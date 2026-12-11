"""JSONL telemetry event bus for streaming agent workflow progress."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

StageName = Literal["init", "plan", "code", "screenshot", "critique", "done", "error"]

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent


@dataclass(frozen=True, slots=True)
class WorkflowEvent:
    """Single workflow telemetry record serialized to the JSONL event stream."""

    milestone: str
    stage: StageName
    detail: str
    ts: float


def default_events_path() -> Path:
    """Resolve the telemetry JSONL path from EVENTS_LOG_PATH or default output location."""
    raw = Path(os.environ.get("EVENTS_LOG_PATH", "output/events.jsonl")).expanduser()
    return raw.resolve() if raw.is_absolute() else (_REPO_ROOT / raw).resolve()


def reset_event_stream(events_path: Path | None = None) -> Path:
    """Create or truncate the telemetry JSONL log file and return its path."""
    target = (events_path if events_path is not None else default_events_path()).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("", encoding="utf-8")
    return target


def emit_event(
    stage: StageName,
    detail: str,
    milestone: str = "M1",
    events_path: Path | None = None,
) -> WorkflowEvent:
    """Append a structured WorkflowEvent line to the JSONL stream."""
    target = (events_path if events_path is not None else default_events_path()).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    event = WorkflowEvent(
        milestone=milestone,
        stage=stage,
        detail=detail,
        ts=time.time(),
    )
    payload = json.dumps(asdict(event), ensure_ascii=False)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(f"{payload}\n")
    return event
