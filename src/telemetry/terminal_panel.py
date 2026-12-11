"""Live Rich terminal side-panel monitor for the workflow JSONL event stream."""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
from pathlib import Path
from typing import get_args

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.telemetry.event_bus import StageName, WorkflowEvent, default_events_path

_VALID_STAGES = set(get_args(StageName))
_MAX_VISIBLE_EVENTS = 18

STAGE_STYLES: dict[str, str] = {
    "init": "cyan",
    "plan": "blue",
    "code": "magenta",
    "screenshot": "yellow",
    "critique": "bright_cyan",
    "done": "bold green",
    "error": "bold red",
}


def _read_recent_events(events_path: Path, limit: int = _MAX_VISIBLE_EVENTS) -> list[WorkflowEvent]:
    """Read the last `limit` valid events, skipping partial lines from concurrent writes."""
    if not events_path.exists():
        return []

    try:
        lines = events_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []

    events: list[WorkflowEvent] = []
    for raw_line in lines[-limit:]:
        line = raw_line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue

        if not isinstance(data, dict):
            continue
        stage = data.get("stage")
        milestone = data.get("milestone")
        detail = data.get("detail")
        ts = data.get("ts")
        if (
            stage not in _VALID_STAGES
            or not isinstance(milestone, str)
            or not isinstance(detail, str)
            or not isinstance(ts, (int, float))
        ):
            continue

        events.append(
            WorkflowEvent(
                milestone=milestone,
                stage=stage,
                detail=detail,
                ts=float(ts),
            )
        )
    return events


def _render_panel(events: list[WorkflowEvent], events_path: Path) -> Panel:
    """Build a Rich Panel containing a color-coded table of recent workflow events."""
    table = Table(expand=True, box=None, padding=(0, 1))
    table.add_column("Time", style="dim", width=8, no_wrap=True)
    table.add_column("MS", style="bold white", width=4, no_wrap=True)
    table.add_column("Stage", width=11, no_wrap=True)
    table.add_column("Detail", ratio=1)

    if not events:
        table.add_row("--:--:--", "--", Text("waiting", style="dim"), "Waiting for workflow events...")
    else:
        for event in events:
            timestamp = datetime.fromtimestamp(event.ts).strftime("%H:%M:%S")
            stage_style = STAGE_STYLES.get(event.stage, "white")
            table.add_row(
                timestamp,
                event.milestone,
                Text(event.stage, style=stage_style),
                event.detail,
            )

    return Panel(
        table,
        title="[bold cyan]inside-human-body[/] · Workflow Monitor",
        subtitle=f"[dim]{events_path}[/]",
        border_style="cyan",
    )


def watch_workflow(
    events_path: Path | None = None,
    poll_interval: float = 0.25,
) -> None:
    """Poll the JSONL event stream and render live updates until interrupted."""
    target = (events_path if events_path is not None else default_events_path()).resolve()
    console = Console()
    refresh_hz = max(1, int(round(1.0 / max(poll_interval, 0.05))))

    with Live(
        _render_panel(_read_recent_events(target), target),
        console=console,
        refresh_per_second=refresh_hz,
    ) as live:
        try:
            while True:
                events = _read_recent_events(target)
                live.update(_render_panel(events, target))
                time.sleep(poll_interval)
        except KeyboardInterrupt:
            pass


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live workflow monitor for inside-human-body.")
    parser.add_argument(
        "--events-path",
        type=Path,
        default=None,
        help="Path to the JSONL event stream (defaults to EVENTS_LOG_PATH).",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=0.25,
        help="Polling interval in seconds (default: 0.25).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    watch_workflow(events_path=args.events_path, poll_interval=args.poll_interval)
