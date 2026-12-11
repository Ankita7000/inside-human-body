Upgrade `output/index.html` from an exterior model viewer into an immersive **Body Room / Walk-Through Anatomical Chamber** experience while preserving existing controls, coordinate conventions (`1 unit = 10 cm`, torso `y = 0..18`, `-X` anatomical right, `+X` anatomical left, `+Z` front, `-Z` back), and zero console errors:

1. Telemetry & Planning:
   - Call `log_step("plan", "Reframing camera stations and inspector into a walk-through Body Room with components and neighbors")` before modifying `output/index.html`.

2. Walk-Through Body Room & Safe Vantage Stations:
   - Add a subtle interior **Chamber Floor / Reference Plane** (`y` aligned to the active cavity floor, low-opacity grid/ring) and soft cavity rim lighting so stepping inside feels like entering a structured anatomical chamber rather than clipping through solid walls.
   - Define **Organ Stations** (`Heart`, `Lungs & Airways`, `Aorta & Vena Cava`, `Liver`, `Stomach`, `Small & Large Intestines`, `Kidneys`) where each station places the camera at a clear, unobstructed observation point slightly offset from nearby meshes (never buried inside a mesh) and aims smoothly at the target organ.
   - Add `Prev Station` and `Next Station` buttons in the HUD/Inspector (and `N` / `B` keys) so the user can step from organ to organ at their own pace, plus keep Guided Tour (`T`) stepping smoothly through these stations.

3. Organ Components & Neighboring Organs in the Inspector:
   - Enrich each organ's `userData` metadata with:
     * `components`: array of key anatomical components/sub-structures (e.g., chambers, lobes, segments, vessels/ducts).
     * `neighbors`: array of adjacent organ/structure names that sit next to it.
   - Update the **Organ Inspector Card** to display:
     * Organ Name, System badge, and Primary Function
     * **Components** list (chips/bullets)
     * **Neighbors** list (clickable chips that step the camera to that neighboring organ station when available)
     * A **Context Mode** toggle (`Neighbors Visible` vs. `Highlight Focus` which gently dims non-neighboring/non-selected meshes so components and neighbors stand out clearly).

4. Verification & Critique Loop:
   - Call `log_step("code", "Implemented Body Room stations, organ components, and neighbor inspection in output/index.html")`.
   - Call `capture_webgl_screenshot` for `m4_body_room_heart` (`preset_key="2"`), `m4_body_room_overview` (`preset_key="1"`), and `m4_body_room_abdominal` (`preset_key="3"`).
   - Verify `Console errors: 0`, non-blank renders, and clear visibility of the inspector card without blocking the organ; run up to `MAX_CRITIQUE_ROUNDS` (3) targeted fixes if needed, then call `log_step("done", "Body Room view verified")`.
