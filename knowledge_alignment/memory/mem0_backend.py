"""Mem0 persistent memory layer adapter (`mem0.Memory` / `mem0.MemoryClient`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from ..models import AlignmentEvent, MemoryDocument
from .base import MemoryBackend, format_concept_text


class Mem0Backend(MemoryBackend):
    """Stores and recalls developer comprehension cards via Mem0's native API."""

    backend_name = "mem0"

    def __init__(self, user_id: str = "developer", client: Optional[Any] = None) -> None:
        self.user_id = user_id
        self._client = client

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                from mem0 import Memory  # type: ignore
            except ImportError as exc:
                raise ImportError(
                    "Mem0 backend requires the `mem0ai` package. "
                    "Install with: pip install 'knowledge-alignment[mem0]'"
                ) from exc
            self._client = Memory()
        return self._client

    def upsert_event(self, event: AlignmentEvent) -> str:
        client = self._get_client()
        summary = format_concept_text(event)
        messages = [
            {
                "role": "assistant",
                "content": f"Knowledge Alignment verification completed for {event.concept}.\n{summary}",
            },
            {
                "role": "user",
                "content": f"Recorded alignment status '{event.status}' with Feynman score {event.feynman_score:.1f}/5.",
            },
        ]
        metadata = {
            "event_id": event.id,
            "concept": event.concept,
            "domain": event.domain,
            "project": event.project,
            "status": event.status,
            "feynman_score": float(event.feynman_score),
        }
        client.add(messages, user_id=self.user_id, metadata=metadata)
        return event.id

    def search(self, query: str, top_k: int = 5) -> List[MemoryDocument]:
        client = self._get_client()
        raw = client.search(query=query, user_id=self.user_id, limit=top_k)
        entries = raw.get("results", []) if isinstance(raw, dict) else list(raw or [])
        results: List[MemoryDocument] = []
        for idx, item in enumerate(entries[:top_k]):
            meta = item.get("metadata") or {}
            text = item.get("memory") or item.get("text") or ""
            results.append(
                MemoryDocument(
                    doc_id=str(item.get("id") or f"mem0-{idx}"),
                    concept=str(meta.get("concept") or "recalled-memory"),
                    domain=str(meta.get("domain") or "general"),
                    project=str(meta.get("project") or "default"),
                    content=str(text),
                    metadata=dict(meta),
                    score=round(float(item.get("score", 0.0)), 4),
                )
            )
        return results

    def export_bundle(self, output_dir: Path) -> List[Path]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        docs = self.search("knowledge alignment concept engineering intuition", top_k=50)
        out = output_dir / "mem0-knowledge-export.md"
        lines = ["# Knowledge Alignment Export (Mem0)", ""]
        for d in docs:
            lines.extend([f"## {d.concept} ({d.domain})", "", d.content, ""])
        out.write_text("\n".join(lines), encoding="utf-8")
        return [out]

    def health_check(self) -> Dict[str, Any]:
        if self._client is not None:
            return {"backend": self.backend_name, "ok": True, "user_id": self.user_id}
        try:
            import mem0  # noqa: F401
            installed = True
        except ImportError:
            installed = False
        return {
            "backend": self.backend_name,
            "ok": installed,
            "installed": installed,
            "user_id": self.user_id,
        }
