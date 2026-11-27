"""Tests for Local BM25, Obsidian, and optional Chroma/LanceDB/Mem0 RAG adapters."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

from knowledge_alignment.memory import (
    ChromaBackend,
    LanceDBBackend,
    LocalBM25Backend,
    Mem0Backend,
    ObsidianVaultBackend,
)
from knowledge_alignment.models import AlignmentEvent


def _sample_event(
    concept: str,
    intuition: str,
    engineering: str,
    file_path: str = "storage/bloom.py",
) -> AlignmentEvent:
    return AlignmentEvent(
        id="ka-evt-mem1",
        timestamp="2026-11-10T12:00:00+00:00",
        project="engine",
        concept=concept,
        domain="algorithms",
        tier=2,
        status="aligned",
        feynman_score=4.5,
        rounds=2,
        first_pass=True,
        anti_buzzword_pass=True,
        remedial_count=0,
        duration_sec=120,
        reused_concepts=["Write-Ahead Log"],
        files=[file_path],
        intuition_summary=intuition,
        engineering_map=engineering,
    )


class _FakeChromaCollection:
    def __init__(self) -> None:
        self.store = {}

    def upsert(self, ids, documents, metadatas) -> None:
        for i, doc_id in enumerate(ids):
            self.store[doc_id] = (documents[i], metadatas[i])

    def query(self, query_texts, n_results=5):
        items = list(self.store.items())[:n_results]
        return {
            "ids": [[k for k, _ in items]],
            "documents": [[v[0] for _, v in items]],
            "metadatas": [[v[1] for _, v in items]],
            "distances": [[0.25 for _ in items]],
        }


class _FakeChromaClient:
    def __init__(self) -> None:
        self.col = _FakeChromaCollection()

    def get_or_create_collection(self, name: str):
        return self.col


class _FakeLanceSearch:
    def __init__(self, rows) -> None:
        self.rows = rows

    def limit(self, k: int):
        self.rows = self.rows[:k]
        return self

    def to_list(self):
        return self.rows


class _FakeLanceTable:
    def __init__(self, rows) -> None:
        self.rows = list(rows)

    def delete(self, expr: str) -> None:
        target = expr.split("'")[1]
        self.rows = [r for r in self.rows if r["id"] != target]

    def add(self, new_rows) -> None:
        self.rows.extend(new_rows)

    def search(self, vec):
        return _FakeLanceSearch([{**r, "_distance": 0.1} for r in self.rows])


class _FakeLanceDB:
    def __init__(self) -> None:
        self.tables = {}

    def table_names(self):
        return list(self.tables.keys())

    def create_table(self, name: str, data):
        self.tables[name] = _FakeLanceTable(data)
        return self.tables[name]

    def open_table(self, name: str):
        return self.tables[name]


class _FakeMem0Client:
    def __init__(self) -> None:
        self.entries = []

    def add(self, messages, user_id: str, metadata=None) -> None:
        self.entries.append(
            {
                "id": f"mem-{len(self.entries) + 1}",
                "memory": messages[0]["content"],
                "metadata": metadata or {},
                "score": 0.91,
            }
        )

    def search(self, query: str, user_id: str, limit: int = 5):
        return {"results": self.entries[:limit]}


class TestMemoryBackends(unittest.TestCase):
    def test_local_bm25_ranks_relevant_concept_first(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            backend = LocalBM25Backend(Path(tmp) / "concepts")
            backend.upsert_event(
                _sample_event(
                    "Bloom Filter",
                    "Checkbox bouncer preventing useless disk reads.",
                    "Double hashing over bit array.",
                    file_path="storage/bloom.py",
                )
            )
            backend.upsert_event(
                _sample_event(
                    "OAuth2 PKCE",
                    "Coat-check hashed ticket verification.",
                    "SHA-256 code challenge handshake.",
                    file_path="auth/pkce.py",
                )
            )
            hits = backend.search("bloom checkbox disk reads", top_k=2)
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0].concept, "Bloom Filter")
            self.assertGreater(hits[0].score, 0.0)

            bundle = backend.export_bundle(Path(tmp) / "export")
            self.assertTrue(bundle[0].exists())

    def test_obsidian_writes_wikilinks_and_notebooklm_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "ObsidianVault"
            backend = ObsidianVaultBackend(vault_path=vault)
            evt = _sample_event(
                "LSM Compaction",
                "Sorted daily notebooks merged nightly.",
                "LeveledCompactor merges overlapping SSTables.",
            )
            note_path = Path(backend.upsert_event(evt))
            self.assertTrue(note_path.exists())
            content = note_path.read_text(encoding="utf-8")
            self.assertIn("[[Write-Ahead Log]]", content)
            self.assertIn("feynman_score: 4.5", content)

            exported = backend.export_bundle(Path(tmp) / "notebooklm")
            self.assertEqual(len(exported), 2)
            self.assertTrue(all(p.exists() for p in exported))

    def test_injected_chroma_lancedb_and_mem0_adapters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            evt = _sample_event("Consistent Hashing", "Clock face ring.", "Virtual nodes.")

            chroma = ChromaBackend(Path(tmp) / "chroma", client=_FakeChromaClient())
            chroma.upsert_event(evt)
            c_hits = chroma.search("clock face")
            self.assertEqual(c_hits[0].concept, "Consistent Hashing")

            lance = LanceDBBackend(Path(tmp) / "lance", db=_FakeLanceDB())
            lance.upsert_event(evt)
            l_hits = lance.search("clock face")
            self.assertEqual(l_hits[0].concept, "Consistent Hashing")

            mem0 = Mem0Backend(user_id="dev1", client=_FakeMem0Client())
            mem0.upsert_event(evt)
            m_hits = mem0.search("clock face")
            self.assertEqual(m_hits[0].concept, "Consistent Hashing")

    def test_optional_backends_raise_clear_import_error_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            orig_chromadb = sys.modules.get("chromadb")
            sys.modules["chromadb"] = None  # type: ignore
            try:
                chroma = ChromaBackend(Path(tmp) / "chroma")
                with self.assertRaises(ImportError):
                    chroma.search("test")
            finally:
                if orig_chromadb is None:
                    sys.modules.pop("chromadb", None)
                else:
                    sys.modules["chromadb"] = orig_chromadb


if __name__ == "__main__":
    unittest.main()
