"""CLI entrypoint and async runner for Milestone 1 using local Ollama via Antigravity."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from google.antigravity import Agent

from src.agent.prompts import MILESTONE_1_PROMPT, SYSTEM_INSTRUCTIONS
from src.config import build_agent_config, project_paths
from src.telemetry.event_bus import StageName, emit_event, reset_event_stream
from src.tools.webgl_screenshot import capture_webgl_screenshot


def _load_dotenv(env_path: Path) -> None:
    """Populate os.environ from .env without overriding already-exported variables."""
    if not env_path.exists():
        return

    try:
        from dotenv import load_dotenv
    except ImportError:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)
    else:
        load_dotenv(dotenv_path=env_path, override=False)


def log_step(stage: StageName, detail: str) -> str:
    """Record a Milestone 1 telemetry event for the live workflow monitor."""
    event = emit_event(stage=stage, detail=detail, milestone="M1")
    return f"Logged [{event.milestone}] {event.stage}: {event.detail}"


async def run_milestone_1() -> None:
    """Run the Milestone 1 build-and-critique agent loop against local Ollama."""
    paths = project_paths()
    _load_dotenv(paths["root"] / ".env")
    os.environ["WORKFLOW_MILESTONE"] = "M1"

    reset_event_stream()
    emit_event("init", "Starting Milestone 1 agent run", milestone="M1")

    config = build_agent_config(
        system_instructions=SYSTEM_INSTRUCTIONS,
        tools=[capture_webgl_screenshot, log_step],
    )

    try:
        async with Agent(config) as agent:
            response = await agent.chat(MILESTONE_1_PROMPT)
            async for token in response:
                sys.stdout.write(token)
                sys.stdout.flush()
            print()

        emit_event("done", "Milestone 1 agent run completed", milestone="M1")
    except Exception as exc:
        emit_event("error", f"Milestone 1 failed: {exc}", milestone="M1")
        raise


if __name__ == "__main__":
    asyncio.run(run_milestone_1())
