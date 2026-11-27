<!--
  Apache-Inspired Human Stewardship & AI Tooling Disclosure Template
  Adapted from ASF Generative Tooling Guidance, Apache Airflow, Arrow, and DataFusion policies.
  Tip: Auto-generate this filled block using `ka attest --format pr`.
-->

## Generative AI Tooling Disclosure & Human Stewardship Attestation

### 1. Generative Tooling Disclosure
- **Was generative AI tooling used in preparing this change?** Yes (`<Tool / Model Name>`, e.g., `Claude / Antigravity / Codex`)
- **Scope assisted by AI**: `<briefly state what the AI drafted vs. what you architected, trimmed, or modified>`

### 2. End-to-End Human Comprehension & Alignment Proof
| Concept | Domain | Tier | Feynman Score | Anti-Buzzword | Defensible Invariant / Trade-Off |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `<concept>` | `<domain>` | `Tier 2` | `5/5` | `PASS` | `<plain-English invariant you can explain in review>` |

### 3. Explicitly Called-Out Unknowns & Knowledge Debt
<!-- Call out any deferred areas openly so reviewers know where to focus. -->
- None — all substantive AI-assisted changes passed human reverse-grill alignment.
<!-- Or list: - [OPEN DEBT ka-debt-xxxx] `<concept>` in `<files>`: `<reason / question for reviewer>` -->

### 4. Anti-Maintainer-Tax & Provenance Hygiene Checklist
- [ ] **Human Accountability**: I understand every line of this change end-to-end and accept full responsibility for correctness, security, and maintainability (*"the AI wrote it"* is not a defense).
- [ ] **No AI Dump / Reviewer Bandwidth Respected**: Redundant LLM boilerplate, noisy comments, and speculative test fluff have been trimmed.
- [ ] **Originality & License Provenance**: Verified no incompatible third-party or proprietary snippets were introduced.
- [ ] **Human-Only Attribution**: AI assistance is disclosed above and via `Generated-by:` only—never inside `Signed-off-by:` or `Co-authored-by:`.

### 5. Recommended Commit Trailers
```text
Generated-by: <AI Tool / Model>
Knowledge-Aligned: <concept> (Feynman <score>/5, <rounds>r, ref:<event-id>)
Knowledge-Debt: none
Signed-off-by: <Your Human Name> <<your-email@example.com>>
```
