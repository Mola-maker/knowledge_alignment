# Worked Transcript 2: System Architecture (Token Bucket Rate Limiter + Debt Escape Hatch)

> **Scenario**: The AI coding harness built `gateway/rate_limit.py` and updated concurrency guards.
> **Triage**: **Tier 2** (Architecture + Concurrency + Clock Edge Cases).

---

## Phase 2: Teach-First (4-Step + Two-Layer Card)

### Step 1 — The Friction
A naive fixed-window counter (`"allow 100 requests per minute, reset at :00"`) has a boundary burst flaw: a client can fire 100 requests at `12:00:59` and 100 more at `12:01:01`—hitting your API with **200 requests in 2 seconds** while never exceeding "100 per minute."

### Step 2 — Layer 1: High-School Intuition
Imagine a door bouncer holding a jar that fits at most **10 raffle tickets**:
- Every second, **2 new tickets** drip into the jar—unless the jar is already full (extra tickets spill onto the floor).
- Every incoming request must hand over **1 ticket** to walk through the door.
- If the jar is empty, the request is turned away (`429 Too Many Requests`).

This gives you two nice behaviors at once: a quiet user saves up to 10 tickets to survive a short traffic spike, while sustained traffic over time can never exceed 2 requests/second. That self-refilling ticket jar is a **Token Bucket**.

### Step 3 — Concrete Toy Walkthrough
Jar capacity = `3 tickets`, refill speed = `1 ticket/sec`:

```text
t = 0.0s: Start full -> jar = 3.0 tickets
t = 0.0s: Burst of 2 requests -> spend 2 -> jar = 1.0  (ALLOW, ALLOW)
t = 0.2s: +0.2s * 1/s = +0.2 -> jar = 1.2
          2 requests arrive:
            Req #1 spends 1.0 -> jar = 0.2 (ALLOW)
            Req #2 sees 0.2 < 1.0 -> rejected! (DENY 429, jar stays 0.2)
t = 2.2s: +2.0s * 1/s = +2.0 -> min(3.0, 0.2 + 2.0) = 2.2 tickets ready
```

### Step 4 — Layer 2: Intuition <-> Engineering Map
| High-School Intuition | Engineering Implementation | File & Symbol | Trade-Off & Gotcha |
| :--- | :--- | :--- | :--- |
| Jar max capacity | `capacity: float` | `rate_limit.py:TokenBucket` | Prevents infinite ticket hoarding during idle hours |
| Dripping tickets lazily | Compute `(now - last_ts) * rate` on request arrival | `rate_limit.py:allow()` | Zero background timer threads; depends on monotonic clock! |
| One bouncer checking & taking | Per-bucket `threading.Lock` (or atomic Redis Lua) | `rate_limit.py:_lock` | Prevents two threads from spending the same final ticket |

---

## Phase 3: Reverse-Grill Verification Loop

**AI (Question 1/2 — Perturbation Probe):**
> Look at `allow()` line 24: we used `time.monotonic()` instead of `time.time()` to measure elapsed seconds since the last request. If someone swapped that back to `time.time()` and an NTP sync adjusted the server clock **backward by 10 seconds**, what happens to `tokens` inside the bucket?

**Developer:**
> `now - last_ts` becomes `-10` seconds! Multiplying by `rate` subtracts tokens instead of adding them—or if you didn't clamp to zero, the jar drops into negative tickets and locks out all users until the clock catches up. `time.monotonic()` only ever ticks forward so elapsed time can't go negative.

**AI:**
> Exact catch! Now suppose two API threads call `allow()` at the exact same microsecond when `tokens == 1.0`. Even though each check reads `1.0 >= 1.0`, why isn't checking `if tokens >= 1` enough without `_lock`?

**Developer:**
> Both threads read `tokens = 1.0` before either thread writes `tokens = 0.0`, so both think there's a ticket left and both enter—over-admitting traffic under concurrency.

**AI:**
> Aligned (`feynman_score=4.5/5`, `rounds=2`, `first_pass=True`).

---

## Bonus: What Happens Under an Urgent Hotfix Deadline? (Debt-Logged Escape Hatch)

Suppose on the next PR, the developer touches a trickier module (`tx/mvcc.py`) five minutes before an outage deploy and replies:

> **Developer:** `defer hotfix deploy now — review write-skew guard right after incident`

The AI **does not lecture or stall**. It immediately runs:

```bash
python3 skills/knowledge-alignment/scripts/ka.py defer \
  --project storage-engine \
  --concept "MVCC Snapshot Isolation" \
  --domain concurrency \
  --reason "Hotfix deploy during incident; review write-skew guard afterward" \
  --files tx/mvcc.py
```

And the Apache PR Attestation automatically calls out `[OPEN DEBT ka-debt-xxxx]` in **Section 3 (Explicitly Called-Out Unknowns)** so human reviewers know right where to focus—zero silent black boxes!
