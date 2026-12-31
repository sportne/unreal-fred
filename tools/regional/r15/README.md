# R15 · Building cost in the expanded city

For the GTX 1650 SUPER start with the [launch settings and measured tradeoffs](profile.md). The [city rendering research](city-performance.md) covers lessons from other Unreal games and alternatives for future work.

Use the [GTX measurements](gtx/README.md) for frame times and the [city guide](../baseline/README.md) for the current game. A short screen includes 3,328 core frames and nine separate outward views in both directions. The complete core covers 14,116 frames. Compare like routes and frame counts.

## What changed in each test

The original 98 expanded building groups contain 198 visible mesh parts with 16,299,871 triangles and 4,539 material sections. The street props, terrain, vegetation and collision are separate. A single 604-triangle building part stays at full detail in every distance test.

- **A** adds a native 30% level to 197 parts. The distant set totals 4,890,358 triangles including the small exemption. The full set is unchanged up close. A blind review of ten pairs found nine ties and a slight preference for the original in one aerial. The thin white sashes on distant riverside buildings lost contrast.
- **B** starts again from the original meshes. It combines 571 repeated sections, leaving 3,968 across the city. The 521,933 triangles that move between parts keep their common actor, positions, normal samples, UVs and material. The [planner](sections.py) limits cumulative bounds growth to 10% of footprint area and 5 m on any edge. A wider part can stay visible longer, so fewer sections alone cannot establish a speedup.
- **C** uses the same installed package as A and changes only the second shadow cascade's distance factor. The nearby cascade is unchanged. An independent review tied seven pairs including the garden, Caroline terrace and Market Square. Still frames cannot establish stability in motion.
- **D** tests a 36% middle level and 14% far level. Both use the full source independently. Reloading all 198 parts found 5,868,319 triangles across 4,061 sections at the middle level and 2,282,454 across 3,867 sections at the far level. The [screen thresholds](lod.py) use the bounding sphere of each whole mesh part. The reference calculation assumes a 90° horizontal projection at 16:9, with 55 and 230 m beyond the sphere, compared with 90 m for A. The actual switch depends on the camera projection. A player near the end of a long block can be much closer to a wall than to the center of its mesh. Check the ordinary player camera as well as the 78° benchmark.

## Keeping window trim visible

The first D setting lost white sash bars as the stock camera turned near Lewis and Prince Edward. The wider player view and the bounds of the reduced mesh both matter. D2 measured the outermost bounds across all levels and kept the first change at least 30 m beyond those bounds at the wider field of view. That fixed both street views, but a flight toward the row still showed all the white sashes changing together about 38 m from the closest house.

D3 moves that first change to at least 75 m beyond the combined bounds and reserves at least another 20 m for the middle level. The first visible change in the same approach now occurs around 89 m. A different lens or a different house will have a different transition distance. The near model, actor, shared materials, collision and two reduced triangle counts stay the same. When evaluating a change, turn close to a broad street wall and also cross the actual transition in flight. A selection of stationary frames can miss both problems.

A blind check tied the first 13 matched views. One crop favored D3 over D near Lewis. A full-detail reference still retained more of the white grids in both elevated comparisons. The grid spans world-aligned shop glass with a 1.6 m repeat and no window bounds. Painting grids into that shared shader would also draw them on larger storefronts.

## Later building edits

The [city mesh writer](../baseline/ue_blocks.py) calls `add_city_levels` for new visible CityBlocks parts named `*_BuildingNN` only. A building with fewer than 1,280 triangles keeps its original model. Unchanged packages, custom assets, solids, StreetFinish cells and greenery are untouched. Edited source geometry still creates its own content-addressed asset. Never use these experiment commands to recreate the initial project just to edit one building.

The fresh importer records the source bounds before saving. The next rendered sample checks the new levels and verifies surviving material slots separately at each distance. In UE 5.9 a mesh can go from nine sections to seven without changing materials. Checking for equal section counts would reject valid reductions. A scratch import covered 604, 1,938 and 3,981 triangles. The same check passed on all 198 installed parts with their original bounds.

## Checks

The commandlets change existing editor packages in place. They require unmodified single-level source parts for a fresh trial. Do not rerun them on a finished mesh. [lod_run.py](lod_run.py) and [sections_run.py](sections_run.py) describe inputs, the separate reload checks and the temporary receipts. Use an offscreen rendering commandlet to verify LOD thresholds. [lod_check.py](lod_check.py) checks surviving geometry against source material slots on a sample where sections disappear. A material slot can survive under a different section index.

[views.py](views.py) takes matched stills outside timed captures. [walk.py](walk.py) checks collision with the actual pawn. It follows the alley, turns inside the plaza and climbs the flight beside the seating. Walking straight through the seating stops at the 48 cm tier, above the pawn's 45 cm step limit. The UMW legs use independent starts. Test the complete approach separately when changing how two legs join.
