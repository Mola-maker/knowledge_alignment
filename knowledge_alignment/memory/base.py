"""Abstract interface and shared utilities for personal RAG memory backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import math
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from ..config import AlignmentConfig
from ..models import AlignmentEvent, MemoryDocument


_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    slug = _SLUG_RE.sub("-", text.lower()).strip("-")
    return slug or "concept"


def format_concept_text(event: AlignmentEvent) -> str:
    """Format an AlignmentEvent into rich searchable plain text."""
    parts = [
        f"Concept: {event.concept}",
        f"Domain: {event.domain} | Project: {event.project} | Status: {event.status}",
        f"Feynman Score: {event.feynman_score:.1f}/5 | Rounds: {event.rounds} | First Pass: {event.first_pass}",
    ]
    if event.intuition_summary:
        parts.append(f"High-School Intuition: {event.intuition_summary}")
    if event.engineering_map:
        parts.append(f"Engineering Map: {event.engineering_map}")
    if event.reused_concepts:
        parts.append(f"Reused Concepts: {', '.join(event.reused_concepts)}")
    if event.files:
        parts.append(f"Files: {', '.join(event.files)}")
    if event.notes:
        parts.append(f"Notes: {event.notes}")
    return "\n".join(parts)


def deterministic_hash_embedding(text: str, dims: int = 64) -> List[float]:
    """Deterministic L2-normalized feature-hashing vector (zero dependencies)."""
    vec = [0.0] * dims
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    if not tokens:
        vec[0] = 1.0
        return vec
    for tok in tokens:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class MemoryBackend(ABC):
    """Unified interface across local BM25, Obsidian, ChromaDB, LanceDB, and Mem0."""

    backend_name: str = "base"

    @abstractmethod
    def upsert_event(self, event: AlignmentEvent) -> str:
        """Persist or update a concept record and return its storage identifier."""

    @abstractmethod
    def search(self, query: str, top_k: int = 5) -> List[MemoryDocument]:
        """Retrieve top-k matching mastered concepts or open debt notes."""

    @abstractmethod
    def export_bundle(self, output_dir: Path) -> List[Path]:
        """Export portable Markdown sources (for Obsidian / QMD / NotebookLM)."""

    @abstractmethod
    def health_check(self) -> Dict[str, Any]:
        """Verify backend dependencies and writable paths without failing."""


def create_backend(name: Optional[str], config: AlignmentConfig, ka_home: Path) -> MemoryBackend:
    """Instantiate the configured MemoryBackend."""
    from .chroma_backend import ChromaBackend
    from .lancedb_backend import LanceDBBackend
    from .local_bm25 import LocalBM25Backend
    from .mem0_backend import Mem0Backend
    from .obsidian import ObsidianVaultBackend

    chosen = (name or config.backend or "local").lower()
    if chosen == "local":
        return LocalBM25Backend(ka_home / "concepts")
    if chosen == "obsidian":
        vault = Path(config.obsidian_vault_path).expanduser() if config.obsidian_vault_path else (ka_home / "obsidian_vault")
        return ObsidianVaultBackend(vault_path=vault, subfolder=config.obsidian_subfolder)
    if chosen == "chroma":
        chroma_dir = Path(config.chroma_path).expanduser() if config.chroma_path else (ka_home / "vector_stores" / "chroma")
        return ChromaBackend(persist_dir=chroma_dir)
    if chosen == "lancedb":
        lance_dir = Path(config.lancedb_path).expanduser() if config.lancedb_path else (ka_home / "vector_stores" / "lancedb")
        return LanceDBBackend(uri=lance_dir)
    if chosen == "mem0":
        return Mem0Backend(user_id=config.mem0_user_id)
    raise ValueError(f"Unknown memory backend '{chosen}'.")
