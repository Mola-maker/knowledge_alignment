#!/usr/bin/env python3
"""Optional Stop Hook hard-gate for Knowledge Alignment.

Blocks an AI coding harness from finishing a turn when substantive repository
changes exist in git without a corresponding recent `aligned` or `deferred`
record in the Knowledge Alignment ledger.

Exit codes (compatible with Claude Code / Antigravity Stop hooks):
  0 -> Allow agent to finish cleanly.
  2 -> Block completion and instruct the agent on stderr to run knowledge-alignment.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


EXEMPT_EXTENSIONS = {
    ".md",
    ".txt",
    ".rst",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".lock",
}
EXEMPT_PREFIXES = (".knowledge-alignment/", "docs/")


def _parse_iso_ts(value: str) -> Optional[datetime]:
    if not value:
        return None
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def resolve_ledger_path(explicit: Optional[str], cwd: Path) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_home = os.environ.get("KA_HOME")
    if env_home:
        return Path(env_home).expanduser().resolve() / "ledger.jsonl"
    project_ledger = cwd / ".knowledge-alignment" / "ledger.jsonl"
    if project_ledger.exists():
        return project_ledger.resolve()
    return (Path.home() / ".knowledge-alignment" / "ledger.jsonl").resolve()


def list_dirty_files(cwd: Path) -> List[str]:
    """Return modified/untracked relative paths via git status --porcelain."""
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except OSError:
        return []
    if proc.returncode != 0:
        return []
    files: List[str] = []
    for line in proc.stdout.splitlines():
        if len(line) < 4:
            continue
        path_part = line[3:].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip()
        if path_part:
            files.append(path_part.strip('"'))
    return files


def filter_substantive_files(files: Iterable[str], strict: bool = False) -> List[str]:
    if strict:
        return [f for f in files if not f.startswith(".knowledge-alignment/")]
    substantive: List[str] = []
    for rel in files:
        norm = rel.replace("\\", "/")
        if any(norm.startswith(prefix) for prefix in EXEMPT_PREFIXES):
            continue
        suffix = Path(norm).suffix.lower()
        if suffix in EXEMPT_EXTENSIONS:
            continue
        substantive.append(norm)
    return substantive


def has_recent_alignment(
    ledger_path: Path,
    max_age_minutes: int,
    project: Optional[str] = None,
    now: Optional[datetime] = None,
) -> Tuple[bool, Optional[dict]]:
    if not ledger_path.exists():
        return False, None
    current = now or datetime.now(timezone.utc)
    cutoff = current - timedelta(minutes=max_age_minutes)
    latest_match: Optional[dict] = None
    for raw_line in ledger_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("status") not in {"aligned", "deferred"}:
            continue
        if project and record.get("project") not in {project, None, ""}:
            continue
        ts = _parse_iso_ts(str(record.get("timestamp", "")))
        if ts is not None and ts >= cutoff:
            latest_match = record
    return (latest_match is not None), latest_match


def evaluate_gate(
    cwd: Path,
    ledger_path: Path,
    max_age_minutes: int = 180,
    strict: bool = False,
    always_require: bool = False,
    project: Optional[str] = None,
    now: Optional[datetime] = None,
) -> Tuple[int, str]:
    dirty = list_dirty_files(cwd)
    substantive = filter_substantive_files(dirty, strict=strict)
    if not substantive and not always_require:
        return 0, "No substantive uncommitted code changes detected; Knowledge Alignment gate passed."

    ok, match = has_recent_alignment(
        ledger_path=ledger_path,
        max_age_minutes=max_age_minutes,
        project=project,
        now=now,
    )
    if ok and match is not None:
        return (
            0,
            f"Knowledge Alignment verified ({match.get('status')}: {match.get('concept')}).",
        )

    sample_files = ", ".join(substantive[:5]) if substantive else "<workspace>"
    message = (
        "KNOWLEDGE ALIGNMENT GATE BLOCKED COMPLETION: "
        f"Substantive changes detected ({sample_files}), but no recent alignment or "
        f"explicit deferral was logged in {ledger_path} within the last {max_age_minutes}m. "
        "Execute the `knowledge-alignment` skill now: explain complex logic in high-school-clear "
        "language, run one-question-at-a-time Reverse-Grill with the developer (or accept an explicit "
        "`skip`/`defer`), then record `ka log` or `ka defer` before finishing."
    )
    return 2, message


def _read_stdin_payload() -> dict:
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        raw = sys.stdin.read().strip()
        if not raw:
            return {}
        return json.loads(raw)
    except Exception:
        return {}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stop-hook gate enforcing Knowledge Alignment before agent completion."
    )
    parser.add_argument("--cwd", help="Workspace root directory (defaults to hook payload cwd or CWD).")
    parser.add_argument("--ledger", help="Explicit path to ledger.jsonl.")
    parser.add_argument("--project", help="Optional project name filter in ledger.")
    parser.add_argument(
        "--max-age-minutes",
        type=int,
        default=180,
        help="Window (minutes) within which an aligned/deferred event counts as active.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat documentation/markdown edits as substantive too.",
    )
    parser.add_argument(
        "--always-require",
        action="store_true",
        help="Require a recent alignment record even when git working tree is clean.",
    )
    args = parser.parse_args(argv)

    payload = _read_stdin_payload()
    cwd_str = args.cwd or payload.get("cwd") or os.getcwd()
    cwd = Path(cwd_str).expanduser().resolve()
    ledger_path = resolve_ledger_path(args.ledger, cwd)

    code, msg = evaluate_gate(
        cwd=cwd,
        ledger_path=ledger_path,
        max_age_minutes=args.max_age_minutes,
        strict=args.strict,
        always_require=args.always_require,
        project=args.project,
    )
    if code != 0:
        sys.stderr.write(msg + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
