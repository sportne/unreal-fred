# R15 · Building detail by distance

The [expanded city](../baseline/README.md) uses **D3** on 197 of 198 visible mesh parts in 98 building groups. Both native and [GTX play](profile.md) keep the street model up close and use two levels of detail (LODs) farther away. The 604-triangle part stays unchanged. Props, terrain, vegetation and collision have separate rules.

| Level | Target fraction of source | Triangles across the city | Material sections |
|---|---:|---:|---:|
| Street | 100% | 16,299,871 | 4,539 |
| Middle | 36% | 5,868,319 | 4,061 |
| Far | 14% | 2,282,454 | 3,867 |

Both reductions use the original model independently. The [screen thresholds](lod.py) use whole-part bounds. Check the closest point on the building as well as the distance to the center of its group. See the [GTX measurements](gtx/README.md) for performance and the [rendering research](city-performance.md) for related work.

## Keeping window trim visible

The first D setting targeted changes 55 and 230 m outside the sphere at 90° horizontal in 16:9. It lost white sash bars as the stock camera turned near Lewis and Prince Edward. The wider player view and the bounds of the reduced mesh both matter. D2 measured the outermost bounds across all levels and kept the first change at least 30 m beyond those bounds at the wider field of view. That fixed both street views, but a flight toward the row still showed all the white sashes changing together about 38 m from the closest house.

D3 moves that first change to at least 75 m beyond the combined bounds and reserves at least another 20 m for the middle level. The first visible change in the same approach now occurs around 89 m. A different lens or a different house will have a different transition distance. The near model, actor, shared materials, collision and two reduced triangle counts stay the same. When evaluating a change, turn close to a broad street wall and also cross the actual transition in flight. A selection of stationary frames can miss both problems.

A blind check tied the first 13 matched views. One crop favored D3 over D near Lewis. A full-detail reference still retained more of the white grids in both elevated comparisons. The grid spans world-aligned shop glass with a 1.6 m repeat and no window bounds. Painting grids into that shared shader would also draw them on larger storefronts.

## Later building edits

The [city mesh writer](../baseline/ue_blocks.py) calls `add_city_levels` for new visible CityBlocks parts named `*_BuildingNN` only. A building with fewer than 1,280 triangles keeps its original model. Unchanged packages, custom assets, solids, StreetFinish cells and greenery are untouched. Edited source geometry still creates its own content-addressed asset. Never use these experiment commands to recreate the initial project just to edit one building.

The fresh importer records the source bounds before saving. The next rendered sample checks the new levels and verifies surviving material slots separately at each distance. In UE 5.9 a mesh can go from nine sections to seven without changing materials. Checking for equal section counts would reject valid reductions. A scratch import covered 604, 1,938 and 3,981 triangles. The same check passed on all 198 installed parts with their original bounds.

## Experimental controls

A single 30% level at 90 m (A) reduced distant geometry to 4,890,358 triangles but weakened sash contrast. The same model with only the second cascade factor doubled (C) showed no clear overall gain. The independent [section planner](sections.py) (B) combined 571 repeated material sections on the full models, allowing up to 10% footprint growth and 5 m per edge. Broader bounds can keep more geometry visible. The [matched comparison](gtx/README.md#which-changes-mattered) favored the two D3 levels.

## Checks

The commandlets change existing editor packages in place. They require unmodified single-level source parts for a fresh trial. Do not rerun them on a finished mesh. [lod_run.py](lod_run.py) and [sections_run.py](sections_run.py) describe inputs, the separate reload checks and the temporary receipts. Use an offscreen rendering commandlet to verify LOD thresholds. [lod_check.py](lod_check.py) checks surviving geometry against source material slots on a sample where sections disappear. A material slot can survive under a different section index.

[views.py](views.py) takes matched stills outside timed captures. [walk.py](walk.py) checks collision with the actual pawn. It follows the alley, turns inside the plaza and climbs the flight beside the seating. Walking straight through the seating stops at the 48 cm tier, above the pawn's 45 cm step limit. The UMW legs use independent starts. Test the complete approach separately when changing how two legs join.
