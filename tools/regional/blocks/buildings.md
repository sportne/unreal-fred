# Market Square neighbors • exterior preview

[buildings.py](buildings.py) reads the 16 December 2026 William Pilot publication at `Saved/phase4c/c1/blender/publish/current.json`. It verifies each original mesh against the [regional source index](../../phase4b/streaming/source/batches.json) by regenerating the original position, UV and material buffers in order. A separate SHA-256 constant `C1_REVIEWED` pins the three batch names, ordered owner IDs, pivots, ordered material slots, triangle counts and transfer digests. Republishing both files still triggers review if these fields change. Check all face assignments before updating the constant.

Run `python -B tools/regional/blocks/building_check.py` from the project root. [compare.py](compare.py) assembles the preview. Only the three original render components named by `HIDE` become invisible in that game process. Collision and all authored source assets stay in place. The 20 in-memory render meshes use the batch pivot at (0, 0, −1000) cm.

## Scope and evidence

Buildings follow the December 2026 [Context](../../phase4b/README.md) edits. See the [geographic notes](../../../data/README.md) for original CC0 Virginia footprints and public-domain December 2022 USGS heights. Architectural details and display geometry are original. The preview uses existing project shaders and textures from Context, 3L, Caroline Brick and Old Town Hall. The coordinator compared the rows with private March 2026 city EagleView obliques on 28 December 2026. Those views inform color, broad silhouette and visible features only. Do not include photographs in the transfer. The evidence is stronger for street elevations than for interiors or backs.

| Block and VGIN ID | Retained evidence and new interpretation |
|---|---|
| A • 2317343, 2317360 | William north side and Princess Anne return. The 17 March south and 26 March west views support tall arched bank lights, pale adjacent bays, pink and gray shopfronts and a terracotta canopy. Profiles, glazing divisions, lettering and stock are estimates. |
| A • 2317352, 2317368 | 1013 Princess Anne and the low Caroline store. Retain the authored outlines. Color and door locations remain provisional. |
| A • 2317388, 2317384 | Church, education wing, theater and separately authored projecting canopy. The west and east comparisons support tall white pilasters, black canopy, white church and red doors. The Amelia observation supports a white switchback stair over the central three window columns. The source has four rows of windows and the image interpretation suggested five. Keep four pending review. The stair is decorative. Platforms below alternate sills and a guarded roof landing are inferred. The 4B theater identification informs the original marquee lettering. |
| A • 2317402 | Existing apothecary refit and three dormers. Retain the original shutters, openings and roof. |
| B • 2317424 | Long mixed Caroline and William row. The 17 March north and 26 March west views support the red cone, blue and slate runs, shutters, dormers, light plaster and cupola. Add two pairs of gabled dormers and retain the C1 roof breaks. The exact green exterior stair location remains uncertain. |
| B • 2317372, 2317395, 2317383 | William river end, Sophia house and associated rear gallery. Preserve the gallery geometry and material. The 17 March view supports a light gray isolated house and dark roof. Retain the C1 brick substrate under the pale wash on 2317395. Paint tone and actual wall construction remain uncertain. |
| C • 2317350 | Caroline, George, Sophia and William returns. The 26 March west view supports the arched upper lights, cream setback, dark display windows, awnings and dormer pair. Cut three arched openings and three terrace lights. The rear observations support warehouse shutters, paneled door, green arch and paired sashes on George. Bay spacing and all thresholds are inferred. |
| C • 2317349 | Existing station mass and window layout. Preserve its authored elevations and add framing and door hardware. |

## Limits

Twelve of the 13 target IDs change geometry or material assignments. Gallery 2317383 retains its 168 triangles and ReBalcony material. All 13 receive regenerated texture coordinates.

The 13 retained IDs describe several joined rows and accessory elements. Nine other procedural IDs in these blocks remain in their existing batches. They are 2317317, 2317338, 2317342, 2317344, 2317348, 2317358, 2317371, 2317407 and 2317413. Neighboring IDs 2317347, 2317354, 2317448, 2317462, 2317502, 2317268 and 2317302 retain their original per-triangle positions and material assignments. This includes one inherited zero-area triangle on 2317268. Two collinear triangles on target IDs 2317349 and 2317424 are omitted.

The 604 source panels include 92 door panels. Adjacent leaves, upper panes and separate pieces of a single sash may each count once. The 57 display cases, selected OPEN placards, 925 and 1001 address lettering, trade emblems and theater and bicycle signs are illustrative. Their presence makes no claim about current business names, hours or stock. The cases use recessed opaque reflective backings.

The original solid geometry continues to block at the older collision surface. New relief, display boxes and the 16 cm rear insets have no gameplay collision. Rebuild collision before a permanent replacement. No live actor, HLOD, map, texture or Blender scene is saved. Streetscape grades, rear walls, trim colors, inferred signage and roof junctions still warrant integrated review. Service copings and downpipes are estimates, with each pipe foot fitted to a local ground sample. The adjacent brick return at 2317338 remains separate from the white warehouse in 2317350.
