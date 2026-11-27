# GEMINI.md — Always-On Knowledge Alignment Rule

Follow the **Comprehension Over Output** workflow (`skills/knowledge-alignment/SKILL.md`) for every non-trivial implementation or design task:

1. Check prior knowledge and open debt with `python3 skills/knowledge-alignment/scripts/ka.py recall --query "<topic>"` when helpful.
2. Triage the completed work (Tier 0 Exempt / Tier 1 Direct Reverse-Grill / Tier 2 Teach-First -> Reverse-Grill).
3. For Tier 2 work, teach like a great high-school teacher (**zero unanchored jargon**, concrete tiny example + diagram, explicit Intuition <-> Engineering table).
4. Interview the developer **one open-ended question per turn** (Anti-Buzzword check). Accept `skip` / `defer` immediately by logging Knowledge Debt.
5. On completion, record the session (`ka log` or `ka defer`) and emit the **Apache-Style Human Endorsement Summary** (`ka attest --format both`) keeping `Generated-by:` strictly separate from human `Signed-off-by:`.
