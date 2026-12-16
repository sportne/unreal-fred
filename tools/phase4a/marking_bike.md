# William shared-lane paint

Edit [MarkingBike.blend](../../Art/Library/Streetscape/MarkingBike.blend) in Blender 5.2. The centre object, **Bicycle stencil | Edit flat**, is the reusable drawing. Its two neighbours are the grade-fitted meshes for Unreal. The flat drawing stays out of the transfer.

1. Edit the master in Edit Mode. Its local X points right and +Y points ahead. Keep Z at zero, the origin fixed and rotation and scale unchanged. Keep the outline within ±0.95 m horizontally and ±1.95 m longitudinally. Keep the wheel and frame cutouts open. Refit uses boundary edges, so remove duplicate vertices and keep the faces inside each stroke connected.
2. Save the drawing. For surveyed station corrections, update [marking_bike.py](marking_bike.py) as well. Keep west and east in the same order and retain their IDs. Station changes require another fit. Each fitted mesh already contains the changes of slope under its entire footprint.
3. Run this command from the project root to rebuild **both** fits in a separate working copy. The fitted objects in that copy are replaced, so move any intended design edits to the master first.

    ```powershell
    & 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/marking_bike_seed.py -- --refit
    ```

4. Review `Saved/phase4a2/marking_bike/MarkingBike.blend` before saving the accepted copy back to the library with relative paths. Re-export only `MarkingBike.blend` using the [junction workflow](README.md). Rebuild the placement stage to pick up survey corrections. Check both silhouettes from the approach, both chevrons pointing toward Caroline, separation from lane and stall paint, and the 2 mm offset along all edges. The underlying road supplies collision.

## Evidence and limits

The September 2025 city corridor study and VGIN segment 353506 support shared-lane markings and traffic toward Caroline. See the [street study](../../Saved/phase3m/evidence/evidence.md) and [source terms](../../data/README.md). The two positions in the block-side lane are estimates. The 218 William packet of 11 May 2026 includes an aerial map dated 23 April. Its scale bar and plaza ladder locate the west symbol. The 922 Caroline packet of 12 January 2026 shows both markings. A map label partially covers the east symbol. Exposure dates are unknown.

These images are private visual references only, with redistribution rights unverified. The bicycle and paired chevrons are original geometry. The paint uses the project's existing 3M2 stripe material. The original wheel proportions, fading and precise stationing remain unverified.
