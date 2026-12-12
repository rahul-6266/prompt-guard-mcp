"""Deterministic secret redaction and token estimation for AI prompts."""

from __future__ import annotations

import math
import re

SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("ANTHROPIC_KEY", re.compile(r"\bsk-ant-[A-Za-z0-9\-_]{16,}\b")),
    ("OPENAI_KEY", re.compile(r"\bsk-(?:proj-[A-Za-z0-9\-_]{20,}|[A-Za-z0-9]{20,})\b")),
    (
        "PRIVATE_KEY",
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            re.DOTALL,
        ),
    ),
    ("BEARER_JWT", re.compile(r"\bBearer\s+eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b")),
)


def redact_secrets(text: str) -> dict[str, object]:
    """Redact common API keys, tokens, and private keys from prompt text."""
    if not isinstance(text, str):
        raise TypeError("text must be a str")

    redacted = text
    findings: list[dict[str, object]] = []

    for label, pattern in SECRET_RULES:
        matches = list(pattern.finditer(redacted))
        if matches:
            findings.append({"type": label, "count": len(matches)})
            redacted = pattern.sub(f"[REDACTED_{label}]", redacted)

    return {
        "redacted_text": redacted,
        "findings": findings,
        "total_redactions": sum(int(f["count"]) for f in findings),
    }


def estimate_tokens(text: str) -> dict[str, int]:
    """Estimate character, word, line, and approximate LLM token counts."""
    if not isinstance(text, str):
        raise TypeError("text must be a str")

    chars = len(text)
    words = len(text.split())
    lines = len(text.splitlines()) if text else 0
    approx_tokens = max(1, math.ceil(chars / 4)) if chars else 0
    return {
        "characters": chars,
        "words": words,
        "lines": lines,
        "estimated_tokens": approx_tokens,
    }
