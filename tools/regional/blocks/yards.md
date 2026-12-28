# Sophia parking and service yards

The 28 December 2026 Blocks01 visual trial uses [yards.py](yards.py) in the
R12C comparison. Street coordinates increase toward Sophia and Amelia from
the intersection of William and Caroline. All four meshes are temporary.
The original collision and curbs remain in place.

## Evidence and estimates

The coordinator inspected the [city Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.3041842&x=-77.4599327)
on 28 December 2026. The 17 and 26 March 2026 EagleView views were private
visual references. Only written observations informed this work. No imagery
is included or licensed here for redistribution. The [geographic notes](../../../data/README.md)
cover the CC0 2026 VGIN roads and footprints and the public-domain USGS
3DEP flight on 27 December 2022. The trial reuses the project's Market
Square asphalt and stripe materials at their original 4 m and 1.5 m repeats.

| Location | Observed cues | Estimated geometry |
| --- | --- | --- |
| B behind 1000 Caroline | Large striped lot with straight rows, a diagonal row to the south, hatched ends and two access points among the Sophia trees | 70 spaces, 10 cm stripes and four 1.15 m chevron strips. Two clear aisles meet the inner edge of the Sophia walk near 56 and 91 m north of William. |
| C near William and Sophia | Small parking area by the white garage and adjoining service space | Unmarked asphalt through two passages and around the station. A 3 m gap keeps the modeled William entrance approach clear. Extent and finish are uncertain. |
| C near George and Sophia | Worn, open hardscape with a patch of grass | Keep the existing ground visible around the [corner planting](plants.md). |

The first comparison showed an unmarked B lot in Lawn, SophiaNorth and
Across. Wharf and RiverHigh showed grass extending between garages. In the
second Wharf view the lane was paved but two thin strips of grass remained
across the shutters. The revised asphalt follows both skewed fronts to
within 15 mm, with cutouts around the drainpipes and pilasters. It stops
short of the Sophia walk. See [the street trial](street.md) for the
separate curb treatment. Space counts,
vehicle turning, accessible routes and parking restrictions are unverified.

## Checks

Run `python -B tools/regional/blocks/yards_check.py` with the same local
inputs as [the street checks](street.md). Include `yards` in the comparison
groups alongside buildings, street and plants. Recheck the five views above.

The four meshes contain 546 asphalt and 931 paint triangles. Each layer
follows its support with a 6 mm lift. The check probes every transferred
vertex and face center and compares the projected triangles with the plans.
It checks the two entries, connecting aisles, door approaches, fitted
planting and fixtures. B retains 36 cm or more clearance to the entire
building silhouette. C passes below the projecting copings. Minimum gaps
to the original footprints or revised surfaces near grade, existing paving
and planting beds are respectively 4 mm, 5 mm and 170 mm. The checks
require asphalt across the openings on faces 1091 and 1481 of VGIN 2317350.
At 20 mm out from each jamb the garage thresholds stand 25 to 29 mm above
the finish. The adjoining door stands 23 to 42 mm above it. Negative
controls reject paint sunk 7 mm and a patch laid over the Sophia sidewalk.
