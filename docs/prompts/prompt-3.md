Update `output/index.html` for Milestone 2 (Thoracic & Circulatory Systems) while keeping all existing Milestone 1 torso geometry, spine/ribcage, WASD/QE + drag navigation, 4 camera presets, dark-glass HUD, and coordinate conventions (`1 unit = 10 cm`, torso `y = 0..18`, `-X` anatomical right, `+X` anatomical left, `+Z` front, `-Z` back) intact:

1. Telemetry & Planning:
   - Call `log_step("plan", "Adding respiratory and cardiovascular organs to thoracic cavity")` before modifying `output/index.html`.

2. Respiratory System (`respiratoryGroup`):
   - Build a procedural trachea tube along the midline (`x = 0`, `y = 16.2` down to `y = 13.8`) branching into left (`+X`) and right (`-X`) main bronchi (`TubeGeometry` with cartilage-ring styling).
   - Build sculpted, lobed procedural left and right lungs (`y = 10.6` to `15.1`, flanking the heart inside the ribcage) using smooth translucent tissue material (`MeshPhysicalMaterial`, `opacity: 0.72`, `transparent: true`, `side: THREE.DoubleSide`) so internal vessels remain visible.
   - Animate gentle rhythmic breathing expansion/contraction (~14 breaths/min) when physiological motion is active.

3. Cardiovascular System (`cardiovascularGroup`):
   - Build a stylized, multi-chambered procedural heart positioned slightly toward anatomical left (`x ≈ +0.45`, `y ≈ 12.1`, `z ≈ +0.55`) inside the thoracic cavity, tilted slightly downward and left, with a smooth rhythmic systolic/diastolic pulse (~72 BPM) when motion is active.
   - Build procedural `CatmullRomCurve3` + `TubeGeometry` pathways for:
     * Arterial trunk (crimson `#dc2626`): Ascending aorta, aortic arch curving over the heart, and descending thoracic/abdominal aorta along `-Z` beside the spine.
     * Venous trunk (deep blue `#2563eb`): Superior and inferior vena cava entering the right atrium (`-X` side of the heart).
   - Add small animated glowing pulse spheres traveling along the arterial and venous curves to visualize blood flow.

4. HUD Controls & Camera Framing:
   - Add `Respiratory` and `Cardiovascular` visibility checkboxes to the dark-glass HUD alongside `Outer Body` and `Skeletal Frame`.
   - Add a `Motion: Playing / Paused` toggle button in the HUD to start/stop heartbeat, breathing, and blood-flow particle motion.
   - Ensure Preset `2` (Inside Thoracic Cavity) frames the beating heart, lungs, aortic arch, and inner ribcage clearly without clipping into lung meshes.

5. Verification & Critique Loop:
   - Call `log_step("code", "Implemented heart, lungs, trachea, and major vessels in output/index.html")`.
   - Call `capture_webgl_screenshot` for `m2_thoracic_organs` (`preset_key="2"`), `m2_overview` (`preset_key="1"`), and `m2_thoracic_angled` (`preset_key="2"`, `yaw_drag_px=140`).
   - Verify `Console errors: 0` and non-blank renders; run up to `MAX_CRITIQUE_ROUNDS` (3) fixes if any console errors, dark interiors, or organ overlaps occur, then call `log_step("done", "Milestone 2 verified")`.
