"""Tests for Apache provenance rules, endorsement summaries, and Stop Hook gate."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import subprocess
import tempfile
import unittest

from adapters.hooks.stop_gate import evaluate_gate, filter_substantive_files
from knowledge_alignment.demo_data import build_demo_dataset
from knowledge_alignment.ledger import AlignmentLedger
from knowledge_alignment.models import AlignmentEvent
from knowledge_alignment.provenance import (
    generate_commit_trailers,
    generate_pr_attestation,
    validate_human_attribution,
)
from knowledge_alignment.visualize.certificate_svg import compute_attestation_fingerprint


class TestProvenanceAndHook(unittest.TestCase):
    def test_human_attribution_guardrail_rejects_ai_and_allows_real_names(self) -> None:
        # Must NOT false-positive on names containing "ai" like Craig / Claire / Aiden
        validate_human_attribution("Craig Miller", "craig@example.com")
        validate_human_attribution("Claire Chen", "claire@example.com", co_authors=["Aiden Park <aiden@example.com>"])

        for bad in ("Claude Code", "GPT-4o", "Gemini Pro", "GitHub Copilot", "Cursor Agent"):
            with self.assertRaises(ValueError):
                validate_human_attribution(bad, "ai@example.com")

        with self.assertRaises(ValueError):
            validate_human_attribution("Craig Miller", "craig@example.com", co_authors=["Claude <noreply@anthropic.com>"])

    def test_apache_attestation_and_trailers(self) -> None:
        events, debts = build_demo_dataset()
        open_debts = [d for d in debts if d.status == "open"]

        trailers = generate_commit_trailers(
            events=events,
            open_debts=open_debts,
            human_name="Alex Rivera",
            human_email="alex@example.com",
            ai_tool="Claude Code",
        )
        self.assertIn("Generated-by: Claude Code", trailers)
        self.assertIn("Knowledge-Aligned: Backpressure Bounded Queue", trailers)
        self.assertIn("Knowledge-Debt: ka-debt-demo02", trailers)
        self.assertIn("Signed-off-by: Alex Rivera <alex@example.com>", trailers)

        pr_md = generate_pr_attestation(
            events=events,
            open_debts=open_debts,
            human_name="Alex Rivera",
            human_email="alex@example.com",
            ai_tool="Claude Code",
        )
        self.assertIn("Generative Tooling Disclosure", pr_md)
        self.assertIn("End-to-End Human Comprehension & Alignment Proof", pr_md)
        self.assertIn("Explicitly Called-Out Unknowns & Open Knowledge Debt", pr_md)
        self.assertIn("HNSW Graph Quantization", pr_md)

        fp1 = compute_attestation_fingerprint(events, open_debts, "Alex Rivera", "Claude Code")
        fp2 = compute_attestation_fingerprint(events, open_debts, "Alex Rivera", "Claude Code")
        self.assertEqual(fp1, fp2)
        self.assertTrue(fp1.startswith("KA-"))

    def test_stop_gate_filter_and_enforcement(self) -> None:
        self.assertEqual(filter_substantive_files(["README.md", "docs/guide.md", "logo.png"]), [])
        self.assertEqual(filter_substantive_files(["README.md", "src/app.py"]), ["src/app.py"])

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
            (repo / "app.py").write_text("print('hi')\n", encoding="utf-8")

            ledger_path = repo / ".knowledge-alignment" / "ledger.jsonl"
            now = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc)

            # Dirty Python file with no ledger -> BLOCK (exit code 2)
            code, msg = evaluate_gate(cwd=repo, ledger_path=ledger_path, max_age_minutes=60, now=now)
            self.assertEqual(code, 2)
            self.assertIn("BLOCKED", msg)

            # Log a recent alignment -> PASS (exit code 0)
            ledger = AlignmentLedger(ledger_path)
            ledger.record_event(
                AlignmentEvent(
                    id="ka-evt-gate1",
                    timestamp="2026-11-20T11:45:00+00:00",
                    project="demo",
                    concept="CLI Handler",
                    domain="systems",
                    tier=1,
                    status="aligned",
                    feynman_score=5.0,
                    rounds=1,
                    first_pass=True,
                    anti_buzzword_pass=True,
                    remedial_count=0,
                    duration_sec=45,
                )
            )
            code_ok, _ = evaluate_gate(cwd=repo, ledger_path=ledger_path, max_age_minutes=60, now=now)
            self.assertEqual(code_ok, 0)


if __name__ == "__main__":
    unittest.main()
