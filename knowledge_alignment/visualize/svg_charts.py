"""GitHub-safe animated SVG charts using pure CSS keyframes (no <script>)."""

from __future__ import annotations

from html import escape
import math
from typing import List, Sequence, Tuple

from ..analytics import AnalyticsReport


def _catmull_rom_svg_path(
    points: Sequence[Tuple[float, float]],
    y_bounds: Tuple[float, float] | None = None,
) -> str:
    """Convert (x, y) coordinates into a smooth cubic Bezier SVG path string."""
    if not points:
        return ""
    if len(points) == 1:
        x, y = points[0]
        return f"M {x:.2f} {y:.2f}"
    if len(points) == 2:
        (x0, y0), (x1, y1) = points
        return f"M {x0:.2f} {y0:.2f} L {x1:.2f} {y1:.2f}"

    path_parts = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    n = len(points)
    for i in range(n - 1):
        p0 = points[i - 1] if i > 0 else points[0]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[i + 2] if i + 2 < n else points[-1]

        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0

        # Keep monotone segments flat and clamp handles inside plot viewport
        min_y = min(p1[1], p2[1])
        max_y = max(p1[1], p2[1])
        if y_bounds is not None:
            low_y, high_y = y_bounds
            min_y = max(low_y, min_y - 8.0)
            max_y = min(high_y, max_y + 8.0)
        if abs(p1[1] - p2[1]) < 1e-6:
            c1y = p1[1]
            c2y = p2[1]
        else:
            c1y = max(min_y, min(max_y, c1y))
            c2y = max(min_y, min(max_y, c2y))

        path_parts.append(
            f"C {c1x:.2f} {c1y:.2f}, {c2x:.2f} {c2y:.2f}, {p2[0]:.2f} {p2[1]:.2f}"
        )
    return " ".join(path_parts)


def _area_path(line_path: str, points: Sequence[Tuple[float, float]], baseline_y: float) -> str:
    if not points:
        return ""
    return f"{line_path} L {points[-1][0]:.2f} {baseline_y:.2f} L {points[0][0]:.2f} {baseline_y:.2f} Z"


def _fmt_delta(delta: float) -> str:
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.1f} pts"


def render_growth_curves_svg(
    report: AnalyticsReport,
    title: str = "Developer-AI Knowledge Alignment Growth Curves",
) -> str:
    """Render an animated 960x520 SVG showing Understanding, Efficiency, and ROI."""
    width, height = 960, 520
    pad_left, pad_right = 72, 42
    pad_top, pad_bottom = 148, 72
    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom
    baseline_y = pad_top + plot_h

    series = report.series
    n = len(series)

    def x_for(idx: int) -> float:
        if n <= 1:
            return pad_left + plot_w / 2.0
        return pad_left + (idx / (n - 1)) * plot_w

    def y_for(val: float) -> float:
        clamped = max(0.0, min(100.0, float(val)))
        return pad_top + plot_h * (1.0 - clamped / 100.0)

    u_pts = [(x_for(i), y_for(pt.understanding_index)) for i, pt in enumerate(series)]
    e_pts = [(x_for(i), y_for(pt.efficiency_index)) for i, pt in enumerate(series)]
    r_pts = [(x_for(i), y_for(pt.roi_index)) for i, pt in enumerate(series)]

    u_path = _catmull_rom_svg_path(u_pts, y_bounds=(pad_top, baseline_y))
    e_path = _catmull_rom_svg_path(e_pts, y_bounds=(pad_top, baseline_y))
    r_path = _catmull_rom_svg_path(r_pts, y_bounds=(pad_top, baseline_y))
    u_area = _area_path(u_path, u_pts, baseline_y)

    # Horizontal gridlines at 0, 25, 50, 75, 100
    grid_lines: List[str] = []
    for tick in (0, 25, 50, 75, 100):
        gy = y_for(tick)
        stroke = "#334155" if tick > 0 else "#475569"
        dash = ' stroke-dasharray="4 5"' if tick > 0 else ""
        grid_lines.append(
            f'<line x1="{pad_left}" y1="{gy:.1f}" x2="{pad_left + plot_w}" y2="{gy:.1f}" '
            f'stroke="{stroke}" stroke-width="1"{dash}/>'
        )
        grid_lines.append(
            f'<text x="{pad_left - 12}" y="{gy + 4:.1f}" text-anchor="end" '
            f'fill="#94a3b8" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{tick}</text>'
        )

    # X-axis labels + debt markers
    x_labels: List[str] = []
    step = 1 if n <= 10 else max(1, n // 8)
    for i, pt in enumerate(series):
        px = x_for(i)
        if i % step == 0 or i == n - 1:
            x_labels.append(
                f'<text x="{px:.1f}" y="{baseline_y + 22}" text-anchor="middle" '
                f'fill="#94a3b8" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">S{pt.index}</text>'
            )
        if pt.status == "deferred":
            x_labels.append(
                f'<line x1="{px:.1f}" y1="{pad_top}" x2="{px:.1f}" y2="{baseline_y}" '
                f'stroke="#f43f5e" stroke-width="1" stroke-dasharray="3 4" opacity="0.55"/>'
            )
            x_labels.append(
                f'<text x="{px:.1f}" y="{pad_top - 6}" text-anchor="middle" fill="#fda4af" '
                f'font-size="10" font-weight="600" font-family="system-ui, sans-serif">Debt</text>'
            )

    # Animated points along curves
    dots_svg: List[str] = []
    for i, pt in enumerate(series):
        delay = round(0.35 + i * 0.08, 2)
        ux, uy = u_pts[i]
        ex, ey = e_pts[i]
        rx, ry = r_pts[i]
        dots_svg.append(
            f'<circle class="ka-dot" style="animation-delay:{delay}s" cx="{ux:.1f}" cy="{uy:.1f}" r="4.2" '
            f'fill="#38bdf8" stroke="#0f172a" stroke-width="1.6">'
            f'<title>S{pt.index} {escape(pt.concept)}: Understanding {pt.understanding_index:.1f}</title></circle>'
        )
        dots_svg.append(
            f'<circle class="ka-dot" style="animation-delay:{delay}s" cx="{ex:.1f}" cy="{ey:.1f}" r="3.6" '
            f'fill="#34d399" stroke="#0f172a" stroke-width="1.4">'
            f'<title>S{pt.index} {escape(pt.concept)}: Efficiency {pt.efficiency_index:.1f}</title></circle>'
        )
        dots_svg.append(
            f'<circle class="ka-dot" style="animation-delay:{delay}s" cx="{rx:.1f}" cy="{ry:.1f}" r="3.6" '
            f'fill="#f59e0b" stroke="#0f172a" stroke-width="1.4">'
            f'<title>S{pt.index} {escape(pt.concept)}: ROI {pt.roi_index:.1f}</title></circle>'
        )

    # End-of-curve value pills
    end_pills: List[str] = []
    if series:
        for label, pts, color, val in [
            ("U", u_pts, "#38bdf8", report.understanding_index),
            ("E", e_pts, "#34d399", report.efficiency_index),
            ("R", r_pts, "#f59e0b", report.roi_index),
        ]:
            lx, ly = pts[-1]
            end_pills.append(
                f'<circle class="ka-pulse" cx="{lx:.1f}" cy="{ly:.1f}" r="7" fill="{color}" opacity="0.25"/>'
            )
            end_pills.append(
                f'<text x="{lx + 8:.1f}" y="{ly + 4:.1f}" fill="{color}" font-size="11" '
                f'font-weight="700" font-family="ui-monospace, monospace">{val:.0f}</text>'
            )

    kpi_cards = [
        (48, "UNDERSTANDING", f"{report.understanding_index:.1f}", _fmt_delta(report.understanding_delta), "#38bdf8"),
        (274, "EFFICIENCY", f"{report.efficiency_index:.1f}", _fmt_delta(report.efficiency_delta), "#34d399"),
        (500, "ALIGNMENT ROI", f"{report.roi_index:.1f}", _fmt_delta(report.roi_delta), "#f59e0b"),
        (726, "BLACK-BOX ELIMINATED", f"{report.comprehension_coverage:.0f}%", f"{report.open_debt_count} open debt", "#a78bfa"),
    ]
    cards_svg: List[str] = []
    for cx, k_label, k_val, k_sub, k_col in kpi_cards:
        cards_svg.append(
            f'<g transform="translate({cx}, 64)">'
            f'<rect width="194" height="58" rx="10" fill="#1e293b" stroke="#334155" stroke-width="1"/>'
            f'<rect width="4" height="58" rx="2" fill="{k_col}"/>'
            f'<text x="14" y="20" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.8">{escape(k_label)}</text>'
            f'<text x="14" y="45" fill="#f8fafc" font-size="22" font-weight="800">{escape(k_val)}</text>'
            f'<text x="180" y="44" text-anchor="end" fill="{k_col}" font-size="11" font-weight="600">{escape(k_sub)}</text>'
            f'</g>'
        )

    empty_notice = ""
    if not series:
        empty_notice = (
            f'<text x="{width / 2}" y="{pad_top + plot_h / 2}" text-anchor="middle" '
            f'fill="#94a3b8" font-size="15">No sessions recorded yet</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="kaBgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <linearGradient id="kaAreaBlue" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.0"/>
    </linearGradient>
  </defs>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .ka-line {{
      stroke-dasharray: 2200;
      stroke-dashoffset: 2200;
      animation: kaDraw 2.1s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .ka-line-eff {{ animation-delay: 0.2s; }}
    .ka-line-roi {{ animation-delay: 0.4s; }}
    .ka-area {{ opacity: 0; animation: kaFade 1.2s ease-out 0.7s forwards; }}
    .ka-dot {{ opacity: 0; animation: kaFade 0.45s ease-out forwards; }}
    .ka-pulse {{ animation: kaPulse 2.4s ease-in-out infinite; }}
    @keyframes kaDraw {{ to {{ stroke-dashoffset: 0; }} }}
    @keyframes kaFade {{ to {{ opacity: 1; }} }}
    @keyframes kaPulse {{
      0%, 100% {{ transform: scale(1); opacity: 0.25; }}
      50% {{ transform: scale(1.25); opacity: 0.55; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .ka-line {{ stroke-dashoffset: 0; animation: none; }}
      .ka-area, .ka-dot {{ opacity: 1; animation: none; }}
      .ka-pulse {{ animation: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="16" fill="url(#kaBgGrad)" stroke="#1e293b" stroke-width="1.5"/>

  <text x="48" y="34" fill="#f8fafc" font-size="18" font-weight="700">{escape(title)}</text>
  <text x="48" y="52" fill="#94a3b8" font-size="12">Apache-Inspired Comprehension Over Output  •  {report.total_sessions} Sessions ({report.aligned_sessions} Aligned, {report.resolved_debt_count} Debt Paid Down)</text>

  {"".join(cards_svg)}

  {"".join(grid_lines)}
  {"".join(x_labels)}

  {f'<path class="ka-area" d="{u_area}" fill="url(#kaAreaBlue)"/>' if u_area else ""}
  {f'<path class="ka-line ka-line-roi" d="{r_path}" fill="none" stroke="#f59e0b" stroke-width="2.8" stroke-linecap="round"/>' if r_path else ""}
  {f'<path class="ka-line ka-line-eff" d="{e_path}" fill="none" stroke="#34d399" stroke-width="2.8" stroke-linecap="round"/>' if e_path else ""}
  {f'<path class="ka-line" d="{u_path}" fill="none" stroke="#38bdf8" stroke-width="3.2" stroke-linecap="round"/>' if u_path else ""}

  {"".join(dots_svg)}
  {"".join(end_pills)}
  {empty_notice}

  <g transform="translate(48, {height - 24})">
    <circle cx="6" cy="-4" r="5" fill="#38bdf8"/>
    <text x="16" y="0" fill="#cbd5e1" font-size="12" font-weight="600">Understanding Index</text>
    <circle cx="170" cy="-4" r="5" fill="#34d399"/>
    <text x="180" y="0" fill="#cbd5e1" font-size="12" font-weight="600">Alignment Efficiency</text>
    <circle cx="336" cy="-4" r="5" fill="#f59e0b"/>
    <text x="346" y="0" fill="#cbd5e1" font-size="12" font-weight="600">Alignment ROI</text>
    <text x="{width - 96}" y="0" text-anchor="end" fill="#64748b" font-size="11">Generated by knowledge_alignment</text>
  </g>
</svg>
'''


def render_debt_and_mastery_svg(report: AnalyticsReport) -> str:
    """Render an animated 960x440 SVG with Knowledge Debt Burndown and Domain Mastery."""
    width, height = 960, 440

    # Left Panel: Knowledge Debt Burndown & Coverage Ring
    lp_x, lp_y, lp_w, lp_h = 36, 74, 430, 330
    plot_x, plot_y, plot_w, plot_h = lp_x + 48, lp_y + 52, lp_w - 76, 150
    series = report.series
    n = len(series)

    max_debt = max([1] + [pt.open_debt_count + pt.resolved_debt_count for pt in series])

    def dx(i: int) -> float:
        if n <= 1:
            return plot_x + plot_w / 2.0
        return plot_x + (i / (n - 1)) * plot_w

    def dy(count: int) -> float:
        return plot_y + plot_h * (1.0 - (count / max_debt))

    open_pts = [(dx(i), dy(pt.open_debt_count)) for i, pt in enumerate(series)]
    res_pts = [(dx(i), dy(pt.resolved_debt_count)) for i, pt in enumerate(series)]
    open_path = _catmull_rom_svg_path(open_pts, y_bounds=(plot_y, plot_y + plot_h))
    res_path = _catmull_rom_svg_path(res_pts, y_bounds=(plot_y, plot_y + plot_h))
    open_area = _area_path(open_path, open_pts, plot_y + plot_h)

    # Coverage ring gauge
    ring_r = 34.0
    circ = 2.0 * math.pi * ring_r
    cov_frac = max(0.0, min(1.0, report.comprehension_coverage / 100.0))
    cov_offset = circ * (1.0 - cov_frac)

    # Right Panel: Domain Mastery Animated Bars
    rp_x, rp_y, rp_w, rp_h = 494, 74, 430, 330
    domains = report.domains[:6]
    bars_svg: List[str] = []
    palette = ["#38bdf8", "#34d399", "#a78bfa", "#f59e0b", "#fb7185", "#22d3ee"]
    for idx, dom in enumerate(domains):
        by = rp_y + 58 + idx * 42
        bar_max_w = 225.0
        bar_w = max(4.0, (dom.mastery_score / 100.0) * bar_max_w)
        col = palette[idx % len(palette)]
        delay = round(0.15 + idx * 0.1, 2)
        bars_svg.append(
            f'<text x="{rp_x + 22}" y="{by + 15}" fill="#e2e8f0" font-size="12" font-weight="600">{escape(dom.domain.title())}</text>'
            f'<rect x="{rp_x + 128}" y="{by + 3}" width="{bar_max_w}" height="16" rx="8" fill="#0f172a" stroke="#334155" stroke-width="1"/>'
            f'<rect class="ka-bar" style="animation-delay:{delay}s" x="{rp_x + 128}" y="{by + 3}" width="{bar_w:.1f}" height="16" rx="8" fill="{col}"/>'
            f'<text x="{rp_x + 365}" y="{by + 15}" fill="{col}" font-size="12" font-weight="700">{dom.mastery_score:.0f}%</text>'
            f'<text x="{rp_x + 412}" y="{by + 15}" text-anchor="end" fill="#94a3b8" font-size="10">n={dom.session_count}</text>'
        )

    if not domains:
        bars_svg.append(
            f'<text x="{rp_x + rp_w / 2}" y="{rp_y + 160}" text-anchor="middle" fill="#94a3b8" font-size="13">No domain sessions logged yet</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Knowledge Debt Burndown and Domain Mastery">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .ka-line {{
      stroke-dasharray: 1600;
      stroke-dashoffset: 1600;
      animation: kaDraw 1.8s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .ka-bar {{
      transform-box: fill-box;
      transform-origin: left center;
      transform: scaleX(0);
      animation: kaBarGrow 0.9s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .ka-ring {{
      stroke-dasharray: {circ:.2f};
      stroke-dashoffset: {circ:.2f};
      animation: kaRing 1.4s ease-out 0.3s forwards;
    }}
    @keyframes kaDraw {{ to {{ stroke-dashoffset: 0; }} }}
    @keyframes kaBarGrow {{ to {{ transform: scaleX(1); }} }}
    @keyframes kaRing {{ to {{ stroke-dashoffset: {cov_offset:.2f}; }} }}
    @media (prefers-reduced-motion: reduce) {{
      .ka-line {{ stroke-dashoffset: 0; animation: none; }}
      .ka-bar {{ transform: scaleX(1); animation: none; }}
      .ka-ring {{ stroke-dashoffset: {cov_offset:.2f}; animation: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="16" fill="#0b1120" stroke="#1e293b" stroke-width="1.5"/>
  <text x="36" y="34" fill="#f8fafc" font-size="18" font-weight="700">Knowledge Debt Burndown &amp; Domain Mastery</text>
  <text x="36" y="53" fill="#94a3b8" font-size="12">Black-box AI debt vs. verified human comprehension across engineering domains</text>

  <!-- Left Card -->
  <rect x="{lp_x}" y="{lp_y}" width="{lp_w}" height="{lp_h}" rx="12" fill="#1e293b" stroke="#334155"/>
  <text x="{lp_x + 20}" y="{lp_y + 28}" fill="#f8fafc" font-size="14" font-weight="700">Knowledge Debt Trajectory</text>
  <line x1="{plot_x}" y1="{plot_y + plot_h}" x2="{plot_x + plot_w}" y2="{plot_y + plot_h}" stroke="#475569"/>
  <line x1="{plot_x}" y1="{plot_y}" x2="{plot_x + plot_w}" y2="{plot_y}" stroke="#334155" stroke-dasharray="4 4"/>
  <text x="{plot_x - 10}" y="{plot_y + 4}" text-anchor="end" fill="#94a3b8" font-size="10">{max_debt}</text>
  <text x="{plot_x - 10}" y="{plot_y + plot_h + 4}" text-anchor="end" fill="#94a3b8" font-size="10">0</text>
  {f'<path d="{open_area}" fill="#f43f5e" opacity="0.16"/>' if open_area else ""}
  {f'<path class="ka-line" d="{open_path}" fill="none" stroke="#fb7185" stroke-width="2.6" stroke-linecap="round"/>' if open_path else ""}
  {f'<path class="ka-line" d="{res_path}" fill="none" stroke="#34d399" stroke-width="2.6" stroke-linecap="round"/>' if res_path else ""}

  <circle cx="{lp_x + 26}" cy="{lp_y + 225}" r="4.5" fill="#fb7185"/>
  <text x="{lp_x + 36}" y="{lp_y + 229}" fill="#cbd5e1" font-size="11">Open Debt ({report.open_debt_count})</text>
  <circle cx="{lp_x + 150}" cy="{lp_y + 225}" r="4.5" fill="#34d399"/>
  <text x="{lp_x + 160}" y="{lp_y + 229}" fill="#cbd5e1" font-size="11">Paid Down ({report.resolved_debt_count})</text>

  <!-- Coverage Ring Gauge -->
  <g transform="translate({lp_x + 68}, {lp_y + 282})">
    <circle cx="0" cy="0" r="{ring_r}" fill="none" stroke="#0f172a" stroke-width="8"/>
    <circle class="ka-ring" cx="0" cy="0" r="{ring_r}" fill="none" stroke="#a78bfa" stroke-width="8" stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="5" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="800">{report.comprehension_coverage:.0f}%</text>
  </g>
  <text x="{lp_x + 120}" y="{lp_y + 276}" fill="#f8fafc" font-size="13" font-weight="700">Apache Stewardship Coverage</text>
  <text x="{lp_x + 120}" y="{lp_y + 296}" fill="#94a3b8" font-size="11">{report.aligned_sessions} aligned / {report.aligned_sessions + report.open_debt_count} active items verified</text>

  <!-- Right Card -->
  <rect x="{rp_x}" y="{rp_y}" width="{rp_w}" height="{rp_h}" rx="12" fill="#1e293b" stroke="#334155"/>
  <text x="{rp_x + 22}" y="{rp_y + 28}" fill="#f8fafc" font-size="14" font-weight="700">Domain Mastery &amp; Sample Maturity</text>
  {"".join(bars_svg)}
</svg>
'''
