"""Self-contained interactive animated HTML dashboard (zero external dependencies)."""

from __future__ import annotations

from dataclasses import asdict
from html import escape
import json
from typing import Sequence

from ..analytics import AnalyticsReport, compute_analytics
from ..models import AlignmentEvent, KnowledgeDebtItem


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>__TITLE__</title>
<style>
  :root[data-theme="dark"] {
    --bg: #0b1120;
    --card: #111a2e;
    --card-border: #23324d;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --grid: #24324a;
    --pill: #1e293b;
  }
  :root[data-theme="light"] {
    --bg: #f8fafc;
    --card: #ffffff;
    --card-border: #cbd5e1;
    --text: #0f172a;
    --muted: #475569;
    --grid: #e2e8f0;
    --pill: #f1f5f9;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 24px;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.5;
  }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .topbar {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 14px; margin-bottom: 18px;
  }
  h1 { margin: 0; font-size: 1.5rem; letter-spacing: -0.02em; }
  .subtitle { color: var(--muted); font-size: 0.88rem; margin-top: 2px; }
  .controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  select, button {
    background: var(--card); color: var(--text); border: 1px solid var(--card-border);
    border-radius: 8px; padding: 7px 12px; font-size: 0.85rem; cursor: pointer;
  }
  button:hover { border-color: #38bdf8; }
  .btn-primary { background: #0284c7; border-color: #38bdf8; color: #fff; font-weight: 600; }
  .kpis {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px; margin-bottom: 16px;
  }
  .kpi {
    background: var(--card); border: 1px solid var(--card-border); border-radius: 12px;
    padding: 14px 16px; position: relative; overflow: hidden;
  }
  .kpi::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
    background: var(--accent, #38bdf8);
  }
  .kpi-label { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); font-weight: 700; }
  .kpi-row { display: flex; justify-content: space-between; align-items: baseline; margin-top: 6px; }
  .kpi-val { font-size: 1.8rem; font-weight: 800; }
  .kpi-sub { font-size: 0.82rem; font-weight: 600; color: var(--accent, #38bdf8); }
  .card {
    background: var(--card); border: 1px solid var(--card-border); border-radius: 12px;
    padding: 16px 18px; margin-bottom: 16px;
  }
  .card-head {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 10px; margin-bottom: 10px;
  }
  .card-title { font-weight: 700; font-size: 1rem; }
  .toggles { display: flex; gap: 12px; flex-wrap: wrap; font-size: 0.84rem; }
  .toggles label { display: flex; align-items: center; gap: 5px; cursor: pointer; }
  .playback {
    display: flex; flex-wrap: wrap; align-items: center; gap: 10px;
    padding-top: 10px; border-top: 1px solid var(--card-border); margin-top: 8px;
  }
  .playback input[type="range"] { flex: 1; min-width: 180px; accent-color: #38bdf8; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; }
  svg.chart { width: 100%; height: auto; display: block; }
  .tooltip {
    position: fixed; pointer-events: none; background: rgba(15, 23, 42, 0.96);
    color: #f8fafc; border: 1px solid #38bdf8; border-radius: 8px; padding: 9px 11px;
    font-size: 0.78rem; max-width: 280px; display: none; z-index: 20;
    box-shadow: 0 10px 24px rgba(0,0,0,0.45);
  }
  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--card-border); }
  th { color: var(--muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; }
  .badge {
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.72rem; font-weight: 700;
  }
  .badge-aligned { background: rgba(52, 211, 153, 0.16); color: #34d399; }
  .badge-deferred { background: rgba(244, 63, 94, 0.16); color: #fb7185; }
  .badge-open { background: rgba(244, 63, 94, 0.16); color: #fb7185; }
  .badge-resolved { background: rgba(56, 189, 248, 0.16); color: #38bdf8; }
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <h1>Knowledge Alignment Analytics</h1>
      <div class="subtitle">Apache-Inspired Comprehension Over Output &bull; Interactive Learning Trajectory &amp; Debt Burndown</div>
    </div>
    <div class="controls">
      <select id="projectFilter" aria-label="Filter by project">
        <option value="__ALL__">All Projects</option>
      </select>
      <button id="themeToggle" type="button">Light / Dark</button>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi" style="--accent:#38bdf8">
      <div class="kpi-label">Understanding Index</div>
      <div class="kpi-row"><span class="kpi-val" id="kpiU">0.0</span><span class="kpi-sub" id="kpiUDelta">Feynman 0.0/5</span></div>
    </div>
    <div class="kpi" style="--accent:#34d399">
      <div class="kpi-label">Alignment Efficiency</div>
      <div class="kpi-row"><span class="kpi-val" id="kpiE">0.0</span><span class="kpi-sub" id="kpiEDelta">0.0 rounds avg</span></div>
    </div>
    <div class="kpi" style="--accent:#f59e0b">
      <div class="kpi-label">Alignment ROI</div>
      <div class="kpi-row"><span class="kpi-val" id="kpiR">0.0</span><span class="kpi-sub" id="kpiCov">0% coverage</span></div>
    </div>
    <div class="kpi" style="--accent:#fb7185">
      <div class="kpi-label">Knowledge Debt</div>
      <div class="kpi-row"><span class="kpi-val" id="kpiDebt">0</span><span class="kpi-sub" id="kpiDebtSub">0 paid down</span></div>
    </div>
  </div>

  <div class="card">
    <div class="card-head">
      <div class="card-title">Understanding, Efficiency &amp; ROI Growth Curves</div>
      <div class="toggles">
        <label><input type="checkbox" id="showU" checked/><span style="color:#38bdf8;font-weight:700">Understanding</span></label>
        <label><input type="checkbox" id="showE" checked/><span style="color:#34d399;font-weight:700">Efficiency</span></label>
        <label><input type="checkbox" id="showR" checked/><span style="color:#f59e0b;font-weight:700">ROI</span></label>
      </div>
    </div>
    <svg id="mainChart" class="chart" viewBox="0 0 920 340"></svg>
    <div class="playback">
      <button id="playBtn" class="btn-primary" type="button">Play Journey</button>
      <button id="resetBtn" type="button">Reset</button>
      <select id="speedSelect" aria-label="Playback speed">
        <option value="550">1x Speed</option>
        <option value="300">2x Speed</option>
        <option value="150">3x Speed</option>
      </select>
      <input id="scrubber" type="range" min="1" max="1" value="1" aria-label="Session scrubber"/>
      <span id="stepLabel" style="font-size:0.82rem;color:var(--muted);min-width:110px;text-align:right">Session 0 / 0</span>
    </div>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-head"><div class="card-title">Domain Mastery Radar</div></div>
      <svg id="radarChart" class="chart" viewBox="0 0 420 300"></svg>
    </div>
    <div class="card">
      <div class="card-head"><div class="card-title">Knowledge Debt Burndown</div></div>
      <svg id="debtChart" class="chart" viewBox="0 0 420 300"></svg>
    </div>
  </div>

  <div class="card">
    <div class="card-head"><div class="card-title">Alignment Sessions &amp; Knowledge Debt Ledger</div></div>
    <div style="overflow-x:auto">
      <table>
        <thead>
          <tr><th>#</th><th>Concept</th><th>Project</th><th>Domain</th><th>Status</th><th>Feynman</th><th>Rounds</th><th>Reused</th></tr>
        </thead>
        <tbody id="ledgerBody"></tbody>
      </table>
    </div>
  </div>
</div>
<div id="tooltip" class="tooltip"></div>

<script>
const KA_DATA = __PAYLOAD_JSON__;

(function () {
  const projectFilter = document.getElementById("projectFilter");
  const themeToggle = document.getElementById("themeToggle");
  const scrubber = document.getElementById("scrubber");
  const stepLabel = document.getElementById("stepLabel");
  const playBtn = document.getElementById("playBtn");
  const resetBtn = document.getElementById("resetBtn");
  const speedSelect = document.getElementById("speedSelect");
  const tooltip = document.getElementById("tooltip");

  const projects = Array.from(new Set(KA_DATA.events.map(e => e.project))).sort();
  projects.forEach(p => {
    const opt = document.createElement("option");
    opt.value = p; opt.textContent = p;
    projectFilter.appendChild(opt);
  });

  let activeEvents = [];
  let activeSeries = [];
  let visibleCount = 0;
  let timer = null;

  function filteredSeries() {
    const proj = projectFilter.value;
    if (proj === "__ALL__") {
      activeEvents = KA_DATA.events.slice();
      activeSeries = KA_DATA.report.series.slice();
    } else {
      activeEvents = KA_DATA.events.filter(e => e.project === proj);
      activeSeries = KA_DATA.report.series.filter(s => s.project === proj);
    }
    scrubber.max = Math.max(1, activeSeries.length);
    visibleCount = activeSeries.length;
    scrubber.value = visibleCount;
    renderAll();
  }

  function smoothPath(pts, minBound, maxBound) {
    if (!pts.length) return "";
    if (pts.length === 1) return `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
    let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[Math.max(0, i - 1)];
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const p3 = pts[Math.min(pts.length - 1, i + 2)];
      const c1x = p1[0] + (p2[0] - p0[0]) / 6;
      const c2x = p2[0] - (p3[0] - p1[0]) / 6;
      let c1y = p1[1], c2y = p2[1];
      if (Math.abs(p1[1] - p2[1]) > 1e-6) {
        const lo = Math.max(minBound ?? -1e9, Math.min(p1[1], p2[1]) - 8);
        const hi = Math.min(maxBound ?? 1e9, Math.max(p1[1], p2[1]) + 8);
        c1y = Math.max(lo, Math.min(hi, p1[1] + (p2[1] - p0[1]) / 6));
        c2y = Math.max(lo, Math.min(hi, p2[1] - (p3[1] - p1[1]) / 6));
      }
      d += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
    }
    return d;
  }

  function renderMainChart(slice) {
    const svg = document.getElementById("mainChart");
    const W = 920, H = 340, padL = 52, padR = 24, padT = 22, padB = 42;
    const pw = W - padL - padR, ph = H - padT - padB;
    const totalN = Math.max(1, activeSeries.length);
    const xAt = i => totalN === 1 ? padL + pw / 2 : padL + (i / (totalN - 1)) * pw;
    const yAt = v => padT + ph * (1 - Math.max(0, Math.min(100, v)) / 100);

    let html = "";
    [0, 25, 50, 75, 100].forEach(t => {
      const y = yAt(t);
      html += `<line x1="${padL}" y1="${y}" x2="${padL + pw}" y2="${y}" stroke="var(--grid)" stroke-dasharray="${t ? '4 4' : ''}"/>`;
      html += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="var(--muted)" font-size="11">${t}</text>`;
    });

    activeSeries.forEach((pt, i) => {
      if (activeSeries.length <= 12 || i % Math.ceil(activeSeries.length / 8) === 0 || i === activeSeries.length - 1) {
        html += `<text x="${xAt(i)}" y="${padT + ph + 22}" text-anchor="middle" fill="var(--muted)" font-size="11">S${i + 1}</text>`;
      }
      if (pt.status === "deferred" && i < slice.length) {
        html += `<line x1="${xAt(i)}" y1="${padT}" x2="${xAt(i)}" y2="${padT + ph}" stroke="#f43f5e" stroke-dasharray="3 4" opacity="0.6"/>`;
      }
    });

    const uPts = slice.map((p, i) => [xAt(i), yAt(p.understanding_index)]);
    const ePts = slice.map((p, i) => [xAt(i), yAt(p.efficiency_index)]);
    const rPts = slice.map((p, i) => [xAt(i), yAt(p.roi_index)]);

    if (document.getElementById("showR").checked && rPts.length) {
      html += `<path d="${smoothPath(rPts, padT, padT + ph)}" fill="none" stroke="#f59e0b" stroke-width="2.8" stroke-linecap="round"/>`;
    }
    if (document.getElementById("showE").checked && ePts.length) {
      html += `<path d="${smoothPath(ePts, padT, padT + ph)}" fill="none" stroke="#34d399" stroke-width="2.8" stroke-linecap="round"/>`;
    }
    if (document.getElementById("showU").checked && uPts.length) {
      html += `<path d="${smoothPath(uPts, padT, padT + ph)}" fill="none" stroke="#38bdf8" stroke-width="3.2" stroke-linecap="round"/>`;
    }

    slice.forEach((p, i) => {
      const cx = xAt(i);
      if (document.getElementById("showU").checked) {
        html += `<circle class="pt" data-idx="${i}" cx="${cx}" cy="${yAt(p.understanding_index)}" r="4.5" fill="#38bdf8" stroke="var(--bg)" stroke-width="1.5"/>`;
      }
      if (document.getElementById("showE").checked) {
        html += `<circle class="pt" data-idx="${i}" cx="${cx}" cy="${yAt(p.efficiency_index)}" r="3.8" fill="#34d399" stroke="var(--bg)" stroke-width="1.3"/>`;
      }
      if (document.getElementById("showR").checked) {
        html += `<circle class="pt" data-idx="${i}" cx="${cx}" cy="${yAt(p.roi_index)}" r="3.8" fill="#f59e0b" stroke="var(--bg)" stroke-width="1.3"/>`;
      }
    });

    svg.innerHTML = html;
    svg.querySelectorAll(".pt").forEach(el => {
      el.addEventListener("mousemove", ev => {
        const pt = slice[Number(el.getAttribute("data-idx"))];
        tooltip.style.display = "block";
        tooltip.style.left = (ev.clientX + 14) + "px";
        tooltip.style.top = (ev.clientY - 12) + "px";
        tooltip.innerHTML = `<strong>${pt.concept}</strong> (${pt.domain})<br/>
          Status: <b>${pt.status}</b> | Feynman: <b>${pt.feynman_score}/5</b><br/>
          Understanding: ${pt.understanding_index} | Efficiency: ${pt.efficiency_index} | ROI: ${pt.roi_index}`;
      });
      el.addEventListener("mouseleave", () => { tooltip.style.display = "none"; });
    });
  }

  function renderRadar(sliceEvents) {
    const svg = document.getElementById("radarChart");
    const byDom = {};
    sliceEvents.forEach(e => {
      if (!byDom[e.domain]) byDom[e.domain] = [];
      if (e.status === "aligned") byDom[e.domain].push(e);
    });
    const keys = Object.keys(byDom).sort();
    if (keys.length < 3) {
      svg.innerHTML = `<text x="210" y="150" text-anchor="middle" fill="var(--muted)" font-size="13">Need 3+ domains for radar view</text>`;
      return;
    }
    const cx = 210, cy = 152, R = 100;
    let html = "";
    [0.25, 0.5, 0.75, 1.0].forEach(lvl => {
      const pts = keys.map((_, i) => {
        const a = -Math.PI / 2 + (i / keys.length) * 2 * Math.PI;
        return `${(cx + Math.cos(a) * R * lvl).toFixed(1)},${(cy + Math.sin(a) * R * lvl).toFixed(1)}`;
      }).join(" ");
      html += `<polygon points="${pts}" fill="none" stroke="var(--grid)" stroke-width="1"/>`;
    });

    const polyPts = keys.map((k, i) => {
      const evts = byDom[k];
      let val = 0;
      if (evts.length) {
        const avgF = evts.reduce((s, e) => s + e.feynman_score, 0) / evts.length;
        const fp = evts.filter(e => e.first_pass).length / evts.length;
        const mat = Math.min(1, 0.65 + 0.15 * evts.length);
        val = (0.7 * (avgF / 5) + 0.3 * fp) * mat;
      }
      const a = -Math.PI / 2 + (i / keys.length) * 2 * Math.PI;
      const lx = cx + Math.cos(a) * (R + 22);
      const ly = cy + Math.sin(a) * (R + 22);
      html += `<line x1="${cx}" y1="${cy}" x2="${cx + Math.cos(a) * R}" y2="${cy + Math.sin(a) * R}" stroke="var(--grid)"/>`;
      html += `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" text-anchor="middle" fill="var(--text)" font-size="11" font-weight="600">${k}</text>`;
      return `${(cx + Math.cos(a) * R * val).toFixed(1)},${(cy + Math.sin(a) * R * val).toFixed(1)}`;
    }).join(" ");

    html += `<polygon points="${polyPts}" fill="rgba(56, 189, 248, 0.28)" stroke="#38bdf8" stroke-width="2.5"/>`;
    svg.innerHTML = html;
  }

  function renderDebtChart(slice) {
    const svg = document.getElementById("debtChart");
    const W = 420, H = 300, padL = 42, padR = 20, padT = 26, padB = 42;
    const pw = W - padL - padR, ph = H - padT - padB;
    const totalN = Math.max(1, activeSeries.length);
    const maxY = Math.max(1, ...activeSeries.map(p => p.open_debt_count + p.resolved_debt_count));
    const xAt = i => totalN === 1 ? padL + pw / 2 : padL + (i / (totalN - 1)) * pw;
    const yAt = v => padT + ph * (1 - v / maxY);

    let html = `<line x1="${padL}" y1="${padT + ph}" x2="${padL + pw}" y2="${padT + ph}" stroke="var(--grid)"/>`;
    html += `<text x="${padL - 8}" y="${padT + 4}" text-anchor="end" fill="var(--muted)" font-size="11">${maxY}</text>`;
    html += `<text x="${padL - 8}" y="${padT + ph + 4}" text-anchor="end" fill="var(--muted)" font-size="11">0</text>`;

    const openPts = slice.map((p, i) => [xAt(i), yAt(p.open_debt_count)]);
    const resPts = slice.map((p, i) => [xAt(i), yAt(p.resolved_debt_count)]);
    if (openPts.length) html += `<path d="${smoothPath(openPts, padT, padT + ph)}" fill="none" stroke="#fb7185" stroke-width="2.6"/>`;
    if (resPts.length) html += `<path d="${smoothPath(resPts, padT, padT + ph)}" fill="none" stroke="#34d399" stroke-width="2.6"/>`;

    html += `<circle cx="70" cy="${H - 14}" r="4.5" fill="#fb7185"/><text x="80" y="${H - 10}" fill="var(--muted)" font-size="11">Open Debt</text>`;
    html += `<circle cx="170" cy="${H - 14}" r="4.5" fill="#34d399"/><text x="180" y="${H - 10}" fill="var(--muted)" font-size="11">Paid Down</text>`;
    svg.innerHTML = html;
  }

  function renderTable(sliceEvents) {
    const body = document.getElementById("ledgerBody");
    body.innerHTML = sliceEvents.slice().reverse().map((e, idx) => {
      const num = sliceEvents.length - idx;
      const badge = e.status === "aligned" ? "badge-aligned" : "badge-deferred";
      const reused = (e.reused_concepts || []).join(", ") || "—";
      return `<tr>
        <td>S${num}</td>
        <td><strong>${e.concept}</strong></td>
        <td>${e.project}</td>
        <td>${e.domain}</td>
        <td><span class="badge ${badge}">${e.status}</span></td>
        <td>${e.status === "aligned" ? e.feynman_score.toFixed(1) + "/5" : "—"}</td>
        <td>${e.rounds}</td>
        <td>${reused}</td>
      </tr>`;
    }).join("");
  }

  function renderAll() {
    const slice = activeSeries.slice(0, visibleCount);
    const sliceEvents = activeEvents.slice(0, visibleCount);
    const last = slice[slice.length - 1];
    stepLabel.textContent = `Session ${slice.length} / ${activeSeries.length}`;

    if (last) {
      document.getElementById("kpiU").textContent = last.understanding_index.toFixed(1);
      document.getElementById("kpiE").textContent = last.efficiency_index.toFixed(1);
      document.getElementById("kpiR").textContent = last.roi_index.toFixed(1);
      document.getElementById("kpiCov").textContent = `${last.comprehension_coverage.toFixed(0)}% coverage`;
      document.getElementById("kpiDebt").textContent = String(last.open_debt_count);
      document.getElementById("kpiDebtSub").textContent = `${last.resolved_debt_count} paid down`;

      const aligned = sliceEvents.filter(e => e.status === "aligned");
      const avgF = aligned.length ? (aligned.reduce((s, e) => s + e.feynman_score, 0) / aligned.length) : 0;
      const avgR = aligned.length ? (aligned.reduce((s, e) => s + e.rounds, 0) / aligned.length) : 0;
      document.getElementById("kpiUDelta").textContent = `Feynman ${avgF.toFixed(1)}/5`;
      document.getElementById("kpiEDelta").textContent = `${avgR.toFixed(1)} rounds avg`;
    }
    renderMainChart(slice);
    renderRadar(sliceEvents);
    renderDebtChart(slice);
    renderTable(sliceEvents);
  }

  function stopPlay() {
    if (timer) { clearInterval(timer); timer = null; }
    playBtn.textContent = "Play Journey";
  }

  playBtn.addEventListener("click", () => {
    if (timer) { stopPlay(); return; }
    if (visibleCount >= activeSeries.length) visibleCount = 1;
    playBtn.textContent = "Pause";
    const stepDelay = Number(speedSelect.value);
    timer = setInterval(() => {
      if (visibleCount >= activeSeries.length) { stopPlay(); return; }
      visibleCount += 1;
      scrubber.value = visibleCount;
      renderAll();
    }, stepDelay);
  });

  resetBtn.addEventListener("click", () => {
    stopPlay();
    visibleCount = activeSeries.length;
    scrubber.value = visibleCount;
    renderAll();
  });

  scrubber.addEventListener("input", () => {
    stopPlay();
    visibleCount = Number(scrubber.value);
    renderAll();
  });

  ["showU", "showE", "showR"].forEach(id => {
    document.getElementById(id).addEventListener("change", renderAll);
  });
  projectFilter.addEventListener("change", () => { stopPlay(); filteredSeries(); });
  themeToggle.addEventListener("click", () => {
    const root = document.documentElement;
    root.setAttribute("data-theme", root.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  filteredSeries();
})();
</script>
</body>
</html>
"""


def render_html_dashboard(
    report: AnalyticsReport,
    events: Sequence[AlignmentEvent],
    debts: Sequence[KnowledgeDebtItem],
    title: str = "Knowledge Alignment Analytics Dashboard",
) -> str:
    """Return a zero-dependency interactive HTML5 dashboard string."""
    sorted_events = sorted(events, key=lambda e: e.timestamp)
    payload = {
        "report": report.to_dict(),
        "events": [e.to_dict() for e in sorted_events],
        "debts": [d.to_dict() for d in debts],
    }
    safe_json = json.dumps(payload, ensure_ascii=True).replace("</", "<\\/")
    return _HTML_TEMPLATE.replace("__TITLE__", escape(title)).replace(
        "__PAYLOAD_JSON__", safe_json
    )
