"""Zero-dependency Markdown concept card store with Okapi BM25 retrieval."""

from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
import re
from typing import Any, Dict, List, Tuple

from ..models import AlignmentEvent, MemoryDocument
from .base import MemoryBackend, format_concept_text, slugify


_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "with",
}


def tokenize(text: str) -> List[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS and len(t) > 1]


def _parse_frontmatter(raw: str) -> Tuple[Dict[str, str], str]:
    if not raw.startswith("---\n"):
        return {}, raw
    end_idx = raw.find("\n---\n", 4)
    if end_idx == -1:
        return {}, raw
    meta_block = raw[4:end_idx]
    body = raw[end_idx + 5 :]
    meta: Dict[str, str] = {}
    for line in meta_block.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return meta, body


class LocalBM25Backend(MemoryBackend):
    """Stores concept cards as plain Markdown files and searches via Okapi BM25."""

    backend_name = "local"

    def __init__(self, concepts_dir: Path, k1: float = 1.5, b: float = 0.75) -> None:
        self.concepts_dir = Path(concepts_dir)
        self.k1 = k1
        self.b = b

    def upsert_event(self, event: AlignmentEvent) -> str:
        self.concepts_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{slugify(event.project)}--{slugify(event.concept)}.md"
        path = self.concepts_dir / filename

        reused_str = ", ".join(event.reused_concepts)
        files_str = ", ".join(event.files)
        md = "\n".join(
            [
                "---",
                f'id: "{event.id}"',
                f'concept: "{event.concept}"',
                f'domain: "{event.domain}"',
                f'project: "{event.project}"',
                f'status: "{event.status}"',
                f'feynman_score: "{event.feynman_score:.1f}"',
                f'timestamp: "{event.timestamp}"',
                f'ai_tool: "{event.ai_tool}"',
                "---",
                "",
                f"# {event.concept}",
                "",
                f"- **Domain**: `{event.domain}` | **Project**: `{event.project}` | **Status**: `{event.status}`",
                f"- **Feynman Score**: `{event.feynman_score:.1f}/5` | **Rounds**: `{event.rounds}` | **First Pass**: `{event.first_pass}`",
                f"- **Reused Prior Concepts**: {reused_str or 'None'}",
                f"- **Files**: {files_str or 'N/A'}",
                "",
                "## Layer 1: High-School Intuition",
                event.intuition_summary or "_Pending alignment._",
                "",
                "## Layer 2: Engineering Map & Trade-Offs",
                event.engineering_map or "_Pending alignment._",
                "",
                "## Notes",
                event.notes or "Verified via Knowledge Alignment Reverse-Grill.",
                "",
            ]
        )
        path.write_text(md, encoding="utf-8")
        return str(path)

    def _load_cards(self) -> List[Tuple[Path, Dict[str, str], str]]:
        if not self.concepts_dir.exists():
            return []
        cards: List[Tuple[Path, Dict[str, str], str]] = []
        for path in sorted(self.concepts_dir.glob("*.md")):
            raw = path.read_text(encoding="utf-8")
            meta, body = _parse_frontmatter(raw)
            cards.append((path, meta, body))
        return cards

    def search(self, query: str, top_k: int = 5) -> List[MemoryDocument]:
        cards = self._load_cards()
        if not cards:
            return []

        q_tokens = tokenize(query)
        if not q_tokens:
            # Return latest cards if query contains no indexable keywords
            results = []
            for path, meta, body in cards[:top_k]:
                results.append(
                    MemoryDocument(
                        doc_id=meta.get("id", path.stem),
                        concept=meta.get("concept", path.stem),
                        domain=meta.get("domain", "general"),
                        project=meta.get("project", "default"),
                        content=body.strip(),
                        metadata=meta,
                        score=0.0,
                    )
                )
            return results

        doc_tokens: List[List[str]] = []
        doc_freqs: Counter[str] = Counter()
        for path, meta, body in cards:
            full_text = f"{meta.get('concept', '')} {meta.get('domain', '')} {body}"
            toks = tokenize(full_text)
            doc_tokens.append(toks)
            for unique_tok in set(toks):
                doc_freqs[unique_tok] += 1

        num_docs = len(cards)
        avgdl = sum(len(t) for t in doc_tokens) / max(1, num_docs)

        scored: List[Tuple[float, MemoryDocument]] = []
        for idx, (path, meta, body) in enumerate(cards):
            toks = doc_tokens[idx]
            dl = len(toks)
            tf = Counter(toks)
            score = 0.0
            for qt in q_tokens:
                if qt not in tf:
                    continue
                df = doc_freqs[qt]
                idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
                freq = tf[qt]
                denom = freq + self.k1 * (1.0 - self.b + self.b * (dl / max(1.0, avgdl)))
                score += idf * (freq * (self.k1 + 1.0)) / max(1e-9, denom)
            if score > 0.0:
                scored.append(
                    (
                        score,
                        MemoryDocument(
                            doc_id=meta.get("id", path.stem),
                            concept=meta.get("concept", path.stem),
                            domain=meta.get("domain", "general"),
                            project=meta.get("project", "default"),
                            content=body.strip(),
                            metadata=meta,
                            score=round(score, 4),
                        ),
                    )
                )

        scored.sort(key=lambda item: item[0], reverse=True)
        return [doc for _, doc in scored[:top_k]]

    def export_bundle(self, output_dir: Path) -> List[Path]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cards = self._load_cards()
        bundle_path = output_dir / "knowledge-alignment-sources.md"
        sections = [
            "# Knowledge Alignment Mastered Concepts Bundle",
            "",
            f"Total concept cards: {len(cards)}",
            "",
        ]
        for path, meta, body in cards:
            sections.extend(
                [
                    "---",
                    f"Source Card: `{path.name}` | Feynman: `{meta.get('feynman_score', 'N/A')}/5`",
                    "",
                    body.strip(),
                    "",
                ]
            )
        bundle_path.write_text("\n".join(sections), encoding="utf-8")
        return [bundle_path]

    def health_check(self) -> Dict[str, Any]:
        return {
            "backend": self.backend_name,
            "ok": True,
            "concepts_dir": str(self.concepts_dir),
            "card_count": len(list(self.concepts_dir.glob("*.md"))) if self.concepts_dir.exists() else 0,
        }
