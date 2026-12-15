import pytest

from llm_cost_autopilot.classifier import classify


def test_trivial_fact_is_tier_1():
    assert classify("What is the capital of France?").tier == 1


def test_classification_is_tier_1():
    c = classify("Classify this ticket as billing or technical: 'charged twice.'")
    assert c.tier == 1


def test_drafting_is_tier_2():
    assert classify("Draft a polite follow-up email about an unpaid invoice.").tier == 2


def test_explanation_is_tier_2():
    c = classify("Explain the difference between TCP and UDP for a junior engineer.")
    assert c.tier == 2


def test_code_is_tier_3():
    c = classify("Write a Python function that parses a CSV file, with unit tests.")
    assert c.tier == 3
    assert any("code" in r for r in c.reasons)


def test_proof_is_tier_3():
    assert classify("Prove by induction that the sum of the first n odd numbers is n squared.").tier == 3


def test_very_long_prompt_is_tier_3():
    assert classify("Summarize this document: " + ("lorem ipsum dolor sit amet. " * 600)).tier == 3


def test_empty_prompt_raises():
    with pytest.raises(ValueError):
        classify("   ")


def test_reasons_are_nonempty_and_specific():
    c = classify("Debug this traceback: FileNotFoundError in app.py")
    assert c.reasons
    assert c.signals
