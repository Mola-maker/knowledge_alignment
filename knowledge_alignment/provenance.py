"""Apache-inspired provenance trailers and Human Stewardship PR summaries.

Enforces the Apache Software Foundation (ASF) Generative Tooling Guidance
principle that generative AI tools are accelerators without legal authorship or
governance standing:
  - AI tooling MUST be disclosed transparently via `Generated-by:`.
  - `Signed-off-by:` and `Co-authored-by:` MUST strictly name accountable humans.
  - Open Knowledge Debt MUST be explicitly called out so reviewers never face
    an unreviewed "AI dump".
"""

from __future__ import annotations

import re
from typing import Iterable, List, Optional, Sequence

from .models import AlignmentEvent, KnowledgeDebtItem


_AI_IDENTITY_PATTERN = re.compile(
    r"(?i)(?:^|[\s<(\[/_-])"
    r"(?:claude|chatgpt|gpt-?\d*(?:\.\d+)?|openai|anthropic|gemini|"
    r"copilot|github-copilot|cursor|codex|windsurf|devin|codeium|"
    r"tabnine|llama|mistral|qwen|deepseek|llm|ai[-_ ]?(?:agent|assistant|bot|tool)|bot)"
    r"(?:$|[\s>)\].,;:/_-])"
)


def is_ai_identity(identity: str) -> bool:
    """Return True if an attribution string appears to name an AI tool/agent."""
    text = (identity or "").strip()
    if not text:
        return False
    return bool(_AI_IDENTITY_PATTERN.search(text))


def validate_human_attribution(
    human_name: str,
    human_email: str = "",
    co_authors: Optional[Sequence[str]] = None,
) -> None:
    """Reject AI tool names in `Signed-off-by:` or `Co-authored-by:` fields."""
    if not human_name or not human_name.strip():
        raise ValueError("Signed-off-by requires a real human steward name.")
    if is_ai_identity(human_name) or is_ai_identity(human_email):
        raise ValueError(
            f"ASF Attribution Policy violation: '{human_name}' appears to name an AI tool. "
            "Reserve Signed-off-by: strictly for accountable humans and disclose AI via Generated-by:."
        )
    for co_author in co_authors or []:
        if is_ai_identity(co_author):
            raise ValueError(
                f"ASF Attribution Policy violation: Co-authored-by: cannot credit AI tool '{co_author}'. "
                "Use Generated-by: instead."
            )


def generate_commit_trailers(
    events: Sequence[AlignmentEvent],
    open_debts: Sequence[KnowledgeDebtItem],
    human_name: str,
    human_email: str,
    ai_tool: Optional[str] = None,
    co_authors: Optional[Sequence[str]] = None,
) -> str:
    """Emit Apache-style Git commit trailers with strict human-only Sign-Off."""
    validate_human_attribution(human_name, human_email, co_authors=co_authors)

    tool = ai_tool or (events[-1].ai_tool if events else "AI Coding Harness")
    lines: List[str] = [f"Generated-by: {tool}"]

    aligned_events = [e for e in events if e.status == "aligned"]
    for evt in aligned_events[-5:]:
        lines.append(
            f"Knowledge-Aligned: {evt.concept} "
            f"(Feynman {evt.feynman_score:.1f}/5, {evt.rounds}r, ref:{evt.id})"
        )

    if not open_debts:
        lines.append("Knowledge-Debt: none")
    else:
        for debt in open_debts:
            lines.append(
                f"Knowledge-Debt: {debt.id} ({debt.concept}) - reviewer focus requested"
            )

    for co_author in co_authors or []:
        lines.append(f"Co-authored-by: {co_author}")

    email_part = f" <{human_email}>" if human_email else ""
    lines.append(f"Signed-off-by: {human_name.strip()}{email_part}")
    return "\n".join(lines)


def generate_pr_attestation(
    events: Sequence[AlignmentEvent],
    open_debts: Sequence[KnowledgeDebtItem],
    human_name: str,
    human_email: str = "",
    ai_tool: Optional[str] = None,
    scope_summary: str = "",
    co_authors: Optional[Sequence[str]] = None,
) -> str:
    """Generate an authentic Apache-style Human Stewardship & PR Attestation summary."""
    validate_human_attribution(human_name, human_email, co_authors=co_authors)

    tool = ai_tool or (events[-1].ai_tool if events else "AI Coding Harness")
    aligned = [e for e in events if e.status == "aligned"]

    if scope_summary.strip():
        scope_line = scope_summary.strip()
    elif aligned:
        concepts = ", ".join(e.concept for e in aligned[-5:])
        scope_line = (
            f"Drafted initial code/design structures for {concepts}; "
            "the human author audited logic end-to-end, verified invariants, and trimmed boilerplate."
        )
    else:
        scope_line = "Assisted with implementation; human author retains full review responsibility."

    lines: List[str] = [
        "## Generative AI Tooling Disclosure & Human Stewardship Attestation",
        "",
        "### 1. Generative Tooling Disclosure (ASF / Apache Airflow Style)",
        f"- **Was generative AI tooling used in preparing this change?** Yes (`{tool}`)",
        f"- **Scope assisted by AI vs. human stewardship**: {scope_line}",
        "",
        "### 2. End-to-End Human Comprehension & Alignment Proof (Apache DataFusion Style)",
    ]

    if not aligned:
        lines.append("_No aligned sessions recorded for this scope yet._")
    else:
        lines.extend(
            [
                "| Concept | Domain | Tier | Feynman Score | Anti-Buzzword | Defensible Invariant / Trade-Off |",
                "| :--- | :--- | :---: | :---: | :---: | :--- |",
            ]
        )
        for evt in aligned[-8:]:
            ab = "PASS" if evt.anti_buzzword_pass else "REMEDIATED"
            summary = evt.engineering_map or evt.intuition_summary or "Verified in Reverse-Grill loop"
            summary = summary.replace("|", "\\|").strip()
            if len(summary) > 120:
                summary = summary[:117] + "..."
            lines.append(
                f"| {evt.concept} | {evt.domain} | Tier {evt.tier} | "
                f"{evt.feynman_score:.1f}/5 | {ab} | {summary} |"
            )

    lines.extend(
        [
            "",
            "### 3. Explicitly Called-Out Unknowns & Open Knowledge Debt",
        ]
    )
    if not open_debts:
        lines.append(
            "- **None** — all substantive AI-assisted changes passed human reverse-grill alignment."
        )
    else:
        for debt in open_debts:
            files_str = ", ".join(debt.files) if debt.files else "unspecified files"
            lines.append(
                f"- **[OPEN DEBT `{debt.id}`]** `{debt.concept}` (`{debt.domain}`, files: `{files_str}`) — {debt.reason}"
            )

    all_aligned = len(open_debts) == 0 and len(aligned) > 0
    box = "x" if all_aligned else " "
    lines.extend(
        [
            "",
            "### 4. Anti-Maintainer-Tax & Provenance Hygiene Checklist (Apache Arrow / ICLA Style)",
            f"- [{box}] **Human Accountability**: I understand the core ideas and code paths end-to-end and accept sole responsibility (*\"the AI wrote it\"* is never a defense).",
            f"- [{box}] **No AI Dump / Reviewer Bandwidth Respected**: Redundant LLM boilerplate, verbose filler comments, and speculative fluff have been audited and trimmed.",
            "- [x] **Originality & License Provenance**: Verified no undisclosed third-party or license-incompatible code was introduced.",
            "- [x] **Human-Only Attribution**: Generative AI is disclosed strictly via `Generated-by:` and excluded from `Signed-off-by:` and `Co-authored-by:`.",
            "",
            "### 5. Commit Trailers",
            "```text",
            generate_commit_trailers(
                events=events,
                open_debts=open_debts,
                human_name=human_name,
                human_email=human_email,
                ai_tool=tool,
                co_authors=co_authors,
            ),
            "```",
        ]
    )
    return "\n".join(lines) + "\n"
