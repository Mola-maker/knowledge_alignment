# Worked Transcript 1: Algorithm Design (LSM-Tree Compaction + Bloom Filters)

> **Scenario**: The AI coding harness finished implementing `storage/lsm.py` and `index/bloom.py`.
> **Triage**: **Tier 2** (New algorithm + storage data structure) -> Execute **Teach-First** -> **Reverse-Grill** -> **Log & Apache Endorsement**.

---

## Phase 2: Teach-First (4-Step + Two-Layer Card)

### Step 1 — The Friction (Why the Naive Approach Breaks)
If you try to insert incoming key-value updates directly into one giant alphabetically sorted file on disk, every single small write forces the disk head or SSD to shuffle millions of surrounding bytes just to make room in the middle. Writes crawl to a halt under load.

### Step 2 — Layer 1: High-School Intuition (Zero Unanchored Jargon)
Think of running a busy warehouse ledger:

1. **Append-only Sorted Notebooks (LSM-Tree)**: Instead of erasing and rewriting one giant encyclopedia on every sale, you jot fast notes in memory, sort one small page when it fills up, and slap it into a stack of read-only notebooks on the shelf. Because notebooks are *never edited in place*, writes fly—you only ever write sequentially.
2. **Periodic Shelf Cleanup (Compaction & Tombstones)**: When you delete a product, you don't hunt down old notebooks; you write a "DELETED" sticker (a **tombstone**) on today's page. Every night, a clerk takes two overlapping notebooks, reads both top-to-bottom like merging two sorted decks of cards, drops superseded prices and expired deletion stickers, and replaces them with one clean notebook.
3. **The 10-Checkbox Bouncer (Bloom Filter)**: Because answers might live in any of 20 notebooks on the shelf, opening every notebook to check *"Do you have item #482?"* would kill read speed. So each notebook keeps a tiny punch-card of checkboxes on its cover. When saving an item, 3 deterministic stamps punch 3 boxes on the cover. Later, if **any** of those 3 boxes for item #482 is still blank (`0`), you know with **100% certainty** the item is not in that notebook—skip opening it completely!

> **When to use vs. avoid**: Great when writes are heavy and disk I/O is expensive; avoid for tiny in-memory maps or workloads requiring heavy random in-place updates with zero read amplification.

### Step 3 — Concrete Toy Walkthrough
Suppose a notebook cover has **8 checkboxes** (`[0..7]`) and uses **2 hash stamps**:

```text
Initial cover: [0, 0, 0, 0, 0, 0, 0, 0]

1. Insert "apple" -> stamps (1, 5):
   cover becomes: [0, 1, 0, 0, 0, 1, 0, 0]

2. Insert "grape" -> stamps (3, 5):
   cover becomes: [0, 1, 0, 1, 0, 1, 0, 0]

3. Lookup "mango" -> stamps (2, 5):
   Check box 2 -> it is 0!
   Result: DEFINITELY NOT IN NOTEBOOK (0 disk reads!)

4. Lookup "peach" -> stamps (1, 3):
   Box 1 is 1 (stamped by "apple"), Box 3 is 1 (stamped by "grape")!
   Result: MAYBE IN NOTEBOOK (false positive -> open notebook once to confirm)
```

### Step 4 — Layer 2: Intuition <-> Engineering Map
| High-School Intuition | Exact Engineering Mechanism | File & Symbol | Trade-Off / Failure Mode |
| :--- | :--- | :--- | :--- |
| Small sorted notebook on shelf | Immutable sorted key-value file | `storage/lsm.py:SSTable` | Fast sequential writes; older keys require searching newer->older tables |
| Deletion sticker | Zero-byte delete marker entry | `storage/lsm.py:TOMBSTONE` | Reads must stop at the newest version; tombstones linger until compaction |
| Cover punch-card on each table | Bit array of `m` bits with `k=7` double hashes | `index/bloom.py:BloomFilter` | Tiny RAM cost (~10 bits/key for ~1% false positive); zero false negatives |
| Nightly clerk merge-sort | Background leveled merge of overlapping ranges | `storage/lsm.py:LeveledCompactor` | Reclaims disk space & tombstones at the cost of temporary write amplification |

---

## Phase 3: Reverse-Grill Verification Loop

**AI (Question 1/3 — Perturbation Probe):**
> Suppose we delete key `"user:42"` by writing a tombstone into today's top SSTable, while an old value for `"user:42"` sits in Level-2 on disk. If our compactor accidentally drops the tombstone during a Level-0 -> Level-1 merge *without* merging Level-2 yet, what bug will a reader hit next?

**Developer:**
> It'll break eventual consistency or cause dirty reads because of LSM compaction ordering.

**AI (Anti-Buzzword Pushback + Targeted Micro-Remediation):**
> Wait—let's peel off the buzzwords (`"eventual consistency"` / `"dirty reads"`). This is a single-node storage layout! Trace what a reader actually sees step by step:
> - Level-0/1 now has **nothing** for `"user:42"` (because you dropped the tombstone).
> - Level-2 still holds the **old** `"user:42" = "active"` record.
>
> So when `get("user:42")` walks top-to-bottom, what exact value does it hand back to the user? And under what condition is it *actually* safe to erase a tombstone?

**Developer:**
> Oh! Because the reader scans newest-to-oldest, without the tombstone stopping the search at Level-1, the reader keeps scanning down to Level-2 and resurrects the deleted key as `"active"` ("zombie key"). You can only erase a tombstone when compacting all the way into the bottommost level where no older SSTables exist below it.

**AI:**
> Spot-on! Zero buzzwords, exact causal trace.
>
> **Question 2/2 (Toy Check + Trade-Off):**
> In `index/bloom.py`, why do we forbid removing keys directly by flipping a Bloom filter's bits back from `1` to `0` when a key is deleted, and how do we clean up stale Bloom filter bits instead?

**Developer:**
> Because multiple keys can stamp the same bit! In our toy example `"apple"` and `"grape"` both stamped box 5. If I zeroed box 5 when deleting `"apple"`, `"grape"` would suddenly return "definitely not present" (a false negative, breaking correctness). Instead, SSTables and their Bloom filters are immutable—stale keys disappear naturally when compaction creates a brand-new merged SSTable and builds a fresh Bloom filter from only the surviving keys.

**AI:**
> Aligned! You passed in 2 rounds (`remedial_count=1`, `feynman_score=4.0/5`).

---

## Phase 4: Logged Event & Apache Human Endorsement Summary

```text
Logged alignment event ka-evt-demo06: 'LSM-Tree Compaction' (Feynman 4.0/5)
```

```markdown
## Generative AI Tooling Disclosure & Human Stewardship Attestation

### 1. Generative Tooling Disclosure (ASF / Apache Airflow Style)
- **Was generative AI tooling used in preparing this change?** Yes (`Claude Code`)
- **Scope assisted by AI vs. human stewardship**: Drafted `storage/lsm.py` and `index/bloom.py`; human author verified zombie-key tombstone retention invariant and Bloom filter immutability during compaction.

### 2. End-to-End Human Comprehension & Alignment Proof (Apache DataFusion Style)
| Concept | Domain | Tier | Feynman Score | Anti-Buzzword | Defensible Invariant / Trade-Off |
| :--- | :--- | :---: | :---: | :---: | :--- |
| LSM-Tree Compaction | algorithms | Tier 2 | 4.0/5 | PASS | Tombstones are retained until bottommost-level compaction to prevent zombie-key resurrection; Bloom filters are rebuilt rather than bit-cleared. |

### 3. Explicitly Called-Out Unknowns & Open Knowledge Debt
- **None** — all substantive AI-assisted changes passed human reverse-grill alignment.

### 4. Anti-Maintainer-Tax & Provenance Hygiene Checklist
- [x] **Human Accountability**: Author understands and accepts sole responsibility for correctness and compaction edge cases.
- [x] **No AI Dump / Reviewer Bandwidth Respected**: Audited and verified end-to-end before review.
- [x] **Originality & License Provenance**: Verified clean Apache-2.0 compatibility.
- [x] **Human-Only Attribution**: Disclosed via `Generated-by:` only.

### 5. Commit Trailers
Generated-by: Claude Code
Knowledge-Aligned: LSM-Tree Compaction (Feynman 4.0/5, 2r, ref:ka-evt-demo06)
Knowledge-Debt: none
Signed-off-by: Alex Rivera <alex@example.com>
```
