"""Local HTTP preview server and headless Chromium WebGL screenshot capture."""

from __future__ import annotations

import base64
import functools
import http.server
import os
import socketserver
import threading
from pathlib import Path
from typing import Any

from playwright.async_api import Page, async_playwright

from src.config import project_paths
from src.telemetry.event_bus import emit_event

_SERVER_LOCK = threading.Lock()
_SERVERS: dict[int, tuple[socketserver.TCPServer, Path]] = {}

_WEBGL_LAUNCH_ARGS = [
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
]


class _ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


class _QuietHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return


def ensure_preview_server(output_dir: Path, port: int = 8765) -> str:
    """Start a quiet background HTTP server for `output_dir` if not already running."""
    resolved_dir = output_dir.expanduser().resolve()
    resolved_dir.mkdir(parents=True, exist_ok=True)

    with _SERVER_LOCK:
        existing = _SERVERS.get(port)
        if existing is not None:
            server, served_dir = existing
            if served_dir == resolved_dir:
                return f"http://127.0.0.1:{port}"
            server.shutdown()
            server.server_close()
            _SERVERS.pop(port, None)

        handler = functools.partial(_QuietHTTPRequestHandler, directory=str(resolved_dir))
        server = _ReusableTCPServer(("127.0.0.1", port), handler)
        thread = threading.Thread(
            target=server.serve_forever,
            name=f"webgl-preview-{port}",
            daemon=True,
        )
        thread.start()
        _SERVERS[port] = (server, resolved_dir)

    return f"http://127.0.0.1:{port}"


async def _compute_mean_brightness(page: Page, screenshot_path: Path) -> float:
    """Compute mean perceived RGB brightness (0-255) of the saved PNG."""
    b64 = base64.b64encode(screenshot_path.read_bytes()).decode("ascii")
    return float(
        await page.evaluate(
            """async (dataUrl) => {
              const img = new Image();
              img.src = dataUrl;
              await img.decode();
              const canvas = document.createElement('canvas');
              canvas.width = img.width;
              canvas.height = img.height;
              const ctx = canvas.getContext('2d');
              ctx.drawImage(img, 0, 0);
              const { data } = ctx.getImageData(0, 0, img.width, img.height);
              let sum = 0;
              const pixels = data.length / 4;
              for (let i = 0; i < data.length; i += 4) {
                sum += 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2];
              }
              return pixels ? sum / pixels : 0;
            }""",
            f"data:image/png;base64,{b64}",
        )
    )


async def capture_webgl_screenshot(
    label: str = "overview",
    preset_key: str = "",
    yaw_drag_px: int = 0,
    pitch_drag_px: int = 0,
    wait_ms: int = 1200,
) -> str:
    """Render output HTML in headless WebGL Chromium, capture PNG, and report errors."""
    paths = project_paths()
    output_html = paths["output_html"]
    output_dir = paths["output_dir"]
    screenshots_dir = paths["screenshots_dir"]
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    milestone = os.environ.get("WORKFLOW_MILESTONE", "M1")
    safe_label = Path(label).name.strip() or "overview"
    screenshot_path = screenshots_dir / f"{safe_label}.png"

    if not output_html.exists():
        msg = f"Output HTML not found: {output_html}"
        emit_event("error", msg, milestone=milestone)
        return f"Screenshot failed: {msg}\nConsole errors: 1"

    port = int(os.environ.get("PREVIEW_PORT", "8765"))
    base_url = ensure_preview_server(output_dir, port=port)
    target_url = f"{base_url}/{output_html.name}"

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=True,
                args=_WEBGL_LAUNCH_ARGS,
            )
            try:
                page = await browser.new_page(viewport={"width": 1280, "height": 800})
                page.on(
                    "console",
                    lambda msg: (
                        console_errors.append(msg.text)
                        if msg.type == "error"
                        else None
                    ),
                )
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                await page.goto(target_url, wait_until="load")
                if wait_ms > 0:
                    await page.wait_for_timeout(wait_ms)

                if preset_key:
                    await page.keyboard.press(preset_key)
                    await page.wait_for_timeout(350)

                if yaw_drag_px or pitch_drag_px:
                    cx, cy = 640, 400
                    await page.mouse.move(cx, cy)
                    await page.mouse.down()
                    await page.mouse.move(cx + yaw_drag_px, cy + pitch_drag_px, steps=12)
                    await page.mouse.up()
                    await page.wait_for_timeout(300)

                await page.screenshot(path=str(screenshot_path), full_page=False)
                mean_brightness = await _compute_mean_brightness(page, screenshot_path)
            finally:
                await browser.close()
    except Exception as exc:
        emit_event("error", f"Screenshot '{safe_label}' failed: {exc}", milestone=milestone)
        raise

    all_errors = console_errors + page_errors
    warning = " | WARNING: Image is nearly all black" if mean_brightness < 5 else ""
    if all_errors:
        emit_event(
            "error",
            f"Screenshot '{safe_label}' captured with {len(all_errors)} error(s): {all_errors[0]}{warning}",
            milestone=milestone,
        )
    elif warning:
        emit_event(
            "error",
            f"Captured {screenshot_path.name} (mean_brightness={mean_brightness:.2f}){warning}",
            milestone=milestone,
        )
    else:
        emit_event(
            "screenshot",
            f"Captured {screenshot_path.name} (Console errors: 0, mean_brightness={mean_brightness:.2f})",
            milestone=milestone,
        )

    lines = [
        f"Screenshot saved: {screenshot_path}",
        f"URL: {target_url}",
        f"Console errors: {len(all_errors)}",
        f"Mean brightness: {mean_brightness:.2f}{warning}",
    ]
    if all_errors:
        lines.extend(f"- {err}" for err in all_errors)
    return "\n".join(lines)
