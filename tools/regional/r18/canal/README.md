# R18B · Rappahannock Canal

The original [Phase 4C](../../../phase4c/greybox.py) surface included the river and rapids but omitted the separate canal polygon. Its 10 m terrain grid also loses parts of the narrow berm between the canal and the ponds. [canal.py](canal.py) adds the missing pool, banks, towpath, two footbridges and the screen at Princess Anne. The existing road crossings, terrain, play boundary and Rappahannock meshes stay in place.

## What the evidence covers

- **Water.** [USGS NHD](../../../phase4c/PIPELINE.md#inputs-sources-and-recovery) Area 123120079, dated 29 July 2004, and artificial paths 123120367 and 123120366, dated 15 April 2013, give the historical reach. The project ledger presumes public domain for this service. USGS 3DEP, flown 27 December 2022 and public domain, gives a series of low cross sections along the channel. Both were retrieved 13 December 2026. The area runs about 3.1 km from near the old dam to Princess Anne. It crosses the US 1 limit of play.
- **Present course.** [VGIN VBMP](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS/MapServer) viewed 31 December 2026 shows water both sides of the upper Fall Hill bridge, at US 1, Washington, lower Fall Hill and the widened end west of Princess Anne. The [tile index](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS_Tile_Index/MapServer/4) lists 2025 coverage in the DO_N16_7779 and DO_N16_7870 groups. Flight dates are unknown. [VGIN terms](https://www.arcgis.com/home/item.html?id=0507f50c7db34ac9a726a59c65edd8e1) allow general information. Images served as visual references only. No imagery ships.
- **Limits.** The model starts just upstream of the upper Fall Hill crossing. The uppermost roughly 600 m is hard to distinguish from silt, woods and trail. Leave it dry in the game pending better evidence. At Princess Anne a headwall faces the last open pool. Treat the reach under the road and mill blocks as covered. The [city code](https://ecode360.com/28969233) places the discharge east of Ford and Caroline, but the exact buried alignment and outlet geometry remain uncertain. No added surface crosses the street or connects to the river. The neighboring ponds are outside this work.
- **Use and crossings.** The city describes a [1.8 mile paved Canal Path](https://www.fredericksburgva.gov/1560/Canal-Path) and [low circulation after dam removal](https://va-fredericksburg.civicplus.com/DocumentCenter/View/31408/7-Capital-Improvement-Plan?bidId=#page=13) in project PW-0004. Use these as references only. The horizontal footbridge positions, switching banks at lower Fall Hill and the path separating the ponds follow aerial cues. The two small trusses, walkway widths, headwall, colors and section details are interpretations. The deck checks use [VGIN Q3 2026 road IDs](../../r16/roads.md), CC0, retrieved 13 December 2026. The added shoulders reuse the [regional ground finish](../../rollout/README.md), including the 2021 Chesapeake Bay land cover under CC0.

## Fit and transfer

Controls are in local east, north and NAVD 88 metres. Nominal station increases eastward. Width and center follow the depression in 3DEP, adjusted to the existing terrain and structures. The field of elevations near 14.1 m in the main reach represents the survey surface. To retain the existing walking bed and allow for the coarser grid, the model treats that depression as bed and sets the estimated visible pool near 15.1 m, falling to 14.8 m at the intake. Estimated depth along the center is typically about 0.7 m. There is no bathymetric survey. The partly buried upstream taper is a modeling limit.

A low soil shelf enters the pool on each side. The shoulder rises to a 2.72 m path where evidence supports one. A back slope ties the raised berm into existing ground. The path eases into the old crossfall at road approaches. Four sections total about 2.33 km. Interruptions remain at crossings, including the US 1 travel limit. The western section is scenery. The model does not establish a continuous 1.8 mile walk.

The first R18 motion capture approaching the pond footbridge showed a changing blue stripe along the deck edge. The outer faces of the steel girders and slab occupied the same plane over a 14 cm band. Both footbridges now use estimated 15 cm girders, inset 25 mm behind each slab edge. Only the four lower girders and their collision narrow. The deck width, walking surface, railings and clear height above water stay the same. [check.py](check.py) checks both edges of each span.

Use Python 3.12 with the local R9 NumPy and Shapely packages. Retain the original C320 terrain readback in Saved/R18/geo, the R3 C319 grade, R5a placements and visual receipts, R8i trunk snapshot, and [R16 road inputs](../../r16/roads.md). The builder checks both terrain digests. Use the coordinator's original pre-install readback when reproducing the transfer.

```powershell
python -B tools/regional/r18/canal/canal.py
python -B tools/regional/r18/canal/check.py
python -B tools/regional/r18/canal/finish.py
```

The first two scripts use Saved/R18Canal/geo. The index names the existing C319 and C320 actors and material runs in each triangle file. Coordinates are little-endian float64 in absolute local metres. Assign the calm surface to CanalWater without collision. The banks, path, trusses and intake share solid collision. The mesh split at x = −2000 m preserves the original tile boundary. Their combined bounds extend farther south and higher than the old river geometry.

The first in-game PondTrail and PondDeck views showed pale, disconnected strips where the existing ground hid parts of the gravel shelf. [finish.py](finish.py) writes a separate transfer to Saved/R18Canal/revised. It gives the shelf the adjacent ground finish and samples where the combined terrain and berm emerge from the pool. A narrow damp soil edge and scattered rushes follow this line. Both use existing Market Square materials. Plant locations, shapes and the wet margin are artistic estimates. Large angular bends can remain where the old terrain intrudes.

Use the revised index for this finish. Keep only slot zero of each pool for water masks. The other two visual slots carry soil and foliage. The script verifies that the original water bytes, collision triangles with winding and tree list are preserved and that no added triangles intersect the towpath in plan. The only change to solid triangle order separates the twelve intake faces from the adjacent ground.

In the PondTrail and PondCross views, a short taper left slivers of water behind the soil crest where the original terrain dipped. The revised taper stays above water until it reaches the buried shelf. The builder tests the rear edge against the combined terrain and berm every eighth of a panel. Along 195 m of the right bank it also checks for water behind exposed soil at 20 cm intervals along the canal and 5 cm across it. The original taper failed at 147 sample points. The longer return cleared all of them.

The tree list joins each conflicting R8i cylinder to its stable R5a ID, near and far actors and trunk grid. Exclude the same instances across all three. Keep the bank fringe, including stems within the estimated 65 cm edge allowance and roots barely touching water. Check shore trees in the installed views. The filtering only covers the regional R5a inventory.

## Review

Offline against the R17 baseline at 02bc8907, the script verifies the transferred triangles, tile seam, wet sections, walking surfaces and tree list. All 4,926 interior cross sections sampled at 0.5 m intervals contain water over the existing grade. The five sampled road decks clear the pool by at least 1.5 m. The list contains 315 submerged stems and seven conflicts with a path or footbridge. The highest sampled center grade is about 11% in the playable sections and 19% on a western scenery approach. These are geometry checks. Check movement, materials and streaming in the integrated game.

| View or walk | Start in local metres | Look or walk toward |
| --- | --- | --- |
| Raised berm beside ponds | −1267.3, 593.1, 16.16 | −1252.1, 583.8, 16.16 |
| Pond footbridge | −1180.2, 539.6, 16.47 | −1168, 561.4, 16.94 |
| Lower Fall Hill footbridge | −645.9, 531.7, 15.98 | −619.9, 526.3, 16.28 |
| Intake from pool | −559, 770, 18.5 | −524, 781, 15.2 |
| US 1 from above | −1420, 785, 42 | −1485, 855, 15 |
