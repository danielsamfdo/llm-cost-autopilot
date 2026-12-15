"""Model catalog: prices and capability tiers.

Prices are DEFAULTS (USD per 1M tokens, approximate public list prices
as of Dec 2026). They drift — verify against the provider pricing pages
and override with your own table via :func:`load_models` or the CLI's
``--models`` flag. The router never treats a price as a fact about the
world; it is a config value you own.

Tiers:
- 1 = light — short Q&A, classification, short summaries.
- 2 = standard — drafting, extraction, explanations.
- 3 = flagship — code, hard reasoning, long documents.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Model:
    id: str
    provider: str
    input_per_1m: float  # USD per 1M input tokens
    output_per_1m: float  # USD per 1M output tokens
    tier: int  # 1 = light, 2 = standard, 3 = flagship
    context_window: int  # tokens
    quality: float  # 0..1, rough relative quality within this catalog
    strengths: tuple[str, ...] = ()


DEFAULT_MODELS: tuple[Model, ...] = (
    Model("gemini-2.5-flash-lite", "Google", 0.10, 0.40, 1, 1_000_000, 0.72,
          ("chat", "classification", "extraction")),
    Model("gpt-4o-mini", "OpenAI", 0.15, 0.60, 1, 128_000, 0.75,
          ("chat", "summarization", "classification")),
    Model("llama-3.3-70b", "Groq", 0.35, 0.40, 1, 128_000, 0.70,
          ("chat", "summarization")),
    Model("gemini-2.5-flash", "Google", 0.30, 2.50, 2, 1_000_000, 0.83,
          ("chat", "long-context", "extraction")),
    Model("gpt-4o", "OpenAI", 2.50, 10.00, 2, 128_000, 0.85,
          ("chat", "drafting", "extraction")),
    Model("gpt-5", "OpenAI", 1.25, 10.00, 3, 400_000, 0.94,
          ("code", "reasoning", "agents")),
    Model("gemini-2.5-pro", "Google", 1.25, 10.00, 3, 1_000_000, 0.93,
          ("reasoning", "long-context", "code")),
    Model("claude-sonnet-4-5", "Anthropic", 3.00, 15.00, 3, 200_000, 0.95,
          ("code", "reasoning", "long-context")),
)


def load_models(path: str | Path) -> tuple[Model, ...]:
    """Load a model table from JSON.

    Expected shape: a list of objects with keys ``id``, ``provider``,
    ``input_per_1m``, ``output_per_1m``, ``tier``, ``context_window``,
    ``quality`` and optional ``strengths``. See ``models.example.json``.
    """
    data = json.loads(Path(path).read_text())
    models = []
    for row in data:
        models.append(Model(
            id=row["id"],
            provider=row["provider"],
            input_per_1m=float(row["input_per_1m"]),
            output_per_1m=float(row["output_per_1m"]),
            tier=int(row["tier"]),
            context_window=int(row["context_window"]),
            quality=float(row["quality"]),
            strengths=tuple(row.get("strengths", ())),
        ))
    if not models:
        raise ValueError(f"no models in {path}")
    return tuple(models)


def flagship(models: tuple[Model, ...] = DEFAULT_MODELS) -> Model:
    """The most expensive tier-3 model — the 'always use the best' baseline.

    Falls back to the most expensive model overall if the table has no
    tier-3 model at all (e.g. a tiny custom table).
    """
    tier3 = [m for m in models if m.tier == 3]
    pool = tier3 if tier3 else list(models)
    if not pool:
        raise ValueError("model table is empty")
    # Most expensive by output price, then input price.
    return max(pool, key=lambda m: (m.output_per_1m, m.input_per_1m))
