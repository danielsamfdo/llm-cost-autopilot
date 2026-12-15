"""Built-in demo workload: 10 prompts spanning all three tiers.

No API key, no network — the demo routes the prompts, prices them, and
renders the savings dashboard from the log it just wrote. The long
contract prompt simulates a ~9,000-character document by repeating a
realistic clause block across sections; it is labelled as simulated in
the output.
"""

from __future__ import annotations

_CONTRACT_CLAUSE = (
    "Section {n}. Services and Fees. Provider shall deliver the services described in "
    "Exhibit A for the fees set out in Exhibit B, payable net-30 from invoice date. "
    "Late payment accrues interest at 1.5% per month. Either party may terminate for "
    "convenience on ninety (90) days' written notice; termination for cause requires "
    "thirty (30) days to cure a material breach. Provider's aggregate liability shall "
    "not exceed the fees paid in the twelve (12) months preceding the claim, and neither "
    "party shall be liable for indirect, incidental, or consequential damages. "
    "Confidential information must be held in confidence for five (5) years after "
    "disclosure. This agreement is governed by the laws of the State of California, "
    "and disputes shall be resolved by binding arbitration in San Francisco County."
)

LONG_CONTRACT_PROMPT = (
    "Summarize this contract and flag any risky clauses for a small business owner:\n\n"
    + "\n\n".join(_CONTRACT_CLAUSE.format(n=n) for n in range(1, 13))
)

# (prompt, what the demo expects)
DEMO_WORKLOAD: list[tuple[str, str]] = [
    ("What is the capital of France?", "trivial fact — tier 1"),
    ("Summarize this in one sentence: The city council voted 7-2 on Tuesday to "
     "approve funding for the new library branch, with construction starting in spring.",
     "short summary — tier 1"),
    ("Classify this support ticket as billing, technical, or account: "
     "'I was charged twice for my subscription this month.'", "classification — tier 1"),
    ("Draft a polite follow-up email to a client about an unpaid invoice from last month.",
     "drafting — tier 2"),
    ("Extract all dates and amounts from this invoice text: Invoice #1042, dated March 3, "
     "total $1,240.00, due April 2, late fee $25 after April 15.", "extraction — tier 2"),
    ("Explain the difference between TCP and UDP for a junior engineer, with one example each.",
     "explanation — tier 2"),
    ("Write a Python function that parses a CSV file and returns the rows matching a "
     "predicate, with unit tests using pytest.", "code — tier 3"),
    ("Prove by induction that the sum of the first n odd numbers is n squared. "
     "Show each step.", "proof — tier 3"),
    ("Debug this traceback and explain the root cause:\n"
     "Traceback (most recent call last):\n  File \"app.py\", line 42, in <module>\n"
     "    main()\n  File \"app.py\", line 17, in main\n    data = json.load(open(\"config.json\"))\n"
     "FileNotFoundError: [Errno 2] No such file or directory: 'config.json'",
     "debugging — tier 3"),
    (LONG_CONTRACT_PROMPT, "long document + legal risk — tier 3"),
]
