# Inside Human Body

**Inside Human Body** is an interactive 3D human anatomy explorer where kids, students, and curious learners can **step inside the body's cavities** like a walk-in museum—watching a 4-chamber heart beat, following a 3D apple down the esophagus into a churning stomach and villi-lined small intestine, taking a voice-guided tour, or playing an interactive anatomy game.

Under the hood, it showcases a **100% offline, self-verifying local AI agent harness** powered by Ollama (`qwen3:30b-a3b`), headless Playwright WebGL sensors, pixel-brightness guardrails, live JSONL telemetry, and local Kokoro ONNX neural narration—built with **zero cloud API quota** and **zero external 3D `.glb` assets** in Phase 1.

---

## Demo Video (Narrated Product + Engineering Walkthrough)

<video src="https://raw.githubusercontent.com/Ankita7000/inside-human-body/main/output/videos/inside_human_body_demo.mp4" controls width="100%" poster="docs/architecture_infographic.png"></video>

> **Watch directly:** [▶ Inside Human Body — Narrated Demo (`output/videos/inside_human_body_demo.mp4`)](output/videos/inside_human_body_demo.mp4) · [WebM version](output/videos/inside_human_body_demo.webm)
>
> *(Recorded automatically by [`scripts/record_demo.py`](scripts/record_demo.py) in a single Playwright session with synced Kokoro `af_heart` voice-over muxed via `ffmpeg`.)*

---

## What You Can Do Inside the App

- **Walk-In Body Room (`1 · Heart Room`, `2 · Tummy Room`, `3 · Kidney Wall`, `4 · Complete Body`):** Step inside a 360° organic rib-lined cavern with smooth `WASD` walk, drag-to-look, scroll/`+`/`−` zoom, and one-click `Reset (R)`.
- **3D 4-Chamber Beating Heart & Directional Flow:** Distinct Right/Left Atria and Right/Left Ventricles, central septum, 4 gold valve rings, two-step *lub-dub* contraction, and directional **Incoming (Blue)** vs. **Outgoing (Red)** blood-flow arrows shown cleanly only when explaining.
- **Hybrid 3D `🍎 Eat!` Digestion Ride:** Ride *inside* a ribbed 3D esophagus tunnel → vaulted churning stomach cavern with a golden digestive pool → velvety villi-lined small intestine, with a one-click **`Switch to Cutaway`** toggle to view a WebGL sliced-open organ cross-section at the exact same progress point.
- **Watch It Work (`💨 Breath!`, `💓 Run!`):** Inflate both lungs (`+22%`) with oxygen flow or jump heart rate from `72 BPM` → `145 BPM` with accelerated blood flow.
- **Museum Guide Tour (`T`) & 6-Mission `★ Kid Game!`:** Top-to-bottom 3-act narration (*Meet It → Neighbors → How It Works*) with real audio/tour `Pause ⏸ / Resume ▶` and 39 offline Kokoro (`af_heart`) `.wav` voice clips.

---

## Architecture Overview

![Inside Human Body — System Architecture & Phase 2 Roadmap](docs/architecture_infographic.png)

### Repository Structure

```text
inside-human-body/
├── src/
│   ├── config.py                     # Local Ollama config, CompactionConfig & BudgetConfig
│   ├── agent/
│   │   ├── prompts.py                # Spatial coordinate contract & milestone prompts
│   │   └── runner.py                 # Local Antigravity/Ollama agent execution loop
│   ├── telemetry/
│   │   ├── event_bus.py              # Append-only JSONL workflow event emitter
│   │   └── terminal_panel.py         # Live Rich terminal side-panel monitor
│   └── tools/
│       └── webgl_screenshot.py       # Headless Playwright WebGL sensor + pixel luma check
├── scripts/
│   ├── generate_voiceover.py         # Offline Kokoro ONNX (af_heart) TTS generator (39 clips)
│   └── record_demo.py                # Automated 1280x720 narrated demo recorder (Playwright + FFmpeg)
├── output/
│   ├── index.html                    # Self-contained procedural Three.js interactive app
│   ├── audio/                        # Pre-generated Kokoro af_heart .wav narration clips
│   └── videos/                       # Generated narrated MP4 & WebM walkthrough demos
└── docs/
    ├── architecture_infographic.png  # Vintage editorial system architecture infographic
    ├── prd.md                        # Product requirements document
    └── prompts/                      # Milestone prompt history
```

---

## Software Engineering & AI Engineering Concepts Used

### AI Engineering Concepts
| Concept | Implementation |
| :--- | :--- |
| **Offline Local Agent Harness** | Runs locally against Ollama (`qwen3:30b-a3b`, 32K context) via `LocalOpenAIAgentConfig` with `$0` cloud spend and full offline privacy. |
| **Closed-Loop Sensor Verification** | Instead of trusting text-only LLM output, the agent invokes headless Playwright Chromium (`SwiftShader` WebGL) to capture live renders, assert `Console errors: 0`, and check **mean pixel luma (`< 5` flags blank/black frames)**. |
| **Bounded Critique Loops & Context Hygiene** | Enforces `MAX_CRITIQUE_ROUNDS = 3`, `BudgetConfig(max_turns=30)`, and `CompactionConfig(token_threshold=24000)` to prevent runaway loops or context bloat across milestones (`M0 → M4`). |
| **Local Neural TTS (ONNX Runtime)** | Uses `kokoro-onnx` (`af_heart`) instead of heavy PyTorch/spaCy stacks for fast, reproducible voice synthesis on Apple Silicon / Python 3.13. |

### Software & Graphics Engineering Principles
| Principle | Implementation |
| :--- | :--- |
| **Contract-First Spatial Governance** | Shared anatomical coordinate spec (`1 unit = 10 cm`, torso `y = 0..18`, `-X` anatomical right, `+X` left, `+Z` anterior) ensures organs generated across separate milestones align cleanly. |
| **Decoupled Observability** | Append-only JSONL event bus (`output/events.jsonl`) with concurrent-safe tailing in a live `rich.live.Live` terminal dashboard (`src/telemetry/terminal_panel.py`). |
| **Procedural 3D & WebGL Craft** | Zero external `.glb`/texture dependencies in Phase 1; uses `CatmullRomCurve3`, vertex-deformed `BufferGeometry`, `MeshPhysicalMaterial`, `InstancedMesh` (135 intestinal villi), and `renderer.localClippingEnabled` for real-time organ cutaways. |
| **Deterministic E2E Testability** | Exposes `window.__bodyExplorerDebug` state telemetry so Playwright tests verify camera position, audio playback, pause/resume, BPM, and apple trajectory programmatically. |
| **Non-Destructive Demo Automation** | `scripts/record_demo.py` serves `output/` on an ephemeral port (`127.0.0.1:0`), injects runtime-only callout overlays without mutating `output/index.html`, and muxes wall-clock synced Kokoro narration via `ffmpeg`. |

---

## Quick Start

### 1. Open the Interactive 3D App
```bash
cd output
python3 -m http.server 8765 --bind 127.0.0.1
# Open http://127.0.0.1:8765/index.html
```

### 2. Install Python Environment (for Agent Harness, TTS & Demo Recorder)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium
```

### 3. Run Telemetry Monitor, Agent Loop, Voice-Over, or Demo Recorder
```bash
# Live terminal telemetry monitor (in a separate terminal)
python -m src.telemetry.terminal_panel

# Run the local Ollama agent milestone runner
python -m src.agent.runner

# Regenerate all 39 Kokoro (af_heart) voice-over clips
python scripts/generate_voiceover.py

# Re-record the narrated 1280x720 demo video (.mp4 + .webm)
python scripts/record_demo.py
```

---

## Phase 2 Roadmap (Z-Anatomy & Dual-Lens Clinical Mode)

- **Z-Anatomy + `TA2.csv` Pipeline (`scripts/build_z_anatomy_assets.py`):** Ingest authentic open-source Z-Anatomy Blender/GLB meshes and Terminologia Anatomica 2 metadata into a normalized `output/data/anatomy_graph.json` with graceful procedural fallback and `CC BY-SA 4.0` attribution.
- **Dual-Lens Inspector (`Kid` | `Surgeon` | `Both`):** Switch seamlessly between kid-friendly analogies and clinical TA2 terminology, anatomical levels, vascular/ductal supply, and surgical landmarks.
- **3D Leader Callouts & Label Density (`Off` | `Organs` | `Sub-Parts`):** Projected 3D pins with zero HUD clutter.
