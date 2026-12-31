# Ground finishes and planting exclusions

Use [regional coverage](../regional/rollout/README.md#regional-coverage) for the R4a inventory and [R16 water and ground](../regional/r16/river.md) for the installed material. R16 retains the page colors, grain and mip limit and adds broad variation and a damp river margin. The local studies below explain how to evaluate changes to the underlying estimates.

## Separate ground cover from planting permission

Use the [R4a surface queries](../regional/rollout/source/R4a/ground/surface.py.in) with the matching [local inputs](../regional/rollout/README.md). Work in local east and north metres.

- `surface.appearance(e, n)` returns the finish, method and confidence. Infer continuous lawn, access, woodland or bank beneath walls and slabs, leaving modeled surfaces intact. Apply the finish to the generic terrain slot. Check that sidewalks have their own material. Cutting color at every partly occupied pixel creates sawtooth edges.
- `surface.lookup(e, n)` retains the R4 evidence and reason alongside the new appearance and reserves. Keep uncertainty visible. Chatham paving under canopy was inferred from its surroundings.
- `surface.blocked(e, n, radius_m)` tests the whole footprint against the original exclusions and additional access and bare-ground reserves. At Hawke (−447.5, 280.5), the turf estimate overlaps a building. At Bunker Hill (−1205.5, 645.5), a possible path spans a one-cell gap. Both block planting. A clear result still needs suitable evidence, grade and clearance against the latest installed geometry.

## What the three blocks tell us

Use the [USGS Chesapeake Bay 2024 edition](https://www.usgs.gov/data/chesapeake-bay-land-useland-cover-lulc-database-2024-edition) (Claggett and colleagues, 1 July 2025, CC0). Its latest [Fredericksburg City file](https://www.sciencebase.gov/catalog/item/68011c16d4be0263cab100af) is **2021**, at 1 m. It distinguishes turf from other hard surfaces even under trees. These are classifications and estimates of past conditions. They cannot establish a 2026 driveway edge or a paving material.

In the [Roads 05 pilot](regional.md), 19,328 of 34,063 points remained on terrain outside modeled streets and projected C2 buildings. Of those, 9,701 indicated turf, 4,220 other impervious surfaces, 1,783 small woods or managed vegetation and 3,624 roads or structures needing review. These counts describe sample labels before secondary exclusions. Measure area and accuracy separately.

### Read the 2021 codes

Keep crown coverage independent of the surface below. Decode the [release CSV crosswalk](https://prod-is-usgs-sb-prod-publish.s3.amazonaws.com/66d099c9d34e98e8a924e574/visualization_lulc_2024-Edition.zip) into two layers.

| Ground or land use indicated | Without mapped canopy | With mapped canopy |
|---|---:|---:|
| Road | 20 | 23 |
| Structure | 21 | 24 |
| Other impervious surface | 22 | 25 |
| Turf | 27 | 26 |
| Forest, check ground separately | — | 40 |
| Other wooded patch, check ground separately | — | 41 |

The [natural features study](natural-features.md) counts crowns across all 34,063 points, including roofs and streets. Codes 23–26 and 41 account for 10,886 points, including 3,238 over hard surfaces (23–25). Code 40 was absent. After the modeled exclusions, 8,095 of the remaining 19,328 points still have crown evidence. Of the turf points, 5,359 were under trees, as were 967 of the other impervious points.

Where shade leaves the ground uncertain, retain the crown record and flag the substrate unknown. Infer a visual finish from context and withhold automatic trunks and scatter. Resolve the evidence with a reviewed override backed by independent field observations or dated photographs. A crown can extend over asphalt from a nearby planting site. Never place a trunk automatically through paving.

### Repeat the sample

1. Use [fred_51630_lulc_2021_2024-Edition.tif](https://prod-is-usgs-sb-prod-publish.s3.amazonaws.com/68011c16d4be0263cab100af/fred_51630_lulc_2021_2024-Edition.tif) (3,890,033 bytes, SHA-256 `96e1a64b2201ace55a0dd59b54170a450ec4dd471977218aa7bde7097a947f7c`) and the release's [CSV crosswalk in the visualization ZIP](https://prod-is-usgs-sb-prod-publish.s3.amazonaws.com/66d099c9d34e98e8a924e574/visualization_lulc_2024-Edition.zip). Retrieved 20 December 2026. Check independent coverage and dates across jurisdiction boundaries, especially [Stafford](https://www.sciencebase.gov/catalog/item/68011c32d4be0263cab10152) beyond the river.
2. Polygonize the distinct `pilot_blocks` link polylines in `Saved/roads5/plan/pilot.json`. Sample the union at local half-integer east/north metres. Keep points on `terrain` faces labeled `Terrain` in `Saved/roads5/geo/pilot/C2.json` (digest starts `b88a74b841d4`). Reject road and other terrain finishes, plus all projected `building*` triangles over 0.00001 m² from the plan's C2 publication (`adc0fefbd9af`), adding instance offsets. This conservative sample includes roof projections.
3. Transform from [4C TMERC](../phase4c/common.py) to the TIFF's NAD83 Albers grid (parameters match EPSG:5070). Read the containing pixel, nearest neighbour only. Upper left is (1589535, 1854793) m, rows increase south. Zero means no data. Compare against stable street interiors and large roofs before adjusting anything. Never shift the terrain to fit old pixels.

### Cross a jurisdiction line

Clip each cell to the zones and terrain owners it touches. Record area separately from sample counts. In R3, 27 streaming grid squares crossed a zone boundary and three small analysis-cell sections contained no one-metre sample center. Keep those sections in the inventory and hold their finish where the evidence is missing.

Match the year, projection, pixel spacing, grid alignment and class definitions before combining files. Read the containing pixel from each available source and record which supplies the class. One 128 m regional cell drew on Fredericksburg, Stafford and Spotsylvania. Assigning a county from the cell center would lose evidence along that seam. Ignore zero values and hold samples with no valid class or conflicting values. Test both sides of the boundary against the original rasters. Land-cover coverage alone says nothing about LiDAR coverage or safe planting.

## Make one surface plan

1. **Pin ownership.** Start with [regional_geo.py](regional_geo.py) and the retained publications, including unchanged terrain. Clip cells to all owners and zones. Collect at-grade pavement, gutters, walks, plazas, authored paths, stairs, wall bases, water, rail beds and protected Market Square work from every affected owner. Keep the underlying support. Resolve decks by height and hold uncertain overlaps. Check courtyards, porches and gaps against [VGIN and 3DEP](../phase4c/PIPELINE.md).
2. **Classify connected patches** across boundaries before clipping. Preserve holes and narrow routes. Prefer reviewed local corrections, then corroborated patches, then raster estimates. Record conflicts, ambiguous shade and missing data. City pavement permission covers [sidewalk presence only](regional.md#check-which-side-has-a-sidewalk).
3. **Refine visible edges** against wall bases, planting borders and the back of walks. Keep editable polygons separate from generated estimates. Record observations, dates and rights. Fill canopy gaps only with matching evidence on both sides and no intervening wall, grade break or access. Do not extrapolate over missing shoreline data.

| Finish | Evidence and limits |
|---|---|
| Parking, drives, courts, connecting paths | 22 and 25 suggest hardscape. Check access to alleys, garages and steps. Preserve an uninterrupted route. Choose asphalt for confirmed lots, concrete for observed aprons and brick only with local support. Hold 20/23 and 21/24 outside modeled roads and buildings for review. |
| Mown lawn or verge | 27 and 26 suggest turf. Check park and yard edges. Use short, quiet grass with restrained color variation. Shade alone does not establish woodland. |
| Rough grass and herbs | 37 and 43 suggest low growth. Check mowing and disturbance on slopes and along rights of way. Treat 38 and 44 as possible scrub with the natural objects team. |
| Woodland floor | 40 or a confirmed wooded part of 41. Look for connected stands and an unmanaged understory. Mix litter and soil, retaining trails and lawn openings. |
| Beds, mulch and tree pits | Require a visible border, planting layout or authored cutout. Record pits in paved walks for the street owner. Never paint through intact paving. |
| Bare soil or gravel | 28, 36 and 42 suggest disturbed or bare ground. Confirm aggregate independently on drives or parking. Bare soil can also be temporary construction. |
| Riverbank | Follow actual exposed grade above modeled water. Check bare shore (15), wetland groups (50–55, 60–65, 70–75) and field evidence for sediment, stones, herbs or woodland. The city file has no 15 pixels. Reserve open water (10–14) and review inconsistent banks. |

## Check placement against walls and pavement

Use actor bounds to find neighbors. Test actual projected faces on verified complete surfaces. The Market Square road extension covers about 4,518 m² inside a 68,283 m² bounding box. Check the face count and a point outside the pavement. For incomplete assemblies retain a protective polygon or hold. Use verified wall bases at doors. A roof projection can conceal exposed terrain at a threshold.

For a discrete exclusion mask, inset the site and expand buildings by half a texel diagonal. At four texels per metre, a center 10 cm from a straight wall can overlap by 2.5 cm. [Check the final footprint](landscape_ground_check.py), including unresolved cells. Compression and filtering can still mix colors. Keep this exclusion test separate from continuous ground rendering.

### Automate broad paving first

- [Generate hard-surface candidates](landscape3_ground.py) along local street axes, protecting tree bases. [Estimate grid direction](landscape5_ground.py) from road lengths and bearings, combining perpendicular streets. [Hold missing or conflicting directions](landscape5_ground_check.py). Check side lots, shadows and roofs independently. Near the street, a registration error can turn a frontage into asphalt. Within the trial's 4 m strip, require a sustained hard surface or evidence extending into the lot.
- Clip [new sample sites](landscape5_sites.py) with 15 m of context, including streamed buildings, water, rail, roads and decks from adjacent owners. Reserve the space between paired carriageways. Check [median pairing](landscape5_ground_highway.py) at ramps, merges and changes of name. Where confirmed, clip [grass](landscape5_ground_finish.py) to the actual walk and road edges. One-metre steps were visible on Washington Avenue. Check crossings and islands separately.
- [Compare broad lots and narrow connectors separately](landscape3_ground_compare.py) using area overlap and connector sample coverage. A widened lot can hide a lost path. Extending lines to the closest wall created paths to blank walls. [Review connected edges](landscape2_ground_edges.py) against entrances and walls, retaining hard-surface holds where a yard finish is inferred. [Recheck tree clearance](landscape2_tree_edges_check.py) after edits.

### Check opening type and grade before drawing a path

Use the [exterior generator's opening labels](../phase4b/procedural/blend.py) and verify the jambs against the published mesh. At Orchard, two workshop windows looked like garage doors because the terrain reached their sills. Regional02 supplies pedestrian doors only. A modeled door alone cannot justify a vehicle apron.

Sample terrain just outside both jambs and the center of the threshold. In the Charles trial only 43 of 75 doorways were within 15 cm of grade at all three points. Use this as a diagnostic. A deliberate stoop may explain a difference. Leave automatic connections on hold until the approach, grade and destination are supported.

### Keep exclusions intact across terrain owners

Address noise and sampling on one world grid. Align page origins and pad for the coarsest color mip, full bilinear footprint and source filter radius. R4 used 1 m cells aligned to 32 m origins, at least 12 m of matching margin and mips 0–3. Recheck after changing scale, filtering or mip limits.

- Compare overlapping strips in both bake orders. The [woodland pair](landscape6_ground_finish.py) used 25 m of context for a 128-pixel border at six pixels per metre and a 3 m filter. The [test material](landscape6_ground_ue.py) blended across 8 m. Inspect coarser mips in both directions.
- Include diagonal neighbors in the combined masks and filters. The [Caroline check](landscape7_ground_check.py) compares all four strips, a shared 256 × 256 corner and protected pixels. Its [two-axis blend](landscape7_ground_ue.py) used one mesh. Recheck grade and registration across independently loaded meshes.
- Use the full placement query. A protected cell surrounded by 15 painted cells averages to 94% painted at mip 2. On the R4 Core page a clear point (−389.5, 284.5) touched a building exclusion with a 0.5 m radius.

## Handoff and review

Export stable `surface_id`, `owner`, `grade_revision`, `polygon_en_m` including holes, `class`, `evidence`, `confidence`, `exclusions` and `scatter_allowed`. Record source, date, reuse terms and whether observed, inferred or proposed. Interpolate NAVD 88 height from the owning triangles. The natural objects team places trees, shrubs and large rocks and returns footprint and clearance discs. Apply these to low scatter only. Keep base cover under crowns. Block scatter on hard surfaces, unresolved ground, door approaches and clear routes. Reserve medians and traffic islands from automatic placement until reviewed.

For new patches keep world scale consistent, pad edges and inspect distant mips. Original terrain UVs repeat a unit triangle per face. A baked mask consumes texture memory and samples. Splitting broad finishes on the original triangle planes adds faces and sections but keeps close edges crisp. Avoid overlapping sheets, per-cell actors and extra collision.

Review an offline class and uncertainty map. Count correct, wrong and unresolved cases separately by finish, recording lost access. Check shaded drives, lawns, paths to steps, woods, Chatham bank, the US 1 crossing and both Washington verges. In a copy of `L_RegionalStream` compare Hawke, Charles, Princess Anne and relevant MS01–MS06 views. Check joins after streaming and reload, oblique material scale, grade, collision and routes. Measure draw calls, resident texture memory and frame time before adding tufts. Keep working comparisons in ignored `docs/` during review.
