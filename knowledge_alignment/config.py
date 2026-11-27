"""Configuration resolution for global vs. project-scoped storage."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


DEFAULT_HOME_DIRNAME = ".knowledge-alignment"
SUPPORTED_BACKENDS = ("local", "obsidian", "chroma", "lancedb", "mem0")


def resolve_ka_home(
    scope: str = "auto",
    cwd: Optional[Path] = None,
    explicit_home: Optional[Path] = None,
) -> Path:
    """Resolve the active Knowledge Alignment data directory.

    Precedence:
      1. `explicit_home` argument
      2. `KA_HOME` environment variable (unless `scope == "project"`)
      3. Project-local `.knowledge-alignment/` if `scope == "project"` or when present in `cwd`
      4. User global `~/.knowledge-alignment/`
    """
    work_dir = (cwd or Path.cwd()).resolve()
    if explicit_home is not None:
        return Path(explicit_home).expanduser().resolve()

    if scope == "project":
        return (work_dir / DEFAULT_HOME_DIRNAME).resolve()

    env_home = os.environ.get("KA_HOME")
    if env_home and scope != "global":
        return Path(env_home).expanduser().resolve()

    if scope == "auto":
        local_dir = work_dir / DEFAULT_HOME_DIRNAME
        if local_dir.exists():
            return local_dir.resolve()

    return (Path.home() / DEFAULT_HOME_DIRNAME).resolve()


@dataclass
class AlignmentConfig:
    """Persistent configuration stored in `<ka_home>/config.json`."""

    backend: str = "local"
    scope: str = "global"
    default_project: str = "default"
    ai_tool: str = "AI Coding Harness"
    human_steward: str = ""
    human_email: str = ""
    obsidian_vault_path: str = ""
    obsidian_subfolder: str = "Knowledge-Alignment"
    chroma_path: str = ""
    lancedb_path: str = ""
    mem0_user_id: str = "developer"
    extra: Dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if self.backend not in SUPPORTED_BACKENDS:
            raise ValueError(
                f"Unsupported backend '{self.backend}'. Choose from: {', '.join(SUPPORTED_BACKENDS)}"
            )

    @classmethod
    def load(cls, ka_home: Path) -> "AlignmentConfig":
        config_path = ka_home / "config.json"
        if not config_path.exists():
            return cls(
                chroma_path=str(ka_home / "vector_stores" / "chroma"),
                lancedb_path=str(ka_home / "vector_stores" / "lancedb"),
            )
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        known_fields = {
            "backend",
            "scope",
            "default_project",
            "ai_tool",
            "human_steward",
            "human_email",
            "obsidian_vault_path",
            "obsidian_subfolder",
            "chroma_path",
            "lancedb_path",
            "mem0_user_id",
        }
        kwargs = {k: raw[k] for k in known_fields if k in raw}
        extra = {k: v for k, v in raw.items() if k not in known_fields and k != "extra"}
        if isinstance(raw.get("extra"), dict):
            extra.update(raw["extra"])
        cfg = cls(**kwargs, extra=extra)
        if not cfg.chroma_path:
            cfg.chroma_path = str(ka_home / "vector_stores" / "chroma")
        if not cfg.lancedb_path:
            cfg.lancedb_path = str(ka_home / "vector_stores" / "lancedb")
        return cfg

    def save(self, ka_home: Path) -> Path:
        self.validate()
        ka_home.mkdir(parents=True, exist_ok=True)
        config_path = ka_home / "config.json"
        config_path.write_text(json.dumps(asdict(self), indent=2) + "\n", encoding="utf-8")
        return config_path
