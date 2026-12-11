Update `output/index.html` for Milestone 4 (Interactive Medical Cross-Section Clipping, Hover Tooltips, and Guided Anatomical Tour) while keeping all existing Milestone 1–3 organs, skeletal frame, outer body shell, WASD/QE + drag navigation, 4 camera presets, raycast Organ Inspector card, dark-glass HUD, and coordinate conventions (`1 unit = 10 cm`, torso `y = 0..18`, `-X` anatomical right, `+X` anatomical left, `+Z` front, `-Z` back) intact:

1. Telemetry & Planning:
   - Call `log_step("plan", "Adding WebGL cross-section clipping slider, hover labels, and Guided Tour mode")` before editing `output/index.html`.

2. WebGL Cross-Section Clipping Plane:
   - Enable `renderer.localClippingEnabled = true`.
   - Define an anterior-posterior clipping plane (`new THREE.Plane(new THREE.Vector3(0, 0, -1), 3.0)`) and apply it across the outer body shell, skeletal frame, and organ materials so sliding from `100%` (full body) down to `0%` slices smoothly from anterior (`+Z`) to posterior (`-Z`), revealing internal cross-sections without turning the interior black.
   - Add a `CROSS-SECTION SLICE` slider (`0%` to `100%`, default `100%`) with live percentage readout in the dark-glass HUD.

3. Hover Organ Tooltip:
   - Reuse the existing `THREE.Raycaster` on `pointermove` (throttled via `requestAnimationFrame` or pointer delta) to detect hovered organ meshes that carry `userData.name`.
   - Display a compact floating dark-glass tooltip near the cursor (`pointer-events: none`) showing `userData.name` and a subtle `userData.system` badge, hiding automatically when the pointer leaves organ meshes or while dragging the camera.

4. Guided Anatomical Tour Mode (`T`):
   - Add a `Guided Tour: Off / Active` toggle button in the HUD (also bound to the `T` key).
   - When active, smoothly interpolate camera position and look-at target along a looping anatomical tour through 4 key stops (~5 seconds per stop with smooth cubic easing):
     * Stop 1: **Exterior Overview** — full translucent torso & skeletal frame
     * Stop 2: **Thoracic Cavity** — beating heart, lungs, trachea, and aortic arch
     * Stop 3: **Digestive Tract** — liver, stomach, and coiled intestines
     * Stop 4: **Posterior Renal & Circulatory** — descending aorta, vena cava, and kidneys
   - At each stop, automatically highlight the featured organ and update the bottom-right **Organ Inspector Card** with that organ's `name`, `system`, and `function`.
   - Cancel/pause Guided Tour automatically if the user presses any movement key (`WASD`/`QE`), clicks a camera preset (`1`–`4`), or drags the camera manually.

5. Verification & Critique Loop:
   - Call `log_step("code", "Implemented cross-section clipping, hover tooltips, and Guided Tour in output/index.html")`.
   - Call `capture_webgl_screenshot` for `m4_overview` (`preset_key="1"`), `m4_guided_tour` (`preset_key="t"`), and `m4_thoracic_tour` (`preset_key="2"`).
   - Verify `Console errors: 0`, non-blank renders, and clean HUD layout; run up to `MAX_CRITIQUE_ROUNDS` (3) targeted fixes if needed, then call `log_step("done", "Milestone 4 verified")`.
