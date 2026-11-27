"""End-to-end CLI smoke tests and SKILL.md Open Agent Skills validation."""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_SHIM = REPO_ROOT / "skills" / "knowledge-alignment" / "scripts" / "ka.py"
SKILL_MD = REPO_ROOT / "skills" / "knowledge-alignment" / "SKILL.md"


class TestCLIAndSkill(unittest.TestCase):
    def test_skill_frontmatter_and_relative_links(self) -> None:
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("name: knowledge-alignment", text)
        self.assertIn("license: Apache-2.0", text)

        for match in re.finditer(r"\[[^\]]+\]\(\./([^)]+)\)", text):
            rel = match.group(1)
            target = (SKILL_MD.parent / rel).resolve()
            self.assertTrue(target.exists(), f"Broken SKILL.md link target: {rel}")

    def test_cli_end_to_end_in_isolated_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ka_home = Path(tmp) / "ka_home"
            env = {**os.environ, "KA_HOME": str(ka_home)}

            def run_ka(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run(
                    [sys.executable, str(SKILL_SHIM), *args],
                    cwd=str(REPO_ROOT),
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )

            run_ka("init", "--backend", "local", "--human", "Sam Lee", "--email", "sam@example.com")
            run_ka(
                "log",
                "--project", "sandbox",
                "--concept", "Bloom Filter",
                "--domain", "algorithms",
                "--tier", "2",
                "--feynman-score", "4.5",
                "--rounds", "2",
                "--intuition", "Checkbox stamp filter.",
                "--engineering-map", "bloom.py:BloomFilter",
            )
            recall_out = run_ka("recall", "--query", "checkbox bloom").stdout
            self.assertIn("Bloom Filter", recall_out)

            run_ka(
                "defer",
                "--project", "sandbox",
                "--concept", "Raft Snapshot",
                "--domain", "architecture",
                "--reason", "Deferred before lunch",
            )
            debt_out = run_ka("debt").stdout
            self.assertIn("Raft Snapshot", debt_out)

            attest_out = run_ka("attest", "--project", "sandbox", "--format", "both").stdout
            self.assertIn("Signed-off-by: Sam Lee <sam@example.com>", attest_out)
            self.assertIn("Raft Snapshot", attest_out)

            svg_dir = Path(tmp) / "svgs"
            stacks_dir = Path(tmp) / "stacks"
            cert_svg = Path(tmp) / "cert.svg"
            html_out = Path(tmp) / "dash.html"
            run_ka(
                "attest",
                "--project", "sandbox",
                "--format", "svg",
                "--svg", str(cert_svg),
            )
            self.assertTrue(cert_svg.exists())
            ET.parse(cert_svg)

            run_ka(
                "render",
                "--svg-dir", str(svg_dir),
                "--stacks-dir", str(stacks_dir),
                "--html", str(html_out),
            )
            self.assertTrue((svg_dir / "growth-curves.svg").exists())
            self.assertTrue((svg_dir / "language-stacks.svg").exists())
            self.assertTrue((svg_dir / "apache-certificate.svg").exists())
            self.assertTrue((stacks_dir / "architecture.svg").exists() or len(list(stacks_dir.glob("*.svg"))) >= 1)
            self.assertTrue(html_out.exists())

            bad = subprocess.run(
                [
                    sys.executable,
                    str(SKILL_SHIM),
                    "attest",
                    "--project",
                    "sandbox",
                    "--human",
                    "Claude Code",
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertIn("Error: ASF Attribution Policy violation", bad.stderr)
            self.assertNotIn("Traceback", bad.stderr)


if __name__ == "__main__":
    unittest.main()
