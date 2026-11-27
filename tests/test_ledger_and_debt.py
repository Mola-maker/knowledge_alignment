"""Tests for AlignmentLedger, Knowledge Debt lifecycle, and config resolution."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

from knowledge_alignment.config import AlignmentConfig, resolve_ka_home
from knowledge_alignment.ledger import AlignmentLedger
from knowledge_alignment.models import AlignmentEvent


class TestLedgerAndDebt(unittest.TestCase):
    def test_record_defer_paydown_and_markdown_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = AlignmentLedger(root / "ledger.jsonl")

            evt = AlignmentEvent(
                id="ka-evt-001",
                timestamp="2026-11-01T10:00:00+00:00",
                project="alpha",
                concept="Token Bucket",
                domain="architecture",
                tier=2,
                status="aligned",
                feynman_score=4.5,
                rounds=2,
                first_pass=True,
                anti_buzzword_pass=True,
                remedial_count=0,
                duration_sec=110,
                files=["gateway/rate_limit.py"],
                intuition_summary="Refilling ticket jar.",
                engineering_map="rate_limit.py:TokenBucket",
            )
            ledger.record_event(evt)

            def_evt, debt = ledger.record_deferral(
                project="alpha",
                concept="MVCC Isolation",
                domain="concurrency",
                reason="Urgent production deploy",
                files=["tx/mvcc.py"],
                timestamp="2026-11-01T11:00:00+00:00",
            )
            self.assertEqual(def_evt.status, "deferred")
            self.assertEqual(debt.status, "open")
            self.assertEqual(len(ledger.list_open_debts("alpha")), 1)

            # Pay down debt via new aligned event
            pay_evt = AlignmentEvent(
                id="ka-evt-002",
                timestamp="2026-11-02T10:00:00+00:00",
                project="alpha",
                concept="MVCC Isolation (Paydown)",
                domain="concurrency",
                tier=2,
                status="aligned",
                feynman_score=5.0,
                rounds=1,
                first_pass=True,
                anti_buzzword_pass=True,
                remedial_count=0,
                duration_sec=95,
                resolved_debt_id=debt.id,
            )
            ledger.record_event(pay_evt)
            self.assertEqual(len(ledger.list_open_debts("alpha")), 0)

            mastered = ledger.get_mastered_concepts(min_score=4.0, project="alpha")
            self.assertIn("token bucket", mastered)
            self.assertIn("mvcc isolation (paydown)", mastered)

            ledger_md, debt_md = ledger.export_markdown()
            self.assertTrue(ledger_md.exists())
            self.assertTrue(debt_md.exists())
            self.assertIn("Token Bucket", ledger_md.read_text(encoding="utf-8"))
            self.assertIn("Resolved Knowledge Debt", debt_md.read_text(encoding="utf-8"))

    def test_project_scope_resolution_and_config_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            proj_home = resolve_ka_home(scope="project", cwd=cwd)
            self.assertEqual(proj_home, (cwd / ".knowledge-alignment").resolve())

            cfg = AlignmentConfig(backend="obsidian", default_project="core", human_steward="Ada")
            cfg.save(proj_home)
            loaded = AlignmentConfig.load(proj_home)
            self.assertEqual(loaded.backend, "obsidian")
            self.assertEqual(loaded.human_steward, "Ada")

            # Auto scope detects .knowledge-alignment when present in cwd
            old_env = os.environ.pop("KA_HOME", None)
            try:
                auto_home = resolve_ka_home(scope="auto", cwd=cwd)
                self.assertEqual(auto_home, proj_home)
            finally:
                if old_env is not None:
                    os.environ["KA_HOME"] = old_env


if __name__ == "__main__":
    unittest.main()
