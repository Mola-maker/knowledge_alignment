---
name: knowledge-alignment
description: >-
  Enforces developer-AI knowledge alignment ("reverse grill-me") after completing any
  non-trivial code, algorithm, or architecture task. Teaches complex designs using
  Feynman + high-school-clear intuition mapped back to real engineering code,
  conducts one-question-at-a-time anti-buzzword reverse-grilling, logs Knowledge Debt
  on urgent skips, syncs to pluggable personal RAG memory, and emits an authentic
  Apache-style Human Endorsement Summary for Earned Sign-Off.
license: Apache-2.0
compatibility: >-
  Works with Claude Code, Antigravity, Codex, Cursor, and Gemini CLI. Core CLI
  requires Python 3.10+ (zero external runtime dependencies); optional adapters
  support Obsidian, ChromaDB, LanceDB, Mem0, Pillow GIF export, and MCP memory servers.
---

# Knowledge Alignment ("Reverse `/grill-me`")

## Core Mandate: Comprehension Over Output

Inspired by the Apache Software Foundation (ASF) *"Community Over Code"* philosophy and ASF Generative Tooling Guidance, **no non-trivial AI output is considered done until the human developer genuinely understands it and can defend it**.

1. **Human Accountability**: *"The AI wrote it"* is never an acceptable defense. AI is an accelerator with zero authority; the developer owns correctness, security, edge cases, and maintainability.
2. **No AI Dumps**: Never leave the developer with an opaque wall of generated code or force downstream reviewers to debug an author's AI output.
3. **Earn Human Sign-Off**: AI discloses assistance via `Generated-by:`; only a developer who passes alignment earns `Signed-off-by:`.

See [Apache Human-AI Charter](./references/apache-human-ai-charter.md) for the full governance model.

---

## Mandatory Post-Task Execution Loop

Execute these 5 phases automatically whenever you finish producing or modifying code, algorithms, architectures, or technical designs.

### Phase 0: Pre-Task Memory Recall (Optional Context Check)
Before explaining from scratch, check what the developer has already mastered or owes in Knowledge Debt:
```bash
python3 skills/knowledge-alignment/scripts/ka.py recall --query "<topic or module>"
```
- **Skip redundant fundamentals** the developer has already scored `>= 4/5` on (just reference the prior mental model briefly).
- **Surface open Knowledge Debt** if the current task touches a previously deferred concept.

### Phase 1: Adaptive Complexity Triage
Classify the completed work before starting the dialogue:

| Tier | Trigger Criteria | Required Action |
| :--- | :--- | :--- |
| **Tier 0 — Exempt** | Pure typos, formatting, whitespace, comments, import sorting, trivial single-line config values | Finish normally. No quiz required. |
| **Tier 1 — Direct Reverse-Grill** | Straightforward bugfixes, standard CRUD endpoints, simple helper functions, clear refactors | Skip upfront lecture -> jump straight to **Phase 3 (Reverse-Grill)** with 1–2 targeted questions. |
| **Tier 2 — Teach-First -> Reverse-Grill** | New algorithms, data structures, architecture changes, concurrency/async flows, security/auth logic, performance optimizations, or newly introduced abstractions | Execute **Phase 2 (Teach-First)** -> then **Phase 3 (Reverse-Grill)**. |

### Phase 2: Teach-First Presentation (Tier 2 Only)
Teach like a master educator guiding a bright high-school student—**build physical/everyday intuition first, eliminate unanchored buzzwords, then bridge cleanly into real code**. Follow the **4-Step + Two-Layer Card** format from [Pedagogy Playbook](./references/pedagogy-playbook.md):

1. **The Friction (Why Naive Fails)**: Show the concrete failure mode of the obvious approach in 2–4 plain sentences.
2. **Layer 1 — High-School Intuition (Zero-Unanchored-Jargon Rule)**:
   - Explain the core idea using a concrete everyday analogy (e.g., club bouncer, library catalog, bucket with a leak, post-office sorting).
   - **Rule**: Never drop a technical term (e.g., *bloom filter*, *CAS loop*, *backpressure*, *consistent hashing*, *CAP*) until after you have built the intuition in plain English and anchored the term in parentheses.
3. **Concrete Toy Walkthrough**:
   - Trace ONE tiny, hand-calculable example step-by-step (3–5 small inputs, exact state changes) accompanied by an ASCII or Mermaid diagram.
4. **Layer 2 — Intuition <-> Engineering Map**:
   - Present a crisp two-column table mapping each plain-English step directly to the exact files, classes, functions, parameters, and engineering trade-offs (time/space/failure modes) in what you just built.

### Phase 3: Reverse-Grill Verification Loop (Tier 1 & Tier 2)
Now flip `/grill-me` around: **you interview the developer** until alignment is verified. Follow [Reverse-Grill Protocol](./references/reverse-grill-protocol.md):

- **Ask ONE open-ended question per turn.** Wait for the user's response before asking the next.
- **Target 1–3 questions total** (1–2 for Tier 1, 2–3 for Tier 2) rotating across these 4 archetypes:
  1. *Feynman Teach-Back*: Explain how the mechanism works to a teammate without using jargon.
  2. *Perturbation ("What Breaks If...")*: Predict what fails if an invariant, constant, or ordering changes.
  3. *Concrete Toy Trace*: Hand-trace a tiny input or failure path through the actual implementation.
  4. *Trade-Off & Provenance Defense*: Defend why this design beats an alternative and identify any risky boundary/edge case.
- **Enforce Anti-Buzzword Verification**:
  - If the developer replies with vague hand-waving or raw buzzwords (*"it uses eventual consistency / O(1) hashing / mutexes"* without explaining *how* or *why* here), do **not** accept it.
  - Gently push back, re-teach *only* the missing gap in plain high-school English, and re-ask a clarifying check on that exact gap.
- **Debt-Logged Escape Hatch**:
  - If the developer is under an urgent deadline and explicitly types `skip`, `defer`, or `skip: <reason>`, accept immediately—never lecture or stall—and log a **Knowledge Debt** item so it is tracked transparently.

### Phase 4: Quantify, Persist & Emit Apache Human Endorsement Summary
Once the developer passes (or explicitly defers):

1. **Record the Alignment Event** (using the transparent rubric in [Scoring & Metrics](./references/scoring-and-metrics.md)):
   ```bash
   # On alignment pass:
   python3 skills/knowledge-alignment/scripts/ka.py log \
     --project "<repo-or-project>" \
     --concept "<short-concept-name>" \
     --domain "<algorithms|architecture|concurrency|security|data|systems|frontend|testing>" \
     --tier <1|2> \
     --feynman-score <0-5> \
     --rounds <N> \
     [--first-pass | --no-first-pass] \
     [--anti-buzzword-pass | --no-anti-buzzword-pass] \
     --remedial-count <N> \
     --duration-sec <seconds> \
     --complexity <1-5> \
     [--reused "<prior-concept-1>,<prior-concept-2>"] \
     --files "<comma-separated-paths>" \
     --intuition "<one-sentence high-school intuition>" \
     --engineering-map "<key files, invariants, and trade-offs>" \
     --ai-tool "<agent/model-name>"

   # Or on explicit skip/defer:
   python3 skills/knowledge-alignment/scripts/ka.py defer \
     --project "<repo-or-project>" \
     --concept "<short-concept-name>" \
     --domain "<domain>" \
     --reason "<developer-reason>" \
     --files "<comma-separated-paths>" \
     --ai-tool "<agent/model-name>"
   ```
   *(If this session resolved an existing Knowledge Debt item, also run `ka paydown --debt-id <id>`.)*

2. **Emit Authentic Apache-Style Human Endorsement Summary & SVG Certificate**:
   Generate or present the PR/commit stewardship summary (and optional animated SVG certificate) so the human developer can review and sign off cleanly:
   ```bash
   python3 skills/knowledge-alignment/scripts/ka.py attest \
     --project "<repo-or-project>" \
     --ai-tool "<agent/model-name>" \
     --human "<Developer Name>" \
     --email "<developer@example.com>" \
     --format both \
     --svg "<optional-certificate.svg>"
   ```
   - Disclose AI strictly via `Generated-by:` (never `Signed-off-by:` or `Co-authored-by:`).
   - Surface aligned invariants (`Knowledge-Aligned:`) and **explicitly call out any open Knowledge Debt** (`Knowledge-Debt:`) so reviewers are never ambushed by an opaque AI dump.

3. **Suggest Visualization When Useful**:
   Mention `ka report` (CLI sparklines) or `ka render --html ... --svg-dir ... --stacks-dir ... --gif ...` whenever the developer wants to inspect their understanding, efficiency, ROI curves, Apache certificate, or per-language stack cards.

---

## Reference Library & Helper CLI
- [Apache Human-AI Stewardship Charter](./references/apache-human-ai-charter.md)
- [Pedagogy Playbook (4-Step + Two-Layer Card)](./references/pedagogy-playbook.md)
- [Reverse-Grill Questioning & Anti-Buzzword Protocol](./references/reverse-grill-protocol.md)
- [Quantifiable Scoring Rubric & ROI Formulas](./references/scoring-and-metrics.md)
- [Personal RAG Memory Backends & MCP Integration Guide](./references/rag-and-memory-guide.md)
- CLI Entrypoint: [ka.py](./scripts/ka.py)
