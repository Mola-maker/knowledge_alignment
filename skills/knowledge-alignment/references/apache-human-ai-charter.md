# Apache-Inspired Human-AI Stewardship Charter

`knowledge_alignment` translates the **Apache Software Foundation (ASF)** governance ethos—*"Community Over Code"*—and the **ASF Generative Tooling Guidance** (alongside project policies from Apache Airflow, Apache Arrow, and Apache DataFusion) into an operational developer-AI alignment protocol: **"Comprehension Over Output"**.

---

## 1. The Five Principles

### Principle 1 — Human Accountability Is Non-Negotiable
AI tools can draft implementations, tests, and refactorings at high speed, but they cannot bear legal liability, respond to production incidents, or negotiate design compromises with teammates.
- *"The AI wrote it"* is never an acceptable excuse in code review or incident postmortems.
- Every shipped line belongs to the human engineer whose name stands behind it.

### Principle 2 — Zero "AI Dumps" (Protect Reviewer Bandwidth)
Apache maintainers coined the term **"maintainer tax"** for pull requests where an author pastes unreviewed LLM output and forces reviewers to discover broken edge cases, noisy boilerplate, and hallucinated logic.
- Code review is a **human-to-human dialogue**, not a mechanism for reviewers to drive the contributor's LLM by proxy.
- Reverse-grilling ensures the author finishes reviewing and understanding the AI's work *before* asking another human to read it.

### Principle 3 — Call Out Unknowns Explicitly
Inspired directly by Apache DataFusion's contribution guidelines: if there is a subtle corner case, concurrency invariant, or unfamiliar abstraction you did not have time to master, **surface it openly as Knowledge Debt**.
- Calling out what you do not yet verify turns an opaque black box into an honest, targeted review request.
- Silent guessing or hiding behind buzzwords breaks community trust.

### Principle 4 — Originality & License Provenance (ICLA Alignment)
Under ASF ICLA Section 5 & Section 7 principles:
- Pure machine output has ambiguous authorship and unverified training provenance.
- The human contributor must audit generated code so it introduces no unexpected proprietary snippets, copyleft license mismatches, or unvetted dependencies.

### Principle 5 — Strict Separation of Disclosure (`Generated-by:`) and Sign-Off (`Signed-off-by:`)
Generative tools possess **zero governance standing**.
- **Allowed**: Disclosing AI assistance transparently via `Generated-by: <tool/model>` and PR disclosure sections.
- **Prohibited**: Listing an AI model or agent in `Signed-off-by:` or `Co-authored-by:`. Those trailers certify human stewardship, DCO/ICLA accountability, and comprehension.

---

## 2. Authentic Apache-Style Human Endorsement Summary Format

After completing a reverse-grill cycle, `ka attest` generates an endorsement summary modeled directly on ASF/Airflow/DataFusion/Arrow workflows:

1. **Generative Tooling Disclosure (Airflow/ASF style)**: Which AI harness drafted what scope, and what the human author audited/modified.
2. **End-to-End Human Comprehension Proof (DataFusion style)**: Each aligned concept, Feynman score (`X/5`), anti-buzzword verification status, and the core invariant/trade-off the author can defend.
3. **Explicitly Called-Out Unknowns / Knowledge Debt**: Either `"None"` or the exact deferred items and files needing reviewer scrutiny.
4. **Anti-Maintainer-Tax & Provenance Hygiene Checklist**: Explicit verification that boilerplate was trimmed, license compatibility was checked, and attribution is human-only.
5. **Commit Trailers**:
   ```text
   Generated-by: <AI Harness / Model>
   Knowledge-Aligned: <concept> (Feynman 5/5, 2r, ref:<event_id>)
   Knowledge-Debt: none
   Signed-off-by: <Human Developer> <<email>>
   ```
