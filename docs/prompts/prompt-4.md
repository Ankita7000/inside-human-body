Update `output/index.html` for Milestone 3 (Digestive & Abdominal Systems, Renal System, and Interactive Click-to-Inspect) while preserving all existing Milestone 1 and Milestone 2 geometry (torso shell, spine/ribcage, lungs, trachea/bronchi, beating heart, aorta, vena cava), WASD/QE + drag navigation, camera presets, dark-glass HUD, and coordinate conventions (`1 unit = 10 cm`, torso `y = 0..18`, `-X` anatomical right, `+X` anatomical left, `+Z` front, `-Z` back):

1. Telemetry & Planning:
   - Call `log_step("plan", "Adding digestive, abdominal, and renal organs plus raycast click-to-inspect")` before modifying `output/index.html`.

2. Digestive System (`digestiveGroup`):
   - **Esophagus:** Smooth vertical procedural tube descending behind the trachea/heart (`z ≈ -0.45`, `y = 16.0` down through the diaphragm level at `y = 9.8`) into the upper stomach.
   - **Liver:** Sculpted multi-lobed wedge-shaped organ in the upper-right abdominal cavity (`x ≈ -1.1`, `y ≈ 9.2`, `z ≈ +0.4`, rich reddish-brown `#7f1d1d` / `#991b1b` `MeshPhysicalMaterial`) tucked beneath the right diaphragm/lower ribs.
   - **Stomach:** J-curved pouch (`LatheGeometry` / tapered deformed `TubeGeometry`) in the upper-left abdomen (`x ≈ +0.95`, `y ≈ 8.7`, `z ≈ +0.45`, warm rose/peach tissue `#e11d48` / `#fda4af`) connecting the esophagus to the duodenum.
   - **Small & Large Intestines:** Coiled serpentine small intestine (`CatmullRomCurve3` + `TubeGeometry`, `y = 4.6` to `7.4`, centered near `z ≈ +0.45`, coral/pink `#fb7185`) framed by a thicker segmented large intestine / colon frame (`ascending` on `-X`, `transverse` across `y ≈ 7.6`, `descending` on `+X` down to `y ≈ 4.2`, `#f43f5e`).

3. Renal / Urinary System (`renalGroup`):
   - **Bilateral Kidneys:** Two bean-shaped procedural organs positioned posteriorly (`z ≈ -0.95`, `y ≈ 7.8`) flanking the spine at `x ≈ -1.15` (right kidney, slightly lower) and `x ≈ +1.15` (left kidney), colored deep burgundy (`#881337`), connected via thin ureter tubes descending toward the lower pelvic floor (`y ≈ 3.8`) and short renal arteries/veins linking to the descending aorta and inferior vena cava.

4. Interactive Click-to-Inspect & HUD Updates:
   - Assign descriptive `userData` metadata (`{ name, system, function }`) to every organ mesh (Heart, Left Lung, Right Lung, Trachea, Aorta, Vena Cava, Esophagus, Liver, Stomach, Small Intestine, Large Intestine, Right Kidney, Left Kidney, Spine & Ribcage).
   - Add `THREE.Raycaster` pointer click detection on the canvas (ignoring drag orbits > 5px) that highlights the clicked organ with a subtle emissive glow and displays a compact floating **Organ Inspector Card** in the bottom-right corner showing **Organ Name**, **System**, **Primary Function**, and a **Close (`×`)** button.
   - Add `Digestive` and `Renal` visibility checkboxes to the dark-glass HUD alongside `Outer Body`, `Skeletal Frame`, `Respiratory`, and `Cardiovascular`.
   - Update Camera Presets (`1`–`4`) so:
     * `1`: Full Body Overview (exterior front-3/4 view showing all systems inside translucent torso)
     * `2`: Thoracic Cavity (heart, lungs, trachea, aortic arch)
     * `3`: Digestive & Abdominal Path (liver, stomach, small & large intestines at `(0, 7.2, 6.5)` looking toward `(0, 6.8, 0)`)
     * `4`: Posterior Circulatory & Renal View (aorta, vena cava, kidneys, spine)

5. Verification & Critique Loop:
   - Call `log_step("code", "Implemented digestive/renal organs and raycast Organ Inspector in output/index.html")`.
   - Call `capture_webgl_screenshot` for `m3_overview` (`preset_key="1"`), `m3_abdominal` (`preset_key="3"`), and `m3_renal_posterior` (`preset_key="4"`).
   - Verify `Console errors: 0`, no severe organ clipping or dark unlit cavities, and all HUD toggles intact; run up to `MAX_CRITIQUE_ROUNDS` (3) targeted fixes if needed, then call `log_step("done", "Milestone 3 verified")`.
