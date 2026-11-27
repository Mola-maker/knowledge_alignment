"""ChromaDB local vector memory backend adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from ..models import AlignmentEvent, MemoryDocument
from .base import MemoryBackend, format_concept_text


class ChromaBackend(MemoryBackend):
    """Persists and queries concept cards using `chromadb.PersistentClient`."""

    backend_name = "chroma"

    def __init__(
        self,
        persist_dir: Path,
        collection_name: str = "knowledge_alignment",
        client: Optional[Any] = None,
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.collection_name = collection_name
        self._client = client

    def _get_collection(self) -> Any:
        if self._client is None:
            try:
                import chromadb  # type: ignore
            except ImportError as exc:
                raise ImportError(
                    "ChromaDB backend requires the `chromadb` package. "
                    "Install with: pip install 'knowledge-alignment[chroma]'"
                ) from exc
            self.persist_dir.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        return self._client.get_or_create_collection(name=self.collection_name)

    def upsert_event(self, event: AlignmentEvent) -> str:
        collection = self._get_collection()
        doc_id = f"{event.project}:{event.concept}".lower().replace(" ", "-")
        text = format_concept_text(event)
        metadata = {
            "event_id": event.id,
            "concept": event.concept,
            "domain": event.domain,
            "project": event.project,
            "status": event.status,
            "feynman_score": float(event.feynman_score),
            "timestamp": event.timestamp,
        }
        collection.upsert(ids=[doc_id], documents=[text], metadatas=[metadata])
        return doc_id

    def search(self, query: str, top_k: int = 5) -> List[MemoryDocument]:
        collection = self._get_collection()
        res = collection.query(query_texts=[query], n_results=top_k)
        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        results: List[MemoryDocument] = []
        for idx, doc_id in enumerate(ids):
            meta = metas[idx] if idx < len(metas) and metas[idx] else {}
            content = docs[idx] if idx < len(docs) and docs[idx] else ""
            dist = float(dists[idx]) if idx < len(dists) and dists[idx] is not None else 0.0
            similarity = round(max(0.0, 1.0 / (1.0 + max(0.0, dist))), 4)
            results.append(
                MemoryDocument(
                    doc_id=str(doc_id),
                    concept=str(meta.get("concept", doc_id)),
                    domain=str(meta.get("domain", "general")),
                    project=str(meta.get("project", "default")),
                    content=str(content),
                    metadata=dict(meta),
                    score=similarity,
                )
            )
        return results

    def export_bundle(self, output_dir: Path) -> List[Path]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        docs = self.search("algorithm architecture engineering invariant", top_k=50)
        out = output_dir / "chroma-knowledge-export.md"
        lines = ["# Knowledge Alignment Export (ChromaDB)", ""]
        for d in docs:
            lines.extend([f"## {d.concept} ({d.domain})", "", d.content, ""])
        out.write_text("\n".join(lines), encoding="utf-8")
        return [out]

    def health_check(self) -> Dict[str, Any]:
        if self._client is not None:
            return {"backend": self.backend_name, "ok": True, "persist_dir": str(self.persist_dir)}
        try:
            import chromadb  # noqa: F401
            installed = True
        except ImportError:
            installed = False
        return {
            "backend": self.backend_name,
            "ok": installed,
            "installed": installed,
            "persist_dir": str(self.persist_dir),
        }
