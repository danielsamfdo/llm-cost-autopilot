"""Request tracking: every routed request is a record; savings are computed, not asserted.

Records are plain dicts serialised as JSONL, so the dashboard can be
rebuilt from the log at any time and the numbers are auditable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .router import RoutingDecision


@dataclass
class RequestRecord:
    prompt_preview: str  # first 80 chars — never log full prompts by default
    tier: int
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    baseline_cost_usd: float
    timestamp: str = ""

    def to_dict(self) -> dict:
        return {
            "prompt_preview": self.prompt_preview,
            "tier": self.tier,
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost_usd": self.cost_usd,
            "baseline_cost_usd": self.baseline_cost_usd,
            "timestamp": self.timestamp or datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def from_dict(cls, row: dict) -> "RequestRecord":
        return cls(
            prompt_preview=row["prompt_preview"],
            tier=int(row["tier"]),
            model=row["model"],
            input_tokens=int(row["input_tokens"]),
            output_tokens=int(row["output_tokens"]),
            cost_usd=float(row["cost_usd"]),
            baseline_cost_usd=float(row["baseline_cost_usd"]),
            timestamp=row.get("timestamp", ""),
        )

    @classmethod
    def from_decision(cls, decision: RoutingDecision) -> "RequestRecord":
        return cls(
            prompt_preview=decision.prompt[:80],
            tier=decision.tier,
            model=decision.model.id,
            input_tokens=decision.input_tokens,
            output_tokens=decision.output_tokens,
            cost_usd=decision.cost_usd,
            baseline_cost_usd=decision.baseline_cost_usd,
        )


@dataclass
class Summary:
    requests: int
    total_cost_usd: float
    baseline_cost_usd: float
    savings_usd: float
    savings_pct: float
    by_model: dict[str, dict]  # model -> {requests, cost_usd, baseline_cost_usd}
    by_tier: dict[int, dict]  # tier -> {requests, cost_usd, baseline_cost_usd}

    @property
    def avg_cost_per_request(self) -> float:
        return self.total_cost_usd / self.requests if self.requests else 0.0

    @property
    def avg_baseline_per_request(self) -> float:
        return self.baseline_cost_usd / self.requests if self.requests else 0.0


@dataclass
class Tracker:
    """In-memory log with optional JSONL persistence."""

    path: Path | None = None
    records: list[RequestRecord] = field(default_factory=list)

    def record(self, decision: RoutingDecision) -> RequestRecord:
        rec = RequestRecord.from_decision(decision)
        self.records.append(rec)
        if self.path is not None:
            with open(self.path, "a") as f:
                f.write(json.dumps(rec.to_dict()) + "\n")
        return rec

    @classmethod
    def load(cls, path: str | Path) -> "Tracker":
        path = Path(path)
        records = []
        if path.exists():
            for line in path.read_text().splitlines():
                if line.strip():
                    records.append(RequestRecord.from_dict(json.loads(line)))
        return cls(path=path, records=records)

    def summary(self) -> Summary:
        total = sum(r.cost_usd for r in self.records)
        baseline = sum(r.baseline_cost_usd for r in self.records)
        savings = baseline - total
        by_model: dict[str, dict] = {}
        by_tier: dict[int, dict] = {}
        for r in self.records:
            m = by_model.setdefault(r.model, {"requests": 0, "cost_usd": 0.0,
                                              "baseline_cost_usd": 0.0})
            m["requests"] += 1
            m["cost_usd"] += r.cost_usd
            m["baseline_cost_usd"] += r.baseline_cost_usd
            t = by_tier.setdefault(r.tier, {"requests": 0, "cost_usd": 0.0,
                                            "baseline_cost_usd": 0.0})
            t["requests"] += 1
            t["cost_usd"] += r.cost_usd
            t["baseline_cost_usd"] += r.baseline_cost_usd
        return Summary(
            requests=len(self.records),
            total_cost_usd=total,
            baseline_cost_usd=baseline,
            savings_usd=savings,
            savings_pct=(savings / baseline * 100) if baseline > 0 else 0.0,
            by_model=by_model,
            by_tier=by_tier,
        )
