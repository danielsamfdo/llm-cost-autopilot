"""LLM Cost Autopilot — route every prompt to the cheapest model that can handle it.

No API keys, no network calls: the router classifies prompts with
transparent heuristics, prices them against a model table, and logs
every decision so the savings dashboard is computed from real records,
not vibes.
"""

from .classifier import Classification, classify
from .models import DEFAULT_MODELS, Model, load_models
from .router import RoutingDecision, estimate_tokens, route, route_with_fallback
from .tracker import RequestRecord, Summary, Tracker

__all__ = [
    "Classification",
    "DEFAULT_MODELS",
    "Model",
    "RequestRecord",
    "RoutingDecision",
    "Summary",
    "Tracker",
    "classify",
    "estimate_tokens",
    "load_models",
    "route",
    "route_with_fallback",
]

__version__ = "0.1.0"
