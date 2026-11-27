"""LanceDB serverless local vector memory backend adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from ..models import AlignmentEvent, MemoryDocument
from .base import MemoryBackend, deterministic_hash_embedding, format_concept_text


class LanceDBBackend(MemoryBackend):
    """Persists and searches concept cards using `lancedb.connect`."""

    backend_name = "lancedb"

    def __init__(
        self,
        uri: Path,
        table_name: str = "knowledge_alignment_cards",
        db: Optional[Any] = None,
        embed_fn: Optional[Callable[[str], List[float]]] = None,
    ) -> None:
        self.uri = Path(uri)
        self.table_name = table_name
        self._db = db
        self._embed_fn = embed_fn or deterministic_hash_embedding

    def _connect(self) -> Any:
        if self._db is None:
            try:
                import lancedb  # type: ignore
            except ImportError as exc:
                raise ImportError(
                    "LanceDB backend requires the `lancedb` package. "
                    "Install with: pip install 'knowledge-alignment[lancedb]'"
                ) from exc
            self.uri.mkdir(parents=True, exist_ok=True)
            self._db = lancedb.connect(str(self.uri))
        return self._db

    def upsert_event(self, event: AlignmentEvent) -> str:
        db = self._connect()
        doc_id = f"{event.project}:{event.concept}".lower().replace(" ", "-")
        text = format_concept_text(event)
        row = {
            "id": doc_id,
            "concept": event.concept,
            "domain": event.domain,
            "project": event.project,
            "status": event.status,
            "feynman_score": float(event.feynman_score),
            "timestamp": event.timestamp,
            "text": text,
            "vector": self._embed_fn(text),
        }
        table_names = db.table_names() if hasattr(db, "table_names") else []
        if self.table_name in table_names:
            table = db.open_table(self.table_name)
            if hasattr(table, "delete"):
                table.delete(f"id = '{doc_id}'")
            table.add([row])
        else:
            db.create_table(self.table_name, data=[row])
        return doc_id

    def search(self, query: str, top_k: int = 5) -> List[MemoryDocument]:
        db = self._connect()
        table_names = db.table_names() if hasattr(db, "table_names") else []
        if self.table_name not in table_names:
            return []
        table = db.open_table(self.table_name)
        q_vec = self._embed_fn(query)
        rows = table.search(q_vec).limit(top_k).to_list()
        results: List[MemoryDocument] = []
        for row in rows:
            dist = float(row.get("_distance", 0.0))
            similarity = round(max(0.0, 1.0 / (1.0 + max(0.0, dist))), 4)
            results.append(
                MemoryDocument(
                    doc_id=str(row.get("id", "")),
                    concept=str(row.get("concept", "")),
                    domain=str(row.get("domain", "general")),
                    project=str(row.get("project", "default")),
                    content=str(row.get("text", "")),
                    metadata={
                        "status": row.get("status", "aligned"),
                        "feynman_score": row.get("feynman_score", 0.0),
                        "timestamp": row.get("timestamp", ""),
                    },
                    score=similarity,
                )
            )
        return results

    def export_bundle(self, output_dir: Path) -> List[Path]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        docs = self.search("algorithm architecture engineering invariant", top_k=50)
        out = output_dir / "lancedb-knowledge-export.md"
        lines = ["# Knowledge Alignment Export (LanceDB)", ""]
        for d in docs:
            lines.extend([f"## {d.concept} ({d.domain})", "", d.content, ""])
        out.write_text("\n".join(lines), encoding="utf-8")
        return [out]

    def health_check(self) -> Dict[str, Any]:
        if self._db is not None:
            return {"backend": self.backend_name, "ok": True, "uri": str(self.uri)}
        try:
            import lancedb  # noqa: F401
            installed = True
        except ImportError:
            installed = False
        return {
            "backend": self.backend_name,
            "ok": installed,
            "installed": installed,
            "uri": str(self.uri),
        }
