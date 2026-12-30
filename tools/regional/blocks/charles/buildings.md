# William Street between Princess Anne and Charles · Exterior study

[buildings.py](buildings.py) uses the 16 December 2026 William Pilot publication in `Saved/phase4c/c1/blender/publish/current.json`. The editable scenes, original IDs and installed collision stay in place. Run `python -B tools/regional/blocks/charles/building_check.py` from the project root.

## References and interpretation

The [geographic inputs](../../../../data/README.md) include CC0 Virginia outlines and public-domain USGS returns from 27 December 2022. The block study uses the authored C1 shell dimensions and grade as its starting point. The coordinator compared private EagleView obliques from the city's Parcel Viewer dated 17, 20 and 26 March 2026. Only observations inform the shapes and colors. No images enter the project. The preview uses original geometry and the existing Context, 3L, Caroline Brick and Old Town Hall materials.

| Block and VGIN owner | Treatment and limits |
| --- | --- |
| F · 2317336, 2317319, 2317328 | The north side of William keeps the chamfered corner, wrapping red awning, tall shop windows, stepped cornices, cream row, gabled brick end and two Charles dormers. Two new white dormers on the William slope sit between the earlier pair. The narrow storefront colors and fascia graphics are estimates. |
| F · 2317339 | Keep the Charles frontage and upper hatch. Add a warm roof, eight court-facing dormers, two facing the mews, flashed eaves and five stacks along the inner row. The brick and painted court walls follow the original footprint and stepped eaves. The 52 openings facing the court and mews, including four grade-fitted doors, are inferred. Their alignment with individual units is uncertain. |
| F · 2317347, 2317354 | Use white painted walls at the irregular gables with visible brick on the end. Keep the blue-gray hip, porch, red masonry and light trim on 304 Amelia. |
| G · 2317240, 2317245, 2317247, 2317250, 2317257 | Two mirrored pairs and one wider building read as three masses. The six flights keep their original treads. White rails follow the actual stair pitch. Dark shutters, pale roofs and the setback slate upper stories follow the oblique. |
| G · 2317260, 2317278, 2317284 | Keep the traditional brick gable, stacks and shuttered end at 900 Princess Anne. The tall cream exterior at 904 retains the smooth C1 plaster, separate curved portico and steps. Four inset windows face west from the low south wing. Their spacing and the service coping remain estimates. |
| G · 2317261, 2317274, 2317298, 2317300 | Charles keeps its low shops and the corner terrace over a long pale canopy. Retain the original slope of all eight inclined William and Charles panes and follow the glass with bronze framing. The silver roof finish and frame divisions are estimates. |
| G · 2317306, 2317308, 2317315 | Retain the lower shop beside the brick dormer house. The shallow hip above the flat C1 cap at 300 William uses sage panels and zinc seams. The WilliamHigh review caught a tan stone finish on the first version. The pitch and rear extent are estimated. Keep the vermilion door, light trim and brick Princess Anne return. The inward-facing north wall carries two sash rows. The oblique supports openings here, but the eight bays per floor are approximate. |

Nine additional regional footprints retain their earlier meshes. F contains 2317322, 2317323, 2317327, 2317335 and 2317345. G contains 2317258, 2317287, 2317289 and 2317295. Count 16 building exteriors for budgeting. Four separately modeled canopies (2317274, 2317300, 2317319 and 2317328) and the portico (2317278) bring the number of revised IDs to 21. The geographic inventory labels two of these canopies as buildings. The authored meshes contain only the projecting covers.

## Verification and open issues

The preview hides four original C1 components numbered 0, 10, 20 and 30 and the installed `SM_C_Base_7050f883670a`. The C trim child stays visible. Blocks A and B, including the church, stay live. The pinned C1 readers verify original geometry, assignments, pivots and batch membership. The transfer contains 95,278 triangles for revised owners and 56,107 for shared owners. Offline tests compare all 21 unchanged neighbors at transfer precision and match the combined base and trim of eight previously detailed neighbors. Hanover contributes helper functions and original C1 inputs only.

The tests verify material availability and finite, nonduplicate triangles at float32 precision. They check 428 original panels, 24 display recesses 57 cm deep, eight angled lights, the returns and caps of the 52 added court openings, eight court-facing dormers and 20 new wing windows. Across 168 samples at 56 door panels, the visible threshold lies 1–18.2 cm above the modeled ground or stoop, sampled 8 cm outside the wall before paving overlays. Multiple panels can form one doorway. The 13 boards, stock and opening signs are illustrative.

The preview leaves collision unchanged. The added rails, court cuts, display interiors, overhangs and roof details need collision and streaming review before installation. Several roofs and service elevations remain simplified. No tenant identities, current opening hours or measured access routes are implied.
