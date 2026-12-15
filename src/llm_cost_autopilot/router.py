"""Routing: pick the cheapest model that meets the prompt's tier.

Policies:
- ``cheapest`` (default): cheapest model in the required tier.
- ``balanced``: cheapest in tier, but escalate one tier for high-stakes
  prompts (production / legal / medical / customer-facing).
- ``quality``: always the flagship — the baseline everything is measured
  against. Useful for A/B comparisons, not for saving money.

Cost math uses a ~4-chars-per-token estimate for input tokens and a
per-tier expected output length. Both are estimates and are labelled
as such wherever they are shown; the tracker records what you actually
spent when you wire it to real calls.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .classifier import HIGH_STAKES_SIGNALS, Classification, classify
from .models import DEFAULT_MODELS, Model, flagship

# Expected output length (tokens) per tier, used for cost estimates.
EXPECTED_OUTPUT_TOKENS = {1: 150, 2: 400, 3: 800}

POLICIES = ("cheapest", "balanced", "quality")


@dataclass(frozen=True)
class RoutingDecision:
    prompt: str
    tier: int
    model: Model
    input_tokens: int
    output_tokens: int  # expected output tokens (estimate)
    cost_usd: float
    baseline_model: Model
    baseline_cost_usd: float
    savings_usd: float
    savings_pct: float  # 0..100 vs the always-flagship baseline
    reasons: tuple[str, ...]
    policy: str
    classification: Classification


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 characters per token. Documented approximation."""
    return max(1, math.ceil(len(text) / 4))


def blended_cost(model: Model, input_tokens: int, output_tokens: int) -> float:
    return (
        input_tokens * model.input_per_1m / 1_000_000
        + output_tokens * model.output_per_1m / 1_000_000
    )


def _cheapest_in_tier(models: tuple[Model, ...], tier: int,
                      input_tokens: int, output_tokens: int) -> Model | None:
    candidates = [m for m in models if m.tier == tier]
    if not candidates:
        return None
    # Cheapest blended cost; ties break toward higher quality.
    return min(candidates,
               key=lambda m: (blended_cost(m, input_tokens, output_tokens), -m.quality))


def _pick_model(models: tuple[Model, ...], tier: int,
                input_tokens: int, output_tokens: int) -> Model:
    """Cheapest model at the tier, falling back up (then down) if the tier is empty."""
    model = _cheapest_in_tier(models, tier, input_tokens, output_tokens)
    if model is not None:
        return model
    for fallback_tier in (tier + 1, tier + 2, tier - 1, tier - 2):
        model = _cheapest_in_tier(models, fallback_tier, input_tokens, output_tokens)
        if model is not None:
            return model
    raise ValueError("model table is empty")


def route(prompt: str, models: tuple[Model, ...] = DEFAULT_MODELS,
          policy: str = "cheapest",
          expected_output_tokens: int | None = None) -> RoutingDecision:
    """Route one prompt. Returns the decision, including cost vs baseline."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}; expected one of {POLICIES}")

    classification = classify(prompt)
    tier = classification.tier
    reasons = list(classification.reasons)

    if policy == "quality":
        tier = 3
        reasons.append("quality policy: always flagship")
    elif policy == "balanced":
        lowered = prompt.lower()
        if any(s in lowered for s in HIGH_STAKES_SIGNALS) and tier < 3:
            tier += 1
            reasons.append("balanced policy: high-stakes prompt escalated one tier")

    input_tokens = estimate_tokens(prompt)
    output_tokens = expected_output_tokens or EXPECTED_OUTPUT_TOKENS[tier]
    if policy == "quality":
        # Quality means the flagship itself, not the cheapest flagship-tier model.
        model = flagship(models)
    else:
        model = _pick_model(models, tier, input_tokens, output_tokens)

    base = flagship(models)
    cost = blended_cost(model, input_tokens, output_tokens)
    baseline_cost = blended_cost(base, input_tokens, output_tokens)
    savings = baseline_cost - cost
    savings_pct = (savings / baseline_cost * 100) if baseline_cost > 0 else 0.0

    return RoutingDecision(
        prompt=prompt,
        tier=tier,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        baseline_model=base,
        baseline_cost_usd=baseline_cost,
        savings_usd=savings,
        savings_pct=savings_pct,
        reasons=tuple(reasons),
        policy=policy,
        classification=classification,
    )


def route_with_fallback(prompt: str, attempt, models: tuple[Model, ...] = DEFAULT_MODELS,
                        policy: str = "cheapest"):
    """Route, then escalate on failure.

    ``attempt(model, prompt)`` returns ``(ok, output_tokens)``. If the
    chosen model fails, the next tier up is tried, until the flagship.
    Returns ``(decision, attempts)`` where ``attempts`` is a list of
    ``(model_id, ok)``. A failed cheap attempt still costs its input
    tokens; the decision's cost reflects only the successful attempt,
    and the caller can add failed-attempt costs from ``attempts``.
    """
    decision = route(prompt, models=models, policy=policy)
    attempts: list[tuple[str, bool]] = []
    tier = decision.tier
    current = decision
    while True:
        ok, _out = attempt(current.model, prompt)
        attempts.append((current.model.id, ok))
        if ok or tier >= 3:
            return current, attempts
        tier += 1
        current = _reroute_at_tier(prompt, models, tier, current.output_tokens)


def _reroute_at_tier(prompt: str, models: tuple[Model, ...], tier: int,
                     output_tokens: int) -> RoutingDecision:
    """Internal helper: route a prompt at a forced tier (for escalation)."""
    classification = classify(prompt)
    input_tokens = estimate_tokens(prompt)
    model = _pick_model(models, tier, input_tokens, output_tokens)
    base = flagship(models)
    cost = blended_cost(model, input_tokens, output_tokens)
    baseline_cost = blended_cost(base, input_tokens, output_tokens)
    savings = baseline_cost - cost
    return RoutingDecision(
        prompt=prompt,
        tier=tier,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        baseline_model=base,
        baseline_cost_usd=baseline_cost,
        savings_usd=savings,
        savings_pct=(savings / baseline_cost * 100) if baseline_cost > 0 else 0.0,
        reasons=classification.reasons + (f"escalated to tier {tier} after failure",),
        policy="cheapest",
        classification=classification,
    )
