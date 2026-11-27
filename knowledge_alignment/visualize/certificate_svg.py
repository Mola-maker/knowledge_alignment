"""GitHub-safe Apache-inspired Human Stewardship Attestation Certificate SVG."""

from __future__ import annotations

import hashlib
from html import escape
import math
from typing import List, Optional, Sequence

from ..models import AlignmentEvent, KnowledgeDebtItem
from ..provenance import validate_human_attribution


def compute_attestation_fingerprint(
    events: Sequence[AlignmentEvent],
    open_debts: Sequence[KnowledgeDebtItem],
    human_name: str,
    ai_tool: str,
) -> str:
    """Compute a deterministic SHA-256 attestation fingerprint (`KA-XXXX-...`)."""
    event_ids = ",".join(sorted(e.id for e in events))
    debt_ids = ",".join(sorted(d.id for d in open_debts))
    payload = f"{human_name.strip()}|{ai_tool.strip()}|{event_ids}|{debt_ids}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()
    return f"KA-{digest[0:4]}-{digest[4:8]}-{digest[8:12]}-{digest[12:16]}"


def _truncate(text: str, limit: int) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: max(1, limit - 3)] + "..."


def render_apache_certificate_svg(
    events: Sequence[AlignmentEvent],
    open_debts: Sequence[KnowledgeDebtItem],
    human_name: str,
    human_email: str = "",
    ai_tool: Optional[str] = None,
    project: Optional[str] = None,
    title: str = "Human Stewardship Attestation Certificate",
) -> str:
    """Render an animated 960x560 GitHub-safe Apache-style stewardship certificate SVG."""
    validate_human_attribution(human_name, human_email)

    sorted_events = sorted(events, key=lambda e: e.timestamp)
    aligned = [e for e in sorted_events if e.status == "aligned"]
    tool = (ai_tool or (sorted_events[-1].ai_tool if sorted_events else "AI Coding Harness")).strip()
    scope_name = (project or (sorted_events[-1].project if sorted_events else "workspace")).strip()

    n_aligned = len(aligned)
    n_open = len(open_debts)
    coverage = (100.0 * n_aligned / (n_aligned + n_open)) if (n_aligned + n_open) > 0 else 0.0
    avg_feynman = (sum(e.feynman_score for e in aligned) / n_aligned) if n_aligned > 0 else 0.0
    first_pass_n = sum(1 for e in aligned if e.first_pass)
    fingerprint = compute_attestation_fingerprint(sorted_events, open_debts, human_name, tool)

    if n_open == 0 and n_aligned > 0:
        seal_label = "EARNED SIGN-OFF"
        seal_sub = "VERIFIED"
        seal_color = "#10b981"
        seal_ring_pct = 1.0
    elif n_open > 0:
        seal_label = "DEBT DISCLOSED"
        seal_sub = "REVIEW FOCUS"
        seal_color = "#f59e0b"
        seal_ring_pct = max(0.25, coverage / 100.0)
    else:
        seal_label = "PENDING CHECK"
        seal_sub = "NO SESSIONS"
        seal_color = "#64748b"
        seal_ring_pct = 0.0

    ring_r = 38.0
    ring_circ = 2.0 * math.pi * ring_r
    ring_offset = ring_circ * (1.0 - seal_ring_pct)

    email_display = f" <{human_email.strip()}>" if human_email.strip() else ""
    steward_line = _truncate(f"{human_name.strip()}{email_display}", 58)
    steward_font = "12" if len(steward_line) > 38 else "14"
    tool_line = _truncate(tool, 34)

    # Concept proof pills (up to 4 most recent aligned concepts)
    recent_aligned = aligned[-4:]
    pill_svgs: List[str] = []
    pill_w = 212
    pill_gap = 12
    start_x = 40
    for idx, evt in enumerate(recent_aligned):
        px = start_x + idx * (pill_w + pill_gap)
        score_col = "#34d399" if evt.feynman_score >= 4.0 else "#38bdf8"
        delay = round(0.25 + idx * 0.1, 2)
        pill_svgs.append(
            f'<g class="ka-fade" style="animation-delay:{delay}s" transform="translate({px}, 312)">'
            f'<rect width="{pill_w}" height="64" rx="10" fill="#131c31" stroke="#28354f" stroke-width="1"/>'
            f'<rect width="3" height="64" rx="1.5" fill="{score_col}"/>'
            f'<text x="12" y="23" fill="#f8fafc" font-size="12" font-weight="700">{escape(_truncate(evt.concept, 24))}</text>'
            f'<text x="12" y="42" fill="#94a3b8" font-size="10.5">{escape(evt.domain)}  •  Tier {evt.tier}</text>'
            f'<rect x="{pill_w - 64}" y="32" width="52" height="20" rx="6" fill="#0b1120" stroke="{score_col}" stroke-width="1"/>'
            f'<text x="{pill_w - 38}" y="46" text-anchor="middle" fill="{score_col}" font-size="10.5" font-weight="700">{evt.feynman_score:.1f}/5</text>'
            f'</g>'
        )

    if not pill_svgs:
        pill_svgs.append(
            '<g transform="translate(40, 312)">'
            '<rect width="880" height="64" rx="10" fill="#131c31" stroke="#28354f" stroke-width="1"/>'
            '<text x="440" y="37" text-anchor="middle" fill="#94a3b8" font-size="12">'
            'No aligned concept proofs logged yet for this scope.</text>'
            '</g>'
        )

    # Explicit Unknowns / Knowledge Debt banner
    if n_open == 0:
        debt_bg = "#062c22"
        debt_border = "#10b981"
        debt_title_col = "#6ee7b7"
        debt_heading = "EXPLICIT UNKNOWNS &amp; KNOWLEDGE DEBT: NONE"
        debt_body = "All substantive AI-assisted changes passed human reverse-grill comprehension verification."
        debt_trailer = "none"
    else:
        first_debt = open_debts[0]
        extra_note = f" (+{n_open - 1} more)" if n_open > 1 else ""
        files_str = ", ".join(first_debt.files[:2]) if first_debt.files else "unspecified files"
        debt_bg = "#2b161b"
        debt_border = "#fb7185"
        debt_title_col = "#fda4af"
        debt_heading = f"EXPLICIT UNKNOWNS &amp; OPEN KNOWLEDGE DEBT ({n_open} ITEM{'S' if n_open > 1 else ''})"
        debt_body = _truncate(
            f"[{first_debt.id}] {first_debt.concept} ({files_str}) — {first_debt.reason}{extra_note}",
            106,
        )
        debt_trailer = f"{first_debt.id} ({_truncate(first_debt.concept, 24)})"

    width, height = 960, 560
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="kaCertBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#090f1d"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <linearGradient id="kaGoldFrame" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#d97706"/>
      <stop offset="50%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <linearGradient id="kaFeather" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fbbf24"/>
      <stop offset="55%" stop-color="#f97316"/>
      <stop offset="100%" stop-color="#e11d48"/>
    </linearGradient>
  </defs>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .ka-mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    .ka-seal-ring {{
      stroke-dasharray: {ring_circ:.2f};
      stroke-dashoffset: {ring_circ:.2f};
      animation: kaSealDraw 1.4s cubic-bezier(0.22, 1, 0.36, 1) 0.2s forwards;
    }}
    .ka-fade {{
      opacity: 0;
      animation: kaFadeIn 0.55s ease-out forwards;
    }}
    @keyframes kaSealDraw {{ to {{ stroke-dashoffset: {ring_offset:.2f}; }} }}
    @keyframes kaFadeIn {{ to {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{
      .ka-seal-ring {{ stroke-dashoffset: {ring_offset:.2f}; animation: none; }}
      .ka-fade {{ opacity: 1; animation: none; }}
    }}
  </style>

  <!-- Outer Frame & Double Border -->
  <rect width="{width}" height="{height}" rx="18" fill="url(#kaCertBg)" stroke="url(#kaGoldFrame)" stroke-width="2"/>
  <rect x="10" y="10" width="{width - 20}" height="{height - 20}" rx="13" fill="none" stroke="#24324a" stroke-width="1"/>

  <!-- Geometric Quill & Shield Emblem (Original Vector Art) -->
  <g transform="translate(36, 28)">
    <rect width="58" height="58" rx="14" fill="#131c31" stroke="#334155" stroke-width="1.2"/>
    <path d="M 29 10 L 45 17 L 45 31 C 45 41 37 47 29 50 C 21 47 13 41 13 31 L 13 17 Z" fill="#0b1120" stroke="#fbbf24" stroke-width="1.5"/>
    <path d="M 21 40 C 23 29 29 19 39 14 C 37 24 32 33 23 39 Z" fill="url(#kaFeather)"/>
    <line x1="20" y1="42" x2="36" y2="17" stroke="#fef3c7" stroke-width="1.3" stroke-linecap="round"/>
  </g>

  <!-- Header Titles -->
  <text x="110" y="47" fill="#fbbf24" font-size="11" font-weight="800" letter-spacing="1.6">INSPIRED BY THE APACHE WAY  •  COMPREHENSION OVER OUTPUT</text>
  <text x="110" y="74" fill="#f8fafc" font-size="22" font-weight="800">{escape(title)}</text>
  <text x="110" y="94" fill="#94a3b8" font-size="11.5">Project Scope: {escape(scope_name)}  •  ASF Generative Tooling Guidance &amp; Human-Only Sign-Off</text>

  <!-- Upper-Right Animated Verification Seal -->
  <g transform="translate(866, 62)">
    <circle cx="0" cy="0" r="{ring_r}" fill="#111a2e" stroke="#23324d" stroke-width="6"/>
    <circle class="ka-seal-ring" cx="0" cy="0" r="{ring_r}" fill="none" stroke="{seal_color}" stroke-width="6" stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="-3" text-anchor="middle" fill="{seal_color}" font-size="9.2" font-weight="800" letter-spacing="0.5">{seal_sub}</text>
    <text x="0" y="13" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="800">{coverage:.0f}%</text>
  </g>
  <rect x="708" y="45" width="108" height="24" rx="12" fill="#131c31" stroke="{seal_color}" stroke-width="1.2"/>
  <text x="762" y="61" text-anchor="middle" fill="{seal_color}" font-size="9.8" font-weight="800" letter-spacing="0.6">{seal_label}</text>

  <!-- Steward & Tooling Disclosure Row -->
  <g transform="translate(40, 118)">
    <rect width="432" height="74" rx="11" fill="#131c31" stroke="#28354f"/>
    <rect width="4" height="74" rx="2" fill="#10b981"/>
    <text x="16" y="22" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.9">ACCOUNTABLE HUMAN STEWARD (SIGNED-OFF-BY)</text>
    <text x="16" y="45" fill="#f8fafc" font-size="{steward_font}" font-weight="700">{escape(steward_line)}</text>
    <text x="16" y="62" fill="#6ee7b7" font-size="10.5">Sole owner of correctness, security, license provenance &amp; maintenance</text>
  </g>
  <g transform="translate(488, 118)">
    <rect width="432" height="74" rx="11" fill="#131c31" stroke="#28354f"/>
    <rect width="4" height="74" rx="2" fill="#38bdf8"/>
    <text x="16" y="22" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.9">GENERATIVE TOOLING DISCLOSURE (GENERATED-BY)</text>
    <text x="16" y="45" fill="#f8fafc" font-size="14" font-weight="700">{escape(tool_line)}</text>
    <rect x="278" y="48" width="142" height="18" rx="9" fill="#0b1120" stroke="#334155"/>
    <text x="349" y="60.5" text-anchor="middle" fill="#7dd3fc" font-size="9.5" font-weight="700">Zero Governance Authority</text>
    <text x="16" y="62" fill="#94a3b8" font-size="10.5">Excluded from Signed-off-by / Co-authored-by</text>
  </g>

  <!-- 3 Summary Metric Cards -->
  <g transform="translate(40, 206)">
    <rect width="284" height="72" rx="11" fill="#131c31" stroke="#28354f"/>
    <text x="16" y="22" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.8">AVG FEYNMAN DEPTH</text>
    <text x="16" y="54" fill="#f8fafc" font-size="25" font-weight="800">{avg_feynman:.2f} <tspan fill="#94a3b8" font-size="14" font-weight="600">/ 5.00</tspan></text>
    <text x="268" y="52" text-anchor="end" fill="#38bdf8" font-size="11" font-weight="700">Anti-Buzzword Checked</text>
  </g>
  <g transform="translate(338, 206)">
    <rect width="284" height="72" rx="11" fill="#131c31" stroke="#28354f"/>
    <text x="16" y="22" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.8">BLACK-BOX DEBT ELIMINATED</text>
    <text x="16" y="54" fill="#f8fafc" font-size="25" font-weight="800">{coverage:.1f}%</text>
    <text x="268" y="52" text-anchor="end" fill="{seal_color}" font-size="11" font-weight="700">{n_aligned} aligned / {n_aligned + n_open} active</text>
  </g>
  <g transform="translate(636, 206)">
    <rect width="284" height="72" rx="11" fill="#131c31" stroke="#28354f"/>
    <text x="16" y="22" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.8">VERIFIED HUMAN PROOFS</text>
    <text x="16" y="54" fill="#f8fafc" font-size="25" font-weight="800">{n_aligned}</text>
    <text x="268" y="52" text-anchor="end" fill="#34d399" font-size="11" font-weight="700">{first_pass_n} first-pass mastery</text>
  </g>

  <!-- Recent Verified Concepts Proof Strip -->
  <text x="40" y="302" fill="#cbd5e1" font-size="11" font-weight="700" letter-spacing="0.8">END-TO-END COMPREHENSION PROOF (RECENT ALIGNED INVARIANTS)</text>
  {"".join(pill_svgs)}

  <!-- Explicit Unknowns / Open Debt Callout -->
  <g transform="translate(40, 394)">
    <rect width="880" height="70" rx="11" fill="{debt_bg}" stroke="{debt_border}" stroke-width="1.2"/>
    <text x="16" y="24" fill="{debt_title_col}" font-size="10.5" font-weight="800" letter-spacing="0.8">{debt_heading}</text>
    <text x="16" y="48" fill="#f1f5f9" font-size="12" font-weight="600">{escape(debt_body)}</text>
  </g>

  <!-- Footer Trailers & Fingerprint Bar -->
  <g transform="translate(40, 480)">
    <rect width="880" height="46" rx="9" fill="#0b1120" stroke="#24324a"/>
    <text x="16" y="20" class="ka-mono" fill="#fbbf24" font-size="10.5" font-weight="700">Attestation Fingerprint: {fingerprint}</text>
    <text x="864" y="20" text-anchor="end" class="ka-mono" fill="#94a3b8" font-size="10.5">Knowledge-Debt: {escape(debt_trailer)}</text>
    <text x="16" y="37" class="ka-mono" fill="#cbd5e1" font-size="10.5">Generated-by: {escape(_truncate(tool, 26))}  |  Signed-off-by: {escape(_truncate(steward_line, 66))}</text>
  </g>
</svg>
'''
