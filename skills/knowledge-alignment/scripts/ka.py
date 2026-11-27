#!/usr/bin/env python3
"""Standalone CLI shim for the Knowledge Alignment Open Agent Skill."""

from __future__ import annotations

import sys
from pathlib import Path

# Resolve repository root (skills/knowledge-alignment/scripts/ka.py -> repo root)
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from knowledge_alignment.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
