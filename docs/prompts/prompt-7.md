Transform `output/index.html` into an immersive, kid-friendly **Giant Walk-In Body Room** where the user stands *inside* the open anatomical chambers, can touch individual organ sub-components, and sees glowing physical connections tying neighboring organs together:

1. Telemetry & Planning:
   - Call `log_step("plan", "Redesigning into a giant walk-in Body Room with inside-cavity camera framing, touchable sub-components, and glowing connection pathways")` before editing `output/index.html`.

2. True "Inside the Body Room" Spatial Framing (No Rib Bars Blocking View):
   - Use a wide, immersive first-person perspective (`FOV = 68`) and place all interior stations **inside** the open anterior cavity (`z` behind the front sternum/rib plane, looking slightly inward/angled across the open chamber) so white rib bars NEVER sit between the camera and the organs.
   - Make the anterior chest/abdominal wall cutaway/transparent from the inside (`side: THREE.BackSide` or faded anterior rib arcs when inside the cavity) while keeping the posterior spine, posterior ribs, and inner body wall curved around the far side like the walls of a giant cavern.
   - Add subtle glowing **Observation Decks / Cavity Floor Rings** (`Thoracic Chamber`, `Digestive Chamber`, `Renal & Filtration Chamber`) with soft floor grid lines so the user feels like they are walking inside a giant living pavilion.

3. Individually Touchable Sub-Components (Granular Raycasting):
   - Split major organs into distinct, clickable child meshes so a kid can touch and inspect every part:
     * **Heart:** `Right Atrium`, `Left Atrium`, `Right Ventricle`, `Left Ventricle`
     * **Major Vessels:** `Aortic Arch`, `Descending Aorta`, `Superior Vena Cava`, `Inferior Vena Cava`
     * **Respiratory:** `Trachea (Windpipe)`, `Left & Right Bronchi`, `Left Lung`, `Right Lung`
     * **Digestive:** `Esophagus`, `Stomach`, `Liver`, `Small Intestine`, `Large Intestine`
     * **Renal:** `Right Kidney`, `Left Kidney`, `Ureters`
   - Give every clickable sub-mesh `userData = { name, parentOrgan, system, kidSummary, connectsTo: [list of connected component names], cameraOffset }`.

4. Gentle Dimming & Glowing "How It Ties Together" Connections:
   - When any component is clicked or stepped to (`Next` / `Prev` / `Follow Connection`):
     * **Selected Component:** `100%` opacity + warm golden/cyan emissive glow.
     * **Directly Connected Neighbors (`connectsTo`):** `90%` opacity + highlighted animated flow pulses along the connecting tubes/tracts (e.g., blood flow from `Left Ventricle` -> `Aortic Arch` -> `Descending Aorta`, air flow from `Trachea` -> `Bronchi` -> `Lungs`, food path from `Esophagus` -> `Stomach` -> `Small Intestine` -> `Large Intestine`).
     * **All Unrelated Meshes & Outer Shell:** gently dimmed to `10%–14%` opacity (`transparent: true`, `depthWrite: false`) so they never block sightlines.
   - Include a **Dim Others: On / Off** toggle in the Inspector Card and restore normal opacities when closed (`×` or `Esc`).

5. Kid-Friendly Inspector Card ("Touch & Follow Connections"):
   - In the bottom-right card, show:
     * **Component Name** + parent organ & system badge
     * **Kid-Friendly Explanation** (clear, engaging 1–2 sentence explanation of what this part does)
     * **Connected Parts ("Follow the Path"):** clickable chips for each item in `connectsTo` that smoothly glide the camera inside the chamber to that connected part.

6. Verification & Critique Loop:
   - Call `log_step("code", "Implemented giant walk-in Body Room, sub-component raycasting, and gentle-dim connection paths in output/index.html")`.
   - Call `capture_webgl_screenshot` for `m5_inside_thoracic_room` (`preset_key="2"`), `m5_inside_digestive_room` (`preset_key="3"`), and `m5_body_overview` (`preset_key="1"`).
   - Confirm `Console errors: 0`, verify that `preset_key="2"` and `"3"` have unobstructed interior sightlines (no rib bars across the foreground) and active gentle dimming, run up to `MAX_CRITIQUE_ROUNDS` (3) fixes if needed, then call `log_step("done", "Giant walk-in Body Room verified")`.
