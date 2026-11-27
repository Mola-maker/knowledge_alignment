"""Quantifiable metrics engine for Understanding, Efficiency, and ROI."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from .models import AlignmentEvent, KnowledgeDebtItem


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


@dataclass
class SessionMetricPoint:
    """Computed cumulative/rolling analytics snapshot at session `index`."""

    index: int
    event_id: str
    timestamp: str
    project: str
    concept: str
    domain: str
    status: str
    feynman_score: float
    rounds: int
    duration_sec: int
    understanding_index: float
    efficiency_index: float
    roi_index: float
    comprehension_coverage: float
    open_debt_count: int
    resolved_debt_count: int
    reused_count: int


@dataclass
class DomainSummary:
    """Aggregated mastery breakdown for a technical domain."""

    domain: str
    session_count: int
    aligned_count: int
    avg_feynman_score: float
    first_pass_rate: float
    mastery_score: float


@dataclass
class AnalyticsReport:
    """Complete analytics summary ready for CLI, SVG, HTML, and GIF renderers."""

    total_sessions: int
    aligned_sessions: int
    deferred_sessions: int
    open_debt_count: int
    resolved_debt_count: int
    understanding_index: float
    efficiency_index: float
    roi_index: float
    comprehension_coverage: float
    avg_feynman_score: float
    avg_rounds: float
    first_pass_rate: float
    anti_buzzword_rate: float
    remedial_rate: float
    concept_transfer_rate: float
    total_reused_concepts: int
    understanding_delta: float
    efficiency_delta: float
    roi_delta: float
    series: List[SessionMetricPoint] = field(default_factory=list)
    domains: List[DomainSummary] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_sessions": self.total_sessions,
            "aligned_sessions": self.aligned_sessions,
            "deferred_sessions": self.deferred_sessions,
            "open_debt_count": self.open_debt_count,
            "resolved_debt_count": self.resolved_debt_count,
            "understanding_index": self.understanding_index,
            "efficiency_index": self.efficiency_index,
            "roi_index": self.roi_index,
            "comprehension_coverage": self.comprehension_coverage,
            "avg_feynman_score": self.avg_feynman_score,
            "avg_rounds": self.avg_rounds,
            "first_pass_rate": self.first_pass_rate,
            "anti_buzzword_rate": self.anti_buzzword_rate,
            "remedial_rate": self.remedial_rate,
            "concept_transfer_rate": self.concept_transfer_rate,
            "total_reused_concepts": self.total_reused_concepts,
            "understanding_delta": self.understanding_delta,
            "efficiency_delta": self.efficiency_delta,
            "roi_delta": self.roi_delta,
            "series": [asdict(pt) for pt in self.series],
            "domains": [asdict(d) for d in self.domains],
        }


def _compute_window_indices(
    events_so_far: Sequence[AlignmentEvent],
    resolved_event_ids: set[str],
    open_debt_count: int,
    resolved_debt_count: int,
    window: int = 6,
) -> Dict[str, float]:
    """Compute Understanding, Efficiency, and ROI indices up to current step.

    Understanding & Efficiency evaluate over a trailing window (default 6) of
    active events (excluding deferred events once their Knowledge Debt has been
    resolved), while ROI evaluates overall Black-Box Debt Eliminated, concept
    transfer/reuse across sessions, and debt burndown.
    """
    active_window_pool = [
        e
        for e in events_so_far
        if not (e.status == "deferred" and e.id in resolved_event_ids)
    ]
    recent = active_window_pool[-window:] if active_window_pool else list(events_so_far[-window:])
    recent_aligned = [e for e in recent if e.status == "aligned"]

    # 1. Understanding Index (0-100)
    if recent:
        avg_feynman = sum(e.feynman_score for e in recent) / len(recent)
        fp_rate = sum(1 for e in recent if e.first_pass) / len(recent)
        ab_rate = sum(1 for e in recent if e.anti_buzzword_pass) / len(recent)
        understanding = 100.0 * (
            0.55 * (avg_feynman / 5.0) + 0.25 * fp_rate + 0.20 * ab_rate
        )
    else:
        understanding = 0.0

    # 2. Alignment Efficiency (0-100)
    if recent_aligned:
        avg_rounds = sum(e.rounds for e in recent_aligned) / len(recent_aligned)
        total_rounds = max(1, sum(e.rounds for e in recent_aligned))
        total_remedial = sum(e.remedial_count for e in recent_aligned)
        remedial_rate = _clamp(total_remedial / total_rounds)
        avg_score_per_min = sum(
            e.feynman_score / max(e.duration_sec / 60.0, 0.5) for e in recent_aligned
        ) / len(recent_aligned)

        rounds_eff = _clamp((4.0 - avg_rounds) / 3.0)
        remedial_eff = 1.0 - remedial_rate
        pace_eff = _clamp(avg_score_per_min / 2.0)
        efficiency = 100.0 * (0.45 * rounds_eff + 0.35 * remedial_eff + 0.20 * pace_eff)
    else:
        efficiency = 0.0

    # 3. Alignment ROI (0-100)
    all_aligned = [e for e in events_so_far if e.status == "aligned"]
    aligned_n = len(all_aligned)
    coverage = aligned_n / (aligned_n + open_debt_count) if (aligned_n + open_debt_count) > 0 else 0.0
    transfer_rate = (
        _clamp(sum(1 for e in all_aligned if len(e.reused_concepts) > 0) / aligned_n)
        if aligned_n > 0
        else 0.0
    )
    total_debts = open_debt_count + resolved_debt_count
    debt_burndown = 1.0 if total_debts == 0 else (resolved_debt_count / total_debts)
    roi = 100.0 * (0.45 * coverage + 0.30 * transfer_rate + 0.25 * debt_burndown)

    return {
        "understanding": round(_clamp(understanding / 100.0) * 100.0, 1),
        "efficiency": round(_clamp(efficiency / 100.0) * 100.0, 1),
        "roi": round(_clamp(roi / 100.0) * 100.0, 1),
        "coverage": round(100.0 * coverage, 1),
    }


def compute_analytics(
    events: Sequence[AlignmentEvent],
    debts: Optional[Sequence[KnowledgeDebtItem]] = None,
    window: int = 6,
) -> AnalyticsReport:
    """Compute time-series learning curves, domain mastery, and headline KPIs."""
    sorted_events = sorted(events, key=lambda e: e.timestamp)
    debt_list = list(debts or [])

    if not sorted_events:
        open_n = sum(1 for d in debt_list if d.status == "open")
        res_n = sum(1 for d in debt_list if d.status == "resolved")
        return AnalyticsReport(
            total_sessions=0,
            aligned_sessions=0,
            deferred_sessions=0,
            open_debt_count=open_n,
            resolved_debt_count=res_n,
            understanding_index=0.0,
            efficiency_index=0.0,
            roi_index=0.0,
            comprehension_coverage=0.0,
            avg_feynman_score=0.0,
            avg_rounds=0.0,
            first_pass_rate=0.0,
            anti_buzzword_rate=0.0,
            remedial_rate=0.0,
            concept_transfer_rate=0.0,
            total_reused_concepts=0,
            understanding_delta=0.0,
            efficiency_delta=0.0,
            roi_delta=0.0,
            series=[],
            domains=[],
        )

    # Map linked deferred event ids to debt records for step-by-step burndown replay
    debt_by_linked_evt: Dict[str, KnowledgeDebtItem] = {
        d.linked_event_id: d for d in debt_list if d.linked_event_id
    }
    debt_by_id: Dict[str, KnowledgeDebtItem] = {d.id: d for d in debt_list}

    open_debt_ids: set[str] = set()
    resolved_debt_ids: set[str] = set()
    resolved_event_ids: set[str] = set()

    series: List[SessionMetricPoint] = []
    history: List[AlignmentEvent] = []
    cumulative_reused = 0

    for idx, evt in enumerate(sorted_events, start=1):
        history.append(evt)
        cumulative_reused += len(evt.reused_concepts)

        if evt.status == "deferred":
            linked = debt_by_linked_evt.get(evt.id)
            did = linked.id if linked else f"synthetic-{evt.id}"
            open_debt_ids.add(did)

        if evt.resolved_debt_id:
            if evt.resolved_debt_id in open_debt_ids:
                open_debt_ids.remove(evt.resolved_debt_id)
            resolved_debt_ids.add(evt.resolved_debt_id)
            debt_obj = debt_by_id.get(evt.resolved_debt_id)
            if debt_obj and debt_obj.linked_event_id:
                resolved_event_ids.add(debt_obj.linked_event_id)

        # Also honor explicit resolved_at timestamps if resolved outside an event's resolved_debt_id
        for d in debt_list:
            if (
                d.status == "resolved"
                and d.resolved_at
                and d.resolved_at <= evt.timestamp
                and d.id in open_debt_ids
            ):
                open_debt_ids.remove(d.id)
                resolved_debt_ids.add(d.id)
                if d.linked_event_id:
                    resolved_event_ids.add(d.linked_event_id)

        metrics = _compute_window_indices(
            events_so_far=history,
            resolved_event_ids=resolved_event_ids,
            open_debt_count=len(open_debt_ids),
            resolved_debt_count=len(resolved_debt_ids),
            window=window,
        )
        series.append(
            SessionMetricPoint(
                index=idx,
                event_id=evt.id,
                timestamp=evt.timestamp,
                project=evt.project,
                concept=evt.concept,
                domain=evt.domain,
                status=evt.status,
                feynman_score=round(evt.feynman_score, 1),
                rounds=evt.rounds,
                duration_sec=evt.duration_sec,
                understanding_index=metrics["understanding"],
                efficiency_index=metrics["efficiency"],
                roi_index=metrics["roi"],
                comprehension_coverage=metrics["coverage"],
                open_debt_count=len(open_debt_ids),
                resolved_debt_count=len(resolved_debt_ids),
                reused_count=cumulative_reused,
            )
        )

    # Reconcile final debt counts against canonical debt_list if provided
    if debt_list:
        final_open = sum(1 for d in debt_list if d.status == "open")
        final_resolved = sum(1 for d in debt_list if d.status == "resolved")
        for d in debt_list:
            if d.status == "resolved" and d.linked_event_id:
                resolved_event_ids.add(d.linked_event_id)
    else:
        final_open = len(open_debt_ids)
        final_resolved = len(resolved_debt_ids)

    final_metrics = _compute_window_indices(
        events_so_far=sorted_events,
        resolved_event_ids=resolved_event_ids,
        open_debt_count=final_open,
        resolved_debt_count=final_resolved,
        window=window,
    )

    aligned_events = [e for e in sorted_events if e.status == "aligned"]
    deferred_events = [e for e in sorted_events if e.status == "deferred"]

    avg_feynman = (
        round(sum(e.feynman_score for e in aligned_events) / len(aligned_events), 2)
        if aligned_events
        else 0.0
    )
    avg_rounds = (
        round(sum(e.rounds for e in aligned_events) / len(aligned_events), 2)
        if aligned_events
        else 0.0
    )
    fp_rate = (
        round(100.0 * sum(1 for e in aligned_events if e.first_pass) / len(aligned_events), 1)
        if aligned_events
        else 0.0
    )
    ab_rate = (
        round(100.0 * sum(1 for e in aligned_events if e.anti_buzzword_pass) / len(aligned_events), 1)
        if aligned_events
        else 0.0
    )
    total_rounds = max(1, sum(e.rounds for e in aligned_events))
    remedial_rate = (
        round(100.0 * min(1.0, sum(e.remedial_count for e in aligned_events) / total_rounds), 1)
        if aligned_events
        else 0.0
    )
    transfer_rate = (
        round(
            100.0 * sum(1 for e in aligned_events if len(e.reused_concepts) > 0) / len(aligned_events),
            1,
        )
        if aligned_events
        else 0.0
    )

    # Early vs. Final delta (baseline from first non-zero aligned session vs final)
    first_aligned_pt = next((p for p in series if p.status == "aligned"), series[0])
    u_delta = round(final_metrics["understanding"] - first_aligned_pt.understanding_index, 1)
    e_delta = round(final_metrics["efficiency"] - first_aligned_pt.efficiency_index, 1)
    r_delta = round(final_metrics["roi"] - first_aligned_pt.roi_index, 1)

    # Per-domain breakdown
    by_domain: Dict[str, List[AlignmentEvent]] = {}
    for evt in sorted_events:
        by_domain.setdefault(evt.domain, []).append(evt)

    domains: List[DomainSummary] = []
    for dom, dom_events in sorted(by_domain.items()):
        dom_aligned = [e for e in dom_events if e.status == "aligned"]
        n_dom = len(dom_aligned)
        if n_dom > 0:
            dom_feynman = sum(e.feynman_score for e in dom_aligned) / n_dom
            dom_fp = sum(1 for e in dom_aligned if e.first_pass) / n_dom
            maturity = min(1.0, 0.65 + 0.15 * n_dom)
            mastery = 100.0 * (0.70 * (dom_feynman / 5.0) + 0.30 * dom_fp) * maturity
        else:
            dom_feynman = 0.0
            dom_fp = 0.0
            mastery = 0.0
        domains.append(
            DomainSummary(
                domain=dom,
                session_count=len(dom_events),
                aligned_count=n_dom,
                avg_feynman_score=round(dom_feynman, 2),
                first_pass_rate=round(100.0 * dom_fp, 1),
                mastery_score=round(mastery, 1),
            )
        )
    domains.sort(key=lambda d: d.mastery_score, reverse=True)

    return AnalyticsReport(
        total_sessions=len(sorted_events),
        aligned_sessions=len(aligned_events),
        deferred_sessions=len(deferred_events),
        open_debt_count=final_open,
        resolved_debt_count=final_resolved,
        understanding_index=final_metrics["understanding"],
        efficiency_index=final_metrics["efficiency"],
        roi_index=final_metrics["roi"],
        comprehension_coverage=final_metrics["coverage"],
        avg_feynman_score=avg_feynman,
        avg_rounds=avg_rounds,
        first_pass_rate=fp_rate,
        anti_buzzword_rate=ab_rate,
        remedial_rate=remedial_rate,
        concept_transfer_rate=transfer_rate,
        total_reused_concepts=cumulative_reused,
        understanding_delta=u_delta,
        efficiency_delta=e_delta,
        roi_delta=r_delta,
        series=series,
        domains=domains,
    )
