"""Multi-language stack classification, inference, and mastery analytics."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .models import AlignmentEvent, KnowledgeDebtItem


@dataclass(frozen=True)
class LanguageSpec:
    """Visual and matching metadata for a programming language stack."""

    name: str
    slug: str
    code: str
    color: str
    accent: str
    extensions: Tuple[str, ...]
    aliases: Tuple[str, ...]


LANGUAGE_CATALOG: Tuple[LanguageSpec, ...] = (
    LanguageSpec(
        name="Python",
        slug="python",
        code="PY",
        color="#3776AB",
        accent="#FFD43B",
        extensions=(".py", ".pyi"),
        aliases=("python", "py", "python3"),
    ),
    LanguageSpec(
        name="Rust",
        slug="rust",
        code="RS",
        color="#F74C00",
        accent="#FDBA74",
        extensions=(".rs",),
        aliases=("rust", "rs"),
    ),
    LanguageSpec(
        name="Go",
        slug="go",
        code="GO",
        color="#00ADD8",
        accent="#7DD3FC",
        extensions=(".go",),
        aliases=("go", "golang"),
    ),
    LanguageSpec(
        name="TypeScript",
        slug="typescript",
        code="TS",
        color="#3178C6",
        accent="#60A5FA",
        extensions=(".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"),
        aliases=("typescript", "ts", "javascript", "js", "node"),
    ),
    LanguageSpec(
        name="C++",
        slug="cpp",
        code="C++",
        color="#00599C",
        accent="#38BDF8",
        extensions=(".cpp", ".cc", ".cxx", ".hpp", ".h", ".c"),
        aliases=("c++", "cpp", "cxx", "c"),
    ),
    LanguageSpec(
        name="Java",
        slug="java",
        code="JVM",
        color="#E76F00",
        accent="#FB923C",
        extensions=(".java", ".kt", ".kts", ".scala"),
        aliases=("java", "jvm", "kotlin", "scala"),
    ),
    LanguageSpec(
        name="SQL",
        slug="sql",
        code="SQL",
        color="#336791",
        accent="#818CF8",
        extensions=(".sql",),
        aliases=("sql", "postgres", "sqlite"),
    ),
    LanguageSpec(
        name="Shell",
        slug="shell",
        code="SH",
        color="#4EAA25",
        accent="#4ADE80",
        extensions=(".sh", ".bash", ".zsh", ".tf", ".yml", ".yaml"),
        aliases=("shell", "bash", "sh", "zsh", "yaml"),
    ),
)

_FALLBACK_SPEC = LanguageSpec(
    name="General",
    slug="general",
    code="GEN",
    color="#64748B",
    accent="#94A3B8",
    extensions=(),
    aliases=("general", "other"),
)

_BY_ALIAS: Dict[str, LanguageSpec] = {}
_BY_EXT: Dict[str, LanguageSpec] = {}
for _spec in LANGUAGE_CATALOG:
    for _alias in _spec.aliases:
        _BY_ALIAS[_alias] = _spec
    for _ext in _spec.extensions:
        _BY_EXT[_ext] = _spec


def get_language_spec(name: str) -> LanguageSpec:
    """Lookup LanguageSpec by display name or alias."""
    key = (name or "").strip().lower()
    return _BY_ALIAS.get(key, _FALLBACK_SPEC)


def normalize_language_alias(name: str) -> str:
    """Normalize a user-supplied language name or alias to canonical display name."""
    key = (name or "").strip().lower()
    if not key:
        return ""
    spec = _BY_ALIAS.get(key)
    return spec.name if spec else name.strip()


def infer_language_stack(files: Iterable[str], explicit_language: str = "") -> LanguageSpec:
    """Resolve LanguageSpec from explicit tag first, then touched file extensions."""
    if explicit_language and explicit_language.strip():
        spec = _BY_ALIAS.get(explicit_language.strip().lower())
        if spec is not None:
            return spec
    for filepath in files:
        ext = Path(str(filepath).strip()).suffix.lower()
        if ext in _BY_EXT:
            return _BY_EXT[ext]
    return _FALLBACK_SPEC


@dataclass
class LanguageStackSummary:
    """Aggregated comprehension and debt metrics for one programming language stack."""

    language: str
    slug: str
    code: str
    color: str
    accent: str
    session_count: int
    aligned_count: int
    open_debt_count: int
    avg_feynman_score: float
    first_pass_rate: float
    mastery_score: float
    comprehension_coverage: float
    top_concepts: List[str] = field(default_factory=list)


def compute_language_stacks(
    events: Sequence[AlignmentEvent],
    debts: Optional[Sequence[KnowledgeDebtItem]] = None,
) -> List[LanguageStackSummary]:
    """Group events and open Knowledge Debt into language-stack mastery summaries."""
    debt_list = list(debts or [])
    grouped: Dict[str, List[AlignmentEvent]] = {}
    specs: Dict[str, LanguageSpec] = {}

    for evt in events:
        spec = infer_language_stack(evt.files, explicit_language=evt.language)
        grouped.setdefault(spec.name, []).append(evt)
        specs[spec.name] = spec

    open_debt_by_lang: Dict[str, int] = {}
    for d in debt_list:
        if d.status != "open":
            continue
        spec = infer_language_stack(d.files)
        open_debt_by_lang[spec.name] = open_debt_by_lang.get(spec.name, 0) + 1

    summaries: List[LanguageStackSummary] = []
    for lang_name, lang_events in grouped.items():
        spec = specs[lang_name]
        aligned = [e for e in lang_events if e.status == "aligned"]
        n_aligned = len(aligned)
        open_debt = open_debt_by_lang.get(lang_name, 0)

        if n_aligned > 0:
            avg_feynman = sum(e.feynman_score for e in aligned) / n_aligned
            fp_rate = sum(1 for e in aligned if e.first_pass) / n_aligned
            maturity = min(1.0, 0.65 + 0.15 * n_aligned)
            mastery = 100.0 * (0.70 * (avg_feynman / 5.0) + 0.30 * fp_rate) * maturity
        else:
            avg_feynman = 0.0
            fp_rate = 0.0
            mastery = 0.0

        denom = n_aligned + open_debt
        coverage = (100.0 * n_aligned / denom) if denom > 0 else 0.0

        sorted_aligned = sorted(
            aligned, key=lambda e: (e.feynman_score, e.timestamp), reverse=True
        )
        seen: set[str] = set()
        top_concepts: List[str] = []
        for evt in sorted_aligned:
            if evt.concept not in seen:
                seen.add(evt.concept)
                top_concepts.append(evt.concept)
            if len(top_concepts) >= 3:
                break

        summaries.append(
            LanguageStackSummary(
                language=spec.name,
                slug=spec.slug,
                code=spec.code,
                color=spec.color,
                accent=spec.accent,
                session_count=len(lang_events),
                aligned_count=n_aligned,
                open_debt_count=open_debt,
                avg_feynman_score=round(avg_feynman, 2),
                first_pass_rate=round(100.0 * fp_rate, 1),
                mastery_score=round(mastery, 1),
                comprehension_coverage=round(coverage, 1),
                top_concepts=top_concepts,
            )
        )

    summaries.sort(key=lambda s: (s.mastery_score, s.aligned_count), reverse=True)
    return summaries
