Inspect `output/index.html` and fix why `output/screenshots/m1_thoracic_interior.png` shows a white top bar over a completely black WebGL viewport:

1. Full-Viewport Canvas & Floating Dark-Glass HUD:
   - Set `html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #070b14; }` and append `renderer.domElement` as a full-screen `position: fixed; inset: 0; display: block;` canvas sized to `window.innerWidth` × `window.innerHeight` (with a `resize` listener).
   - Float the HUD (`position: fixed; top: 16px; left: 16px; z-index: 10;`) as a compact translucent dark-glass card (`rgba(12, 18, 32, 0.78)`, `backdrop-filter: blur(8px)`, light text, subtle border) instead of a full-width white top bar.

2. Guarantee Visible 3D Lighting, Double-Sided Materials & Framing:
   - Ensure Three.js loads reliably via an `<script type="importmap">` pointing to `https://unpkg.com/three@0.170.0/build/three.module.js` and verify `renderer.render(scene, camera)` runs inside `requestAnimationFrame`.
   - Add strong multi-angle lighting (`HemisphereLight(0xdbeafe, 0x1e293b, 1.4)`, `DirectionalLight` front/back, and a warm interior `PointLight(0xffccd5, 2.2, 25)` inside the thoracic cavity at `(0, 12.5, 0)`).
   - Use `side: THREE.DoubleSide` on the translucent outer torso shell (`opacity: 0.28`, `transparent: true`, `depthWrite: false`) and bright anatomical materials for the vertebral spine and 12 pairs of curved ribs (`y = 9.5` to `15.5`) so they remain clearly visible from both outside (`Preset 1`) and inside (`Preset 2`).
   - Verify Preset `1` places the camera outside looking at the full torso `(0, 9.5, 0)` from `(0, 11, 24)` and Preset `2` places the camera inside the thoracic cavity at `(0, 12.2, 2.2)` looking toward `(0, 12.5, -1.5)` so the inner ribcage and spine fill the frame.

3. Pixel-Check Guardrail & Re-Verification:
   - In `src/tools/webgl_screenshot.py`, compute mean pixel brightness of the saved PNG (using Playwright canvas/image evaluation or Pillow/standard lib) and append `| WARNING: Image is nearly all black` if mean brightness < 5 so text-only models detect blank renders.
   - Re-run `capture_webgl_screenshot` for `m1_overview` (`preset_key="1"`) and `m1_thoracic_interior` (`preset_key="2"`) and confirm both screenshots show non-black 3D geometry with `Console errors: 0`.
