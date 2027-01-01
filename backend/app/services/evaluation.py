from __future__ import annotations

import math
import re
from typing import Any, Literal, Optional

import numpy as np

from app.services.embeddings import EmbeddingService, tokenize
from app.services.hybrid_search import HybridResult

STOP_WORDS = {
    # English
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can", "could",
    "did", "do", "does", "for", "from", "had", "has", "have", "how", "i", "if", "in",
    "into", "is", "it", "its", "may", "me", "might", "more", "most", "my", "no", "not",
    "of", "on", "or", "our", "out", "over", "shall", "should", "so", "some", "such",
    "than", "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "those", "to", "under", "up", "us", "was", "we", "were", "what", "when", "where",
    "which", "while", "who", "why", "will", "with", "would", "you", "your",
    "also", "just", "only", "very", "well", "using", "used", "via", "within", "across",
    "between", "through", "during", "following", "subsequently", "however", "therefore",
    "additionally", "specifically", "both", "each", "every", "either", "neither", "per",
    "onto", "upon", "since", "until", "before", "after", "because", "although", "though",
    "whether", "without", "instead", "rather", "about", "above", "below",
    # German
    "aber", "alle", "als", "am", "an", "auch", "auf", "aus", "bei", "beim", "bis", "bzw",
    "damit", "dann", "das", "dass", "dem", "den", "der", "des", "deren", "dessen", "die",
    "dies", "diese", "diesem", "diesen", "dieser", "dieses", "doch", "durch", "ein", "eine",
    "einem", "einen", "einer", "eines", "für", "hat", "haben", "hatte", "hier", "ihr", "ihre",
    "im", "in", "ist", "jedoch", "kann", "können", "mit", "muss", "müssen", "nach", "nicht",
    "noch", "nur", "oder", "ohne", "sehr", "sein", "seine", "sich", "sie", "sind", "so",
    "sowie", "über", "um", "und", "uns", "unser", "unsere", "unter", "vom", "von", "vor",
    "wann", "war", "waren", "warum", "was", "welche", "welchem", "welchen", "welcher",
    "welches", "wenn", "wer", "werden", "wie", "wird", "wir", "wo", "zu", "zum", "zur", "zwischen",
}

CITATION_RE = re.compile(r"\[(\d+)\]")
# Captures concrete numbers, currencies ($/€), percentages, technical units, and enterprise/DIN codes
LITERAL_RE = re.compile(
    r"(?:[$€][\d.,]+|\b\d+(?:[.,]\d+)*(?:%|ms|s|mg|nm|gb|mb|ghz|kg|bar|kw|mm|rpm|std)?\b|\b[A-Z]{2,6}-\d+[A-Z0-9-]*\b)",
    re.IGNORECASE,
)


def _content_tokens(text: str) -> set[str]:
    tokens: set[str] = set()
    for raw in tokenize(text):
        parts = [raw]
        if "_" in raw:
            parts.extend(p for p in raw.split("_") if p)
        for t in parts:
            if len(t) >= 2 and t not in STOP_WORDS:
                tokens.add(t)
    return tokens


def _light_stem(token: str) -> str:
    """Lightweight bilingual (EN + DE) morphological normalizer for natural LLM inflections."""
    if len(token) <= 4 or token.isdigit():
        return token
    for suffix in (
        "ungen", "ation", "ition", "ment", "ness", "heit", "keit", "lich", "isch",
        "ung", "ing", "ied", "ies", "ern", "en", "er", "ed", "es", "em", "ly", "s", "e",
    ):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[: -len(suffix)]
    return token


def _lexical_entailment(claim_tokens: set[str], scope_tokens: set[str]) -> float:
    if not claim_tokens:
        return 1.0
    if not scope_tokens:
        return 0.0

    scope_stems = {_light_stem(t) for t in scope_tokens}
    scope_prefixes = {t[:5] for t in scope_tokens if len(t) >= 5}
    matched = 0.0
    for tok in claim_tokens:
        if tok in scope_tokens:
            matched += 1.0
        elif _light_stem(tok) in scope_stems:
            matched += 0.95
        elif len(tok) >= 5 and tok[:5] in scope_prefixes:
            matched += 0.85
        elif any(
            (len(st) >= 3 and tok.startswith(st) and len(tok) - len(st) <= 4)
            or (len(tok) >= 3 and st.startswith(tok) and len(st) - len(tok) <= 4)
            for st in scope_tokens
            if not st.isdigit() and not tok.isdigit()
        ):
            # Handles standard abbreviations such as max <-> maximum, config <-> configuration
            matched += 0.85
    return min(1.0, matched / len(claim_tokens))


def _chunk_sentence_windows(text: str) -> list[str]:
    """Splits a chunk into individual sentences and 2-sentence sliding windows for claim-level semantic entailment."""
    raw_sents = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", text)
        if len(s.strip()) >= 15
    ]
    if not raw_sents:
        return [text]
    windows = list(raw_sents)
    for i in range(len(raw_sents) - 1):
        windows.append(f"{raw_sents[i]} {raw_sents[i + 1]}")
    windows.append(text)
    return windows


def _extract_literals(text: str) -> set[str]:
    cleaned = CITATION_RE.sub("", text)
    literals: set[str] = set()
    for match in LITERAL_RE.findall(cleaned):
        norm = match.strip().lower().replace(",", "")
        if len(norm) >= 1 and norm not in {"1", "2", "3", "4", "5"}:
            literals.add(norm)
    return literals


def _cosine_sim(vec_a: list[float], vec_b: list[float]) -> float:
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom <= 1e-9:
        return 0.0
    return max(0.0, min(1.0, float(np.dot(a, b) / denom)))


def _split_answer_claims(answer: str) -> list[str]:
    """
    Extracts verifiable factual claim sentences from a RAG answer, ignoring
    boilerplate headers/footers like 'Based on your organization...' or '**Verified Sources:**'.
    """
    lines = [ln.strip() for ln in answer.splitlines() if ln.strip()]
    claims: list[str] = []

    for ln in lines:
        lower = ln.lower()
        if lower.startswith("**verified sources:**") or lower.startswith("verified sources:"):
            continue
        if lower.startswith("based on your organization's indexed knowledge base") and ln.endswith(":"):
            continue
        if ln.startswith("#"):
            continue
        # Strip leading markdown bullet/numbering
        clean_ln = re.sub(r"^(?:[-*•]|\d+\.)\s+", "", ln).strip()
        if len(clean_ln) < 18:
            continue
        # Skip non-factual list lead-in lines ending with ':' when they contain no concrete literals or citations
        if clean_ln.endswith(":") and not CITATION_RE.search(clean_ln) and not _extract_literals(clean_ln):
            continue

        # Split multi-sentence paragraphs into individual claims without detaching trailing [1] citation markers
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+(?!\[\d+\])(?=[A-ZÄÖÜ0-9\"*])", clean_ln)
            if s.strip()
        ]
        for sent in sentences:
            if len(sent) >= 18:
                claims.append(sent)

    if not claims and answer.strip():
        claims = [answer.strip()[:320]]
    return claims


class RAGFaithfulnessEvaluator:
    """
    Deterministic, zero-external-API RAG Faithfulness & Groundedness Evaluator (Mini-RAGAS).
    Computes:
      - faithfulness_score: Claim-by-claim lexical + semantic + numeric/code entailment against retrieved chunks.
      - citation_coverage: Fraction of factual claims carrying valid inline citation markers [1], [2], ...
      - answer_relevance: How directly the answer addresses the user's query (lexical + semantic).
      - context_precision: Quality/relevance of the retrieved chunks relative to the query.
      - overall_score & hallucination_risk ('low' | 'medium' | 'high').
    """

    def __init__(self) -> None:
        self.embedder = EmbeddingService()

    def evaluate(
        self,
        *,
        query: str,
        answer: str,
        results: list[HybridResult],
    ) -> dict[str, Any]:
        if not results:
            no_match_ack = any(
                phrase in answer.lower()
                for phrase in (
                    "no matching documents",
                    "does not contain",
                    "not found",
                    "cannot answer",
                    "keine passenden dokumente",
                    "nicht enthalten",
                    "nicht gefunden",
                )
            )
            faith = 1.0 if no_match_ack else 0.0
            overall = round(0.45 * faith, 4)
            return {
                "faithfulness_score": faith,
                "citation_coverage": 0.0,
                "answer_relevance": 0.25 if no_match_ack else 0.0,
                "context_precision": 0.0,
                "overall_score": overall,
                "hallucination_risk": "medium" if no_match_ack else "high",
                "supported_claims": 1 if no_match_ack else 0,
                "total_claims": 1,
                "invalid_citations": [],
                "warnings": [
                    "No matching chunks retrieved for this query — possible knowledge base gap."
                ],
                "claims": [],
            }

        chunk_map: dict[int, HybridResult] = {
            idx: r for idx, r in enumerate(results, start=1)
        }
        chunk_tokens: dict[int, set[str]] = {
            idx: _content_tokens(f"{r.document_title} {r.department} {r.content}")
            for idx, r in chunk_map.items()
        }
        chunk_raw_lower: dict[int, str] = {
            idx: f"{r.document_title} {r.content}".lower().replace(",", "")
            for idx, r in chunk_map.items()
        }
        chunk_vecs: dict[int, list[float]] = {
            idx: self.embedder._embed_local(f"{r.document_title} {r.content}")
            for idx, r in chunk_map.items()
        }
        chunk_window_vecs: dict[int, list[list[float]]] = {
            idx: [
                self.embedder._embed_local(win)
                for win in _chunk_sentence_windows(f"{r.document_title}. {r.content}")
            ]
            for idx, r in chunk_map.items()
        }

        all_context_tokens: set[str] = set().union(*chunk_tokens.values())
        all_context_raw_lower = " ".join(chunk_raw_lower.values())

        claims = _split_answer_claims(answer)
        claim_reports: list[dict[str, Any]] = []
        invalid_citations: set[int] = set()
        cited_claim_count = 0
        supported_claims = 0
        total_support_sum = 0.0
        unverified_literal_total = 0

        for claim in claims:
            raw_cite_ids = [int(m) for m in CITATION_RE.findall(claim)]
            valid_cite_ids = [cid for cid in raw_cite_ids if cid in chunk_map]
            for cid in raw_cite_ids:
                if cid not in chunk_map:
                    invalid_citations.add(cid)

            if valid_cite_ids:
                cited_claim_count += 1

            claim_text_clean = CITATION_RE.sub("", claim).strip()
            c_tokens = _content_tokens(claim_text_clean)
            c_literals = _extract_literals(claim_text_clean)
            c_vec = self.embedder._embed_local(claim_text_clean)

            # Determine evidence scope: cited chunks if cited, else best-matching chunk across all retrieved chunks
            candidate_ids = valid_cite_ids if valid_cite_ids else list(chunk_map.keys())
            best_lex = 0.0
            best_sem = 0.0

            # Union check across cited chunks (a claim may synthesize [1][2])
            if valid_cite_ids:
                scope_tokens = set().union(*(chunk_tokens[cid] for cid in valid_cite_ids))
                scope_raw = " ".join(chunk_raw_lower[cid] for cid in valid_cite_ids)
                best_lex = _lexical_entailment(c_tokens, scope_tokens)
                best_sem = max(
                    _cosine_sim(c_vec, w_vec)
                    for cid in valid_cite_ids
                    for w_vec in chunk_window_vecs[cid]
                )
            else:
                scope_raw = all_context_raw_lower
                for cid in candidate_ids:
                    lex = _lexical_entailment(c_tokens, chunk_tokens[cid])
                    sem = max(_cosine_sim(c_vec, w_vec) for w_vec in chunk_window_vecs[cid])
                    if lex > best_lex:
                        best_lex = lex
                    if sem > best_sem:
                        best_sem = sem
                # Also allow union overlap across retrieved chunks with slight discount
                if c_tokens:
                    union_lex = _lexical_entailment(c_tokens, all_context_tokens)
                    best_lex = max(best_lex, union_lex * 0.92)

            # Verify concrete numbers, currencies, percentages, and error/compound codes
            unverified_literals: list[str] = []
            for lit in sorted(c_literals):
                if lit not in scope_raw:
                    # Also check stripped unit variant (e.g. '150mg' -> '150')
                    base_num = re.sub(r"[a-z%$]+$", "", lit)
                    if not (base_num and len(base_num) >= 2 and base_num in scope_raw):
                        unverified_literals.append(lit)

            literal_factor = 1.0
            verified_literal_bonus = 0.0
            if c_literals:
                verified_ratio = (len(c_literals) - len(unverified_literals)) / len(c_literals)
                if unverified_literals:
                    literal_factor = 0.45 + 0.55 * verified_ratio
                else:
                    # All concrete numbers/codes in the claim are verbatim-verified in the cited chunk(s)
                    verified_literal_bonus = 0.08
                unverified_literal_total += len(unverified_literals)

            # Combined claim support score (weighted blend of morphological lexical + sentence-window semantic entailment)
            raw_support = (0.62 * best_lex) + (0.38 * best_sem) + verified_literal_bonus
            if not valid_cite_ids:
                raw_support *= 0.88  # small penalty for uncited factual claims
            support_score = max(0.0, min(1.0, raw_support * literal_factor))

            if support_score >= 0.55 and not unverified_literals:
                status: Literal["supported", "partial", "unsupported"] = "supported"
                supported_claims += 1
            elif support_score >= 0.35:
                status = "partial"
                if support_score >= 0.50:
                    supported_claims += 1
            else:
                status = "unsupported"

            total_support_sum += support_score
            claim_reports.append(
                {
                    "text": claim[:280],
                    "cited_ids": valid_cite_ids,
                    "support_score": round(support_score, 4),
                    "status": status,
                    "unverified_literals": unverified_literals,
                }
            )

        total_claims = len(claims)
        faithfulness_score = (total_support_sum / total_claims) if total_claims else 0.0
        citation_coverage = (cited_claim_count / total_claims) if total_claims else 0.0

        # Answer relevance vs query
        q_tokens = _content_tokens(query)
        ans_tokens = _content_tokens(answer)
        q_vec = self.embedder._embed_local(query)
        ans_vec = self.embedder._embed_local(answer)
        q_lex_recall = (len(q_tokens & ans_tokens) / len(q_tokens)) if q_tokens else 0.5
        q_sem = _cosine_sim(q_vec, ans_vec)
        answer_relevance = max(0.0, min(1.0, (0.55 * q_lex_recall) + (0.45 * q_sem)))

        # Context precision across retrieved top-K chunks
        chunk_prec_scores: list[float] = []
        for idx, res in chunk_map.items():
            c_toks = chunk_tokens[idx]
            lex_hit = (len(q_tokens & c_toks) / len(q_tokens)) if q_tokens else 0.0
            sem_hit = max(res.dense_score, _cosine_sim(q_vec, chunk_vecs[idx]))
            rrf_norm = min(1.0, res.rrf_score) if res.rrf_score <= 1.0 else min(1.0, res.rrf_score / 5.0)
            chunk_prec = max(0.0, min(1.0, 0.45 * lex_hit + 0.30 * sem_hit + 0.25 * rrf_norm))
            chunk_prec_scores.append(chunk_prec)
        # Weight higher-ranked chunks slightly more (DCG-style weighting)
        weights = [1.0 / math.log2(i + 2) for i in range(len(chunk_prec_scores))]
        context_precision = (
            sum(s * w for s, w in zip(chunk_prec_scores, weights)) / sum(weights)
            if chunk_prec_scores
            else 0.0
        )

        # Penalize out-of-range hallucinated citation indices
        invalid_penalty = min(0.25, 0.1 * len(invalid_citations))
        faithfulness_score = max(0.0, faithfulness_score - invalid_penalty)

        overall_score = max(
            0.0,
            min(
                1.0,
                (0.40 * faithfulness_score)
                + (0.25 * citation_coverage)
                + (0.20 * answer_relevance)
                + (0.15 * context_precision),
            ),
        )

        if faithfulness_score >= 0.72 and overall_score >= 0.65 and not invalid_citations and unverified_literal_total == 0:
            hallucination_risk: Literal["low", "medium", "high"] = "low"
        elif faithfulness_score >= 0.48 and overall_score >= 0.45:
            hallucination_risk = "medium"
        else:
            hallucination_risk = "high"

        warnings: list[str] = []
        if invalid_citations:
            warnings.append(
                f"Out-of-range citation marker(s) detected: {sorted(invalid_citations)} (only {len(results)} chunks retrieved)."
            )
        if unverified_literal_total > 0:
            warnings.append(
                f"{unverified_literal_total} numeric/code literal(s) in the answer could not be verified in the cited chunks."
            )
        if citation_coverage < 0.5:
            warnings.append("Less than 50% of factual claims contain inline source citations.")
        if context_precision < 0.30:
            warnings.append("Low retrieval confidence — retrieved chunks have weak overlap with the query.")

        return {
            "faithfulness_score": round(faithfulness_score, 4),
            "citation_coverage": round(citation_coverage, 4),
            "answer_relevance": round(answer_relevance, 4),
            "context_precision": round(context_precision, 4),
            "overall_score": round(overall_score, 4),
            "hallucination_risk": hallucination_risk,
            "supported_claims": supported_claims,
            "total_claims": total_claims,
            "invalid_citations": sorted(invalid_citations),
            "warnings": warnings,
            "claims": claim_reports,
        }


def score_eval_case(
    *,
    expected_answer: str,
    expected_keywords: list[str],
    expected_source_type: Optional[str],
    expected_document_title: Optional[str],
    generated_answer: str,
    results: list[HybridResult],
    evaluation: dict[str, Any],
) -> dict[str, Any]:
    """
    Computes benchmark metrics for a single Golden QA test case against actual RAG output.
    """
    embedder = EmbeddingService()
    ans_lower = generated_answer.lower()
    context_lower = " ".join(f"{r.document_title} {r.content}".lower() for r in results)

    # 1. Keyword Recall (in generated answer) & Keyword Context Recall (in retrieved chunks)
    matched_keywords: list[str] = []
    missing_keywords: list[str] = []
    ctx_matched_keywords = 0

    for kw in expected_keywords:
        kw_norm = kw.strip().lower()
        if not kw_norm:
            continue
        kw_compact = kw_norm.replace(",", "")
        if kw_norm in ans_lower or kw_compact in ans_lower.replace(",", ""):
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)

        if kw_norm in context_lower or kw_compact in context_lower.replace(",", ""):
            ctx_matched_keywords += 1

    keyword_recall = (
        len(matched_keywords) / len(expected_keywords)
        if expected_keywords
        else 1.0
    )

    # 2. Context Recall@K: checks expected doc title / source type + expected keywords in retrieved context
    context_signals: list[float] = []
    if expected_keywords:
        context_signals.append(ctx_matched_keywords / len(expected_keywords))
    if expected_document_title:
        title_hit = any(expected_document_title.lower() in r.document_title.lower() for r in results)
        context_signals.append(1.0 if title_hit else 0.0)
    if expected_source_type:
        src_hit = any(r.source_type.lower() == expected_source_type.lower() for r in results)
        context_signals.append(1.0 if src_hit else 0.0)

    context_recall = (
        sum(context_signals) / len(context_signals)
        if context_signals
        else (1.0 if results else 0.0)
    )

    # 3. Expected Answer Similarity (lexical + dense local semantic cosine)
    exp_tokens = _content_tokens(expected_answer)
    gen_tokens = _content_tokens(generated_answer)
    lex_sim = (len(exp_tokens & gen_tokens) / len(exp_tokens)) if exp_tokens else 0.0
    sem_sim = _cosine_sim(
        embedder._embed_local(expected_answer),
        embedder._embed_local(generated_answer),
    )
    expected_answer_similarity = max(0.0, min(1.0, 0.55 * lex_sim + 0.45 * sem_sim))

    faithfulness = float(evaluation.get("faithfulness_score", 0.0))
    passed = (
        faithfulness >= 0.60
        and context_recall >= 0.50
        and (keyword_recall >= 0.50 if expected_keywords else expected_answer_similarity >= 0.40)
    )

    return {
        "keyword_recall": round(keyword_recall, 4),
        "context_recall": round(context_recall, 4),
        "expected_answer_similarity": round(expected_answer_similarity, 4),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "passed": passed,
    }

