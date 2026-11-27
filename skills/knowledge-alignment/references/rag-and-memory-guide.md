# Personal Memory & RAG Backend Integration Guide

`knowledge_alignment` prevents "context amnesia" across sessions: once you prove you understand an algorithm or architecture pattern, future AI sessions recall your mastered mental model and skip lecturing you on basics, while flagging any open **Knowledge Debt**.

---

## Architecture: Pluggable `MemoryBackend` Interface

All backends implement `knowledge_alignment.memory.base.MemoryBackend`:
- `upsert_event(event)` — indexes the concept card (intuition + engineering map + Feynman score)
- `search(query, top_k=5)` — recalls matching prior concepts before Phase 2 teaching
- `export_bundle(output_dir)` — produces portable Markdown / RAG-ready bundles
- `health_check()` — verifies dependencies and storage accessibility

Configure your active backend in `~/.knowledge-alignment/config.json` (or `.knowledge-alignment/config.json` with `--scope project`):

```bash
ka init --backend <local|obsidian|chroma|lancedb|mem0>
```

---

## Supported Backends

### 1. `local` — Zero-Dependency Markdown + Okapi BM25 *(Default)*
- **How it works**: Writes clean Markdown concept cards under `<ka_home>/concepts/*.md` and retrieves prior concepts using pure-Python Okapi BM25 (`k1=1.5, b=0.75`).
- **Pros**: Zero pip installs, instant startup, works completely offline, 100% human-readable files.

### 2. `obsidian` — Obsidian Vault Knowledge Graph + QMD / NotebookLM Export
- **How it works**: Writes concept notes directly into your Obsidian vault (`<vault>/Knowledge-Alignment/`) with YAML frontmatter (`feynman_score`, `domain`, `status`, `tags`), `[[wikilink]]` graph edges between `reused_concepts`, and separate callout blocks for High-School Intuition vs. Engineering Map.
- **Setup**:
  ```bash
  ka init --backend obsidian --obsidian-vault ~/Documents/MyVault
  ka export-obsidian --bundle-dir ~/NotebookLM-Sources   # Clean combined export
  ```
- **Great companion tools**: Works seamlessly alongside [qmd](https://github.com/tobi/qmd) (local Markdown hybrid search CLI) and Google NotebookLM source uploads.

### 3. `chroma` — ChromaDB Local Persistent Vector Store
- **Open-source library**: `chromadb` (`pip install "knowledge-alignment[chroma]"`)
- **How it works**: Uses `chromadb.PersistentClient(path=...)` and `get_or_create_collection("knowledge_alignment")` to index concept cards for semantic retrieval across paraphrased questions.

### 4. `lancedb` — LanceDB Serverless Columnar Vector Store
- **Open-source library**: `lancedb` (`pip install "knowledge-alignment[lancedb]"`)
- **How it works**: Connects via `lancedb.connect(uri)` and maintains a local serverless vector table (`knowledge_alignment_cards`) with built-in deterministic hashing embeddings or your custom embedder function.

### 5. `mem0` — Mem0 Persistent Memory Layer
- **Open-source library**: `mem0ai` (`pip install "knowledge-alignment[mem0]"`)
- **How it works**: Wraps `mem0.Memory` (self-hosted open-source) or `mem0.MemoryClient` using standard `add(messages, user_id=..., metadata=...)` and `search(query, user_id=..., limit=...)` calls.

---

## Ready-to-Use MCP Memory Server Configurations

Prefer letting your AI harness query memory natively via MCP tools? Drop one of the pre-wired templates from `adapters/mcp/` into your agent configuration:

| Template File | Upstream Open-Source Server | Best For |
| :--- | :--- | :--- |
| `adapters/mcp/mcp-server-memory.json` | `@modelcontextprotocol/server-memory` | Official lightweight local entity-relation JSON graph |
| `adapters/mcp/mem0-openmemory-mcp.json` | Mem0 / OpenMemory MCP | Cross-tool developer preference & mastery recall |
| `adapters/mcp/cognee-mcp.json` | `cognee-mcp` | Self-hosted hybrid vector + knowledge graph with provenance |
| `adapters/mcp/graphiti-mcp.json` | `graphiti` (Zep) | Bi-temporal knowledge graph tracking evolving codebases |
