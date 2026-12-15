"""CLI: ``python -m llm_cost_autopilot`` runs the demo; subcommands route or report.

Usage:
    python -m llm_cost_autopilot                  # demo workload + dashboard
    python -m llm_cost_autopilot demo --log requests.jsonl
    python -m llm_cost_autopilot route --prompt "What is 2+2?" [--policy balanced]
    python -m llm_cost_autopilot dashboard --log requests.jsonl
    python -m llm_cost_autopilot route --prompt "..." --models my-models.json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .dashboard import render_dashboard, render_routing_table
from .demo import DEMO_WORKLOAD
from .models import DEFAULT_MODELS, load_models
from .router import route
from .tracker import Tracker


def _load_models(path: str | None):
    return load_models(path) if path else DEFAULT_MODELS


def _run_demo(args) -> int:
    models = _load_models(args.models)
    tracker = Tracker(path=Path(args.log) if args.log else None)
    decisions = []
    for prompt, _note in DEMO_WORKLOAD:
        decisions.append(route(prompt, models=models, policy=args.policy))
        tracker.record(decisions[-1])
    print(render_routing_table(decisions))
    print()
    print(render_dashboard(tracker.summary()))
    print()
    print("Costs are estimates from the default price table "
          "(~4 chars/token input, per-tier expected output). "
          "Override prices with --models my-models.json.")
    if args.log:
        print(f"Request log written to {args.log}")
    return 0


def _run_route(args) -> int:
    models = _load_models(args.models)
    d = route(args.prompt, models=models, policy=args.policy)
    print(f"Prompt: {d.prompt[:120]}")
    print(f"Tier: {d.tier} ({d.classification.tier}) — {'; '.join(d.reasons)}")
    print(f"Routed to: {d.model.id} ({d.model.provider})")
    print(f"Est. cost: ${d.cost_usd:.4f} "
          f"({d.input_tokens} in / ~{d.output_tokens} out tokens)")
    print(f"Always-flagship ({d.baseline_model.id}): ${d.baseline_cost_usd:.4f}")
    print(f"Saved: ${d.savings_usd:.4f} ({d.savings_pct:.1f}%)")
    return 0


def _run_dashboard(args) -> int:
    tracker = Tracker.load(args.log)
    print(render_dashboard(tracker.summary()))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="llm-cost-autopilot",
        description="Route each prompt to the cheapest model that can handle it.",
    )
    common = argparse.ArgumentParser(add_help=False)
    # SUPPRESS so a value passed before the subcommand survives;
    # the top-level defaults above apply when nothing is passed.
    common.add_argument("--models", default=argparse.SUPPRESS,
                        help="JSON model table (default: built-in prices)")
    common.add_argument("--policy", default=argparse.SUPPRESS,
                        choices=["cheapest", "balanced", "quality"])
    parser.add_argument("--models", help="JSON model table (default: built-in prices)")
    parser.add_argument("--policy", default="cheapest",
                        choices=["cheapest", "balanced", "quality"])
    sub = parser.add_subparsers(dest="command")

    p_demo = sub.add_parser("demo", parents=[common],
                            help="run the built-in workload and show savings")
    p_demo.add_argument("--log", help="JSONL file to append request records to")
    p_demo.set_defaults(func=_run_demo)

    p_route = sub.add_parser("route", parents=[common],
                             help="route a single prompt")
    p_route.add_argument("--prompt", required=True)
    p_route.set_defaults(func=_run_route)

    p_dash = sub.add_parser("dashboard", parents=[common],
                            help="render the savings dashboard from a log")
    p_dash.add_argument("--log", required=True, help="JSONL request log")
    p_dash.set_defaults(func=_run_dashboard)

    args = parser.parse_args(argv)
    if args.command is None:
        # Default to the demo so `python -m llm_cost_autopilot` just works.
        args.log = None
        return _run_demo(args)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
