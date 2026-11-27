"""Command-line interface (`ka`) for Knowledge Alignment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from .analytics import compute_analytics
from .config import AlignmentConfig, SUPPORTED_BACKENDS, resolve_ka_home
from .demo_data import write_demo_ledger
from .ledger import AlignmentLedger
from .memory import create_backend
from .models import AlignmentEvent, new_short_id, utc_now_iso
from .provenance import generate_commit_trailers, generate_pr_attestation
from .stacks import compute_language_stacks, normalize_language_alias
from .visualize import (
    render_animated_gif,
    render_apache_certificate_svg,
    render_debt_and_mastery_svg,
    render_growth_curves_svg,
    render_html_dashboard,
    render_language_stacks_svg,
    render_single_stack_card_svg,
    render_terminal_report,
)


def _split_csv(value: str) -> List[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def _resolve_context(args: argparse.Namespace) -> tuple[Path, AlignmentConfig, AlignmentLedger]:
    scope = getattr(args, "scope", "auto")
    explicit_home = Path(args.home).expanduser().resolve() if getattr(args, "home", None) else None
    ka_home = resolve_ka_home(scope=scope, explicit_home=explicit_home)
    config = AlignmentConfig.load(ka_home)
    explicit_ledger = getattr(args, "ledger", None)
    ledger_path = Path(explicit_ledger).expanduser().resolve() if explicit_ledger else (ka_home / "ledger.jsonl")
    ledger = AlignmentLedger(ledger_path=ledger_path)
    return ka_home, config, ledger


def _cmd_init(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    if args.backend:
        config.backend = args.backend
    if args.obsidian_vault:
        config.obsidian_vault_path = str(Path(args.obsidian_vault).expanduser())
    if args.project:
        config.default_project = args.project
    if args.ai_tool:
        config.ai_tool = args.ai_tool
    if args.human:
        config.human_steward = args.human
    if args.email:
        config.human_email = args.email
    config.scope = getattr(args, "scope", "auto")
    cfg_path = config.save(ka_home)
    ledger.ensure_dirs()
    print(f"Initialized Knowledge Alignment home at {ka_home}")
    print(f"Configuration saved to {cfg_path} (backend={config.backend})")
    return 0


def _cmd_log(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    event = AlignmentEvent(
        id=new_short_id("ka-evt"),
        timestamp=utc_now_iso(),
        project=args.project or config.default_project,
        concept=args.concept,
        domain=args.domain.lower(),
        tier=args.tier,
        status="aligned",
        feynman_score=args.feynman_score,
        rounds=args.rounds,
        first_pass=args.first_pass,
        anti_buzzword_pass=args.anti_buzzword_pass,
        remedial_count=args.remedial_count,
        duration_sec=args.duration_sec,
        complexity_weight=args.complexity,
        reused_concepts=_split_csv(args.reused),
        files=_split_csv(args.files),
        intuition_summary=args.intuition,
        engineering_map=args.engineering_map,
        ai_tool=args.ai_tool or config.ai_tool,
        notes=args.notes,
        resolved_debt_id=args.resolved_debt_id,
        language=normalize_language_alias(args.language),
    )
    ledger.record_event(event)
    ledger.export_markdown(ledger.ledger_path.parent)

    memory_status = "skipped"
    if args.sync_memory:
        try:
            backend = create_backend(args.backend, config, ka_home)
            stored_ref = backend.upsert_event(event)
            memory_status = f"{backend.backend_name}:{stored_ref}"
        except ImportError as exc:
            memory_status = f"warning ({exc})"

    print(f"Logged alignment event {event.id}: '{event.concept}' (Feynman {event.feynman_score:.1f}/5)")
    print(f"Memory sync: {memory_status}")
    return 0


def _cmd_defer(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    event, debt = ledger.record_deferral(
        project=args.project or config.default_project,
        concept=args.concept,
        domain=args.domain,
        reason=args.reason,
        files=_split_csv(args.files),
        ai_tool=args.ai_tool or config.ai_tool,
        language=normalize_language_alias(args.language),
    )
    ledger.export_markdown(ledger.ledger_path.parent)
    print(f"Logged Knowledge Debt {debt.id} (event {event.id}): '{debt.concept}' — {debt.reason}")
    return 0


def _cmd_paydown(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    debts = ledger.load_debts()
    target = next((d for d in debts if d.id == args.debt_id), None)
    if target is None:
        print(f"Error: Debt ID '{args.debt_id}' not found.", file=sys.stderr)
        return 1

    event = AlignmentEvent(
        id=new_short_id("ka-evt"),
        timestamp=utc_now_iso(),
        project=target.project,
        concept=f"{target.concept} (Debt Paydown)",
        domain=target.domain,
        tier=2,
        status="aligned",
        feynman_score=args.feynman_score,
        rounds=args.rounds,
        first_pass=True,
        anti_buzzword_pass=True,
        remedial_count=0,
        duration_sec=args.duration_sec,
        complexity_weight=4,
        files=target.files,
        intuition_summary=args.intuition or f"Paid down deferred Knowledge Debt {target.id}.",
        engineering_map=args.engineering_map,
        ai_tool=target.ai_tool,
        resolved_debt_id=target.id,
        notes=f"Resolved debt {target.id}",
    )
    ledger.record_event(event)
    ledger.export_markdown(ledger.ledger_path.parent)
    if args.sync_memory:
        try:
            backend = create_backend(args.backend, config, ka_home)
            backend.upsert_event(event)
        except ImportError:
            pass
    print(f"Paid down Knowledge Debt {target.id} via event {event.id} (Feynman {event.feynman_score:.1f}/5).")
    return 0


def _cmd_debt(args: argparse.Namespace) -> int:
    _, _, ledger = _resolve_context(args)
    debts = ledger.load_debts(project=args.project)
    if not args.all:
        debts = [d for d in debts if d.status == "open"]
    if not debts:
        print("No matching Knowledge Debt items.")
        return 0
    for d in debts:
        files = ", ".join(d.files) if d.files else "N/A"
        print(f"[{d.status.upper()}] {d.id} | {d.project} | {d.concept} ({d.domain}) | files: {files}")
        print(f"         Reason: {d.reason}")
    return 0


def _cmd_recall(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    backend = create_backend(args.backend, config, ka_home)
    docs = backend.search(args.query, top_k=args.top_k)
    open_debts = ledger.list_open_debts()
    q_lower = args.query.lower()
    matching_debts = [
        d for d in open_debts if any(tok in f"{d.concept} {d.domain} {d.reason}".lower() for tok in q_lower.split())
    ]

    if args.json:
        print(
            json.dumps(
                {
                    "backend": backend.backend_name,
                    "matches": [
                        {
                            "doc_id": d.doc_id,
                            "concept": d.concept,
                            "domain": d.domain,
                            "project": d.project,
                            "score": d.score,
                            "metadata": d.metadata,
                        }
                        for d in docs
                    ],
                    "open_debts": [d.to_dict() for d in matching_debts],
                },
                indent=2,
            )
        )
        return 0

    print(f"Memory Recall ({backend.backend_name}) for '{args.query}':")
    if not docs:
        print("  No prior aligned concept cards matched.")
    for idx, d in enumerate(docs, start=1):
        score_meta = d.metadata.get("feynman_score", "?")
        print(f"  {idx}. {d.concept} [{d.domain}] (Feynman {score_meta}/5, relevance={d.score})")
    if matching_debts:
        print("\nRelated Open Knowledge Debt:")
        for debt in matching_debts:
            print(f"  - {debt.id}: {debt.concept} ({debt.reason})")
    return 0


def _cmd_attest(args: argparse.Namespace) -> int:
    _, config, ledger = _resolve_context(args)
    events = ledger.load_events(project=args.project)
    open_debts = ledger.list_open_debts(project=args.project)

    human_name = args.human or config.human_steward or "Human Steward"
    human_email = args.email or config.human_email
    ai_tool = args.ai_tool or config.ai_tool
    co_authors = _split_csv(args.co_authors)

    parts: List[str] = []
    svg_content = ""
    try:
        if args.format in {"pr", "both"}:
            parts.append(
                generate_pr_attestation(
                    events=events,
                    open_debts=open_debts,
                    human_name=human_name,
                    human_email=human_email,
                    ai_tool=ai_tool,
                    scope_summary=args.scope_summary,
                    co_authors=co_authors,
                ).rstrip()
            )
        if args.format == "trailers":
            parts.append(
                generate_commit_trailers(
                    events=events,
                    open_debts=open_debts,
                    human_name=human_name,
                    human_email=human_email,
                    ai_tool=ai_tool,
                    co_authors=co_authors,
                )
            )
        if args.format == "svg" or args.svg:
            svg_content = render_apache_certificate_svg(
                events=events,
                open_debts=open_debts,
                human_name=human_name,
                human_email=human_email,
                ai_tool=ai_tool,
                project=args.project,
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.svg:
        svg_path = Path(args.svg)
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(svg_content, encoding="utf-8")
        print(f"Wrote Apache Human Stewardship Certificate SVG to {svg_path}")

    output = svg_content if args.format == "svg" else ("\n".join(parts) + "\n" if parts else "")
    if args.output and output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Wrote Apache Human Endorsement Summary to {out_path}")
    elif output and not (args.format == "svg" and args.svg):
        print(output, end="")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    _, _, ledger = _resolve_context(args)
    events = ledger.load_events(project=args.project)
    debts = ledger.load_debts(project=args.project)
    report = compute_analytics(events, debts)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_terminal_report(report))
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    events = ledger.load_events(project=args.project)
    debts = ledger.load_debts(project=args.project)
    open_debts = [d for d in debts if d.status == "open"]
    report = compute_analytics(events, debts)
    stacks = compute_language_stacks(events, debts)

    human_name = args.human or config.human_steward or "Human Steward"
    human_email = args.email or config.human_email

    if args.svg_dir:
        svg_dir = Path(args.svg_dir)
        svg_dir.mkdir(parents=True, exist_ok=True)
        p1 = svg_dir / f"{args.prefix}growth-curves.svg"
        p2 = svg_dir / f"{args.prefix}debt-and-mastery.svg"
        p3 = svg_dir / f"{args.prefix}language-stacks.svg"
        p4 = svg_dir / f"{args.prefix}apache-certificate.svg"
        p1.write_text(render_growth_curves_svg(report), encoding="utf-8")
        p2.write_text(render_debt_and_mastery_svg(report), encoding="utf-8")
        p3.write_text(render_language_stacks_svg(stacks), encoding="utf-8")
        try:
            cert_svg = render_apache_certificate_svg(
                events=events,
                open_debts=open_debts,
                human_name=human_name,
                human_email=human_email,
                ai_tool=config.ai_tool,
                project=args.project,
            )
            p4.write_text(cert_svg, encoding="utf-8")
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Generated SVGs: {p1}, {p2}, {p3}, {p4}")

    if args.stacks_dir:
        stacks_dir = Path(args.stacks_dir)
        stacks_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for st in stacks:
            sp = stacks_dir / f"{st.slug}.svg"
            sp.write_text(render_single_stack_card_svg(st), encoding="utf-8")
            written.append(str(sp))
        print(f"Generated {len(written)} language stack SVG card(s) in {stacks_dir}")

    if args.html:
        html_path = Path(args.html)
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_html_dashboard(report, events, debts), encoding="utf-8")
        print(f"Generated interactive HTML dashboard: {html_path}")

    if args.gif or args.png:
        gif_path = Path(args.gif) if args.gif else (ka_home / "alignment-journey.gif")
        png_path = Path(args.png) if args.png else None
        render_animated_gif(report, gif_path=gif_path, png_path=png_path)
        print(f"Generated GIF: {gif_path}" + (f" and PNG: {png_path}" if png_path else ""))

    if not any([args.svg_dir, args.stacks_dir, args.html, args.gif, args.png]):
        print(render_terminal_report(report))
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    ledger_out = Path(args.ledger_out)
    ledger = write_demo_ledger(ledger_out)
    events = ledger.load_events()
    debts = ledger.load_debts()
    report = compute_analytics(events, debts)
    stacks = compute_language_stacks(events, debts)

    if args.svg_dir:
        svg_dir = Path(args.svg_dir)
        svg_dir.mkdir(parents=True, exist_ok=True)
        (svg_dir / "demo-growth-curves.svg").write_text(
            render_growth_curves_svg(report), encoding="utf-8"
        )
        (svg_dir / "demo-debt-and-mastery.svg").write_text(
            render_debt_and_mastery_svg(report), encoding="utf-8"
        )
        (svg_dir / "demo-language-stacks.svg").write_text(
            render_language_stacks_svg(stacks), encoding="utf-8"
        )

        # Apache Certificate 1: Clean Verified Earned Sign-Off (storage-engine)
        se_events = [e for e in events if e.project == "storage-engine"]
        se_open = [d for d in debts if d.project == "storage-engine" and d.status == "open"]
        (svg_dir / "demo-apache-certificate.svg").write_text(
            render_apache_certificate_svg(
                events=se_events,
                open_debts=se_open,
                human_name="mola",
                human_email="229602071+Mola-maker@users.noreply.github.com",
                ai_tool="Claude Code",
                project="storage-engine",
            ),
            encoding="utf-8",
        )

        # Apache Certificate 2: Debt-Disclosed Review Focus (rag-service)
        rag_events = [e for e in events if e.project == "rag-service"]
        rag_open = [d for d in debts if d.project == "rag-service" and d.status == "open"]
        (svg_dir / "demo-apache-certificate-debt.svg").write_text(
            render_apache_certificate_svg(
                events=rag_events,
                open_debts=rag_open,
                human_name="mola",
                human_email="229602071+Mola-maker@users.noreply.github.com",
                ai_tool="Cursor",
                project="rag-service",
                title="Human Stewardship Certificate (Debt Disclosed)",
            ),
            encoding="utf-8",
        )

    if args.stacks_dir:
        stacks_dir = Path(args.stacks_dir)
        stacks_dir.mkdir(parents=True, exist_ok=True)
        for st in stacks:
            (stacks_dir / f"{st.slug}.svg").write_text(
                render_single_stack_card_svg(st), encoding="utf-8"
            )

    if args.html:
        html_path = Path(args.html)
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_html_dashboard(report, events, debts), encoding="utf-8")
    if args.gif or args.png:
        gif_path = Path(args.gif) if args.gif else (Path(args.svg_dir or ".") / "demo-alignment-journey.gif")
        png_path = Path(args.png) if args.png else None
        render_animated_gif(report, gif_path=gif_path, png_path=png_path)

    print(render_terminal_report(report))
    return 0


def _cmd_export_obsidian(args: argparse.Namespace) -> int:
    ka_home, config, ledger = _resolve_context(args)
    if args.vault:
        config.obsidian_vault_path = str(Path(args.vault).expanduser())
    backend = create_backend("obsidian", config, ka_home)
    events = ledger.load_events(project=args.project)
    for evt in events:
        backend.upsert_event(evt)
    bundle_dir = Path(args.bundle_dir)
    files = backend.export_bundle(bundle_dir)
    print(f"Exported {len(events)} concept notes to Obsidian vault and {len(files)} bundle file(s) in {bundle_dir}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--home", default=argparse.SUPPRESS, help="Explicit Knowledge Alignment storage directory.")
    common.add_argument(
        "--scope",
        choices=["auto", "global", "project"],
        default=argparse.SUPPRESS,
        help="Storage scope: project (.knowledge-alignment/) or global (~/.knowledge-alignment/).",
    )
    common.add_argument("--ledger", default=argparse.SUPPRESS, help="Explicit path to ledger.jsonl.")

    parser = argparse.ArgumentParser(
        prog="ka",
        description="Knowledge Alignment CLI: Reverse grill-me verification, RAG memory, Apache endorsement & analytics.",
        parents=[common],
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", parents=[common], help="Initialize Knowledge Alignment storage & backend config.")
    p_init.add_argument("--backend", choices=list(SUPPORTED_BACKENDS), default="local")
    p_init.add_argument("--obsidian-vault", default="")
    p_init.add_argument("--project", default="")
    p_init.add_argument("--ai-tool", default="")
    p_init.add_argument("--human", default="")
    p_init.add_argument("--email", default="")
    p_init.set_defaults(func=_cmd_init)

    p_log = sub.add_parser("log", parents=[common], help="Record a completed Knowledge Alignment session.")
    p_log.add_argument("--project", default="")
    p_log.add_argument("--concept", required=True)
    p_log.add_argument("--domain", default="architecture")
    p_log.add_argument("--tier", type=int, choices=[1, 2], default=2)
    p_log.add_argument("--feynman-score", type=float, required=True)
    p_log.add_argument("--rounds", type=int, default=2)
    p_log.add_argument("--first-pass", action=argparse.BooleanOptionalAction, default=True)
    p_log.add_argument("--anti-buzzword-pass", action=argparse.BooleanOptionalAction, default=True)
    p_log.add_argument("--remedial-count", type=int, default=0)
    p_log.add_argument("--duration-sec", type=int, default=120)
    p_log.add_argument("--complexity", type=int, default=3)
    p_log.add_argument("--reused", default="")
    p_log.add_argument("--files", default="")
    p_log.add_argument("--intuition", default="")
    p_log.add_argument("--engineering-map", default="")
    p_log.add_argument("--ai-tool", default="")
    p_log.add_argument("--notes", default="")
    p_log.add_argument("--resolved-debt-id", default=None)
    p_log.add_argument("--language", default="")
    p_log.add_argument("--backend", default=None)
    p_log.add_argument("--sync-memory", action=argparse.BooleanOptionalAction, default=True)
    p_log.set_defaults(func=_cmd_log)

    p_defer = sub.add_parser("defer", parents=[common], help="Log an explicit skip/deferral as Knowledge Debt.")
    p_defer.add_argument("--project", default="")
    p_defer.add_argument("--concept", required=True)
    p_defer.add_argument("--domain", default="architecture")
    p_defer.add_argument("--reason", required=True)
    p_defer.add_argument("--files", default="")
    p_defer.add_argument("--ai-tool", default="")
    p_defer.add_argument("--language", default="")
    p_defer.set_defaults(func=_cmd_defer)

    p_pay = sub.add_parser("paydown", parents=[common], help="Pay down an open Knowledge Debt item.")
    p_pay.add_argument("--debt-id", required=True)
    p_pay.add_argument("--feynman-score", type=float, default=4.5)
    p_pay.add_argument("--rounds", type=int, default=2)
    p_pay.add_argument("--duration-sec", type=int, default=120)
    p_pay.add_argument("--intuition", default="")
    p_pay.add_argument("--engineering-map", default="")
    p_pay.add_argument("--backend", default=None)
    p_pay.add_argument("--sync-memory", action=argparse.BooleanOptionalAction, default=True)
    p_pay.set_defaults(func=_cmd_paydown)

    p_debt = sub.add_parser("debt", parents=[common], help="Inspect open or resolved Knowledge Debt.")
    p_debt.add_argument("--project", default=None)
    p_debt.add_argument("--all", action="store_true", help="Include resolved debt items.")
    p_debt.set_defaults(func=_cmd_debt)

    p_rec = sub.add_parser("recall", parents=[common], help="Search mastered concepts and open debt via active RAG backend.")
    p_rec.add_argument("--query", required=True)
    p_rec.add_argument("--top-k", type=int, default=5)
    p_rec.add_argument("--backend", default=None)
    p_rec.add_argument("--json", action="store_true")
    p_rec.set_defaults(func=_cmd_recall)

    p_att = sub.add_parser("attest", parents=[common], help="Emit an Apache-style Human Endorsement Summary, trailers, and SVG certificate.")
    p_att.add_argument("--project", default=None)
    p_att.add_argument("--ai-tool", default="")
    p_att.add_argument("--human", default="")
    p_att.add_argument("--email", default="")
    p_att.add_argument("--scope-summary", default="")
    p_att.add_argument("--co-authors", default="")
    p_att.add_argument("--format", choices=["pr", "trailers", "both", "svg"], default="both")
    p_att.add_argument("--output", default="")
    p_att.add_argument("--svg", default="", help="Write Apache Human Stewardship Certificate SVG to this path.")
    p_att.set_defaults(func=_cmd_attest)

    p_rep = sub.add_parser("report", parents=[common], help="Print quantified analytics and terminal sparklines.")
    p_rep.add_argument("--project", default=None)
    p_rep.add_argument("--json", action="store_true")
    p_rep.set_defaults(func=_cmd_report)

    p_ren = sub.add_parser("render", parents=[common], help="Render animated SVGs, stack cards, HTML dashboard, and GIF/PNG.")
    p_ren.add_argument("--project", default=None)
    p_ren.add_argument("--svg-dir", default="")
    p_ren.add_argument("--stacks-dir", default="", help="Directory to export per-language SVG badge cards.")
    p_ren.add_argument("--human", default="", help="Steward name for Apache certificate SVG.")
    p_ren.add_argument("--email", default="", help="Steward email for Apache certificate SVG.")
    p_ren.add_argument("--html", default="")
    p_ren.add_argument("--gif", default="")
    p_ren.add_argument("--png", default="")
    p_ren.add_argument("--prefix", default="")
    p_ren.set_defaults(func=_cmd_render)

    p_demo = sub.add_parser("demo", parents=[common], help="Generate sample 16-session ledger and showcase visual assets.")
    p_demo.add_argument("--ledger-out", default="examples/demo-ledger.jsonl")
    p_demo.add_argument("--svg-dir", default="assets")
    p_demo.add_argument("--stacks-dir", default="assets/stacks")
    p_demo.add_argument("--html", default="assets/demo-dashboard.html")
    p_demo.add_argument("--gif", default="assets/demo-alignment-journey.gif")
    p_demo.add_argument("--png", default="assets/demo-summary.png")
    p_demo.set_defaults(func=_cmd_demo)

    p_obs = sub.add_parser("export-obsidian", parents=[common], help="Export concept cards to Obsidian vault and NotebookLM/QMD bundle.")
    p_obs.add_argument("--project", default=None)
    p_obs.add_argument("--vault", default="")
    p_obs.add_argument("--bundle-dir", required=True)
    p_obs.set_defaults(func=_cmd_export_obsidian)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
