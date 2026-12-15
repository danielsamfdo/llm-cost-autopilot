from llm_cost_autopilot.demo import DEMO_WORKLOAD
from llm_cost_autopilot.router import route
from llm_cost_autopilot.tracker import RequestRecord, Tracker


def _tracked():
    tracker = Tracker()
    for prompt, _ in DEMO_WORKLOAD:
        tracker.record(route(prompt))
    return tracker


def test_summary_totals_match_decisions():
    tracker = _tracked()
    s = tracker.summary()
    assert s.requests == len(DEMO_WORKLOAD)
    assert s.total_cost_usd < s.baseline_cost_usd
    assert s.savings_usd == s.baseline_cost_usd - s.total_cost_usd
    assert s.savings_pct > 50


def test_summary_by_tier_covers_all_tiers():
    s = _tracked().summary()
    assert sorted(s.by_tier) == [1, 2, 3]
    assert s.by_tier[1]["requests"] == 3
    assert s.by_tier[2]["requests"] == 3
    assert s.by_tier[3]["requests"] == 4


def test_summary_by_model_counts():
    s = _tracked().summary()
    assert sum(v["requests"] for v in s.by_model.values()) == len(DEMO_WORKLOAD)
    assert "gemini-2.5-flash-lite" in s.by_model  # tier-1 traffic


def test_prompt_preview_is_truncated():
    rec = RequestRecord.from_decision(route("x" * 500))
    assert len(rec.prompt_preview) == 80


def test_jsonl_roundtrip(tmp_path):
    path = tmp_path / "requests.jsonl"
    tracker = Tracker(path=path)
    tracker.record(route("What is the capital of France?"))
    tracker.record(route("Write a Python function that parses a CSV file, with unit tests."))
    assert path.exists()

    loaded = Tracker.load(path)
    assert loaded.summary().requests == 2
    assert loaded.summary().total_cost_usd == tracker.summary().total_cost_usd


def test_empty_tracker_summary():
    s = Tracker().summary()
    assert s.requests == 0
    assert s.total_cost_usd == 0.0
    assert s.savings_pct == 0.0
    assert s.avg_cost_per_request == 0.0
