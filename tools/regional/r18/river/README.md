# R18A river geometry

This is an offline change to the existing five streamed water, terrain and bed groups in C1, C2, C315, C320 and C321. The comparison source was the regional city at 02bc8907, packaged as 58da93bd5341770e. Keep the [original travel limits](../../../phase4c/PIPELINE.md#world-boundaries), barriers, two islands, deck abutments and rail restrictions. The water still has no collision. Players can walk on the **estimated** bed. None of these depths is bathymetry.

## Generate from the installed source

Use the R18 pre-change extraction in `Saved/R18/geo`, the Phase 4C `geo_b4` local boundary, Python 3.12 and the R9 NumPy 2.5.5 and Shapely 2.2 libraries. Run from the project root.

```powershell
python -B tools/regional/r18/river/banks.py
python -B tools/regional/r18/river/check.py
python -B tools/regional/r18/bank_light.py
python -B tools/regional/r18/river/roots.py
```

The two manifests under `Saved/R18River/geo` and `Saved/R18River/extra` use actor labels. Positions are float64 little-endian, east, north and NAVD 88 metres. Read the indexed files only. Regular outputs change Z in source order. A remeshed bed uses CCW triangles grouped by material, preserving every original open edge in XY. Keep each bed colliding, its new near-shore triangles on the same world-projected ground page as the land and its lower triangles on the original bed material. The extras on four water actors are visual only. The existing water, rocks and thin dry surface finishes need no blocking shapes.

The 2 m step pattern and the 15 cm vertical gap at the old water perimeter survived the [R16 material change](../../r16/river.md). Some edge samples also followed land instead of the hydro-flattened surface. Their error against the estimated stage reached 1.33 m on C1 and 2.13 m on C320. The new water surface follows low interior DEM samples along the reach with the original 5 cm offset. It blends out at the two road crossings. The visible contour forms where the bank rises through this sheet. A smoothed distance field controls the toe of each bank and the edges of both islands. Preserve inland heights away from the toe and keep separate C320 stream sections and continuous collision in agreement. Some original bed triangles had no wet interior vertex. Only interior edges are split for the new grade and bars. Refit the coarse C320 backdrop at changed triangles and lattice crossings so that it cannot project above the new bed.

## Source and design notes

[USGS NHD, 2004–21, and public-domain USGS 3DEP, 27 December 2022](../../../phase4c/PIPELINE.md#inputs-sources-and-recovery) were retrieved 13 December 2026. The project presumes the NHD service is public domain. The reach and the island holes are the existing local interpretation. The bank heights, low entries, rock dimensions, ramp slopes and exposed area of each bar are estimates.

Viewed on 31 December 2026 for general visual reference only. No imagery is embedded or redistributed.

- [USDA NAIP via USGS](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer) covers the 16 uncertain stretches in the 14 December 2026 source log under `Saved/phase4c/builds/geo_b/b2/imagery`. All 16 image hashes matched, as did reach crops 00–04 and 06. Crop 05 was unavailable. Acquisition dates are unknown. The original log identifies these federal images as public domain.
- [VGIN VBMP](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS/MapServer) showed visible rocks below Falmouth Bridge, the variable Old Mill shoal, a bare landing and parallel pale launch strips at City Dock. The flight date and stage are unknown. [VGIN terms](https://www.arcgis.com/home/item.html?id=0507f50c7db34ac9a726a59c65edd8e1) limit use to general information.
- [City Dock](https://www.fredericksburgva.gov/1126/City-Dock), [Old Mill Park](https://www.fredericksburgva.gov/1602/Old-Mill-Park) and the [city parks map](https://www.fredericksburgva.gov/DocumentCenter/View/3331/Fredericksburg-Parks-Map?bidId=) identify the access sites. The Old Mill opening is an interpretation of bare ground. Its precise link to the signed launch needs field confirmation.
- The seven low shoals follow the broad exposed areas opposite Old Mill, beside the upper island, at the bend downstream, above Chatham Bridge and on either side of the railway. Both aerial sets show exposed sediment in the upper reach, with substantially different extents. Keep channels open and avoid assuming that every light patch is dry. Only the Falmouth groups have modeled rock crowns.

## All 24 flagged far-bank samples

Reapplying the [25 m sampling rule](../../../phase4c/boundary.py) to the original boundary and cached DEM reproduced all 24 of 223 flags. Positions below are approximate local metres. The reference check informs the surface only. It does not relocate the far-bank travel barrier.

| Flags | Location and image numbers | Reading and decision |
| --- | --- | --- |
| 2 low inland | Falmouth and Blue and Gray cuts, 00 and 14 | Both sample normals cross bridge cutoffs. Water continues beneath the decks. Blend into existing water at the ends. |
| 10 offsets over 10 m | Falmouth (−879,1851), eight at northings 1421–1279 and the field at (720,−933), 01, 04, 05 and 13 | Rocks and a side channel, a small clearing and a wooded edge, then an open field. The old NHD discrepancy reaches 23 m near the clearing. Retain the more recent DEM interpretation with a smoothed toe. |
| 12 high edges | Upper bend and sports fields, 02, 03, 06–08. Chatham lawns, 09–10. Opposite the dock and above the parkway, 11, 12 and 15. | Each of the four groups has three samples. The photos show alternating bars, tree cover and steep land. Use interior water samples instead of projecting the ground height into the river. |

## Old Mill and planted roots

The first installed Old Mill opening looked paved and crossed an existing tree. The following flat finish looked pink in daylight, with detached pieces along the edge. The revised [finish](shore_detail.py) uses a single 69.5 m² patch of textured soil on the low approach from (−598.5, 1580) toward (−581.5, 1607). It clears the retained trunk at (−587.5, 1594.5) by 1.11 m. Split the mesh on the mirrored UV boundaries at multiples of 1/0.84 m. The importer samples the middle of the Market Square soil texture to exclude the brick rim.

At the upper island tip the adjacent ground page covers the exposed light bed triangles. The separate 8 m² bright cap upstream of the sports-field bar was omitted. The physical shoreline still has small pointed projections in the upper side channel. Two extend about 2–2.4 m in plan near (−472, 1427) and (−459, 1391), measured against a contour rounded with a 2 m radius. Correcting these would require another grade, collision and root check. These finish changes leave the physical surfaces intact.

## Falmouth ledges

The original R18 River clip showed individual triangles across the nearest boulders. The revised [ledge generator](shore_detail.py) keeps the eight estimated groups with two smaller fragments per group. It cuts shallow joints into sloping crowns, rounds the shoulders down to the water and assigns one material per crown. The 24 rocks use 4,228 triangles in the C320 visual shore mesh, up from 2,232. They add no collision. The four rock slots retain their order. Recompute shared lighting normals and the [Ledges foam mask](../water/README.md) when changing these surfaces. Each open lower rim sits 0.92 m below the estimated stage at the group centre.

Check a tree against its whole root flare after regrading. On the first pass at (310.5, 213.5), the ground dropped from 2.87 m to 1.81 m. Across the reach 287 trees would have left part of their flare above grade. [roots.py](roots.py) compares the original and revised terrain with 27,950 rotated, scaled root samples from the original R5a placements. It requires the [canal removal list](../canal/) to exclude duplicate edits. The resulting 584 height adjustments share a visual offset across near and far trees, with a separate grade offset for each cylinder. The visual offset retains at least 18 mm of planted root depth. A trunk on a different surface or in open water requires separate review.

## Offline checks and remaining review

The original pass added 42,736 bed triangles and 9,019 visual triangles. With the revised ledges the visual total is 11,015. Checks include the original bed boundaries, positive winding, 30,264 shared bank vertices, 15,963 matched C320 visual and collision points, at least 9 cm of C320 backdrop clearance and six 301-point ground profiles. The City Dock and Old Mill lines peaked at 11% and 15% longitudinal grade. The lower island entries at northings 170 and 162 m and the upper island entries at 1420 and 1396 m are continuous. The lower bank is steep in places around northings 145–153 m. The earlier 8 m detour had no recovered coordinates. The two lower profiles test a separate pair of entries 8 m apart.

Check the installed slopes and tree roots, both channels, bridge ends, ramp transitions and the bars at grazing angles. The elevation checks omit foliage, pawn collision and streaming. The [R16 shore texture](../../r16/river.md) still references the old footprint, so the new shoals have no individually baked damp margins.
