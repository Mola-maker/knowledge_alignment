"""Zero-dependency terminal CLI sparkline and KPI trend report."""

from __future__ import annotations

from typing import List, Sequence

from ..analytics import AnalyticsReport


_SPARK_CHARS = "▁▂▃▄▅▆▇█"


def sparkline(values: Sequence[float], min_val: float = 0.0, max_val: float = 100.0) -> str:
    """Render a compact Unicode sparkline string over [min_val, max_val]."""
    if not values:
        return "(no data)"
    span = max(1e-9, max_val - min_val)
    chars: List[str] = []
    for v in values:
        norm = max(0.0, min(1.0, (float(v) - min_val) / span))
        idx = int(round(norm * (len(_SPARK_CHARS) - 1)))
        chars.append(_SPARK_CHARS[idx])
    return "".join(chars)


def _bar(score: float, width: int = 20) -> str:
    clamped = max(0.0, min(100.0, score))
    filled = int(round((clamped / 100.0) * width))
    return "█" * filled + "░" * (width - filled)


def _fmt_delta(delta: float) -> str:
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.1f}"


def render_terminal_report(report: AnalyticsReport) -> str:
    """Format an AnalyticsReport as a clean terminal summary with sparklines."""
    if report.total_sessions == 0:
        return (
            "Knowledge Alignment Report\n"
            "==========================\n"
            "No alignment sessions recorded yet.\n"
            "Run `ka log ...` after a session or `ka demo` to explore sample analytics."
        )

    u_series = [pt.understanding_index for pt in report.series]
    e_series = [pt.efficiency_index for pt in report.series]
    r_series = [pt.roi_index for pt in report.series]

    lines: List[str] = [
        "========================================================================",
        "  KNOWLEDGE ALIGNMENT REPORT  |  Apache Comprehension Over Output",
        "========================================================================",
        f"  Sessions : {report.total_sessions} total "
        f"({report.aligned_sessions} aligned, {report.deferred_sessions} deferred)",
        f"  Debt     : {report.open_debt_count} open  |  {report.resolved_debt_count} paid down  "
        f"|  Black-Box Eliminated: {report.comprehension_coverage:.1f}%",
        "------------------------------------------------------------------------",
        f"  Understanding Index : {report.understanding_index:5.1f}/100  ({_fmt_delta(report.understanding_delta):>6})  {sparkline(u_series)}",
        f"  Alignment Efficiency: {report.efficiency_index:5.1f}/100  ({_fmt_delta(report.efficiency_delta):>6})  {sparkline(e_series)}",
        f"  Alignment ROI       : {report.roi_index:5.1f}/100  ({_fmt_delta(report.roi_delta):>6})  {sparkline(r_series)}",
        "------------------------------------------------------------------------",
        f"  Avg Feynman Score   : {report.avg_feynman_score:.2f}/5.00  |  First-Pass: {report.first_pass_rate:.1f}%",
        f"  Anti-Buzzword Pass  : {report.anti_buzzword_rate:.1f}%      |  Avg Rounds: {report.avg_rounds:.2f}",
        f"  Remedial Rate       : {report.remedial_rate:.1f}%      |  Concept Reuse: {report.concept_transfer_rate:.1f}% ({report.total_reused_concepts} links)",
    ]

    if report.domains:
        lines.append("------------------------------------------------------------------------")
        lines.append("  Domain Mastery Breakdown:")
        for dom in report.domains:
            lines.append(
                f"    {dom.domain:<14} {_bar(dom.mastery_score, 18)} {dom.mastery_score:5.1f}/100 "
                f"(Feynman {dom.avg_feynman_score:.1f}/5, n={dom.session_count})"
            )

    lines.append("========================================================================")
    return "\n".join(lines)
