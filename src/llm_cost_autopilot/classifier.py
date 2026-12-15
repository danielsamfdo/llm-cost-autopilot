"""Prompt difficulty classification — transparent heuristics, no model calls.

The classifier scores a prompt on length, code, reasoning, and
multi-step signals, then maps the score to a capability tier. Every
decision carries its reasons, so a surprising route is debuggable
instead of mysterious. Tune the signals for your workload; the tests
pin the default behavior.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Signals that push a prompt to the flagship tier.
CODE_SIGNALS = (
    "```", "def ", "class ", "function", "traceback", "stack trace",
    "debug", "refactor", "write a python", "write a function",
    "write a sql", "sql query", "regex", "unit test", "pytest",
)
REASONING_SIGNALS = (
    "prove", "proof", "derive", "induction", "theorem",
    "step by step", "multi-step", "multi step", "trade-off", "tradeoff",
    "compare and contrast", "design a system", "architect",
    "solve this", "calculate", "what is the probability",
    "risky", "clause", "liability",
)
# Signals that add one level of difficulty (drafting, explaining, extracting).
MEDIUM_SIGNALS = (
    "draft", "rewrite", "explain", "extract", "summarize this document",
    "compare", "difference between", "pros and cons", "outline",
)
# Signals for trivially easy prompts — only count when the prompt is short.
SIMPLE_SIGNALS = (
    "classify", "translate", "yes or no", "one sentence",
    "capital of", "what is the", "who is", "when did", "list the",
)
HIGH_STAKES_SIGNALS = (
    "production", "legal", "contract", "lawsuit", "medical",
    "important", "customer-facing", "regression",
)

# Length buckets (characters): short / medium / long / very long.
LEN_MEDIUM = 400
LEN_LONG = 4_000
LEN_VERY_LONG = 12_000


@dataclass(frozen=True)
class Classification:
    tier: int  # 1 = light, 2 = standard, 3 = flagship
    reasons: tuple[str, ...]
    signals: tuple[str, ...]


def _contains(prompt: str, signals: tuple[str, ...]) -> tuple[str, ...]:
    """Word-boundary matching, so 'prove' never fires inside 'approve'."""
    return tuple(
        s for s in signals
        if re.search(r"(?<!\w)" + re.escape(s.strip()) + r"(?!\w)", prompt)
    )


def classify(prompt: str) -> Classification:
    """Classify a prompt into a capability tier, with reasons."""
    if not prompt or not prompt.strip():
        raise ValueError("prompt must not be empty")

    text = prompt.strip()
    lowered = text.lower()
    length = len(text)
    reasons: list[str] = []
    signals: list[str] = []

    code = _contains(lowered, CODE_SIGNALS)
    reasoning = _contains(lowered, REASONING_SIGNALS)
    medium = _contains(lowered, MEDIUM_SIGNALS)
    simple = _contains(lowered, SIMPLE_SIGNALS) if length < 1_500 else ()
    high_stakes = _contains(lowered, HIGH_STAKES_SIGNALS)

    score = 0

    if length < LEN_MEDIUM:
        reasons.append(f"short prompt ({length} chars)")
    elif length < LEN_LONG:
        score += 1
        reasons.append(f"medium prompt ({length} chars)")
    elif length < LEN_VERY_LONG:
        score += 2
        reasons.append(f"long prompt ({length} chars)")
    else:
        score += 3
        reasons.append(f"very long prompt ({length} chars)")

    if code:
        score += 3
        signals.extend(code)
        reasons.append(f"code signals: {', '.join(code)}")
    if reasoning:
        score += 3
        signals.extend(reasoning)
        reasons.append(f"reasoning signals: {', '.join(reasoning)}")
    if medium:
        score += 1
        signals.extend(medium)
        reasons.append(f"medium signals: {', '.join(medium)}")
    if simple:
        score -= 1
        signals.extend(simple)
        reasons.append(f"simple-task signals: {', '.join(simple)}")
    if high_stakes:
        signals.extend(high_stakes)
        reasons.append(f"high-stakes signals: {', '.join(high_stakes)}")

    if score <= 0:
        tier = 1
    elif score <= 2:
        tier = 2
    else:
        tier = 3

    return Classification(tier=tier, reasons=tuple(reasons), signals=tuple(signals))
