"""Tests for analytics formulas and 3-in-1 visual renderers."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from knowledge_alignment.analytics import compute_analytics
from knowledge_alignment.demo_data import build_demo_dataset
from knowledge_alignment.stacks import compute_language_stacks, infer_language_stack
from knowledge_alignment.visualize import (
    render_animated_gif,
    render_apache_certificate_svg,
    render_debt_and_mastery_svg,
    render_growth_curves_svg,
    render_html_dashboard,
    render_language_stacks_svg,
    render_single_stack_card_svg,
    render_terminal_report,
    sparkline,
)


class TestAnalyticsAndViz(unittest.TestCase):
    def test_empty_dataset_handles_zero_gracefully(self) -> None:
        report = compute_analytics([], [])
        self.assertEqual(report.total_sessions, 0)
        self.assertEqual(report.understanding_index, 0.0)
        self.assertEqual(report.roi_index, 0.0)
        self.assertIn("No alignment sessions", render_terminal_report(report))

    def test_demo_analytics_and_visual_outputs(self) -> None:
        events, debts = build_demo_dataset()
        report = compute_analytics(events, debts)

        self.assertEqual(report.total_sessions, 16)
        self.assertEqual(report.aligned_sessions, 14)
        self.assertEqual(report.deferred_sessions, 2)
        self.assertEqual(report.open_debt_count, 1)
        self.assertEqual(report.resolved_debt_count, 1)
        self.assertAlmostEqual(report.comprehension_coverage, 93.3, places=1)
        self.assertGreater(report.understanding_delta, 40.0)
        self.assertGreater(report.efficiency_delta, 50.0)
        self.assertEqual(len(report.series), 16)

        # Terminal sparkline & report
        self.assertEqual(len(sparkline([0, 50, 100])), 3)
        term = render_terminal_report(report)
        self.assertIn("Understanding Index", term)
        self.assertIn("Black-Box Eliminated", term)

        # Animated SVGs must parse as valid XML and avoid inline <script>
        growth_svg = render_growth_curves_svg(report)
        debt_svg = render_debt_and_mastery_svg(report)
        self.assertNotIn("<script", growth_svg.lower())
        self.assertIn("@keyframes kaDraw", growth_svg)
        ET.fromstring(growth_svg)
        ET.fromstring(debt_svg)

        # Interactive HTML dashboard has playback controls and zero external CDNs
        html = render_html_dashboard(report, events, debts)
        self.assertIn("Play Journey", html)
        self.assertIn("KA_DATA", html)
        self.assertNotIn("__PAYLOAD_JSON__", html)
        self.assertNotIn("https://cdn", html)

        # Animated GIF + PNG export via Pillow
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            gif_path = Path(tmp) / "out.gif"
            png_path = Path(tmp) / "out.png"
            render_animated_gif(report, gif_path=gif_path, png_path=png_path, frames=12)
            self.assertTrue(gif_path.exists())
            self.assertTrue(png_path.exists())
            with Image.open(gif_path) as im:
                self.assertEqual(getattr(im, "n_frames", 1), 12)

    def test_language_stack_inference_and_svgs(self) -> None:
        self.assertEqual(infer_language_stack(["src/main.rs"]).name, "Rust")
        self.assertEqual(infer_language_stack(["pkg/server.go"]).name, "Go")
        self.assertEqual(infer_language_stack(["web/app.tsx"]).name, "TypeScript")
        self.assertEqual(infer_language_stack(["core/bloom.hpp"]).name, "C++")
        self.assertEqual(infer_language_stack(["tx/Mvcc.java"]).name, "Java")
        self.assertEqual(infer_language_stack(["migrations/001.sql"]).name, "SQL")
        self.assertEqual(infer_language_stack(["scripts/deploy.sh"]).name, "Shell")
        self.assertEqual(infer_language_stack(["README.txt"], explicit_language="py").name, "Python")

        events, debts = build_demo_dataset()
        stacks = compute_language_stacks(events, debts)
        self.assertEqual({s.language for s in stacks}, {"Python", "Rust", "Go", "TypeScript", "C++", "Java"})

        grid_svg = render_language_stacks_svg(stacks)
        self.assertNotIn("<script", grid_svg.lower())
        self.assertIn("TypeScript", grid_svg)
        self.assertIn("Rust", grid_svg)
        ET.fromstring(grid_svg)

        for st in stacks:
            card_svg = render_single_stack_card_svg(st)
            self.assertNotIn("<script", card_svg.lower())
            self.assertIn(st.language, card_svg)
            ET.fromstring(card_svg)

    def test_apache_certificate_svg_clean_and_debt_states(self) -> None:
        events, debts = build_demo_dataset()

        se_events = [e for e in events if e.project == "storage-engine"]
        se_open = [d for d in debts if d.project == "storage-engine" and d.status == "open"]
        clean_svg = render_apache_certificate_svg(
            events=se_events,
            open_debts=se_open,
            human_name="mola",
            human_email="mola@example.com",
            ai_tool="Claude Code",
            project="storage-engine",
        )
        self.assertNotIn("<script", clean_svg.lower())
        self.assertIn("EARNED SIGN-OFF", clean_svg)
        self.assertIn("KNOWLEDGE DEBT: NONE", clean_svg)
        ET.fromstring(clean_svg)

        rag_events = [e for e in events if e.project == "rag-service"]
        rag_open = [d for d in debts if d.project == "rag-service" and d.status == "open"]
        debt_svg = render_apache_certificate_svg(
            events=rag_events,
            open_debts=rag_open,
            human_name="mola",
            human_email="mola@example.com",
            ai_tool="Cursor",
            project="rag-service",
        )
        self.assertNotIn("<script", debt_svg.lower())
        self.assertIn("DEBT DISCLOSED", debt_svg)
        self.assertIn("HNSW Graph Quantization", debt_svg)
        ET.fromstring(debt_svg)

        with self.assertRaises(ValueError):
            render_apache_certificate_svg(
                events=se_events,
                open_debts=[],
                human_name="Claude Code",
                human_email="ai@example.com",
            )


if __name__ == "__main__":
    unittest.main()
