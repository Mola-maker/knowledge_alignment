"""GitHub-safe animated SVGs for multi-language stack comprehension & debt."""

from __future__ import annotations

from html import escape
import math
from typing import List, Sequence

from ..stacks import LanguageStackSummary


def _truncate(text: str, limit: int) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: max(1, limit - 3)] + "..."


def _emblem_svg(stack: LanguageStackSummary, x: float, y: float, size: int = 44) -> str:
    """Render an original geometric monogram emblem tile for a language stack."""
    grad_id = f"kaLangGrad_{escape(stack.slug)}"
    cx = size / 2.0
    cy = size / 2.0
    font_size = 13 if len(stack.code) <= 2 else 11
    return (
        f'<g transform="translate({x:.1f}, {y:.1f})">'
        f'<rect width="{size}" height="{size}" rx="11" fill="url(#{grad_id})" stroke="{stack.accent}" stroke-opacity="0.55" stroke-width="1.2"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{size * 0.37:.1f}" fill="#0b1120" fill-opacity="0.34"/>'
        f'<text x="{cx:.1f}" y="{cy + 4.5:.1f}" text-anchor="middle" fill="#ffffff" '
        f'font-size="{font_size}" font-weight="800" letter-spacing="0.4">{escape(stack.code)}</text>'
        f'</g>'
    )


def render_language_stacks_svg(
    stacks: Sequence[LanguageStackSummary],
    title: str = "Multi-Language Stack Knowledge Alignment",
) -> str:
    """Render an animated 960px-wide multi-card SVG grid across language stacks."""
    width = 960
    pad_x = 36
    header_h = 84
    footer_h = 34
    card_w = 434
    card_h = 148
    gap_x = 20
    gap_y = 18

    active = list(stacks)
    rows = max(1, math.ceil(len(active) / 2))
    height = header_h + rows * card_h + (rows - 1) * gap_y + footer_h + 18

    defs_grads: List[str] = []
    seen_slugs: set[str] = set()
    for st in active:
        if st.slug in seen_slugs:
            continue
        seen_slugs.add(st.slug)
        defs_grads.append(
            f'<linearGradient id="kaLangGrad_{escape(st.slug)}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0%" stop-color="{st.color}"/>'
            f'<stop offset="100%" stop-color="#0f172a"/>'
            f'</linearGradient>'
        )

    cards_svg: List[str] = []
    for idx, st in enumerate(active):
        col = idx % 2
        row = idx // 2
        cx = pad_x + col * (card_w + gap_x)
        cy = header_h + row * (card_h + gap_y)
        bar_max_w = 296.0
        bar_w = max(6.0, (max(0.0, min(100.0, st.mastery_score)) / 100.0) * bar_max_w)
        delay = round(0.12 + idx * 0.08, 2)

        if st.open_debt_count > 0:
            pill_col = "#fb7185"
            pill_bg = "#2b161b"
            pill_txt = f"{st.open_debt_count} Open Debt"
        else:
            pill_col = "#34d399"
            pill_bg = "#062c22"
            pill_txt = "Clean"

        concepts_str = ", ".join(st.top_concepts) if st.top_concepts else "Pending first aligned session"
        cards_svg.append(
            f'<g transform="translate({cx}, {cy})">'
            f'<rect width="{card_w}" height="{card_h}" rx="12" fill="#131c31" stroke="#28354f" stroke-width="1.2"/>'
            f'<rect width="4" height="{card_h}" rx="2" fill="{st.color}"/>'
            f'{_emblem_svg(st, 16, 16, 44)}'
            f'<text x="72" y="34" fill="#f8fafc" font-size="16" font-weight="800">{escape(st.language)}</text>'
            f'<text x="72" y="52" fill="#94a3b8" font-size="11">{st.session_count} session{"s" if st.session_count != 1 else ""}  •  {st.aligned_count} aligned</text>'
            f'<rect x="{card_w - 98}" y="18" width="82" height="22" rx="11" fill="{pill_bg}" stroke="{pill_col}" stroke-width="1"/>'
            f'<text x="{card_w - 57}" y="32.5" text-anchor="middle" fill="{pill_col}" font-size="10" font-weight="700">{escape(pill_txt)}</text>'
            f'<text x="16" y="81" fill="#cbd5e1" font-size="11" font-weight="600">Mastery</text>'
            f'<rect x="72" y="70" width="{bar_max_w}" height="13" rx="6.5" fill="#0b1120" stroke="#24324a"/>'
            f'<rect class="ka-bar" style="animation-delay:{delay}s" x="72" y="70" width="{bar_w:.1f}" height="13" rx="6.5" fill="{st.accent}"/>'
            f'<text x="{card_w - 16}" y="81" text-anchor="end" fill="{st.accent}" font-size="12.5" font-weight="800">{st.mastery_score:.0f}%</text>'
            f'<text x="16" y="106" fill="#94a3b8" font-size="11">Feynman <tspan fill="#f8fafc" font-weight="700">{st.avg_feynman_score:.1f}/5</tspan>   •   '
            f'Coverage <tspan fill="#f8fafc" font-weight="700">{st.comprehension_coverage:.0f}%</tspan>   •   '
            f'First-Pass <tspan fill="#f8fafc" font-weight="700">{st.first_pass_rate:.0f}%</tspan></text>'
            f'<text x="16" y="129" fill="#64748b" font-size="10.5">Top: <tspan fill="#cbd5e1">{escape(_truncate(concepts_str, 52))}</tspan></text>'
            f'</g>'
        )

    if not cards_svg:
        cards_svg.append(
            f'<g transform="translate({pad_x}, {header_h})">'
            f'<rect width="{width - 2 * pad_x}" height="{card_h}" rx="12" fill="#131c31" stroke="#28354f"/>'
            f'<text x="{(width - 2 * pad_x) / 2}" y="{card_h / 2 + 4}" text-anchor="middle" fill="#94a3b8" font-size="14">'
            f'No language-tagged sessions recorded yet.</text>'
            f'</g>'
        )

    total_sessions = sum(s.session_count for s in active)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="kaStacksBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    {"".join(defs_grads)}
  </defs>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .ka-bar {{
      transform-box: fill-box;
      transform-origin: left center;
      transform: scaleX(0);
      animation: kaStackGrow 0.95s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    @keyframes kaStackGrow {{ to {{ transform: scaleX(1); }} }}
    @media (prefers-reduced-motion: reduce) {{
      .ka-bar {{ transform: scaleX(1); animation: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="16" fill="url(#kaStacksBg)" stroke="#1e293b" stroke-width="1.5"/>
  <text x="{pad_x}" y="36" fill="#f8fafc" font-size="18" font-weight="800">{escape(title)}</text>
  <text x="{pad_x}" y="56" fill="#94a3b8" font-size="12">Comprehension, Feynman depth, and black-box debt coverage across {len(active)} language stack{"s" if len(active) != 1 else ""} ({total_sessions} sessions)</text>

  {"".join(cards_svg)}

  <text x="{pad_x}" y="{height - 14}" fill="#64748b" font-size="11">Auto-inferred from touched files or --language flag</text>
  <text x="{width - pad_x}" y="{height - 14}" text-anchor="end" fill="#64748b" font-size="11">Generated by knowledge_alignment</text>
</svg>
'''


def render_single_stack_card_svg(stack: LanguageStackSummary) -> str:
    """Render a compact 450x172 standalone SVG badge card for one language stack."""
    width, height = 450, 172
    ring_r = 31.0
    circ = 2.0 * math.pi * ring_r
    offset = circ * (1.0 - max(0.0, min(1.0, stack.mastery_score / 100.0)))

    if stack.open_debt_count > 0:
        status_col = "#fb7185"
        status_bg = "#2b161b"
        status_text = f"{stack.open_debt_count} Open Debt"
    else:
        status_col = "#34d399"
        status_bg = "#062c22"
        status_text = "Verified Clean"

    concepts_str = ", ".join(stack.top_concepts) if stack.top_concepts else "No aligned concepts yet"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(stack.language)} Stack Alignment Card">
  <defs>
    <linearGradient id="kaLangGrad_{escape(stack.slug)}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{stack.color}"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
  </defs>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .ka-ring {{
      stroke-dasharray: {circ:.2f};
      stroke-dashoffset: {circ:.2f};
      animation: kaCardRing 1.2s cubic-bezier(0.22, 1, 0.36, 1) 0.15s forwards;
    }}
    @keyframes kaCardRing {{ to {{ stroke-dashoffset: {offset:.2f}; }} }}
    @media (prefers-reduced-motion: reduce) {{
      .ka-ring {{ stroke-dashoffset: {offset:.2f}; animation: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="14" fill="#0d1424" stroke="#24324a" stroke-width="1.5"/>
  <rect width="5" height="{height}" rx="2.5" fill="{stack.color}"/>

  {_emblem_svg(stack, 20, 20, 46)}
  <text x="78" y="38" fill="#f8fafc" font-size="18" font-weight="800">{escape(stack.language)}</text>
  <text x="78" y="57" fill="#94a3b8" font-size="11.5">{stack.session_count} sessions  •  {stack.aligned_count} aligned</text>

  <rect x="20" y="82" width="104" height="22" rx="11" fill="{status_bg}" stroke="{status_col}" stroke-width="1"/>
  <text x="72" y="96.5" text-anchor="middle" fill="{status_col}" font-size="10" font-weight="700">{escape(status_text)}</text>

  <text x="138" y="97" fill="#cbd5e1" font-size="11.5">Feynman <tspan fill="#f8fafc" font-weight="700">{stack.avg_feynman_score:.1f}/5</tspan>  •  Cov <tspan fill="#f8fafc" font-weight="700">{stack.comprehension_coverage:.0f}%</tspan></text>
  <text x="20" y="128" fill="#64748b" font-size="10.5">Aligned: <tspan fill="#e2e8f0">{escape(_truncate(concepts_str, 44))}</tspan></text>
  <text x="20" y="150" fill="#64748b" font-size="10">First-pass {stack.first_pass_rate:.0f}%  •  knowledge_alignment</text>

  <g transform="translate(388, 66)">
    <circle cx="0" cy="0" r="{ring_r}" fill="#131c31" stroke="#24324a" stroke-width="7"/>
    <circle class="ka-ring" cx="0" cy="0" r="{ring_r}" fill="none" stroke="{stack.accent}" stroke-width="7" stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="4" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="800">{stack.mastery_score:.0f}%</text>
    <text x="0" y="46" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-weight="700">MASTERY</text>
  </g>
</svg>
'''
