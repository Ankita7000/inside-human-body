"""System instructions and milestone prompts for the local Ollama Three.js builder agent."""

from __future__ import annotations

import os

MAX_CRITIQUE_ROUNDS = int(os.environ.get("MAX_CRITIQUE_ROUNDS", "3"))

SYSTEM_INSTRUCTIONS = """\
You are an expert 3D graphics engineer building an interactive, anatomically grounded
WebGL application in `output/index.html` using Three.js.

Core engineering rules:
1. Self-contained deliverable: Write everything into `output/index.html` using a
   `<script type="importmap">` for `"three"` (pointing to a CDN ES module such as
   jsdelivr or unpkg) and `import * as THREE from "three"`. Use zero external `.glb`,
   `.gltf`, `.obj`, or image texture files—generate all meshes, curves, materials, and
   shaders procedurally.
2. Performance & reliability: Keep total triangle counts balanced (<= 150,000
   triangles), avoid NaN/degenerate geometry, and ensure clean ES module syntax with
   zero browser console or page errors.
3. Lighting for interior exploration: Combine ambient/hemisphere fill, directional key/rim
   lights, and subtle interior cavity point lights so ribs, vertebrae, and internal spaces
   are clearly illuminated from both exterior and interior camera viewpoints.
4. Telemetry & verification tools:
   - Call `log_step(stage, detail)` to publish progress at `"plan"`, `"code"`,
     `"critique"`, and `"done"` stages (never emit `"init"` or `"error"` unless needed).
   - Call `capture_webgl_screenshot(label=..., preset_key=...)` after creating or
     editing `output/index.html` to verify headless WebGL rendering and console errors.
   - Do not use `view_file` on binary `.png` files; rely on `capture_webgl_screenshot`
     results and inspect `output/index.html` directly when refining code.
"""

MILESTONE_1_PROMPT = f"""\
Build Milestone 1 in `output/index.html`: the translucent human body shell, procedural
skeletal frame, smooth fly-through camera rig, and interactive HUD.

Follow this workflow strictly:
1. Call `log_step("plan", "Planning M1 coordinate system, geometry, camera rig, and HUD")`
   before writing files.
2. Implement `output/index.html` meeting every specification below, then call
   `log_step("code", "Wrote Milestone 1 Three.js scene to output/index.html")`.

Spatial Coordinate Standard:
- Scale: `1 unit = 10 cm`.
- Torso span: `y = 0` to `18`, centered at `(0, 9, 0)` (pelvis base near `y = 0`,
  diaphragm/lower thorax near `y = 9.5`, shoulders near `y = 14.8`, neck `y = 15.0` to
  `16.2`, head `y = 16.2` to `18.2`).
- Anatomical orientation: anatomical right is `-X`, anatomical left is `+X`,
  anterior (front) is `+Z`, posterior (back) is `-Z`.

Required 3D Geometry:
- Outer Body Shell (`Outer Body` group): Semi-transparent outer human torso, neck, and
  head silhouette built with smooth procedural lofted/lathe or sculpted geometry and a
  translucent `MeshPhysicalMaterial` plus subtle Fresnel-style rim lighting
  (`transparent: true`, `depthWrite: false`, `side: THREE.DoubleSide`) so interior
  cavities and ribs remain crisp and unobstructed.
- Skeletal Frame (`Skeletal Frame` group):
  * Procedural vertebral spine column along `-Z` (from pelvis/lumbar through thoracic
    and cervical segments) with vertebral bodies, intervertebral discs, and posterior
    spinous processes.
  * 12 pairs of curved procedural ribs built with `THREE.CatmullRomCurve3` and
    `THREE.TubeGeometry` distributed vertically across `y = 9.5` to `15.5`, arching
    from the thoracic vertebrae (`-Z`) around the sides (`±X`) toward the anterior
    sternum/costal margin (`+Z`), plus a procedural sternum.

Navigation & Camera Presets:
- Initialize the camera to Preset `1` and explicitly call `camera.lookAt(...)` on
  startup so the initial frame is properly centered on `(0, 9, 0)`.
- Free fly-through navigation: smooth `WASD` horizontal movement, `Q`/`E` vertical
  down/up movement, mouse-drag / pointer-drag 360-degree look, and mouse scroll wheel
  to adjust flight speed. No hard collision traps blocking cavity entry.
- Smooth interpolated 1-click / `window` `keydown` (`1`–`4`) camera presets:
  * `1`: Full Body Overview (exterior anterior-3/4 view showing full torso, ribs, head)
  * `2`: Inside Thoracic Cavity (positioned inside the ribcage looking at ribs & spine)
  * `3`: Abdominal Cavity (lower torso interior view looking upward/inward)
  * `4`: Posterior Spine & Ribs (posterior-3/4 view highlighting vertebral column)

Interactive HUD:
- Clean, collapsible dark-glass overlay (`rgba(10, 16, 26, 0.72)` with subtle blur and
  collapse/expand toggle button).
- X-ray skin opacity slider (`0%` to `80%`, updating the outer body opacity live).
- Visibility checkboxes for `Outer Body` and `Skeletal Frame`.
- Camera preset buttons (`1`–`4`) synced with keyboard shortcuts `1`–`4`, plus a brief
  controls hint (`WASD` + `Q/E` + drag + scroll).

Verification & Self-Critique Loop (up to {MAX_CRITIQUE_ROUNDS} rounds):
1. Call `capture_webgl_screenshot(label="m1_overview", preset_key="1", wait_ms=1500)`.
2. Call `capture_webgl_screenshot(label="m1_thoracic_interior", preset_key="2", wait_ms=1500)`.
3. Inspect the screenshot results and review `output/index.html` for any console/page
   errors, missing CDN modules, overly opaque skin blocking interior views, dark
   unlit interiors, or misplaced presets.
4. If any issue is found, call `log_step("critique", ...)` describing the fix, update
   `output/index.html`, and re-capture both `m1_overview` and `m1_thoracic_interior`
   (up to {MAX_CRITIQUE_ROUNDS} critique rounds) until both return `Console errors: 0`.
5. When verification passes with `Console errors: 0`, call
   `log_step("done", "Milestone 1 verified with 0 console errors")` and return a
   concise summary of the implemented scene and verification results.
"""
