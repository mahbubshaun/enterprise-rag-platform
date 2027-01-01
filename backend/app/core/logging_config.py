from __future__ import annotations

import logging
import re
import sys

# Patterns for lightweight DSGVO/GDPR PII redaction in audit telemetry
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[\s-]?[A-Z0-9]){11,30}\b")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,5}(?!\w)")
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")


def configure_logging(level: str = "INFO") -> None:
    """Configures structured single-line logging across the FastAPI backend."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger("aegisrag")
    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s level=%(levelname)s logger=%(name)s msg=%(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)
    root.setLevel(numeric_level)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"aegisrag.{name}")


def redact_pii(text: str) -> str:
    """
    Masks common personal identifiers (emails, IBANs, payment card numbers, phone numbers)
    before persisting user query snippets in audit logs (DSGVO Art. 5 data minimization).
    """
    if not text:
        return text
    masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    masked = _IBAN_RE.sub("[REDACTED_IBAN]", masked)
    masked = _CARD_RE.sub("[REDACTED_CARD]", masked)
    masked = _PHONE_RE.sub("[REDACTED_PHONE]", masked)
    return masked
