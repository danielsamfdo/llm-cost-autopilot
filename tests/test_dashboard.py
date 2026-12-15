from llm_cost_autopilot.dashboard import render_dashboard, render_routing_table
from llm_cost_autopilot.demo import DEMO_WORKLOAD
from llm_cost_autopilot.router import route
from llm_cost_autopilot.tracker import Tracker


def _decisions():
    return [route(p) for p, _ in DEMO_WORKLOAD]


def test_routing_table_has_one_row_per_prompt():
    table = render_routing_table(_decisions())
    assert table.count("gemini-2.5-flash-lite") == 3
    assert "gpt-5" in table
    data_rows = [line for line in table.splitlines()
                 if line.startswith("| ") and line[2].isdigit()]
    assert len(data_rows) == len(DEMO_WORKLOAD)


def test_dashboard_reports_savings():
    tracker = Tracker()
    for d in _decisions():
        tracker.record(d)
    dash = render_dashboard(tracker.summary())
    assert "Requests:** 10" in dash
    assert "Saved:** $" in dash
    assert "By model" in dash
    assert "By tier" in dash
    assert "flagship" in dash


def test_dashboard_empty_log_does_not_crash():
    dash = render_dashboard(Tracker().summary())
    assert "Requests:** 0" in dash
