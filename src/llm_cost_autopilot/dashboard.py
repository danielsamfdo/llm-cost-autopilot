"""Markdown rendering: routing tables and the savings dashboard."""

from __future__ import annotations

from .router import RoutingDecision
from .tracker import Summary

TIER_NAMES = {1: "light", 2: "standard", 3: "flagship"}


def _money(x: float) -> str:
    return f"${x:.4f}"


def render_routing_table(decisions: list[RoutingDecision]) -> str:
    lines = [
        "| # | Prompt | Tier | Routed to | Est. cost | Flagship cost | Saved |",
        "| -: | ------ | ---: | --------- | --------: | ------------: | ----: |",
    ]
    for i, d in enumerate(decisions, 1):
        preview = d.prompt.replace("\n", " ")[:48]
        if len(d.prompt) > 48:
            preview += "…"
        lines.append(
            f"| {i} | {preview} | {d.tier} ({TIER_NAMES[d.tier]}) | {d.model.id} | "
            f"{_money(d.cost_usd)} | {_money(d.baseline_cost_usd)} | "
            f"{d.savings_pct:.0f}% |"
        )
    return "\n".join(lines)


def render_dashboard(summary: Summary, title: str = "Cost Autopilot — savings dashboard") -> str:
    lines = [
        f"## {title}",
        "",
        f"- **Requests:** {summary.requests}",
        f"- **Routed cost:** {_money(summary.total_cost_usd)} "
        f"({_money(summary.avg_cost_per_request)} / request)",
        f"- **Always-flagship cost:** {_money(summary.baseline_cost_usd)} "
        f"({_money(summary.avg_baseline_per_request)} / request)",
        f"- **Saved:** {_money(summary.savings_usd)} ({summary.savings_pct:.1f}%)",
        "",
        "### By model",
        "",
        "| Model | Requests | Cost | Flagship cost | Saved |",
        "| ----- | -------: | ---: | ------------: | ----: |",
    ]
    for model, stats in sorted(summary.by_model.items(),
                               key=lambda kv: -kv[1]["cost_usd"]):
        saved = stats["baseline_cost_usd"] - stats["cost_usd"]
        lines.append(
            f"| {model} | {stats['requests']} | {_money(stats['cost_usd'])} | "
            f"{_money(stats['baseline_cost_usd'])} | {_money(saved)} |"
        )
    lines += [
        "",
        "### By tier",
        "",
        "| Tier | Requests | Cost | Flagship cost | Saved |",
        "| ---: | -------: | ---: | ------------: | ----: |",
    ]
    for tier in sorted(summary.by_tier):
        stats = summary.by_tier[tier]
        saved = stats["baseline_cost_usd"] - stats["cost_usd"]
        lines.append(
            f"| {tier} ({TIER_NAMES[tier]}) | {stats['requests']} | "
            f"{_money(stats['cost_usd'])} | {_money(stats['baseline_cost_usd'])} | "
            f"{_money(saved)} |"
        )
    return "\n".join(lines)
