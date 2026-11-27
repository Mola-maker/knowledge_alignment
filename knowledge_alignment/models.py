"""Core data models for Knowledge Alignment events, debt, and RAG memory."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp with seconds precision."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_short_id(prefix: str) -> str:
    """Generate a compact readable identifier such as ka-evt-a1b2c3d4."""
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


@dataclass
class AlignmentEvent:
    """Represents one completed or deferred Knowledge Alignment session."""

    id: str
    timestamp: str
    project: str
    concept: str
    domain: str
    tier: int
    status: str  # "aligned" | "deferred"
    feynman_score: float
    rounds: int
    first_pass: bool
    anti_buzzword_pass: bool
    remedial_count: int
    duration_sec: int
    complexity_weight: int = 3
    reused_concepts: List[str] = field(default_factory=list)
    files: List[str] = field(default_factory=list)
    intuition_summary: str = ""
    engineering_map: str = ""
    ai_tool: str = "AI Coding Harness"
    notes: str = ""
    resolved_debt_id: Optional[str] = None
    language: str = ""

    def validate(self) -> None:
        if self.status not in {"aligned", "deferred"}:
            raise ValueError(f"Invalid status '{self.status}'; expected 'aligned' or 'deferred'.")
        if self.tier not in {1, 2}:
            raise ValueError(f"Invalid tier '{self.tier}'; expected 1 or 2.")
        if not 0.0 <= float(self.feynman_score) <= 5.0:
            raise ValueError(f"feynman_score must be in [0, 5], got {self.feynman_score}.")
        if self.rounds < 0:
            raise ValueError(f"rounds must be >= 0, got {self.rounds}.")
        if self.remedial_count < 0:
            raise ValueError(f"remedial_count must be >= 0, got {self.remedial_count}.")
        if self.duration_sec < 0:
            raise ValueError(f"duration_sec must be >= 0, got {self.duration_sec}.")
        if not 1 <= int(self.complexity_weight) <= 5:
            raise ValueError(f"complexity_weight must be in [1, 5], got {self.complexity_weight}.")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "AlignmentEvent":
        return cls(
            id=str(raw.get("id") or new_short_id("ka-evt")),
            timestamp=str(raw.get("timestamp") or utc_now_iso()),
            project=str(raw.get("project") or "default"),
            concept=str(raw.get("concept") or "unnamed-concept"),
            domain=str(raw.get("domain") or "general").lower(),
            tier=int(raw.get("tier", 2)),
            status=str(raw.get("status") or "aligned"),
            feynman_score=float(raw.get("feynman_score", 0.0)),
            rounds=int(raw.get("rounds", 1)),
            first_pass=bool(raw.get("first_pass", True)),
            anti_buzzword_pass=bool(raw.get("anti_buzzword_pass", True)),
            remedial_count=int(raw.get("remedial_count", 0)),
            duration_sec=int(raw.get("duration_sec", 90)),
            complexity_weight=int(raw.get("complexity_weight", 3)),
            reused_concepts=list(raw.get("reused_concepts") or []),
            files=list(raw.get("files") or []),
            intuition_summary=str(raw.get("intuition_summary") or ""),
            engineering_map=str(raw.get("engineering_map") or ""),
            ai_tool=str(raw.get("ai_tool") or "AI Coding Harness"),
            notes=str(raw.get("notes") or ""),
            resolved_debt_id=raw.get("resolved_debt_id"),
            language=str(raw.get("language") or ""),
        )


@dataclass
class KnowledgeDebtItem:
    """Represents deferred comprehension debt logged via the escape hatch."""

    id: str
    created_at: str
    project: str
    concept: str
    domain: str
    reason: str
    files: List[str] = field(default_factory=list)
    status: str = "open"  # "open" | "resolved"
    resolved_at: Optional[str] = None
    linked_event_id: Optional[str] = None
    ai_tool: str = "AI Coding Harness"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "KnowledgeDebtItem":
        return cls(
            id=str(raw.get("id") or new_short_id("ka-debt")),
            created_at=str(raw.get("created_at") or utc_now_iso()),
            project=str(raw.get("project") or "default"),
            concept=str(raw.get("concept") or "unnamed-debt"),
            domain=str(raw.get("domain") or "general").lower(),
            reason=str(raw.get("reason") or "Deferred under deadline"),
            files=list(raw.get("files") or []),
            status=str(raw.get("status") or "open"),
            resolved_at=raw.get("resolved_at"),
            linked_event_id=raw.get("linked_event_id"),
            ai_tool=str(raw.get("ai_tool") or "AI Coding Harness"),
        )


@dataclass
class MemoryDocument:
    """Normalized concept record returned from any personal memory/RAG backend."""

    doc_id: str
    concept: str
    domain: str
    project: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    score: float = 0.0
