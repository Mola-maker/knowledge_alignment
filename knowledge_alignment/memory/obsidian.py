"""Obsidian Vault backend with [[wikilinks]] and NotebookLM/QMD bundle export."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from ..models import AlignmentEvent, MemoryDocument
from .base import MemoryBackend, slugify
from .local_bm25 import LocalBM25Backend


class ObsidianVaultBackend(MemoryBackend):
    """Writes Obsidian-native notes with YAML frontmatter, callouts, and [[wikilinks]]."""

    backend_name = "obsidian"

    def __init__(self, vault_path: Path, subfolder: str = "Knowledge-Alignment") -> None:
        self.vault_path = Path(vault_path).expanduser()
        self.subfolder = subfolder.strip("/\\") or "Knowledge-Alignment"
        self.notes_dir = self.vault_path / self.subfolder
        self._bm25 = LocalBM25Backend(self.notes_dir)

    def _note_filename(self, event: AlignmentEvent) -> str:
        safe_title = event.concept.strip().replace("/", "-")
        return f"{safe_title}.md"

    def upsert_event(self, event: AlignmentEvent) -> str:
        self.notes_dir.mkdir(parents=True, exist_ok=True)
        path = self.notes_dir / self._note_filename(event)

        wikilinks = ", ".join(f"[[{c.strip()}]]" for c in event.reused_concepts) if event.reused_concepts else "None"
        callout_kind = "tip" if event.status == "aligned" else "warning"
        status_tag = "mastered" if event.status == "aligned" else "knowledge-debt"
        files_md = "\n".join(f"- `{f}`" for f in event.files) if event.files else "- _Unspecified_"

        note = "\n".join(
            [
                "---",
                f'id: "{event.id}"',
                f'concept: "{event.concept}"',
                f'domain: "{event.domain}"',
                f'project: "{event.project}"',
                f'status: "{event.status}"',
                f"feynman_score: {event.feynman_score:.1f}",
                f"rounds: {event.rounds}",
                f'mastered_at: "{event.timestamp}"',
                f'ai_tool: "{event.ai_tool}"',
                "tags:",
                "  - knowledge-alignment",
                f"  - domain/{slugify(event.domain)}",
                f"  - status/{status_tag}",
                "---",
                "",
                f"# {event.concept}",
                "",
                f"> [!{callout_kind}] Alignment Status: {event.status.upper()} ({event.feynman_score:.1f}/5)",
                f"> Project: `[[{event.project}]]` | Domain: `#{slugify(event.domain)}` | Connected Concepts: {wikilinks}",
                "",
                "## High-School Intuition (Layer 1)",
                event.intuition_summary or "_Pending alignment explanation._",
                "",
                "## Engineering Map & Invariants (Layer 2)",
                event.engineering_map or "_Pending alignment verification._",
                "",
                "## Touched Files",
                files_md,
                "",
                "## Session Notes",
                event.notes or "_None._",
                "",
            ]
        )
        path.write_text(note, encoding="utf-8")
        return str(path)

    def search(self, query: str, top_k: int = 5) -> List[MemoryDocument]:
        return self._bm25.search(query, top_k=top_k)

    def export_bundle(self, output_dir: Path) -> List[Path]:
        """Export both a combined NotebookLM-ready Markdown source and index map."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        written = self._bm25.export_bundle(output_dir)
        index_path = output_dir / "obsidian-moc-index.md"
        notes = sorted(self.notes_dir.glob("*.md")) if self.notes_dir.exists() else []
        lines = [
            "# Knowledge Alignment — Map of Content (MOC)",
            "",
            "Import `knowledge-alignment-sources.md` into NotebookLM or index this folder with `qmd`.",
            "",
        ]
        for note in notes:
            lines.append(f"- [[{note.stem}]]")
        index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        written.append(index_path)
        return written

    def health_check(self) -> Dict[str, Any]:
        return {
            "backend": self.backend_name,
            "ok": True,
            "vault_path": str(self.vault_path),
            "notes_dir": str(self.notes_dir),
            "note_count": len(list(self.notes_dir.glob("*.md"))) if self.notes_dir.exists() else 0,
        }
