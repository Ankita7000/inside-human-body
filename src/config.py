"""Configuration helpers and canonical project paths for inside-human-body."""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from google.antigravity import CompactionConfig, LocalOpenAIAgentConfig
from google.antigravity.types import BudgetConfig

DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"
DEFAULT_OLLAMA_MODEL = "qwen3:30b-a3b"
DEFAULT_COMPACTION_TOKEN_THRESHOLD = 24000
DEFAULT_MAX_MODEL_CALLS = 30


def _resolve_path(env_var: str, default: str, base: Path) -> Path:
    raw = Path(os.environ.get(env_var, default)).expanduser()
    return raw.resolve() if raw.is_absolute() else (base / raw).resolve()


def project_paths(root: Path | str | None = None) -> dict[str, Path]:
    """Return resolved project paths, honoring environment variable overrides."""
    repo_root = (
        Path(root).expanduser().resolve()
        if root is not None
        else Path(__file__).resolve().parent.parent
    )
    output_html = _resolve_path("OUTPUT_HTML_PATH", "output/index.html", repo_root)

    return {
        "root": repo_root,
        "reference_image": _resolve_path(
            "REFERENCE_IMAGE_PATH", "assets/anatomy_reference.png", repo_root
        ),
        "output_dir": output_html.parent.resolve(),
        "output_html": output_html,
        "screenshots_dir": _resolve_path(
            "SCREENSHOT_DIR", "output/screenshots", repo_root
        ),
        "events_log": _resolve_path("EVENTS_LOG_PATH", "output/events.jsonl", repo_root),
    }


def build_agent_config(
    system_instructions: str,
    tools: Sequence[Callable[..., Any]] | None = None,
    workspace_dir: Path | str | None = None,
) -> LocalOpenAIAgentConfig:
    """Build a LocalOpenAIAgentConfig wired to local Ollama with compaction and budget limits."""
    model = os.environ.get("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
    base_url = os.environ.get("OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL)
    raw_threshold = os.environ.get(
        "COMPACTION_TOKEN_THRESHOLD", str(DEFAULT_COMPACTION_TOKEN_THRESHOLD)
    )
    token_threshold = int(raw_threshold)

    resolved_workspace = (
        Path(workspace_dir).expanduser().resolve()
        if workspace_dir is not None
        else project_paths()["root"]
    )

    # google-antigravity>=0.1.18 caps agent turns via BudgetConfig.max_model_calls.
    return LocalOpenAIAgentConfig(
        model=model,
        base_url=base_url,
        system_instructions=system_instructions,
        tools=list(tools) if tools is not None else [],
        workspaces=[str(resolved_workspace)],
        compaction_config=CompactionConfig(token_threshold=token_threshold),
        budget_config=BudgetConfig(max_model_calls=DEFAULT_MAX_MODEL_CALLS),
    )
