# Knowledge Alignment (`knowledge_alignment`)

[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Agent Skills Standard](https://img.shields.io/badge/Agent%20Skills-Open%20Standard-emerald.svg)](skills/knowledge-alignment/SKILL.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Core Dependencies](https://img.shields.io/badge/Core%20Dependencies-Zero-orange.svg)](#quickstart)

> **Reverse `/grill-me` for AI-assisted engineering.**
> Close the comprehension gap between developers and AI coding harnesses—combining **Apache-inspired human accountability**, **high-school-clear Feynman teaching**, **anti-buzzword reverse-grilling**, **pluggable personal RAG memory**, and **quantified animated learning analytics**.

<p align="center">
  <img src="assets/demo-growth-curves.svg" alt="Developer-AI Knowledge Alignment Growth Curves" width="100%"/>
</p>

<p align="center">
  <img src="assets/demo-debt-and-mastery.svg" alt="Knowledge Debt Burndown and Domain Mastery" width="100%"/>
</p>

<p align="center">
  <img src="assets/demo-alignment-journey.gif" alt="Animated Knowledge Alignment Journey" width="760"/>
</p>

*(Also explore the self-contained interactive playback dashboard by opening [`assets/demo-dashboard.html`](assets/demo-dashboard.html) locally in any browser—zero external network calls.)*

---

## Why Knowledge Alignment?

Modern AI coding harnesses can ship an LSM-tree compactor, an OAuth2 PKCE flow, or a distributed rate limiter in seconds—leaving behind **Black-Box Debt**: code that passes unit tests today, yet nobody on the team can explain, debug, or defend tomorrow.

`/grill-me` interviews the user *before* design; **`knowledge-alignment` flips `/grill-me` around**. After the AI completes a substantive task, it **teaches clearly without jargon overload** and **interviews the developer one open-ended question at a time** until real comprehension is proven.

### Rooted in the Apache Way: *"Comprehension Over Output"*

Inspired directly by the **Apache Software Foundation (ASF) Generative Tooling Guidance** (*"Community Over Code"*) and policies pioneered in **Apache Airflow**, **Apache Arrow**, and **Apache DataFusion**:

1. **Human Accountability**: *"The AI wrote it"* is never an acceptable defense. Generative tools have zero governance standing; the human engineer owns every shipped invariant.
2. **Zero AI Dumps**: Never dump unreviewed LLM output onto teammates or force code reviewers to debug code the author does not understand.
3. **Call Out Unknowns Transparently**: If a deadline forces a skip (`skip` / `defer`), log explicit **Knowledge Debt** so reviewers know exactly where to focus.
4. **Earned Human Sign-Off**: Strictly separate machine disclosure (`Generated-by:`) from human accountability (`Signed-off-by:` and `Co-authored-by:`).

---

## How the Adaptive 3-Tier Loop Works

```mermaid
flowchart TD
    A["AI Completes Coding / Design Task"] --> B["Phase 0: Memory Recall (ka recall)"]
    B --> C{"Phase 1: Complexity Triage"}
    C -->|"Tier 0: Typos / Formatting / 1-line config"| D["Exempt — Finish Cleanly"]
    C -->|"Tier 1: Clear Bugfix / Helper"| F["Phase 3: Direct Reverse-Grill (1-2 Qs)"]
    C -->|"Tier 2: Algorithms / Architecture / Concurrency / Security"| E["Phase 2: Teach-First (4-Step + Two-Layer Card)"]
    E --> F
    F -->|"Buzzword / Gap Detected"| G["Targeted Plain-Language Micro-Remediation"]
    G --> F
    F -->|"Explicit 'skip' or 'defer'"| H["Log Knowledge Debt (ka defer)"]
    F -->|"Causal Understanding Verified"| I["Log Alignment (ka log) & Sync RAG Memory"]
    H --> J["Phase 4: Emit Apache Human Endorsement Summary (ka attest)"]
    I --> J
```

### Teaching Like a Great High-School Teacher (4-Step + Two-Layer Card)
For Tier 2 changes, `knowledge-alignment` prohibits unanchored jargon:
1. **The Friction**: Why the naive/obvious approach fails in practice.
2. **Layer 1 — High-School Intuition**: An everyday mental model built *before* naming technical jargon.
3. **Concrete Toy Walkthrough**: Hand-trace 3–5 small inputs with an ASCII/Mermaid diagram.
4. **Layer 2 — Intuition <-> Engineering Map**: Exact side-by-side bridge to files, symbols, parameters, and trade-offs.

---

## Quickstart & Multi-Harness Installation

### 1. Install the Open Agent Skill (`npx skills`)
Works across **Claude Code, Antigravity, Codex, Cursor, Gemini CLI**, and any Open Agent Skills harness:

```bash
npx skills add Mola-maker/knowledge_alignment --yes
```

Or install globally across all your projects:

```bash
npx skills add Mola-maker/knowledge_alignment -g --yes
```

### 2. Run the Zero-Dependency Python CLI (`ka`)
Requires **Python 3.10+** with **zero required third-party dependencies**:

```bash
# Run directly from the skill shim
python3 skills/knowledge-alignment/scripts/ka.py --help

# Or install the `ka` command locally
pip install -e .
ka init --backend local --human "Your Name" --email "you@example.com"
```

Optional extras for vector RAG backends and animated GIF export:

```bash
pip install -e ".[gif]"          # Pillow animated GIF + PNG export
pip install -e ".[chroma,lancedb,mem0]"  # Vector & personalized RAG backends
```

---

## Layered Enforcement (Soft Skill -> Always-On Rules -> Hard Gate)

Choose the strictness level that matches your workflow:

| Layer | Mechanism | Harness Support | Where to Find |
| :--- | :--- | :--- | :--- |
| **Layer 1 — Skill Protocol** | On-demand & triggered post-task loop | All Open Agent Skills harnesses | [`skills/knowledge-alignment/SKILL.md`](skills/knowledge-alignment/SKILL.md) |
| **Layer 2 — Always-On Rules** | Drops mandatory alignment rules into project instructions | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Cursor `.mdc` | [`adapters/rules/`](adapters/rules/) |
| **Layer 3 — Hard Stop Hook** | Blocks agent completion (`exit 2`) if substantive git changes lack a recent `aligned`/`deferred` entry | Claude Code, Antigravity hooks | [`adapters/hooks/stop_gate.py`](adapters/hooks/stop_gate.py) |

Preview the Stop Hook gate manually:

```bash
python3 adapters/hooks/stop_gate.py --max-age-minutes 180
```

---

## Authentic Apache-Style Human Endorsement & SVG Certificate (`ka attest`)

When you pass alignment (or explicitly defer under deadline), generate an authentic ASF / Airflow / DataFusion / Arrow stewardship attestation **plus a GitHub-ready animated SVG Stewardship Certificate** with a deterministic SHA-256 verification fingerprint:

```bash
ka attest --project storage-engine --human "mola" --email "229602071+Mola-maker@users.noreply.github.com" \
  --format both --svg assets/demo-apache-certificate.svg
```

<p align="center">
  <img src="assets/demo-apache-certificate.svg" alt="Apache-Inspired Human Stewardship Attestation Certificate (Verified Earned Sign-Off)" width="100%"/>
</p>

<details>
<summary>Preview: How the Certificate Automatically Flags Open Knowledge Debt (<code>rag-service</code> Example)</summary>

<p align="center">
  <img src="assets/demo-apache-certificate-debt.svg" alt="Apache-Inspired Human Stewardship Certificate with Disclosed Open Knowledge Debt" width="100%"/>
</p>

</details>

Sample Markdown & Git Trailer output:

```markdown
## Generative AI Tooling Disclosure & Human Stewardship Attestation

### 1. Generative Tooling Disclosure (ASF / Apache Airflow Style)
- **Was generative AI tooling used in preparing this change?** Yes (`Claude Code`)
- **Scope assisted by AI vs. human stewardship**: Drafted initial code/design structures for LSM-Tree Compaction, MVCC Snapshot Isolation (Debt Paydown); the human author audited logic end-to-end, verified invariants, and trimmed boilerplate.

### 2. End-to-End Human Comprehension & Alignment Proof (Apache DataFusion Style)
| Concept | Domain | Tier | Feynman Score | Anti-Buzzword | Defensible Invariant / Trade-Off |
| :--- | :--- | :---: | :---: | :---: | :--- |
| LSM-Tree Compaction | algorithms | Tier 2 | 4.0/5 | PASS | Tombstones retained until bottommost compaction to prevent zombie keys; Bloom filters rebuilt immutably. |

### 3. Explicitly Called-Out Unknowns & Open Knowledge Debt
- **[OPEN DEBT `ka-debt-demo02`]** `HNSW Graph Quantization` (`algorithms`, files: `vector/hnsw_pq.py`) — Benchmarking release freeze; needs alignment on efSearch vs recall drop.

### 4. Anti-Maintainer-Tax & Provenance Hygiene Checklist (Apache Arrow / ICLA Style)
- [ ] **Human Accountability**: I understand the core ideas and code paths end-to-end and accept sole responsibility (*"the AI wrote it"* is never a defense).
- [x] **Human-Only Attribution**: Generative AI is disclosed strictly via `Generated-by:` and excluded from `Signed-off-by:` and `Co-authored-by:`.

### 5. Commit Trailers
Generated-by: Claude Code
Knowledge-Aligned: LSM-Tree Compaction (Feynman 4.0/5, 2r, ref:ka-evt-demo06)
Knowledge-Debt: ka-debt-demo02 (HNSW Graph Quantization) - reviewer focus requested
Signed-off-by: Alex Rivera <alex@example.com>
```

> **Built-in Guardrail**: `ka attest` programmatically rejects AI model/agent names (Claude, GPT, Gemini, Copilot, Cursor, Codex, etc.) if passed to `Signed-off-by:` or `Co-authored-by:`.

---

## Multi-Language Stack SVGs (`ka render --stacks-dir`)

Every alignment session automatically detects the active programming language stack (via `--language` or touched file extensions across **Python, Rust, Go, TypeScript, C++, Java/JVM, SQL, and Shell**) and renders both an overview matrix SVG and individual embeddable SVG badge cards:

<p align="center">
  <img src="assets/demo-language-stacks.svg" alt="Multi-Language Stack Knowledge Alignment Overview" width="100%"/>
</p>

Individual standalone stack SVG cards (ready to drop into repo READMEs or developer profiles):

<p align="center">
  <img src="assets/stacks/typescript.svg" alt="TypeScript Stack Card" width="48%"/>
  <img src="assets/stacks/python.svg" alt="Python Stack Card" width="48%"/>
  <img src="assets/stacks/rust.svg" alt="Rust Stack Card" width="48%"/>
  <img src="assets/stacks/java.svg" alt="Java Stack Card" width="48%"/>
  <img src="assets/stacks/cpp.svg" alt="C++ Stack Card" width="48%"/>
  <img src="assets/stacks/go.svg" alt="Go Stack Card" width="48%"/>
</p>

```bash
ka render --ledger examples/demo-ledger.jsonl --svg-dir assets --stacks-dir assets/stacks
```

---

## Personal Memory & Pluggable Open-Source RAG Backends

Stop forcing the AI to re-explain concepts you already mastered—and automatically surface open Knowledge Debt when touching old modules.

| Backend | Mode | Underlying Open-Source Stack | Best For |
| :--- | :--- | :--- | :--- |
| **`local`** *(default)* | Built-in CLI | Markdown cards + pure-Python Okapi BM25 (`k1=1.5, b=0.75`) | Zero-dependency offline recall |
| **`obsidian`** | Built-in CLI | Obsidian Vault notes (`[[wikilinks]]`, callouts, YAML) + NotebookLM/QMD bundle export | Visual PKM knowledge graph & NotebookLM |
| **`chroma`** | Optional Extra | `chromadb.PersistentClient` local semantic vector collection | Paraphrased conceptual recall |
| **`lancedb`** | Optional Extra | `lancedb.connect` serverless columnar vector table | High-speed disk vector storage |
| **`mem0`** | Optional Extra | `mem0.Memory` / `mem0.MemoryClient` (`add`/`search`) | Cross-session personalized memory |
| **MCP Servers** | Config Templates | `@modelcontextprotocol/server-memory`, OpenMemory, Cognee, Graphiti | Native tool-level RAG inside any MCP harness |

Configure or query your memory store anytime:

```bash
ka init --backend obsidian --obsidian-vault ~/Documents/MyVault
ka recall --query "bloom filter tombstones"
ka export-obsidian --bundle-dir ./notebooklm-sources
```

See [`adapters/mcp/`](adapters/mcp/) and [`references/rag-and-memory-guide.md`](skills/knowledge-alignment/references/rag-and-memory-guide.md) for setup details.

---

## Quantified Metrics & Three-in-One Visualizations

No tedious user surveys—`knowledge_alignment` calculates objective session metrics automatically (see exact formulas in [`references/scoring-and-metrics.md`](skills/knowledge-alignment/references/scoring-and-metrics.md)):

- **Understanding Index (0–100)**: Feynman depth (`0–5`), first-pass alignment rate, and anti-buzzword pass rate.
- **Alignment Efficiency (0–100)**: Rounds-to-alignment decay, remedial re-teaching drop, and score-per-minute pace.
- **Alignment ROI (0–100)**: Black-Box Debt eliminated (`aligned / (aligned + open_debt)`), concept reuse/transfer across tasks, and Knowledge Debt burndown.

```bash
# Terminal sparkline report
ka report --ledger examples/demo-ledger.jsonl

# Generate interactive HTML dashboard (with Timeline Playback!), animated SVGs, stack cards, GIF & PNG
ka render --ledger examples/demo-ledger.jsonl \
  --svg-dir assets \
  --stacks-dir assets/stacks \
  --html assets/demo-dashboard.html \
  --gif assets/demo-alignment-journey.gif \
  --png assets/demo-summary.png
```

---

## Worked Dialogues & Repository Map

- **Worked Transcripts**:
  - [Algorithm Design: LSM-Tree Compaction + Bloom Filters](examples/transcript-algorithm-lsm-bloom.md)
  - [System Architecture: Token Bucket Rate Limiter + Debt Escape Hatch](examples/transcript-architecture-rate-limiter.md)
- **Skill Specification**: [`skills/knowledge-alignment/SKILL.md`](skills/knowledge-alignment/SKILL.md)
- **Governance & Contributing**: [`CONTRIBUTING.md`](CONTRIBUTING.md) | [`NOTICE`](NOTICE) | [`LICENSE`](LICENSE)

```text
knowledge_alignment/
├── skills/knowledge-alignment/   # Open Agent Skills package (SKILL.md, references/, scripts/ka.py)
├── adapters/                     # Always-on rules, Stop Hook gate, MCP templates, Apache PR template
├── knowledge_alignment/          # Zero-dep Python core (ledger, provenance, stacks, memory/, analytics, visualize/)
├── examples/                     # Worked transcripts + 16-session longitudinal demo ledger
├── assets/                       # Apache certificate SVGs, language stack cards (assets/stacks/), animated SVGs/GIF & HTML dashboard
└── tests/                        # Pure-stdlib unittest suite
```

## License

Licensed under the **Apache License, Version 2.0**. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
