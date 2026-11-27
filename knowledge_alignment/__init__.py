"""Knowledge Alignment: Developer-AI comprehension verification and analytics."""

from .analytics import AnalyticsReport, compute_analytics
from .config import AlignmentConfig, resolve_ka_home
from .ledger import AlignmentLedger
from .models import AlignmentEvent, KnowledgeDebtItem, MemoryDocument
from .provenance import (
    generate_commit_trailers,
    generate_pr_attestation,
    validate_human_attribution,
)
from .stacks import (
    LanguageStackSummary,
    compute_language_stacks,
    infer_language_stack,
)

__version__ = "0.1.0"

__all__ = [
    "AlignmentConfig",
    "AlignmentEvent",
    "AlignmentLedger",
    "AnalyticsReport",
    "KnowledgeDebtItem",
    "LanguageStackSummary",
    "MemoryDocument",
    "__version__",
    "compute_analytics",
    "compute_language_stacks",
    "generate_commit_trailers",
    "generate_pr_attestation",
    "infer_language_stack",
    "resolve_ka_home",
    "validate_human_attribution",
]
