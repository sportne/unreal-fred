# R16 regional road decks

The [R6 treatment map](../../phase4roads/regional.md) kept a separate
road slot on some bridge spans, overpasses and approaches. In the R2
readbacks every one of the 89,508 triangles in that slot repeats the same
three UVs, `(0,0)`, `(1,0)` and `(0,1)`. Assigning a normal asphalt material
directly would restart a whole 4 m square on each triangle.

The [installer](deck_run.py) gives that slot a new material in the streamed
city. The material samples both [R16 asphalt maps](surface.md) at world XY
divided by 400 cm. This matches the neighboring asphalt coordinates modulo
one repeat. The normal follows the interpolated road grade with the chip
relief projected onto that plane. Only the normal relief fades on steep
faces. The horizontal projection can still stretch the color and roughness
patterns there. The only new material is
`/Game/World/Regional/StreetFinish/M_R16_Deck`.

## Scope

Only slot 0 of the eleven `SM_WP_C<id>_road_block` components in
`/Game/World/Regional/L_RegionalStream` changes. The IDs are 1, 2, 306, 313,
314, 315, 319, 320, 321, 325 and 326. [The inventory](deck.py) pins the
source mesh and original actor package for each one. Slot 1 retains
`MI_3M_Asphalt`. The underlying static meshes, collision, original
`MI_WP_road_1ffa9ec07b8006bf` material, bridge structure and paint stay intact.
The same meshes in historical maps retain their original materials.

The legacy slot covers about 414,352 m² in horizontal projection. Of the
198 [painted links](roads.md), 34 include the R6 original road treatment.
Sampling the support at each paint triangle's center and summing its area
estimates 2,153 m² of paint on the legacy slot. About 6 m² is on the separate
road extension, outside this change. New [campus paths](campus.md) already
use the updated brick, slab and formed concrete materials.

These are project-authored surfaces and estimated finishes. The existing
road layout uses CC0 VGIN Q3 2026 centerlines retrieved 13 December 2026
and public-domain USGS 3DEP terrain surveyed 27 December 2022. See
[geographic credits](../../../data/README.md). This pass adds no imagery,
survey data or geometry. It assumes dry asphalt across the selected road
surfaces. The actual paving mix at each elevated span is unverified.

## Rebuild and check

Run `python -B tools/regional/r16/deck_test.py` to check the inventory. With
the optional R2 readbacks and NumPy, it also checks the R2 index and mesh
hashes, readback digests, UV registration, original slot layout and projected
area. After the R16 surface installation,
run two separate UE 5.9 commandlets following the [lighting example](light.md#install-or-verify)
with the script set to `tools/regional/r16/deck_run.py` and the environment
variable `FRED_R16_DECK_MODE` set first to `apply`, then `verify`. Use
`-AllowCommandletRendering -RenderOffscreen -d3d11` for the material build.

Application checks the original asset hashes and component properties before
overriding the slot. Reload verifies the graph, texture references, both
bindings, transform, collision profile and unchanged meshes. Local reports
go to `Saved/R16/deck`. Compare PaintBridge and PaintEast for aggregate
continuity down the deck. Use PaintUS1 as a control on the standard asphalt.
At the joins check the white and yellow paint from both directions, then
look across the grade for changes of texture scale or bright triangle edges.
