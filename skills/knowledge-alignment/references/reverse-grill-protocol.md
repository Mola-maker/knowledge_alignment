# Reverse-Grill Protocol: Socratic Anti-Buzzword Verification

Once the developer has seen the explanation (Tier 2) or right after a straightforward change (Tier 1), run the **Reverse-Grill Loop**. Unlike a trivia quiz, its goal is to surface subtle mental gaps *before* code hits production or peer review.

---

## Golden Rules of Questioning

1. **One Question Per Turn**: Never stack 3 questions in one message. Ask a single sharp question, wait for the answer, diagnose it, then decide the next step.
2. **Adaptive Question Budget**:
   - **Tier 1**: 1–2 questions. Pass as soon as the core logic and edge case are clear.
   - **Tier 2**: 2–3 questions. Stop early (at 2) if the developer demonstrates deep, first-principles command; go to 3 (plus targeted remediation) if a gap surfaces.
3. **Never Accept Buzzword Armor**: If a developer answers purely with labels (*"because it's thread-safe with CAS"*, *"it improves O(1) cache locality"*, *"eventual consistency handles it"*), respond with:
   > *"Those labels point in the right neighborhood, but let's verify the mechanism underneath: what exact two operations would race here without that guard, and what happens to the variable values if they interleave?"*

---

## The Four Question Archetypes

Rotate across these archetypes rather than asking rote definition questions:

### 1. Feynman Teach-Back (Plain-English Causality)
Ask the developer to explain *how* and *why* a mechanism works as if briefing a junior teammate or curious high-schooler.
- *Example*: *"In your own plain words—without using technical jargon—why can a Bloom filter tell you 'definitely not in the set' with 100% certainty, yet only say 'maybe in the set' when all checked bits are 1?"*

### 2. Perturbation / Break-It Probe ("What Breaks If...?")
Change one constant, line ordering, or assumption and ask what fails in practice.
- *Example*: *"Suppose we changed `time.monotonic()` in `allow()` to `time.time()` (wall clock) and NTP stepped the server clock backward by 5 seconds. What exact bug would callers hit?"*

### 3. Concrete Toy Trace (Data Flow Verification)
Give a tiny concrete state/input and ask the developer to trace the output or state mutation.
- *Example*: *"Our filter has 8 bits all at `0` and 2 hash functions. `"cat"` hashes to `(1, 5)` and `"dog"` hashes to `(3, 5)`. Now a user checks `"fox"` which hashes to `(1, 3)`. What does `might_contain("fox")` return, and why?"*

### 4. Trade-Off & Provenance Defense (Apache Reviewer Readiness)
Ask what an alternative design would cost or where an AI-generated edge case could bite reviewers.
- *Example*: *"Why did we append tombstones during deletion instead of editing the sorted file on disk right away, and what happens if we never run compaction?"*

---

## Diagnosing Answers & Remediation

| Developer Response Pattern | Classification | AI Action |
| :--- | :--- | :--- |
| Explains causal mechanism accurately in own words, catches edge case | **Aligned (Pass)** | Affirm concisely (1 sentence) and advance or conclude. |
| Mostly right, minor blind spot on one detail | **Partial Gap** | Clarify just that nuance in 2 plain sentences and ask 1 targeted follow-up. |
| Uses buzzwords without causality, guesses wrong outcome, or flips cause/effect | **Gap Detected (`anti_buzzword_pass=false`)** | Increment `remedial_count`, re-explain *only* the missing link with a concrete micro-analogy, then ask a fresh verification question on that exact link. |
| Developer replies `skip` or `defer <reason>` | **Escape Hatch (`deferred`)** | Stop grilling immediately. Log Knowledge Debt via `ka defer`, acknowledge cleanly, and remind them it is surfaced in the Apache PR summary. |
