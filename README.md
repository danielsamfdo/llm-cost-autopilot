# LLM Cost Autopilot

**Stop paying flagship prices for "What is the capital of France?"**

Every prompt you send to a flagship model costs 10–50× what a light model
would charge — and most prompts don't need the flagship. LLM Cost Autopilot
is a drop-in router: it classifies each prompt (code, hard reasoning, long
document → flagship; drafting, extraction → standard; trivia, classification
→ light), sends it to the cheapest model in that tier, and logs every
decision so the savings dashboard is computed from real records.

```text
| #  | Prompt | Tier | Routed to | Est. cost | Flagship cost | Saved |
| -: | ------ | ---: | --------- | --------: | ------------: | ----: |
|  1 | What is the capital of France? | 1 (light) | gemini-2.5-flash-lite | $0.0001 | $0.0023 | 97% |
|  2 | Summarize this in one sentence: The city council… | 1 (light) | gemini-2.5-flash-lite | $0.0001 | $0.0024 | 97% |
|  3 | Classify this support ticket as billing, technic… | 1 (light) | gemini-2.5-flash-lite | $0.0001 | $0.0023 | 97% |
|  4 | Draft a polite follow-up email to a client about… | 2 (standard) | gemini-2.5-flash | $0.0010 | $0.0061 | 83% |
|  5 | Extract all dates and amounts from this invoice … | 2 (standard) | gemini-2.5-flash | $0.0010 | $0.0061 | 83% |
|  6 | Explain the difference between TCP and UDP for a… | 2 (standard) | gemini-2.5-flash | $0.0010 | $0.0061 | 83% |
|  7 | Write a Python function that parses a CSV file a… | 3 (flagship) | gpt-5 | $0.0080 | $0.0121 | 34% |
|  8 | Prove by induction that the sum of the first n o… | 3 (flagship) | gpt-5 | $0.0080 | $0.0121 | 33% |
|  9 | Debug this traceback and explain the root cause:… | 3 (flagship) | gpt-5 | $0.0081 | $0.0122 | 34% |
| 10 | Summarize this contract and flag any risky claus… | 3 (flagship) | gpt-5 | $0.0110 | $0.0192 | 43% |

## Cost Autopilot — savings dashboard

- **Requests:** 10
- **Routed cost:** $0.0384 ($0.0038 / request)
- **Always-flagship cost:** $0.0808 ($0.0081 / request)
- **Saved:** $0.0424 (52.5%)
```

The demo numbers are estimates from the default price table
(~4 chars/token input, per-tier expected output) — the point is the
*shape*: light prompts save ~97%, standard ~83%, flagship prompts still
save ~35% because the cheapest flagship-tier model beats the most
expensive one. Wire the tracker to real calls and the dashboard shows
your actual spend.

## Quickstart

```bash
pip install -e .
python -m llm_cost_autopilot                  # demo workload + dashboard
python -m llm_cost_autopilot route --prompt "What is 2+2?"
python -m llm_cost_autopilot demo --log requests.jsonl
python -m llm_cost_autopilot dashboard --log requests.jsonl
pytest                                        # tests
```

No API key needed for the demo — routing and pricing are local. To route
real calls, wrap your `client.chat.completions.create` call: route first,
call the chosen model, then record the decision.

## How it works

1. **Classify** (`classifier.py`) — transparent heuristics score the prompt
   on length, code signals, reasoning signals, and task type, mapping it to
   tier 1 (light), 2 (standard), or 3 (flagship). Every decision carries its
   reasons, so a surprising route is debuggable. (Word-boundary matching:
   "approve" does not trigger the "prove" reasoning signal.)
2. **Route** (`router.py`) — cheapest model in the tier by blended
   input+output cost, ties broken toward higher quality. The baseline is
   always the most expensive flagship-tier model, so "saved" means "vs.
   sending everything to the flagship".
3. **Track** (`tracker.py`) — every decision becomes a JSONL record
   (prompt preview only, never the full prompt). The dashboard rebuilds
   from the log, so the numbers are auditable.
4. **Policies** — `cheapest` (default), `balanced` (escalate one tier for
   high-stakes prompts: production, legal, medical, customer-facing),
   `quality` (always the flagship — the baseline, for A/B comparisons).
5. **Fallback** — `route_with_fallback(prompt, attempt)` retries at the
   next tier up when a model fails, so a cheap miss costs a retry, not a
   wrong answer.

## Bring your own models

Prices drift — the built-in table is a Dec 2026 snapshot of public list
prices. Override it with your own JSON file (see `models.example.json`):

```bash
python -m llm_cost_autopilot route --prompt "..." --models my-models.json
```

```python
from llm_cost_autopilot import route
from llm_cost_autopilot.tracker import Tracker

tracker = Tracker(path="requests.jsonl")
decision = route("Write a SQL query that finds duplicate orders.")
print(decision.model.id, decision.cost_usd, decision.savings_pct)
# call your LLM with decision.model.id, then:
tracker.record(decision)
```

See `examples/quickstart.py` for the full runnable version.

## What it measures

- **Cost per request, twice** — routed vs. always-flagship.
- **Savings** — dollars and percent, overall, per model, and per tier.
- **Routing mix** — how much traffic each tier and model actually gets.
- **Fallbacks** — how often the cheap model failed and escalation paid off
  (when you use `route_with_fallback`).

## Roadmap

- [ ] LiteLLM / OpenAI-compatible proxy mode (route real traffic)
- [ ] Quality guardrails: sample flagship answers to verify cheap-tier quality
- [ ] Budget caps and alerts (`--max-spend-per-day`)
- [ ] Learned routing: replace heuristics with a small classifier trained on your logs

## Contributing

Small, focused PRs welcome — especially new classifier signals with test
cases from real traffic, and price-table updates with a source link.

## License

MIT — see [LICENSE](LICENSE).
