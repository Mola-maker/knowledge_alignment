"""Tests for analytics formulas and 3-in-1 visual renderers."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from knowledge_alignment.analytics import compute_analytics
from knowledge_alignment.demo_data import build_demo_dataset
from knowledge_alignment.visualize import (
    render_animated_gif,
    render_debt_and_mastery_svg,
    render_growth_curves_svg,
    render_html_dashboard,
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


if __name__ == "__main__":
    unittest.main()
