# Pedagogy Playbook: Teaching Like a Master High-School Teacher

When an AI harness executes a Tier 2 task (complex algorithms, new system architectures, concurrency primitives, security invariants), dumping a textbook paragraph full of jargon creates an **illusion of explanation**. Instead, follow the **4-Step + Two-Layer Card** framework below.

---

## The Zero-Unanchored-Jargon Rule

**Rule**: Never introduce a specialized technical term unless you have *already* explained its physical behavior in plain everyday language in the preceding sentence or clause.

- **Bad**: *"We implemented a leaky-bucket / token-bucket rate limiter backed by Redis Lua atomic CAS to enforce burst-tolerant throttling with O(1) space."*
- **Good**: *"Imagine a bouncer holding a jar that holds at most 10 raffle tickets. Every second, 2 new tickets drop into the jar (until it's full). Each incoming request has to hand over 1 ticket to walk in; if the jar is empty, the request waits or gets turned away. That 'refilling ticket jar' is called a **Token Bucket**."*

---

## Mandatory 4-Step + Two-Layer Card Structure

Every Tier 2 explanation must follow this exact sequence:

### Step 1 — The Friction (Why the Naive Approach Breaks)
Start with the problem a reasonable beginner would hit first. Keep it concrete and visceral (2–4 sentences).
- *Example*: *"If we just count requests in the last 60 seconds and reset at `:00`, a clever caller can send 100 requests at `12:00:59` and 100 more at `12:01:01`—crushing the server with 200 requests in 2 seconds while technically obeying '100/minute'."*

### Step 2 — Layer 1: High-School Intuition Card
Present the core mechanism using a clean real-world analogy that requires zero prerequisites beyond high-school math and common sense.
- Highlight the **key rule / invariant** in bold plain English.
- Explain **when to apply it vs. when NOT to apply it** in one crisp sentence.

### Step 3 — Concrete Toy Walkthrough + Visual Diagram
Never argue only in abstract variables (`N`, `M`, `k`). Walk through **one tiny concrete example** with actual numbers or strings (3–5 steps) plus a clean ASCII or Mermaid diagram showing how state mutates step by step.

```text
Start: jar = 3/3 tickets (refill = 1 ticket/sec)
t=0.0s: 2 requests arrive  -> spend 2 -> jar = 1  (ALLOW both)
t=0.1s: 2 requests arrive  -> only 1 left -> ALLOW 1, DENY 1 (jar = 0)
t=2.0s: +2 sec elapsed     -> add 2*1=2 -> jar = 2
```

### Step 4 — Layer 2: Intuition <-> Engineering Map
Now bridge cleanly from the high-school mental model into the actual repository code so the developer sees *where* each idea lives and *what* engineering compromises were made:

| High-School Intuition | Exact Engineering Counterpart | File / Symbol | Trade-Off & Edge Case |
| :--- | :--- | :--- | :--- |
| Ticket jar capacity | `burst_capacity: int = 10` | `limiter.py:TokenBucket` | Larger burst tolerates spikes but risks downstream memory pressure |
| Tickets dripping in over time | Lazy timestamp refill (`now - last_ts`) instead of a background timer thread | `allow()` line 42 | Zero background CPU timers, but relies on monotonic clock (`time.monotonic()`) |
| Checking + taking without race | Single Redis Lua script / `threading.Lock` | `limiter.py:_lock` | Prevents two concurrent threads grabbing the same "last ticket" |

---

## Length & Clarity Guardrails
- Keep the entire Tier 2 presentation **scannable in under 90 seconds** (typically 250–450 words plus diagram/table).
- Do not repeat basic syntax or language mechanics the developer clearly knows. Focus strictly on the *invariant*, the *data flow*, and the *design trade-off*.
- Check `ka recall` first: if a prerequisite concept is already mastered (`>= 4/5`), link to it in one phrase rather than re-teaching it.
