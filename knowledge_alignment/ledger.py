"""Persistent append-only ledger for Knowledge Alignment events and Knowledge Debt."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .models import AlignmentEvent, KnowledgeDebtItem, new_short_id, utc_now_iso


def derive_debt_path(ledger_path: Path) -> Path:
    """Derive the matching debt JSONL path for a given ledger JSONL path."""
    if ledger_path.name == "ledger.jsonl":
        return ledger_path.parent / "debt.jsonl"
    if ledger_path.stem.endswith("-ledger"):
        return ledger_path.with_name(f"{ledger_path.stem[:-7]}-debt.jsonl")
    return ledger_path.with_name(f"{ledger_path.stem}-debt.jsonl")


class AlignmentLedger:
    """Manages alignment session records, Knowledge Debt, and Markdown exports."""

    def __init__(self, ledger_path: Path, debt_path: Optional[Path] = None) -> None:
        self.ledger_path = Path(ledger_path)
        self.debt_path = Path(debt_path) if debt_path else derive_debt_path(self.ledger_path)

    def ensure_dirs(self) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.debt_path.parent.mkdir(parents=True, exist_ok=True)

    def load_events(self, project: Optional[str] = None) -> List[AlignmentEvent]:
        if not self.ledger_path.exists():
            return []
        events: List[AlignmentEvent] = []
        for raw_line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            data = json.loads(line)
            evt = AlignmentEvent.from_dict(data)
            if project and evt.project != project:
                continue
            events.append(evt)
        return events

    def _read_debt_file(self, project: Optional[str] = None) -> List[KnowledgeDebtItem]:
        debts: List[KnowledgeDebtItem] = []
        for raw_line in self.debt_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            item = KnowledgeDebtItem.from_dict(json.loads(line))
            if project and item.project != project:
                continue
            debts.append(item)
        return debts

    def load_debts(self, project: Optional[str] = None) -> List[KnowledgeDebtItem]:
        if self.debt_path.exists():
            return self._read_debt_file(project=project)

        # Fallback: reconstruct debt items from deferred/paydown events in ledger.jsonl
        reconstructed: Dict[str, KnowledgeDebtItem] = {}
        for evt in self.load_events(project=project):
            if evt.status == "deferred":
                debt_id = f"debt-{evt.id}"
                reconstructed[debt_id] = KnowledgeDebtItem(
                    id=debt_id,
                    created_at=evt.timestamp,
                    project=evt.project,
                    concept=evt.concept,
                    domain=evt.domain,
                    reason=evt.notes or "Explicitly deferred under deadline",
                    files=list(evt.files),
                    status="open",
                    linked_event_id=evt.id,
                    ai_tool=evt.ai_tool,
                )
            elif evt.resolved_debt_id and evt.resolved_debt_id in reconstructed:
                item = reconstructed[evt.resolved_debt_id]
                item.status = "resolved"
                item.resolved_at = evt.timestamp
        return list(reconstructed.values())

    def list_open_debts(self, project: Optional[str] = None) -> List[KnowledgeDebtItem]:
        return [d for d in self.load_debts(project=project) if d.status == "open"]

    def _write_debts(self, debts: List[KnowledgeDebtItem]) -> None:
        self.ensure_dirs()
        lines = [json.dumps(d.to_dict(), ensure_ascii=True) for d in debts]
        self.debt_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    def record_event(self, event: AlignmentEvent) -> AlignmentEvent:
        event.validate()
        self.ensure_dirs()
        with self.ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event.to_dict(), ensure_ascii=True) + "\n")
        if event.resolved_debt_id:
            self.paydown_debt(event.resolved_debt_id, resolved_at=event.timestamp)
        return event

    def record_deferral(
        self,
        *,
        project: str,
        concept: str,
        domain: str,
        reason: str,
        files: Optional[List[str]] = None,
        ai_tool: str = "AI Coding Harness",
        timestamp: Optional[str] = None,
        language: str = "",
    ) -> Tuple[AlignmentEvent, KnowledgeDebtItem]:
        ts = timestamp or utc_now_iso()
        event = AlignmentEvent(
            id=new_short_id("ka-evt"),
            timestamp=ts,
            project=project,
            concept=concept,
            domain=domain.lower(),
            tier=2,
            status="deferred",
            feynman_score=0.0,
            rounds=0,
            first_pass=False,
            anti_buzzword_pass=False,
            remedial_count=0,
            duration_sec=0,
            complexity_weight=3,
            files=list(files or []),
            ai_tool=ai_tool,
            notes=reason,
            language=language,
        )
        self.ensure_dirs()
        with self.ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event.to_dict(), ensure_ascii=True) + "\n")

        debt = KnowledgeDebtItem(
            id=new_short_id("ka-debt"),
            created_at=ts,
            project=project,
            concept=concept,
            domain=domain.lower(),
            reason=reason,
            files=list(files or []),
            status="open",
            linked_event_id=event.id,
            ai_tool=ai_tool,
        )
        all_debts = self._read_debt_file() if self.debt_path.exists() else []
        all_debts.append(debt)
        self._write_debts(all_debts)
        return event, debt

    def paydown_debt(
        self, debt_id: str, resolved_at: Optional[str] = None
    ) -> Optional[KnowledgeDebtItem]:
        all_debts = self.load_debts()
        updated: Optional[KnowledgeDebtItem] = None
        for item in all_debts:
            if item.id == debt_id:
                item.status = "resolved"
                item.resolved_at = resolved_at or utc_now_iso()
                updated = item
                break
        if updated is not None:
            self._write_debts(all_debts)
        return updated

    def get_mastered_concepts(
        self, min_score: float = 4.0, project: Optional[str] = None
    ) -> Dict[str, AlignmentEvent]:
        mastered: Dict[str, AlignmentEvent] = {}
        for evt in self.load_events(project=project):
            if evt.status == "aligned" and evt.feynman_score >= min_score:
                key = evt.concept.strip().lower()
                prior = mastered.get(key)
                if prior is None or evt.feynman_score >= prior.feynman_score:
                    mastered[key] = evt
        return mastered

    def export_markdown(self, output_dir: Optional[Path] = None) -> Tuple[Path, Path]:
        target_dir = Path(output_dir) if output_dir else self.ledger_path.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        events = self.load_events()
        debts = self.load_debts()

        ledger_md = target_dir / "ledger.md"
        lines = [
            "# Knowledge Alignment Ledger",
            "",
            "| Timestamp | Project | Concept | Domain | Status | Feynman | Rounds | First Pass | AI Tool |",
            "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
        ]
        for e in reversed(events):
            fp = "yes" if e.first_pass else "no"
            score_str = f"{e.feynman_score:.1f}/5" if e.status == "aligned" else "deferred"
            lines.append(
                f"| {e.timestamp} | {e.project} | {e.concept} | {e.domain} | {e.status} | {score_str} | {e.rounds} | {fp} | {e.ai_tool} |"
            )
        ledger_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

        debt_md = target_dir / "debt.md"
        open_debts = [d for d in debts if d.status == "open"]
        resolved_debts = [d for d in debts if d.status == "resolved"]
        d_lines = [
            "# Knowledge Debt Ledger",
            "",
            f"- **Open Debt**: {len(open_debts)}",
            f"- **Resolved Debt**: {len(resolved_debts)}",
            "",
            "## Open Knowledge Debt (Requires Follow-Up Alignment)",
            "",
        ]
        if not open_debts:
            d_lines.append("None — all AI-assisted changes have passed human comprehension checks.")
        else:
            for d in open_debts:
                files_str = ", ".join(d.files) if d.files else "N/A"
                d_lines.append(
                    f"- **`{d.id}`** — **{d.concept}** (`{d.domain}`, project `{d.project}`)  \n"
                    f"  Created: `{d.created_at}` | Files: `{files_str}`  \n"
                    f"  Reason: {d.reason}"
                )
        d_lines.extend(["", "## Resolved Knowledge Debt", ""])
        if not resolved_debts:
            d_lines.append("_No resolved debt items recorded yet._")
        else:
            for d in resolved_debts:
                d_lines.append(
                    f"- ~~`{d.id}`~~ **{d.concept}** (`{d.domain}`) — resolved `{d.resolved_at}`"
                )
        debt_md.write_text("\n".join(d_lines) + "\n", encoding="utf-8")
        return ledger_md, debt_md
