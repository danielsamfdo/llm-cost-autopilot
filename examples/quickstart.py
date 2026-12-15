"""Route one prompt per policy and print the routing table + dashboard.

This is the 15-line version of the demo — see the README for the
library form (route() + Tracker).
"""

from llm_cost_autopilot import route
from llm_cost_autopilot.dashboard import render_dashboard, render_routing_table
from llm_cost_autopilot.demo import DEMO_WORKLOAD
from llm_cost_autopilot.tracker import Tracker

tracker = Tracker()
decisions = [route(prompt) for prompt, _ in DEMO_WORKLOAD]
for d in decisions:
    tracker.record(d)

print(render_routing_table(decisions))
print()
print(render_dashboard(tracker.summary()))
