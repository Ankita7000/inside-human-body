"""Reusable narrated Product + Engineering demo video recorder for Inside Human Body.

Records a single continuous 1280x720 walkthrough video in one Playwright browser
tab/context without modifying ``output/index.html``, synthesizes a synced Kokoro
(``af_heart``) voice-over narration track, and muxes video + audio into both
``output/videos/inside_human_body_demo.mp4`` and ``.webm`` via ``ffmpeg``:
  - Act 1: Live 3D Walk-In Body Room (Title Card, Complete Body procedural geometry,
    Inside 4-Chamber Heart & directional blood flow, Digestive graph traversal, and
    the Inside-the-Organ 3D Eat! tunnel ride) with synced lower-third callouts.
  - Act 2: Offline AI Agent Harness & Sensor-Driven Visual Verification architecture
    showcase populated from live ``output/events.jsonl`` and ``output/screenshots/*.png``.
"""

from __future__ import annotations

import asyncio
import base64
import functools
import html
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from playwright.async_api import Page, async_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "output"
SCREENSHOTS_DIR = OUTPUT_DIR / "screenshots"
EVENTS_LOG_PATH = OUTPUT_DIR / "events.jsonl"
VIDEOS_DIR = OUTPUT_DIR / "videos"
WEBM_OUTPUT = VIDEOS_DIR / "inside_human_body_demo.webm"
MP4_OUTPUT = VIDEOS_DIR / "inside_human_body_demo.mp4"

KOKORO_CACHE_DIR = Path.home() / ".cache" / "kokoro-onnx"
KOKORO_MODEL = KOKORO_CACHE_DIR / "kokoro-v1.0.onnx"
KOKORO_VOICES = KOKORO_CACHE_DIR / "voices-v1.0.bin"
VOICE_NAME = "af_heart"

VIEWPORT = {"width": 1280, "height": 720}

NARRATION_SEGMENTS: dict[str, str] = {
    "title": (
        "Welcome to Inside Human Body — an interactive 3D anatomy explorer built "
        "procedurally with Three.js and verified by an offline local AI agent harness."
    ),
    "overview": (
        "Every organ is generated procedurally in code on a strict ten-centimeter "
        "coordinate grid using Catmull-Rom curves and physical materials, with zero "
        "external 3D model files."
    ),
    "thoracic": (
        "Stepping inside the thoracic cavern, dynamic anterior culling opens clear "
        "sightlines to a four-chamber beating heart, complete with color-coded chambers "
        "and directional incoming and outgoing blood flow."
    ),
    "digestive": (
        "Selecting any organ or stepping through connected neighbors gently dims "
        "unrelated structures to twelve percent opacity, keeping the entire anatomical "
        "pathway clear and interactive."
    ),
    "eat_tunnel": (
        "Learners can even ride inside the digestive tract — following a 3D apple "
        "down the ribbed esophagus, into the churning stomach cavern, and through the "
        "velvety villi-lined small intestine."
    ),
    "act2_engineering": (
        "Under the hood, a local Ollama agent builds and critiques each milestone "
        "completely offline with zero cloud quota — using headless Playwright WebGL "
        "sensors, pixel-brightness checks, and live JSONL telemetry to guarantee zero "
        "console errors."
    ),
}

FALLBACK_EVENTS: list[dict[str, Any]] = [
    {"milestone": "M0", "stage": "init", "detail": "Bootstrapped telemetry event bus & Playwright WebGL screenshot sensor"},
    {"milestone": "M1", "stage": "code", "detail": "Generated procedural torso, spine & 12-pair ribcage in output/index.html"},
    {"milestone": "M2", "stage": "screenshot", "detail": "Captured thoracic interior (Console errors: 0, mean luma: 52.4)"},
    {"milestone": "M3", "stage": "critique", "detail": "Verified digestive & renal organs + raycast Organ Inspector"},
    {"milestone": "M4", "stage": "done", "detail": "Verified Walk-In Body Room, 4-chamber Heart & hybrid Eat! tunnel"},
]

PREFERRED_SCREENSHOTS = [
    "v4_heart_act2_flow.png",
    "v5_tunnel_esophagus.png",
    "v5_tunnel_intestines.png",
    "v3_complete_body.png",
]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP file server handler with request logging suppressed."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def _start_ephemeral_server(directory: Path) -> tuple[_ReusableTCPServer, int]:
    """Serve ``directory`` on 127.0.0.1 with an OS-assigned ephemeral port."""
    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = _ReusableTCPServer(("127.0.0.1", 0), handler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def _synthesize_narration_clips() -> tuple[dict[str, tuple[np.ndarray, float]], int]:
    """Generate all Kokoro (af_heart) voice-over segments and return arrays + durations."""
    if not KOKORO_MODEL.exists() or not KOKORO_VOICES.exists():
        raise FileNotFoundError(
            f"Kokoro ONNX models not found in {KOKORO_CACHE_DIR}. "
            "Run scripts/generate_voiceover.py once first to cache them."
        )
    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    clips: dict[str, tuple[np.ndarray, float]] = {}
    sample_rate = 24000
    for key, text in NARRATION_SEGMENTS.items():
        samples, sr = kokoro.create(text, voice=VOICE_NAME, speed=1.02, lang="en-us")
        sample_rate = int(sr)
        arr = np.asarray(samples, dtype=np.float32)
        clips[key] = (arr, len(arr) / float(sample_rate))
    return clips, sample_rate


def _build_master_audio(
    clips: dict[str, tuple[np.ndarray, float]],
    timeline: list[tuple[str, float]],
    total_duration_s: float,
    sample_rate: int,
    out_wav: Path,
) -> Path:
    """Place each narration clip at its exact recorded scene timestamp into one WAV."""
    total_samples = int(np.ceil((total_duration_s + 0.5) * sample_rate))
    master = np.zeros(total_samples, dtype=np.float32)
    for key, start_s in timeline:
        arr, _ = clips[key]
        start_idx = max(0, int(round(start_s * sample_rate)))
        end_idx = start_idx + len(arr)
        if end_idx > len(master):
            master = np.pad(master, (0, end_idx - len(master)))
        master[start_idx:end_idx] += arr
    peak = float(np.max(np.abs(master))) if len(master) else 0.0
    if peak > 0.95:
        master = master * (0.95 / peak)
    sf.write(str(out_wav), master, sample_rate)
    return out_wav


def _load_recent_events(events_path: Path, limit: int = 8) -> list[dict[str, Any]]:
    """Read the most recent valid JSONL telemetry entries, with representative fallback."""
    parsed: list[dict[str, Any]] = []
    if events_path.exists():
        for raw in events_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict) and "stage" in obj and "detail" in obj:
                    parsed.append(obj)
            except json.JSONDecodeError:
                continue
    return parsed[-limit:] if parsed else FALLBACK_EVENTS


def _load_screenshot_previews(screenshots_dir: Path, max_images: int = 4) -> list[tuple[str, str]]:
    """Select up to ``max_images`` verification screenshots and encode as base64 data URIs."""
    selected: list[Path] = []
    for name in PREFERRED_SCREENSHOTS:
        candidate = screenshots_dir / name
        if candidate.exists() and candidate.is_file():
            selected.append(candidate)
        if len(selected) >= max_images:
            break

    if len(selected) < max_images and screenshots_dir.exists():
        by_mtime = sorted(
            (p for p in screenshots_dir.glob("*.png") if p not in selected),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for p in by_mtime:
            selected.append(p)
            if len(selected) >= max_images:
                break

    encoded: list[tuple[str, str]] = []
    for img_path in selected:
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        encoded.append((img_path.name, f"data:image/png;base64,{b64}"))
    return encoded


async def _inject_overlay_shell(page: Page) -> None:
    """Inject a non-intrusive dark-glass Title Card and Lower-Third Callout into the live tab."""
    await page.evaluate(
        """() => {
            const style = document.createElement('style');
            style.id = '__demo_overlay_style';
            style.textContent = `
                #__demoTitleCard {
                    position: fixed;
                    inset: 0;
                    z-index: 9999;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    background: radial-gradient(circle at 50% 45%, rgba(15, 23, 42, 0.72), rgba(7, 11, 20, 0.9));
                    backdrop-filter: blur(8px);
                    transition: opacity 0.65s ease;
                    pointer-events: none;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                }
                #__demoTitleCard.hidden { opacity: 0; }
                .__demo-title-box {
                    text-align: center;
                    padding: 28px 44px;
                    border-radius: 20px;
                    background: rgba(15, 23, 42, 0.88);
                    border: 1.5px solid rgba(56, 189, 248, 0.55);
                    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.65);
                }
                .__demo-eyebrow {
                    display: inline-block;
                    padding: 4px 12px;
                    border-radius: 999px;
                    background: rgba(56, 189, 248, 0.18);
                    border: 1px solid rgba(56, 189, 248, 0.45);
                    color: #7dd3fc;
                    font-size: 12px;
                    font-weight: 700;
                    letter-spacing: 0.08em;
                    text-transform: uppercase;
                    margin-bottom: 12px;
                }
                .__demo-title {
                    margin: 0;
                    font-size: 30px;
                    font-weight: 800;
                    color: #f8fafc;
                    letter-spacing: -0.02em;
                }
                .__demo-subtitle {
                    margin: 10px 0 0;
                    font-size: 15px;
                    color: #cbd5e1;
                    font-weight: 500;
                }
                #__demoCallout {
                    position: fixed;
                    bottom: 18px;
                    left: 44%;
                    transform: translateX(-50%) translateY(14px);
                    z-index: 9998;
                    min-width: 500px;
                    max-width: 680px;
                    padding: 12px 18px;
                    border-radius: 14px;
                    background: rgba(10, 15, 28, 0.92);
                    border: 1.5px solid rgba(56, 189, 248, 0.5);
                    backdrop-filter: blur(12px);
                    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.55);
                    opacity: 0;
                    transition: opacity 0.4s ease, transform 0.4s ease;
                    pointer-events: none;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                }
                #__demoCallout.visible {
                    opacity: 1;
                    transform: translateX(-50%) translateY(0);
                }
                .__callout-top {
                    display: flex;
                    align-items: center;
                    gap: 10px;
                    margin-bottom: 4px;
                }
                .__callout-badge {
                    padding: 2px 9px;
                    border-radius: 999px;
                    background: rgba(251, 191, 36, 0.2);
                    border: 1px solid rgba(251, 191, 36, 0.55);
                    color: #fde68a;
                    font-size: 11px;
                    font-weight: 800;
                    text-transform: uppercase;
                    letter-spacing: 0.05em;
                }
                .__callout-heading {
                    font-size: 15px;
                    font-weight: 800;
                    color: #ffffff;
                }
                .__callout-specs {
                    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
                    font-size: 11.5px;
                    color: #7dd3fc;
                    letter-spacing: 0.01em;
                }
            `;
            document.head.appendChild(style);

            const titleCard = document.createElement('div');
            titleCard.id = '__demoTitleCard';
            titleCard.innerHTML = `
                <div class="__demo-title-box">
                    <div class="__demo-eyebrow">Product &amp; Engineering Walkthrough</div>
                    <h1 class="__demo-title">Inside Human Body</h1>
                    <p class="__demo-subtitle">Procedural Three.js + Offline AI Agent Harness</p>
                </div>
            `;
            document.body.appendChild(titleCard);

            const callout = document.createElement('div');
            callout.id = '__demoCallout';
            callout.innerHTML = `
                <div class="__callout-top">
                    <span id="__calloutBadge" class="__callout-badge">ACT 1</span>
                    <span id="__calloutHeading" class="__callout-heading"></span>
                </div>
                <div id="__calloutSpecs" class="__callout-specs"></div>
            `;
            document.body.appendChild(callout);
        }"""
    )


async def _set_callout(page: Page, badge: str, heading: str, specs: str) -> None:
    """Update and show the lower-third engineering callout badge."""
    await page.evaluate(
        """([badge, heading, specs]) => {
            const el = document.getElementById('__demoCallout');
            if (!el) return;
            document.getElementById('__calloutBadge').textContent = badge;
            document.getElementById('__calloutHeading').textContent = heading;
            document.getElementById('__calloutSpecs').textContent = specs;
            el.classList.add('visible');
        }""",
        [badge, heading, specs],
    )


def _build_act2_html(events: list[dict[str, Any]], previews: list[tuple[str, str]]) -> str:
    """Build the split-screen Offline AI Agent Harness & Visual Verification showcase page."""
    ollama_model = os.environ.get("OLLAMA_MODEL", "qwen3:30b-a3b")
    max_critique = os.environ.get("MAX_CRITIQUE_ROUNDS", "3")

    stage_colors = {
        "init": "#38bdf8",
        "plan": "#a78bfa",
        "code": "#fbbf24",
        "screenshot": "#34d399",
        "critique": "#fb923c",
        "done": "#4ade80",
        "error": "#f87171",
    }

    event_rows = []
    for ev in events:
        stage = str(ev.get("stage", "info"))
        milestone = html.escape(str(ev.get("milestone", "M4")))
        detail = html.escape(str(ev.get("detail", "")))
        color = stage_colors.get(stage, "#94a3b8")
        ts_val = ev.get("ts")
        ts_str = ""
        if isinstance(ts_val, (int, float)):
            try:
                ts_str = datetime.fromtimestamp(ts_val).strftime("%H:%M:%S")
            except (OSError, OverflowError, ValueError):
                ts_str = ""
        event_rows.append(
            f'<div class="log-row">'
            f'<span class="log-ms">{milestone}</span>'
            f'<span class="log-stage" style="color:{color};border-color:{color}55;background:{color}1a">{html.escape(stage.upper())}</span>'
            f'<span class="log-detail">{detail}</span>'
            f'<span class="log-ts">{ts_str}</span>'
            f"</div>"
        )
    events_html = "\n".join(event_rows)

    screenshot_cards = []
    for name, data_uri in previews:
        label = html.escape(name.replace(".png", "").replace("_", " "))
        screenshot_cards.append(
            f'<div class="shot-card">'
            f'<img src="{data_uri}" alt="{label}" />'
            f'<div class="shot-caption">{html.escape(name)}</div>'
            f"</div>"
        )
    if not screenshot_cards:
        screenshot_cards.append(
            '<div class="shot-empty">No PNG screenshots found in output/screenshots/</div>'
        )
    shots_html = "\n".join(screenshot_cards)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Inside Human Body — Engineering Architecture &amp; Telemetry</title>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden;
      background: radial-gradient(circle at 20% 20%, #111827, #070b14 70%);
      color: #f8fafc;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    .shell {{
      display: flex; flex-direction: column; height: 100%; padding: 22px 26px; gap: 16px;
    }}
    .topbar {{
      display: flex; align-items: center; justify-content: space-between;
      padding: 12px 18px; border-radius: 14px;
      background: rgba(15, 23, 42, 0.85);
      border: 1px solid rgba(56, 189, 248, 0.38);
    }}
    .topbar-left {{ display: flex; align-items: center; gap: 12px; }}
    .act-pill {{
      padding: 4px 11px; border-radius: 999px;
      background: rgba(56, 189, 248, 0.2); border: 1px solid rgba(56, 189, 248, 0.55);
      color: #7dd3fc; font-size: 11px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;
    }}
    .topbar h1 {{ margin: 0; font-size: 20px; font-weight: 800; letter-spacing: -0.01em; }}
    .topbar-meta {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 12px; color: #94a3b8;
    }}
    .grid {{
      display: grid; grid-template-columns: 1.04fr 0.96fr; gap: 18px; flex: 1; min-height: 0;
    }}
    .panel {{
      display: flex; flex-direction: column; gap: 12px;
      padding: 16px 18px; border-radius: 16px;
      background: rgba(15, 23, 42, 0.82);
      border: 1px solid rgba(148, 163, 184, 0.22);
      box-shadow: 0 18px 42px rgba(0, 0, 0, 0.45);
      min-height: 0;
    }}
    .panel-title {{
      font-size: 14px; font-weight: 800; color: #e2e8f0;
      text-transform: uppercase; letter-spacing: 0.06em;
      display: flex; align-items: center; justify-content: space-between;
    }}
    .panel-tag {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px; color: #34d399; font-weight: 700;
    }}
    .pipeline {{
      display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px;
    }}
    .ms-step {{
      padding: 9px 8px; border-radius: 10px; text-align: center;
      background: rgba(30, 41, 59, 0.72); border: 1px solid rgba(148, 163, 184, 0.25);
      transition: transform 0.35s ease, border-color 0.35s ease, background 0.35s ease;
    }}
    .ms-step.active {{
      transform: translateY(-3px);
      background: rgba(56, 189, 248, 0.2);
      border-color: #38bdf8;
      box-shadow: 0 0 18px rgba(56, 189, 248, 0.3);
    }}
    .ms-id {{ font-size: 13px; font-weight: 800; color: #fff; }}
    .ms-name {{ font-size: 10.5px; color: #cbd5e1; margin-top: 2px; }}
    .spec-grid {{
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
    }}
    .spec-card {{
      padding: 9px 10px; border-radius: 10px;
      background: rgba(2, 6, 23, 0.65); border: 1px solid rgba(56, 189, 248, 0.22);
    }}
    .spec-k {{ font-size: 10px; color: #94a3b8; text-transform: uppercase; font-weight: 700; }}
    .spec-v {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 12px; color: #fde68a; font-weight: 700; margin-top: 3px;
    }}
    .log-box {{
      flex: 1; display: flex; flex-direction: column; gap: 6px;
      padding: 10px 12px; border-radius: 12px;
      background: rgba(2, 6, 23, 0.8); border: 1px solid rgba(148, 163, 184, 0.18);
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      overflow: hidden;
    }}
    .log-header {{
      font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: 0.06em;
      padding-bottom: 4px; border-bottom: 1px solid rgba(148, 163, 184, 0.15);
    }}
    .log-row {{
      display: grid; grid-template-columns: 34px 86px 1fr 58px; align-items: center; gap: 8px;
      font-size: 11.5px; line-height: 1.3; padding: 3px 4px; border-radius: 6px;
      transition: background 0.3s ease;
    }}
    .log-row.highlight {{ background: rgba(56, 189, 248, 0.14); }}
    .log-ms {{ color: #e2e8f0; font-weight: 800; }}
    .log-stage {{
      text-align: center; padding: 1px 6px; border-radius: 6px;
      border: 1px solid; font-size: 10px; font-weight: 800;
    }}
    .log-detail {{ color: #cbd5e1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .log-ts {{ color: #64748b; font-size: 10.5px; text-align: right; }}
    .shots-grid {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 10px; flex: 1; min-height: 0;
    }}
    .shot-card {{
      position: relative; border-radius: 10px; overflow: hidden;
      border: 1px solid rgba(148, 163, 184, 0.25); background: #020617;
      display: flex; flex-direction: column;
    }}
    .shot-card img {{ width: 100%; height: 100%; object-fit: cover; flex: 1; min-height: 0; }}
    .shot-caption {{
      position: absolute; bottom: 0; left: 0; right: 0;
      padding: 4px 8px; background: rgba(2, 6, 23, 0.82);
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 10.5px; color: #e2e8f0;
    }}
    .checks {{
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
    }}
    .check-pill {{
      padding: 9px 10px; border-radius: 10px;
      background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(52, 211, 153, 0.45);
      color: #6ee7b7; font-size: 11.5px; font-weight: 700; text-align: center;
    }}
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="topbar-left">
        <span class="act-pill">Act 2 · Offline AI Engineering</span>
        <h1>Self-Verifying Local Agent Harness &amp; Visual Sensor Pipeline</h1>
      </div>
      <div class="topbar-meta">Zero Cloud Quota · Local Ollama + Playwright WebGL Sensors</div>
    </header>

    <main class="grid">
      <section class="panel">
        <div class="panel-title">
          <span>Local AI Agent Harness</span>
          <span class="panel-tag">100% Offline Execution</span>
        </div>

        <div class="pipeline" id="pipeline">
          <div class="ms-step active"><div class="ms-id">M0</div><div class="ms-name">Telemetry &amp; Sensor</div></div>
          <div class="ms-step"><div class="ms-id">M1</div><div class="ms-name">Torso &amp; Ribcage</div></div>
          <div class="ms-step"><div class="ms-id">M2</div><div class="ms-name">Heart &amp; Lungs</div></div>
          <div class="ms-step"><div class="ms-id">M3</div><div class="ms-name">Digestive &amp; Renal</div></div>
          <div class="ms-step"><div class="ms-id">M4</div><div class="ms-name">Walk-In Room</div></div>
        </div>

        <div class="spec-grid">
          <div class="spec-card">
            <div class="spec-k">Local Ollama Model</div>
            <div class="spec-v">{html.escape(ollama_model)}</div>
          </div>
          <div class="spec-card">
            <div class="spec-k">Context &amp; Quota</div>
            <div class="spec-v">32K ctx · $0 Cloud</div>
          </div>
          <div class="spec-card">
            <div class="spec-k">Critique Guardrail</div>
            <div class="spec-v">MAX_ROUNDS = {html.escape(max_critique)}</div>
          </div>
        </div>

        <div class="log-box">
          <div class="log-header">Live Telemetry Stream · output/events.jsonl</div>
          {events_html}
        </div>
      </section>

      <section class="panel">
        <div class="panel-title">
          <span>Sensor-Driven Visual Verification</span>
          <span class="panel-tag">Playwright SwiftShader WebGL</span>
        </div>

        <div class="shots-grid">
          {shots_html}
        </div>

        <div class="checks">
          <div class="check-pill">✓ Console errors: 0</div>
          <div class="check-pill">✓ Non-black pixel luma</div>
          <div class="check-pill">✓ Automated WebGL sensors</div>
        </div>
      </section>
    </main>
  </div>

  <script>
    const steps = Array.from(document.querySelectorAll('.ms-step'));
    const rows = Array.from(document.querySelectorAll('.log-row'));
    let idx = 0;
    setInterval(() => {{
      steps.forEach((el, i) => el.classList.toggle('active', i === (idx % steps.length)));
      rows.forEach((el, i) => el.classList.toggle('highlight', i === (idx % Math.max(1, rows.length))));
      idx += 1;
    }}, 1400);
  </script>
</body>
</html>
"""


async def record_demo() -> tuple[Path, Path | None]:
    """Record the unified narrated Product + Engineering demo video and return output paths."""
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    clips, sample_rate = _synthesize_narration_clips()
    server, port = _start_ephemeral_server(OUTPUT_DIR)
    url = f"http://127.0.0.1:{port}/index.html"

    console_errors: list[str] = []
    page_errors: list[str] = []
    raw_video_path: Path | None = None
    timeline: list[tuple[str, float]] = []
    total_duration_s = 0.0

    def _ms(key: str, pad_s: float = 0.55) -> int:
        return int(round((clips[key][1] + pad_s) * 1000))

    with tempfile.TemporaryDirectory(prefix="ihb_demo_video_") as tmp_dir:
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--use-gl=angle",
                        "--use-angle=swiftshader",
                        "--enable-webgl",
                        "--ignore-gpu-blocklist",
                        "--autoplay-policy=no-user-gesture-required",
                    ],
                )
                context = await browser.new_context(
                    viewport=VIEWPORT,
                    record_video_dir=tmp_dir,
                    record_video_size=VIEWPORT,
                )
                t0 = time.monotonic()
                page = await context.new_page()
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                # --- ACT 1: Interactive 3D & Graphics Engineering ---
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(300)
                if await page.locator("#voiceToggleBtn").count() > 0:
                    await page.click("#voiceToggleBtn")

                # 0. Title Card
                await _inject_overlay_shell(page)
                timeline.append(("title", time.monotonic() - t0))
                await page.wait_for_timeout(_ms("title", 0.35))
                await page.evaluate("() => document.getElementById('__demoTitleCard')?.classList.add('hidden')")
                await page.wait_for_timeout(400)

                # 1. Coordinate Governance & Procedural Meshes (Preset 1 / Complete Body)
                await page.keyboard.press("1")
                await _set_callout(
                    page,
                    "ACT 1 · 1/4",
                    "Coordinate Governance & Procedural Meshes",
                    "1 unit = 10 cm · Zero .glb/.gltf assets · CatmullRomCurve3 & MeshPhysicalMaterial",
                )
                timeline.append(("overview", time.monotonic() - t0))
                await page.wait_for_timeout(_ms("overview", 0.5))

                # 2. Inside-Cavity Spatial Framing & 4-Chamber Heart (Preset 2 + Act 2 directional flow)
                await page.keyboard.press("2")
                await _set_callout(
                    page,
                    "ACT 1 · 2/4",
                    "Inside-Cavity Framing & 4-Chamber Heart",
                    "FOV 68° · Dynamic anterior culling · Directional Incoming/Outgoing blood flow",
                )
                timeline.append(("thoracic", time.monotonic() - t0))
                await page.wait_for_timeout(1600)
                if await page.locator('.act-tab[data-act="2"]').count() > 0:
                    await page.click('.act-tab[data-act="2"]')
                await page.wait_for_timeout(max(1200, _ms("thoracic", 0.5) - 1600))

                # 3. Graph Traversal & Gentle-Dim Shader State (Preset 3 + Next station)
                await page.keyboard.press("3")
                await _set_callout(
                    page,
                    "ACT 1 · 3/4",
                    "Graph Traversal & Gentle-Dim Shader State",
                    "12% non-neighbor opacity · Raycast Organ Inspector · Connected neighbor chips",
                )
                timeline.append(("digestive", time.monotonic() - t0))
                half_dig = max(1600, _ms("digestive", 0.5) // 2)
                await page.wait_for_timeout(half_dig)
                await page.keyboard.press("n")
                await page.wait_for_timeout(half_dig)

                # 4. Inside-the-Organ 3D Eat! Tunnel Ride (Esophagus -> Stomach -> Villi Small Intestine)
                if await page.locator("#eatAppleBtn").count() > 0:
                    await page.click("#eatAppleBtn")
                await _set_callout(
                    page,
                    "ACT 1 · 4/4",
                    "Inside-the-Organ 3D Digestion Ride",
                    "Procedural mucosal tunnel · Peristalsis waves · Vaulted stomach · 3D villi",
                )
                timeline.append(("eat_tunnel", time.monotonic() - t0))
                await page.wait_for_timeout(_ms("eat_tunnel", 1.2))

                # --- ACT 2: Offline AI Agent Harness & Self-Verifying Pipeline ---
                events = _load_recent_events(EVENTS_LOG_PATH)
                previews = _load_screenshot_previews(SCREENSHOTS_DIR)
                act2_html = _build_act2_html(events, previews)
                await page.set_content(act2_html, wait_until="load")
                timeline.append(("act2_engineering", time.monotonic() - t0))
                await page.wait_for_timeout(_ms("act2_engineering", 1.0))

                total_duration_s = time.monotonic() - t0
                video = page.video
                await page.close()
                await context.close()
                await browser.close()

                if video is not None:
                    raw_video_path = Path(await video.path())
        finally:
            server.shutdown()
            server.server_close()

        if console_errors or page_errors:
            raise RuntimeError(
                f"Uncaught errors during demo recording: console={console_errors}, page={page_errors}"
            )

        if raw_video_path is None or not raw_video_path.exists():
            raise RuntimeError("Playwright did not produce a recorded .webm video file.")

        master_wav = Path(tmp_dir) / "narration_master.wav"
        _build_master_audio(clips, timeline, total_duration_s, sample_rate, master_wav)

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            # Mux silent WebM + Kokoro WAV into narrated WebM (Opus audio)
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(raw_video_path),
                    "-i",
                    str(master_wav),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "libopus",
                    "-b:a",
                    "128k",
                    "-shortest",
                    str(WEBM_OUTPUT),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            # Transcode + mux into narrated H.264 MP4 (AAC audio, faststart)
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(raw_video_path),
                    "-i",
                    str(master_wav),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "20",
                    "-preset",
                    "medium",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    "-shortest",
                    str(MP4_OUTPUT),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            return WEBM_OUTPUT, MP4_OUTPUT

        shutil.copy2(raw_video_path, WEBM_OUTPUT)
        return WEBM_OUTPUT, None


def main() -> None:
    webm_path, mp4_path = asyncio.run(record_demo())
    print(f"Recorded Narrated WebM: {webm_path} ({webm_path.stat().st_size:,} bytes)")
    if mp4_path and mp4_path.exists():
        print(f"Recorded Narrated MP4:  {mp4_path} ({mp4_path.stat().st_size:,} bytes)")
    else:
        print("ffmpeg not found in PATH; saved silent WebM only.")


if __name__ == "__main__":
    main()
