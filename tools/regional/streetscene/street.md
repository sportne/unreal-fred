# Lee Avenue streetscape trial

The [six placements](street.json) pair with [two trees](foliage.md) in the R12C regional scene. They reuse the project's [timber shafts](../../../Art/Library/Streetscape/Timber.blend), [road lamps](../../../Art/Library/Streetscape/Roadway.blend) and [soil beds](../../../Art/Library/Streetscape/Wells.blend). All are temporary visuals. The road, existing collision, yards, house approaches and property records stay intact.

## What is automated

The [regional road generator](../../phase4roads/regional_geo.py) builds the curb and sidewalk. The [regional tree pass](../../phase4roads/natural-features.md) selects and varies tree instances across the landscape. For this small street trial, the team selected individual positions from observations and recorded the mesh, position, scale and rotation for each part. The [preview](preview.py) places the parts and the [checks](street_check.py) evaluate their fit. Picking positions along an unfamiliar street still takes human or agent judgment.

The [Market Square layout](../../phase4a/layout.py) already fits tree wells to grade and assembles lamp arms on poles. A useful next test would reuse those operations on a street with a measured or estimated planting strip, moving the sidewalk and refitting the house paths together. Preserve the existing curb line and leave a clear route past each post.

## What the views show

The R12C `prior_Ring` views Lee, LeeWalk and LeePorches show a concrete walk at the curb, bare gray ground in front of the houses and no poles. The [city Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.29814479&x=-77.46436085) shows a narrow planting strip between the curb and the walk. Two roadside lamps flank the row on the east side. Each has a single pale arm reaching over the road. The southern lamp is near 707–709, just south of a mature tree. The northern one is near 717, beyond the dark gable at 715. No additional signs, wire spans or crossarms were resolved well enough to place.

EagleView images checked on 28 December 2026 include vertical views from 17 March 2026 and opposing obliques from 26 March 2026. Pins at 713 (`VGIN:2311747`) and 707 (`VGIN:2311706`) locate the row. These images are for visual reference only. No imagery enters the assets.

## What the trial estimates

- Distances follow the first straight section of Lee Avenue, VGIN road 353652, from the south end toward the north. The VGIN Q3 2026 alignment is CC0, retrieved 13 December 2026. Both sides have sidewalk evidence in the R2 plan. Width, paving and grades are modeled. The C314 grade derives from public-domain 2022 USGS 3DEP.
- The two lamp stations are estimates at 86 and 126 m. Shaft material, diameter, 8.19 m height, 7.6 m mounting height and lens design are approximate. The timber taper gives a 10.7 cm mounting offset. The road-facing brackets add no light actors.
- The model has only 1.77 m of concrete beside the curb. Restoring the full planting strip would require moving the walk and adjusting the house paths. For this trial the posts sit at the curb edge of the slab. The two 1.56 × 1.24 m soil beds sit **behind** the walk on R4a hardscape. These beds stand in for missing planted ground. Their rectangular outlines are design choices. The trees and soil beds must move together if the sidewalk changes.

## Recheck

Run `python -B tools/regional/streetscene/street_check.py` with local R2 pavement, R3 terrain, R4a finish and R12C geometry. The check reserves a 34 cm square for each pole and verifies at least 1.38 m of continuous slab beside it. For each soil bed it checks both tilt axes at the corners of every clipped terrain triangle. The [soil mesh](../../phase4a/wells.py) has a 14 mm buried edge and a raised inner surface.

| Bed | Plane above grade | Minimum gap to walk or exported front and path |
| --- | ---: | ---: |
| 713 | 0.50–1.97 mm | 0.45 m |
| 715 | 0.50 mm | 0.77 m |

The checks rejected a level bed at 715, an arm turned toward the houses and a bracket centered inside a post. Compare the northern lamp against the 717 approach in LeePorches and the southern lamp down LeeWalk. Inspect the soil edges and door visibility in the individual views. Permanent use would need pole collision, a walking test and confirmation of the verge layout.

## Lee Avenue review · 28 December 2026

The [Arc](../buildings/production/Arc/README.md) street comparison used the revised Lee houses. Two uncooked game runs placed zero and eight temporary actors respectively. The final runs returned identical camera positions and fields of view for 14 views. All six Market Square controls matched pixel for pixel. The independent art reviewer preferred the added trees and lamps in six of the seven original street views. At 717 the northern pole overlaps the left windows from one angle. The steps and door remain visible. A second, straight-on view of 717 shows that the pole clears both sets of windows and the path. Keep the position for now. The soil beds still look like rectangles in gray paving.

To repeat the comparison with an active, verified R12C staging project, run `python -B tools/regional/streetscene/preview.py capture --run lee02` with a fresh run name. The preview leaves the packaged playtest unchanged. It tests placement only. There is no light output or new collision.

## Low planting comparison

Run `python -B tools/regional/streetscene/preview.py capture --planting --run gardens` on the same stage with a fresh run name. This comparison keeps the eight tree, soil and lamp parts on both sides. The [planting layout](understory.md) adds six proposed soil strips, four hedge sections, ten flowering shrubs and forty grass clumps. The [three plant recipes](lowplants.md) build geometry in memory. Adjusting a bed changes the plants in that group. Nothing here identifies the actual species on Lee Avenue.

The independent reviewer preferred the planted version in all ten street views, especially the two heights of shrubs at 715. At 713 the reviewer preferred two uneven clusters of tufts to the initial straight row in both walking views. The wider view was a tie. At 711 the small group sits far to the left. The larger weakness is the gray yard surrounding each rectangle of soil. Check the yard and planting strip before extending the design. The trials use individual temporary actors. Review distance models and shared rendering before considering a region-wide rollout.

Both passes produced 16 matching camera readbacks, including two close views and the six Market Square controls. The largest mean RGB difference in the controls was 0.008 on a 255-point scale. Unreal verified 8 actors before and 68 after. All 25 tests in this folder passed. The preview checks the live transfer, the staged map and the package record before it starts.
