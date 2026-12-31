# Lee Avenue streetscape evidence

The [installed Lee Avenue layout](../r16/lee.md) uses four existing lamps, a new grass verge and adjusted planting. The measurements below refer to the narrower sidewalk in the R12C trial. Do not add the trial lamps to the installed block.

The [six placements](street.json) pair with [two trees](foliage.md) in the R12C regional scene. They reuse the project's [timber shafts](../../../Art/Library/Streetscape/Timber.blend), [road lamps](../../../Art/Library/Streetscape/Roadway.blend) and [soil beds](../../../Art/Library/Streetscape/Wells.blend). All are temporary visuals. The road, existing collision, yards, house approaches and property records stay intact.

## What is automated

The [regional road generator](../../phase4roads/regional_geo.py) builds the curb and sidewalk. The [regional tree pass](../../phase4roads/natural-features.md) selects and varies tree instances across the landscape. For this small street trial, the team selected individual positions from observations and recorded the mesh, position, scale and rotation for each part. The [preview](preview.py) places the parts and the [checks](street_check.py) evaluate their fit. Picking positions along an unfamiliar street still takes human or agent judgment.

The [Market Square layout](../../phase4a/layout.py) fits tree wells to grade and assembles lamp arms on poles. Fit the verge, walk and house paths together. Preserve the curb and pedestrian clearance past each post.

## What the views show

The R12C `prior_Ring` views Lee, LeeWalk and LeePorches show a concrete walk at the curb, bare gray ground in front of the houses and no poles. The [city Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.29814479&x=-77.46436085) shows a narrow planting strip between the curb and the walk. Two roadside lamps flank the row on the east side. Each has a single pale arm reaching over the road. The southern lamp is near 707–709, just south of a mature tree. The northern one is near 717, beyond the dark gable at 715. No additional signs, wire spans or crossarms were resolved well enough to place.

EagleView images checked on 28 December 2026 include vertical views from 17 March 2026 and opposing obliques from 26 March 2026. Pins at 713 (`VGIN:2311747`) and 707 (`VGIN:2311706`) locate the row. These images are for visual reference only. No imagery enters the assets.

## What the trial estimates

- Distances follow the first straight section of Lee Avenue, VGIN road 353652, from the south end toward the north. The VGIN Q3 2026 alignment is CC0, retrieved 13 December 2026. Both sides have sidewalk evidence in the R2 plan. Width, paving and grades are modeled. The C314 grade derives from public-domain 2022 USGS 3DEP.
- The two lamp stations are estimates at 86 and 126 m. Shaft material, diameter, 8.19 m height, 7.6 m mounting height and lens design are approximate. The timber taper gives a 10.7 cm mounting offset. The road-facing brackets add no light actors.
- The pre-integration model had 1.77 m of concrete beside the curb. Restoring the full planting strip would require moving the walk and adjusting the house paths. For this trial the posts sit at the curb edge of the slab. The two 1.56 × 1.24 m soil beds sit **behind** the walk on R4a hardscape. These beds stand in for missing planted ground. Their rectangular outlines are design choices. The trees and soil beds must move together if the sidewalk changes.

## Recheck

Run `python -B tools/regional/streetscene/street_check.py` with local R2 pavement, R3 terrain, R4a finish and R12C geometry. The check reserves a 34 cm square for each pole and verifies at least 1.38 m of continuous slab beside it. For each soil bed it checks both tilt axes at the corners of every clipped terrain triangle. The [soil mesh](../../phase4a/wells.py) has a 14 mm buried edge and a raised inner surface.

| Bed | Plane above grade | Minimum gap to walk or exported front and path |
| --- | ---: | ---: |
| 713 | 0.50–1.97 mm | 0.45 m |
| 715 | 0.50 mm | 0.77 m |

The checks rejected a level bed at 715, an arm turned toward the houses and a bracket centered inside a post. Compare the northern lamp against the 717 approach in LeePorches and the southern lamp down LeeWalk. Inspect the soil edges and door visibility in the individual views.

## What carried over

The pole could mask the 717 windows in one view, so check both the approach and a straight-on view before moving it. The rectangular soil patches looked artificial against bare paving. The planted version worked best with uneven clusters of tufts at 713 and mixed shrub heights at 715. The [trial beds](understory.md) and [plant geometry](lowplants.md) informed the later verge. Species and exact positions remain estimates.

These commands compare the original visual-only proposals and require the old verified R12C stage. Use fresh run names. The first compares the two trees and street fixtures. The second holds them constant and adds planting.

```powershell
python -B tools/regional/streetscene/preview.py capture --run lee02
python -B tools/regional/streetscene/preview.py capture --planting --run gardens
```

These previews have no added lighting or collision. Use the installed block for walking, lighting and performance checks.
