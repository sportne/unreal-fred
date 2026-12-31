# Lee Avenue tree evidence

These are the original trial positions. The [installed verge](../r16/lee.md#evidence-and-fit) moves the 715 stem clear of the driveway.

[Two trees](foliage.json) test the view from the sidewalk in the R12C regional scene. Keep the proposed wells with them. Leave 711 open and omit the smaller curbside tree at 715 where the model has no planting strip. Neither proposed stem is a surveyed location.

| Front | High returns | Peak above base | Proposed tree | Stem to nearest slab |
| --- | ---: | ---: | ---: | ---: |
| 713 Lee | 27 | 7.72 m | 7.83 m | 1.08 m |
| 715 Lee | 23 | 7.59 m | 7.53 m | 1.40 m |

The [2022 USGS 3DEP samples](../../phase4c/PIPELINE.md) are public domain. Use class 1 returns from the R5 input sets (`d8_7`, survey 2 in `d9_0_play`, survey 3 in `d0_9_play`). Count unique XYZ points over 4 m above each proposed base, within 2.2 m either side along the frontage, from 4.1 m streetward to 1.65 m houseward. These unclassified samples indicate possible crowns. At 713 the peak lies 2.69 m toward the road from the proposed base. Planting directly under it would put a trunk on the sidewalk.

The Arc notes and companion street review of March 17 and 26, 2026 Fredericksburg Parcel Viewer / EagleView images provide visual checks only. A tree crosses the middle of 713 and dark foliage appears at the left of 715. The [original street tree](../../../Art/Library/Streetscape/StreetTree.blend) uses project bark and leaf maps. No image or municipal tree records enter the build.

The [2021 Chesapeake Bay land cover](../../phase4roads/ground-cover.md) (USGS, 2024 edition, CC0) labels the base cells 22 and 20. R4 holds both from scatter for unresolved hardscape and road or structure evidence, respectively. Both proposed stems are on terrain behind the **modeled** sidewalk. The wells stand in for missing soil. Preserve the holds. Review the actual strip, paving and tree bases before permanent placement.

## Recheck

Run `python -B tools/regional/streetscene/foliage_check.py` with the local Phase 4A tree transfer, R2 pavement, R3 terrain, R8i trunk cache and R12C live transfers. The check projects complete triangles, including those crossing the height limit. Paving under a crown may rise up to 45 cm above the stem base, with another 2.4 m reserved for pedestrians. The full crown must clear roofs, walls and roadway. Moving each stem to mid-walk must fail.

The closest low branch or trunk projection clears walks and building geometry by 64 cm at 713 and 40 cm at 715. Nearest existing regional trunks are 25.1 and 20.5 m away. The visual trial has no trunk collision, distant proxies or interactive walking check. Inspect the paired Lee, LeeWalk, LeePorches and individual address views for obscured doors and repeated silhouettes.
