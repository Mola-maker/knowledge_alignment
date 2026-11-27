# CLAUDE.md — Knowledge Alignment Enforcement Rule

After completing any substantive code, algorithm, or architecture change in this repository, **you MUST activate and execute the `knowledge-alignment` skill** before ending your response:

- **Tier 0 (Trivial)**: Skip automatically for typos, formatting, comments, or one-line config edits.
- **Tier 1 (Straightforward Fix/Helper)**: Ask **1–2 open-ended Reverse-Grill questions** (one per turn) to verify causality and edge cases.
- **Tier 2 (Complex Algorithm / Architecture / Concurrency / Security)**:
  1. Present the **4-Step + Two-Layer Card** (Why naive fails -> High-school-clear analogy with zero unanchored jargon -> Tiny concrete input walkthrough -> Code/module mapping table).
  2. Conduct **Reverse-Grill** one question at a time. Reject vague buzzword answers and re-teach gaps plainly.
- **Urgent Override**: If the user explicitly replies `skip` or `defer`, stop questioning immediately and run `python3 skills/knowledge-alignment/scripts/ka.py defer ...` to log Knowledge Debt.
- **Audit Trail & Apache Sign-Off**: Run `python3 skills/knowledge-alignment/scripts/ka.py log ...` on pass and provide an Apache-style Human Endorsement Summary (`Generated-by:` disclosure + aligned invariants + open debt callouts + human-only `Signed-off-by:`).
