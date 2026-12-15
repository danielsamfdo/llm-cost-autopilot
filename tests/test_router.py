import pytest

from llm_cost_autopilot.demo import DEMO_WORKLOAD
from llm_cost_autopilot.models import DEFAULT_MODELS, Model, flagship
from llm_cost_autopilot.router import (
    blended_cost,
    estimate_tokens,
    route,
    route_with_fallback,
)

SIMPLE = "What is the capital of France?"
CODE = "Write a Python function that parses a CSV file, with unit tests."
LONG = "Summarize this contract: " + ("clause text. " * 800)


def test_estimate_tokens_roughly_four_chars():
    assert estimate_tokens("a" * 400) == 100
    assert estimate_tokens("") == 1


def test_blended_cost_math():
    m = Model("x", "Test", 1.00, 4.00, 1, 1000, 0.5)
    assert blended_cost(m, 1_000_000, 1_000_000) == pytest.approx(5.0)


def test_simple_prompt_goes_to_cheapest_tier_1():
    d = route(SIMPLE)
    assert d.tier == 1
    assert d.model.id == "gemini-2.5-flash-lite"  # cheapest tier-1 by blended cost
    assert d.savings_pct > 90  # trivial prompt vs flagship


def test_code_never_goes_to_a_light_model():
    d = route(CODE)
    assert d.tier == 3
    assert d.model.tier == 3


def test_quality_policy_always_uses_flagship():
    d = route(SIMPLE, policy="quality")
    assert d.model.id == flagship().id
    assert d.savings_pct == pytest.approx(0.0)


def test_balanced_policy_escalates_high_stakes():
    d = route("Draft a follow-up email about our production outage for a customer.",
              policy="balanced")
    assert d.tier == 3  # tier 2 drafting + high-stakes escalation
    d_cheap = route("Draft a follow-up email about our production outage for a customer.",
                    policy="cheapest")
    assert d_cheap.tier == 2


def test_unknown_policy_raises():
    with pytest.raises(ValueError):
        route(SIMPLE, policy="yolo")


def test_missing_tier_falls_back_up():
    # A table with only tier-1 models: a code prompt must still route somewhere.
    tiny = (Model("mini", "Test", 0.10, 0.40, 1, 1000, 0.5),)
    d = route(CODE, models=tiny)
    assert d.model.id == "mini"


def test_demo_workload_saves_money():
    decisions = [route(p) for p, _ in DEMO_WORKLOAD]
    total = sum(d.cost_usd for d in decisions)
    baseline = sum(d.baseline_cost_usd for d in decisions)
    assert total < baseline
    assert (baseline - total) / baseline > 0.5  # >50% saved on the demo mix
    tiers = {d.tier for d in decisions}
    assert tiers == {1, 2, 3}  # workload spans all tiers


def test_demo_workload_tiers_match_expectations():
    expected = [1, 1, 1, 2, 2, 2, 3, 3, 3, 3]
    actual = [route(p).tier for p, _ in DEMO_WORKLOAD]
    assert actual == expected


def test_fallback_escalates_when_light_model_fails():
    calls = []

    def attempt(model, prompt):
        calls.append(model.id)
        return (model.tier == 3, 100)  # light/standard models "fail" this prompt

    d, attempts = route_with_fallback(SIMPLE, attempt)
    assert d.model.tier == 3
    assert len(attempts) == 3  # tier 1 fails, tier 2 fails, tier 3 succeeds
    assert attempts[-1][1] is True
    assert attempts[0][0] == "gemini-2.5-flash-lite"


def test_fallback_returns_first_success():
    def attempt(model, prompt):
        return (True, 100)

    d, attempts = route_with_fallback(SIMPLE, attempt)
    assert len(attempts) == 1
    assert d.model.id == "gemini-2.5-flash-lite"


def test_custom_price_table_is_honored():
    custom = (
        Model("cheap", "Test", 0.01, 0.01, 1, 1000, 0.5),
        Model("pricey", "Test", 9.00, 9.00, 1, 1000, 0.9),
        Model("flag", "Test", 5.00, 5.00, 3, 1000, 0.9),
    )
    d = route(SIMPLE, models=custom)
    assert d.model.id == "cheap"
    assert d.baseline_model.id == "flag"
