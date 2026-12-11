Writing a clear **Product Requirements Document (PRD)** first locks down the architecture, scope, spatial coordinates, and verification gates so `qwen3:30b-a3b` builds cleanly in predictable milestones instead of drifting or bloating `output/index.html`.

Save this as `PRD.md` in the root of `inside-human-body` (you can also ask Antigravity to write it directly to `PRD.md`).

---

## Product Requirements Document (PRD): `inside-human-body`

### 1. Overview & Vision

* **Product Name:** Inside Human Body (`inside-human-body`)
* **Summary:** A self-contained, browser-based interactive 3D human anatomy explorer (`output/index.html`) built with procedural Three.js geometry and shaders—requiring zero external `.glb`/`.gltf` models or image textures—paired with a local AI agent build harness (`google-antigravity` + Ollama `qwen3:30b-a3b`), automated Playwright WebGL screenshot verification, and a live workflow side-panel monitor.
* **Primary Goal:** Let a user fly or walk *inside* a translucent 3D human body, inspect major organ systems across thoracic, abdominal, and circulatory zones, toggle physiological animations and X-ray cutaway layers, and view real-time step telemetry while the local agent builds and self-corrects the scene.

---

### 2. Target Users & Core Use Cases

1. **Builder / Developer (Primary):** Runs the local agent pipeline (`qwen3:30b-a3b` on Ollama) to iteratively generate, screenshot-verify, and refine the WebGL scene while watching live step execution in a side-panel monitor.
2. **End User / Explorer:** Opens `output/index.html` in any modern desktop browser to navigate inside the human torso, toggle organ systems, inspect individual organs, and switch camera presets.

---

### 3. System Architecture

| Layer | Responsibility | Key Files |
| --- | --- | --- |
| **Agent Harness** | Runs multi-turn build & self-critique loops against local Ollama (`qwen3:30b-a3b`) | `src/config.py`, `src/agent/prompts.py`, `src/agent/runner.py` |
| **Visual Verification Tool** | Serves `output/index.html` locally, captures multi-angle WebGL PNGs via headless Chromium, and reports console errors | `src/tools/webgl_screenshot.py` |
| **Dev Side-Panel Monitor** | Streams live workflow stages, tool calls, and critique rounds to a split terminal or browser side panel | `src/telemetry/event_bus.py`, `src/telemetry/terminal_panel.py`, `web_monitor/monitor.html` |
| **3D WebGL Deliverable** | Single-file Three.js application with procedural organs, lighting, controls, and interactive HUD | `output/index.html` |

---

### 4. Functional Requirements

#### FR-1: Self-Contained Procedural 3D Scene (`output/index.html`)

* **Zero External Assets:** Must load Three.js via CDN import map and generate all meshes, curves, materials, and lighting procedurally in code (no external `.glb`, `.obj`, or texture files).
* **Spatial Coordinate Standard:**
* Units: `1 unit = 10 cm` (torso height spanning `y = 0` to `y = 18`, centered at `x = 0, z = 0`).
* Anatomical Orientation: Anatomical right corresponds to `-X`, anatomical left corresponds to `+X`, anterior (front) corresponds to `+Z`, posterior (back) corresponds to `-Z`.


* **Anatomical Zones & Core Organs (v1 Scope):**
1. **Outer Body Shell & Skeletal Frame:** Semi-transparent torso silhouette (`MeshPhysicalMaterial` / Fresnel rim shader) and curved procedural ribcage (`TubeGeometry`) + spine column.
2. **Thoracic Cavity:** Left and right lungs (lobed procedural geometry + translucent pleura) with branching trachea/bronchi, and a central four-chambered heart shifted slightly toward `+X` (anatomical left).
3. **Digestive & Abdominal Zone:** Esophagus leading into a J-curved stomach (`LatheGeometry` / deformed tube), liver (upper right `-X`), coiled small and large intestines (`CatmullRomCurve3` + `TubeGeometry`), and bilateral kidneys (`-X` and `+X`, posterior).
4. **Circulatory Highway:** Major red arterial trunks (aorta arch + branches) and blue venous trunks (vena cava) connecting the heart to thoracic and abdominal organs.



#### FR-2: Navigation, Camera Presets & Cutaway Controls

* **Free Interior Navigation:** Smooth `WASD` + `Q/E` (up/down) movement with mouse-drag / pointer-drag 360° look and scroll-wheel speed adjustment; no hard collision traps that block entry into cavities.
* **Camera Presets (1-Click Fly-To):**
* `1`: Full Body Overview (exterior front-3/4 view)
* `2`: Inside Thoracic Cavity (heart, lungs, ribcage interior)
* `3`: Digestive & Abdominal Path (stomach, liver, intestines)
* `4`: Circulatory & Renal View (aorta, vena cava, kidneys)


* **X-Ray & Cutaway Controls:** Slider or toggle to switch outer skin and ribcage between *Translucent*, *Wireframe/X-Ray*, and *Hidden* so interior organs remain clearly visible.

#### FR-3: Interactive HUD & Physiological Motion

* **System Layer Toggles:** Checkboxes to show/hide **Outer Body**, **Skeletal (Ribs/Spine)**, **Respiratory**, **Cardiovascular**, and **Digestive** groups independently.
* **Click-to-Inspect:** Raycasting on organ meshes highlights the selected organ and displays a compact info card (Organ Name, System, Primary Function).
* **Physiological Animations (Toggleable Pause/Play):**
* Rhythmic cardiac contraction pulse on the heart (~72 BPM scaled smoothly).
* Subtle respiratory expansion/contraction on the lungs.
* Animated flow markers/pulses along major arterial and venous paths.



#### FR-4: Automated Screenshot & Self-Critique Loop

* **Headless WebGL Capture (`src/tools/webgl_screenshot.py`):** Launches a local HTTP server, opens `output/index.html` in headless Chromium (`--use-gl=angle --use-angle=swiftshader --enable-webgl`), captures PNGs from specified camera angles/presets, and captures any browser console/page errors.
* **Bounded Critique Rounds:** Up to `MAX_CRITIQUE_ROUNDS` (default `3`) per milestone to fix console errors, dark unlit interiors, anatomical left/right swaps, or overlapping geometry.

#### FR-5: Live Dev Side-Panel Workflow Monitor

* **Structured Event Stream (`output/events.jsonl`):** Appends JSON lines with `ts`, `milestone`, `stage` (`plan`, `code`, `screenshot`, `critique`, `done`, `error`), and `detail`.
* **Side-Panel Views:** Supports both a terminal live dashboard (`src/telemetry/terminal_panel.py` via `rich`) and an optional browser panel (`web_monitor/monitor.html`) showing current step status alongside the latest rendered screenshot.

---

### 5. Non-Functional Requirements

* **Performance:** Maintain smooth interactive frame rates (`>= 60 FPS` on desktop GPU) by keeping procedural segment counts balanced (`<= 150k` total triangles) and reusing materials/geometries where possible.
* **Local Model Compatibility (`qwen3:30b-a3b`):** Prompts must execute in discrete milestones rather than one giant single-shot rewrite so responses stay fast, valid, and well within `COMPACTION_TOKEN_THRESHOLD` (`24,000` tokens).
* **Code Quality:** Python 3.11+ type hints, purpose-driven docstrings/comments, and clean separation between agent orchestration, tools, and telemetry.

---

### 6. Phased Build Milestones & Acceptance Criteria

| Milestone | Deliverable | Acceptance Criteria |
| --- | --- | --- |
| **M0: Harness & Telemetry** | `src/telemetry/*`, `src/tools/webgl_screenshot.py`, `web_monitor/monitor.html` | Event bus writes `events.jsonl`; side panel updates live; screenshot tool captures a test HTML canvas with `0` console errors. |
| **M1: Body Shell, Camera Rig & HUD** | `output/index.html` (foundation) | Translucent torso silhouette, spine, ribcage, WASD + drag camera, 4 camera presets, and collapsible HUD render at 60 FPS with `0` errors. |
| **M2: Thoracic & Circulatory Systems** | Heart, lungs, trachea, aorta, vena cava added to `output/index.html` | Organs positioned accurately inside ribcage (`+X` heart offset), heartbeat/breathing animation active, system toggles work, verified via interior screenshots. |
| **M3: Digestive & Abdominal Systems + Inspect** | Esophagus, stomach, liver, intestines, kidneys + raycast info card | All abdominal organs placed without severe clipping, click-to-inspect displays organ metadata, 3 visual critique rounds completed cleanly. |

---

### 7. Out of Scope (v1)

* External 3D asset pipelines (Blender exports, `.glb` loaders, external texture packs).
* Micro-cellular / histological zoom levels (alveoli, nephrons, DNA).
* Multi-user networking or cloud database persistence.