from __future__ import annotations

import re
import time
from typing import Any, Literal, Optional

import httpx

from app.core.config import get_settings
from app.services.embeddings import tokenize
from app.services.evaluation import RAGFaithfulnessEvaluator
from app.services.hybrid_search import HybridResult, HybridSearchEngine


class RAGPipeline:
    """
    Context-aware enterprise RAG orchestrator.
    1. Fast conversational intent router (greetings, thanks, help) -> instant <1ms response without RAG lookup.
    2. Executes tenant-isolated Hybrid Search (BM25 + Dense + RRF) with metadata filtering.
    3. Generates a strictly grounded answer with inline citations [1], [2], ...
       - Uses OpenAI Chat Completions when OPENAI_API_KEY is configured.
       - Uses a deterministic Grounded Extractive Synthesizer when running without an external LLM key.
    """

    GREETING_PHRASES = {
        "hi", "hello", "hey", "hiya", "howdy", "yo", "hola", "sup",
        "good morning", "good afternoon", "good evening", "hi there", "hello there", "hey there",
    }
    THANKS_PHRASES = {
        "thanks", "thank you", "thx", "ty", "thanks a lot", "thank you so much", "appreciate it",
    }
    FAREWELL_PHRASES = {
        "bye", "goodbye", "see ya", "see you", "later", "cya",
    }
    HELP_PHRASES = {
        "help", "who are you", "what are you", "what can you do", "how are you", "how do you work",
    }

    def __init__(self) -> None:
        self.settings = get_settings()
        self.search_engine = HybridSearchEngine()
        self.evaluator = RAGFaithfulnessEvaluator()

    @property
    def active_llm_name(self) -> str:
        if self.settings.GEMINI_API_KEY:
            return self.settings.GEMINI_CHAT_MODEL
        if self.settings.OPENAI_API_KEY:
            return self.settings.OPENAI_CHAT_MODEL
        return "aegis-grounded-synthesizer-v1"

    def _match_conversational_intent(self, query: str, tenant_name: Optional[str] = None) -> Optional[str]:
        normalized = re.sub(r"[^a-z0-9\s]", "", query.lower()).strip()
        normalized = re.sub(r"\s+", " ", normalized)
        if not normalized:
            return None

        org_label = f"**{tenant_name}**'s" if tenant_name else "your organization's"

        if normalized in self.GREETING_PHRASES or normalized.startswith(("hi ", "hello ", "hey ")) and len(normalized.split()) <= 3:
            return (
                f"Hello! I'm **AegisRAG**, your tenant-isolated AI document intelligence assistant for {org_label} workspace.\n\n"
                "Ask me anything about your uploaded **PDFs**, **Notion pages**, or **SQL/CSV/JSON database dumps** — "
                "I'll retrieve the exact passages using Hybrid Search (BM25 + Dense RRF) and cite every source inline."
            )
        if normalized in self.THANKS_PHRASES:
            return "You're welcome! Let me know if you'd like to query another policy, runbook, or dataset."
        if normalized in self.FAREWELL_PHRASES:
            return "Goodbye! Your conversation history remains securely isolated in your tenant vault whenever you return."
        if normalized in self.HELP_PHRASES:
            return (
                f"I'm **AegisRAG**, an enterprise RAG assistant scoped strictly to {org_label} knowledge base. "
                "You can ask questions about security policies, architecture runbooks, contracts, or uploaded datasets, "
                "filter by source type (PDF, Notion, DB Dump), and click any citation badge to inspect the exact source chunk and RRF score."
            )
        return None

    def run(
        self,
        *,
        tenant_id: str,
        query: str,
        search_mode: Literal["hybrid", "dense", "bm25"] = "hybrid",
        hybrid_alpha: float = 0.6,
        top_k: int = 5,
        filters: Optional[dict[str, Any]] = None,
        history: Optional[list[dict[str, str]]] = None,
        tenant_name: Optional[str] = None,
        allow_conversational_bypass: bool = False,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()

        if allow_conversational_bypass:
            smalltalk_reply = self._match_conversational_intent(query, tenant_name=tenant_name)
            if smalltalk_reply is not None:
                total_ms = (time.perf_counter() - t0) * 1000.0
                return {
                    "answer": smalltalk_reply,
                    "effective_query": query,
                    "results": [],
                    "provider": "conversational-router",
                    "llm_model": self.active_llm_name,
                    "latency_ms": round(total_ms, 2),
                    "retrieval_latency_ms": 0.0,
                    "generation_latency_ms": round(total_ms, 2),
                    "evaluation": None,
                }

        effective_query = self._contextualize_query(query, history)

        results = self.search_engine.search(
            tenant_id=tenant_id,
            query=effective_query,
            top_k=top_k,
            search_mode=search_mode,
            hybrid_alpha=hybrid_alpha,
            filters=filters,
        )
        t_retrieval = (time.perf_counter() - t0) * 1000.0

        t_gen_start = time.perf_counter()
        if not results:
            answer = (
                "No matching documents were found in your organization's isolated knowledge base "
                "for the current query and metadata filters. Try broadening your filters or uploading "
                "relevant PDFs, Notion pages, or database dumps."
            )
        else:
            answer = self._generate_answer(query, results, history=history)
        t_gen = (time.perf_counter() - t_gen_start) * 1000.0

        evaluation = self.evaluator.evaluate(
            query=query,
            answer=answer,
            results=results,
        )

        total_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "answer": answer,
            "effective_query": effective_query,
            "results": results,
            "provider": self.search_engine.vector_store.provider_name,
            "llm_model": self.active_llm_name,
            "latency_ms": round(total_ms, 2),
            "retrieval_latency_ms": round(t_retrieval, 2),
            "generation_latency_ms": round(t_gen, 2),
            "evaluation": evaluation,
        }

    def _contextualize_query(
        self,
        query: str,
        history: Optional[list[dict[str, str]]],
    ) -> str:
        """
        Enriches short/follow-up conversational turns (e.g. 'What about its RTO?' or 'Tell me more')
        with salient terms from the previous user turn so Hybrid Search retains topic context.
        """
        if not history:
            return query
        q_tokens = tokenize(query)
        follow_up_pronouns = {"it", "its", "that", "this", "they", "their", "them", "more", "else", "also"}
        is_short_followup = len(q_tokens) <= 7 or bool(follow_up_pronouns & set(q_tokens))
        if not is_short_followup:
            return query

        last_user_msgs = [m["content"] for m in history if m.get("role") == "user"]
        if not last_user_msgs:
            return query
        prev_context = last_user_msgs[-1][:180].strip()
        return f"{query} (context: {prev_context})"

    def _generate_answer(
        self,
        query: str,
        results: list[HybridResult],
        history: Optional[list[dict[str, str]]] = None,
    ) -> str:
        if self.settings.GEMINI_API_KEY:
            try:
                return self._call_gemini(query, results, history=history)
            except Exception:
                pass
        if self.settings.OPENAI_API_KEY:
            try:
                return self._call_openai(query, results, history=history)
            except Exception:
                pass
        return self._synthesize_grounded_answer(query, results)

    def _call_gemini(
        self,
        query: str,
        results: list[HybridResult],
        history: Optional[list[dict[str, str]]] = None,
    ) -> str:
        context_blocks = []
        for idx, r in enumerate(results, start=1):
            context_blocks.append(
                f"[{idx}] Source: {r.document_title} ({r.source_type.upper()} | Dept: {r.department} | {r.confidentiality})\n"
                f"{r.content}"
            )
        context_str = "\n\n".join(context_blocks)

        system_prompt = (
            "You are AegisRAG, a knowledgeable and trustworthy enterprise document intelligence assistant. "
            "Write clear, natural, human-like answers in a confident executive tone using ONLY the provided "
            "tenant-scoped context passages. Do not fabricate or infer numbers, dates, codes, or policies not present in the context. "
            "Important citation rule: place an inline bracketed citation (e.g., [1] or [2]) at the end of EVERY sentence "
            "that states a factual claim, metric, code, or policy from the context — not just once at the end of a paragraph. "
            "Use clean, readable structure (short natural paragraphs or crisp bullet points when comparing multiple items) "
            "without robotic boilerplate headers. If the context does not contain the answer, state that clearly and politely."
        )

        contents: list[dict[str, Any]] = []
        if history:
            for turn in history[-6:]:
                role = "model" if turn.get("role") == "assistant" else "user"
                if turn.get("content"):
                    contents.append({"role": role, "parts": [{"text": turn["content"]}]})

        contents.append(
            {
                "role": "user",
                "parts": [{"text": f"Retrieved Context:\n{context_str}\n\nQuestion: {query}"}],
            }
        )

        model = self.settings.GEMINI_CHAT_MODEL
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={self.settings.GEMINI_API_KEY}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 1024,
            },
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                raise ValueError("Gemini returned no candidates")
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts).strip()
            if not text:
                raise ValueError("Gemini returned empty response text")
            return text

    def _call_openai(
        self,
        query: str,
        results: list[HybridResult],
        history: Optional[list[dict[str, str]]] = None,
    ) -> str:
        context_blocks = []
        for idx, r in enumerate(results, start=1):
            context_blocks.append(
                f"[{idx}] Source: {r.document_title} ({r.source_type.upper()} | Dept: {r.department} | {r.confidentiality})\n"
                f"{r.content}"
            )
        context_str = "\n\n".join(context_blocks)

        system_prompt = (
            "You are AegisRAG, an enterprise document intelligence assistant. "
            "Answer the user's question using ONLY the provided tenant-scoped context passages. "
            "Cite every claim inline using bracketed numbers like [1] or [2]. "
            "Be concise, executive, and accurate. If the context does not contain the answer, say so explicitly."
        )
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        if history:
            for turn in history[-6:]:
                if turn.get("role") in ("user", "assistant") and turn.get("content"):
                    messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": f"Context:\n{context_str}\n\nQuestion: {query}"})

        payload = {
            "model": self.settings.OPENAI_CHAT_MODEL,
            "temperature": 0.1,
            "messages": messages,
        }
        headers = {
            "Authorization": f"Bearer {self.settings.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()

    def _synthesize_grounded_answer(self, query: str, results: list[HybridResult]) -> str:
        """
        High-precision extractive synthesis over RRF-ranked chunks.
        Scores individual sentences against query terms so every claim is 100% grounded
        with zero hallucination and exact inline citations.
        """
        q_tokens = set(tokenize(query))
        stopwords = {
            "what", "when", "where", "which", "who", "how", "does", "do", "is", "are",
            "was", "were", "the", "and", "for", "with", "from", "that", "this", "our",
            "your", "their", "have", "has", "into", "over", "under", "about", "than",
        }
        salient_q_tokens = {t for t in q_tokens if len(t) >= 2 and t not in stopwords} or q_tokens

        def _is_heading_only(sent: str) -> bool:
            s = sent.strip()
            if s.startswith("#"):
                return True
            if re.match(r"^Section\s+\d+[:.\-\s]", s, flags=re.I) and len(s) < 95 and not re.search(r"\d+%|\$\d+|\d+\s*(ms|min|hour|day|ppm|mg|x)\b", s, flags=re.I):
                return True
            return False

        def _score_sentence(sent: str, covered: set[str], rrf_score: float) -> tuple[float, set[str]]:
            s_tokens = set(tokenize(sent))
            overlap = salient_q_tokens & s_tokens
            new_overlap = overlap - covered
            has_data = 0.55 if re.search(r"\d+(?:,\d+)*(?:\.\d+)?%?|\$\d+", sent) else 0.0
            score = (len(new_overlap) * 1.6) + (len(overlap) * 0.6) + has_data + (rrf_score * 1.5)
            return score, overlap

        selected_points: list[tuple[float, int, str, HybridResult]] = []
        covered_tokens: set[str] = set()
        seen_clean: set[str] = set()

        for cite_idx, res in enumerate(results[:4], start=1):
            raw_sentences = [
                s.strip()
                for s in re.split(r"(?<=[.!?])\s+|\n+", res.content)
                if len(s.strip()) >= 25
            ]
            body_sentences = [s for s in raw_sentences if not _is_heading_only(s)]
            sentences = body_sentences or raw_sentences or [res.content.strip()[:260]]

            max_picks = 2 if cite_idx <= 2 else 1
            remaining = list(sentences)
            for pick_num in range(max_picks):
                if not remaining:
                    break
                best_idx = 0
                best_score = -1.0
                best_overlap: set[str] = set()
                for idx_s, sent in enumerate(remaining):
                    sc, ov = _score_sentence(sent, covered_tokens, res.rrf_score)
                    if sc > best_score:
                        best_score = sc
                        best_idx = idx_s
                        best_overlap = ov

                # Only pick a 2nd sentence from the same chunk if it adds new query coverage
                if pick_num > 0 and len(best_overlap - covered_tokens) == 0:
                    break

                chosen = remaining.pop(best_idx)
                cleaned = re.sub(r"\s+", " ", chosen).strip()
                if len(cleaned) > 320:
                    cleaned = cleaned[:317].rstrip() + "..."
                if cleaned.lower() in seen_clean:
                    continue
                seen_clean.add(cleaned.lower())
                covered_tokens |= best_overlap
                selected_points.append((best_score, cite_idx, cleaned, res))

        top_doc = results[0]
        header = (
            f"Based on your organization's indexed knowledge base "
            f"(top match: **{top_doc.document_title}** — {top_doc.department}, {top_doc.confidentiality}):"
        )
        bullets = [
            f"- {sentence} [{cite_idx}]"
            for _, cite_idx, sentence, _ in selected_points
        ]
        source_summary = ", ".join(
            f"[{i}] {r.document_title} ({r.source_type.upper()})"
            for i, r in enumerate(results[:4], start=1)
        )
        return f"{header}\n\n" + "\n".join(bullets) + f"\n\n**Verified Sources:** {source_summary}"

