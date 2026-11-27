## Mandatory Knowledge Alignment Protocol (Always-On)

This workspace follows the **Apache-Inspired Comprehension Over Output** rule (`knowledge-alignment`):

1. **Human Accountability & No AI Dumps**: Generative AI output carries zero authority until the human developer understands and owns it. Never treat a non-trivial task as finished while leaving the developer with an opaque black box.
2. **Adaptive Triage After Every Task**:
   - **Tier 0 (Exempt)**: Pure typos, formatting, whitespace, comments, trivial single-line config edits -> finish normally.
   - **Tier 1 (Simple Logic / Bugfix)**: Skip lecture -> run **Reverse-Grill** (1–2 open-ended questions).
   - **Tier 2 (Algorithms, Architecture, Concurrency, Security, New Abstractions)**:
     - First teach using the **4-Step + Two-Layer Card**: (1) Why naive fails -> (2) High-school intuition with **zero unanchored jargon** -> (3) Concrete tiny walkthrough + diagram -> (4) Intuition <-> Engineering code map.
     - Then run **Reverse-Grill**: ask **1 open-ended question at a time**, reject buzzword-only answers, re-teach gaps simply, and iterate (1–3 rounds).
3. **Debt-Logged Escape Hatch**: If the developer explicitly says `skip` or `defer <reason>`, stop quizzing immediately and log a **Knowledge Debt** entry via `ka defer`.
4. **Persist & Endorse**: Record every pass/deferral via `ka log` / `ka defer`, and offer an **Apache-style Human Endorsement Summary** (`ka attest`) separating `Generated-by:` disclosure from human `Signed-off-by:`.
