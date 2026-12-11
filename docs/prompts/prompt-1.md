Implement Milestone 0 (Telemetry Event Bus, Live Side-Panel Monitor, and Headless WebGL Screenshot Tool) in the `inside-human-body` repository. Follow Python 3.11+ type hints, clean formatting, and concise purpose-driven docstrings/comments (avoid redundant line-by-line comments):

1. `src/telemetry/__init__.py`:
   - Add a brief module docstring for telemetry event publishing and live side-panel rendering.

2. `src/telemetry/event_bus.py`:
   - Define `StageName = Literal["init", "plan", "code", "screenshot", "critique", "done", "error"]` and a frozen dataclass `WorkflowEvent(milestone: str, stage: StageName, detail: str, ts: float)`.
   - Implement `default_events_path() -> Path` reading `EVENTS_LOG_PATH` (default `"output/events.jsonl"`).
   - Implement `reset_event_stream(events_path: Path | None = None) -> Path` to truncate/create the JSONL log file.
   - Implement `emit_event(stage: StageName, detail: str, milestone: str = "M1", events_path: Path | None = None) -> WorkflowEvent` to append a JSON line with `ensure_ascii=False`.

3. `src/telemetry/terminal_panel.py`:
   - Build a live Rich terminal monitor (`watch_workflow(events_path: Path | None = None, poll_interval: float = 0.25) -> None`) that safely reads the last 18 JSONL lines (ignoring partial/corrupt lines during concurrent writes) and renders a color-coded `rich.table.Table` inside a `rich.panel.Panel` using `rich.live.Live`.
   - Support running directly via `python -m src.telemetry.terminal_panel`.

4. `src/tools/__init__.py` and `src/tools/webgl_screenshot.py`:
   - In `src/tools/webgl_screenshot.py`, implement `ensure_preview_server(output_dir: Path, port: int = 8765) -> str` using a quiet `SimpleHTTPRequestHandler` and reusable `TCPServer` in a daemon thread.
   - Implement async `capture_webgl_screenshot(label: str = "overview", preset_key: str = "", yaw_drag_px: int = 0, pitch_drag_px: int = 0, wait_ms: int = 1200) -> str` using `playwright.async_api` with WebGL flags (`--use-gl=angle`, `--use-angle=swiftshader`, `--enable-webgl`, `--ignore-gpu-blocklist`), capturing console/page errors, supporting optional keyboard preset presses and mouse-drag orbiting, saving PNGs to `SCREENSHOT_DIR` (`output/screenshots/<label>.png`), and emitting `"screenshot"` / `"error"` telemetry events.

5. Verification Step:
   - Create a temporary `output/index.html` smoke-test page, run an async verification command in `.venv` that calls `reset_event_stream()`, `emit_event(...)`, and `capture_webgl_screenshot(label="m0_smoke_test", wait_ms=300)`, and verify that `output/events.jsonl` and `output/screenshots/m0_smoke_test.png` are created with `Console errors: 0`.
   - Print a brief summary of the created files and verification output.
