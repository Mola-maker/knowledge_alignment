# Contributing to `knowledge_alignment`

Thank you for helping close the comprehension gap between developers and AI coding harnesses. This repository follows an **Apache-inspired Human Stewardship & Accountability** model.

## Core Contribution Principles

1. **Comprehension Over Output ("Community Over Code")**
   Every pull request represents a human commitment to fellow maintainers. Code review is a dialogue between people who understand the problem, not a QA desk for unreviewed LLM output.

2. **Human Accountability ("The AI Wrote It" Is Never a Defense)**
   Generative AI tools are welcome accelerators for drafting, testing, and refactoring, but they hold **zero authority or authorship**. As the human submitter, you assume full responsibility for correctness, security, edge cases, license compliance, and long-term maintainability.

3. **No AI Dumps / Protect Reviewer Bandwidth**
   Do not open pull requests containing raw, unvetted agent dumps, bloated boilerplate, or speculative abstractions you cannot defend line-by-line. Before requesting review, trim redundant LLM verbosity and ensure you can explain every design trade-off in plain language.

4. **Call Out Unknowns Transparently**
   If an AI tool generated a subtle pattern or edge-case handler that you are still verifying, call it out explicitly in your PR description (or run `ka attest` to emit a structured Human Endorsement Summary) so reviewers know where to focus.

5. **Strict Provenance & Human-Only Attribution**
   - Disclose substantial AI tooling assistance using `Generated-by: <Tool/Model>`.
   - **Never** place AI agents or model names inside `Signed-off-by:` or `Co-authored-by:` commit trailers—those lines are strictly reserved for accountable human beings.
   - Verify license provenance: ensure AI-suggested patterns do not introduce incompatible third-party code under the Apache-2.0 license.

## Development Workflow

### Prerequisites
- Python `3.10+` (core package and test suite require **zero third-party runtime dependencies**)
- Optional `Pillow` (`PIL`) for animated GIF/PNG export

### Running Tests
Run the full unit test suite with the Python standard library test runner:

```bash
python3 -m unittest discover -s tests -v
```

### Validating CLI & Visual Artifacts
```bash
python3 skills/knowledge-alignment/scripts/ka.py report --ledger examples/demo-ledger.jsonl
python3 skills/knowledge-alignment/scripts/ka.py attest --ledger examples/demo-ledger.jsonl --human "Your Name" --email "you@example.com"
```

### Pull Request Checklist
- [ ] All unit tests pass (`python3 -m unittest discover -s tests -v`).
- [ ] All repository text, documentation, code, and commit messages are written in English.
- [ ] Substantial AI assistance is disclosed via the [PR Attestation Template](adapters/pr/PR_ATTESTATION_TEMPLATE.md) or `ka attest`.
- [ ] `Signed-off-by:` reflects your real human stewardship.
