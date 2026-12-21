# Choose ground finishes between streets and buildings

## Separate ground cover from planting permission

The [R4a preview](../../REGIONAL_BACKLOG.md#generate-ground-and-vegetation-then-integrate) keeps two versioned records for each location. One describes the appearance of the ground. The other tells the vegetation generator where it must leave space.

1. Infer the underlying cover as if buildings and sidewalks were absent. Use the surrounding lawn, drive, woodland or bank, local grade and evidence of access. Keep the source label and confidence separate from the chosen finish. Every exposed terrain surface needs a plausible finish, including sites where the evidence is uncertain.
2. Render the base appearance continuously. Preserve the actual walls, sidewalk slabs, roads, water and authored finishes. A cell that partly touches a sidewalk can still show turf right up to the slab.
3. When placing grass blades, shrubs, trees or other objects, test their footprints against installed geometry, clearance and evidence restrictions. Occupancy can block planting without erasing the base cover. An inferred lawn alone never grants planting permission.

Keep both records when handing off a site. R4a uses `surface.appearance(e, n)` for the visual estimate and `surface.blocked(e, n, radius_m)` for the footprint test. A clear footprint still requires suitable evidence, grade and local clearance. The original evidence and reasons remain available through `surface.lookup`.

| Local east, north in metres | Visual estimate | Placement result |
| --- | --- | --- |
| Hawke Street (−447.5, 280.5) | Turf consistent with the yard | Building still blocks planting |
| Bunker Hill (−1205.5, 645.5) | Possible path inferred across a one-cell gap | Added precautionary hold on previously eligible ground |

At Chatham, a canopy label surrounded by paving received a paving finish. The actual material remains unconfirmed. Retain low-confidence decisions separately so that later evidence can change the estimate without disturbing other exclusions.

## What the three blocks tell us

Use the [USGS Chesapeake Bay 2024 edition](https://www.usgs.gov/data/chesapeake-bay-land-useland-cover-lulc-database-2024-edition) (Claggett and colleagues, 1 July 2025, CC0). Its latest [Fredericksburg City file](https://www.sciencebase.gov/catalog/item/68011c16d4be0263cab100af) is **2021**, at 1 m. It distinguishes turf from other hard surfaces even under trees. These are classifications and estimates of past conditions. They cannot establish a 2026 driveway edge or a paving material.

In the [Roads 05 pilot](regional.md), 34,063 sample points fell inside the three blocks. Of those, 19,328 remained on terrain outside modeled streets and projected C2 buildings.

| 2021 indication on remaining ground | Points | First decision |
|---|---:|---|
| Turf, including 5,359 under trees | 9,701 | Candidate lawn |
| Other impervious, including 967 under trees | 4,220 | Preserve access and check paving |
| Small wooded patches or managed low vegetation | 1,783 | Check understory and mowing |
| Roads or structures, including under trees | 3,624 | Check alignment, missing features and redevelopment |

These are point counts before secondary exclusions, not measured coverage or an accuracy score. For example, 2,328 of 6,513 remaining points between Charles and Princess Anne indicated other impervious surfaces. Between Prince Edward and Charles on the same Hawke–Fauquier block row, only 960 of 6,816 did. Both are useful tests.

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

The [natural features study](natural-features.md) counts crowns across all 34,063 points, including roofs and streets. Codes 23–26 and 41 account for 10,886 points, including 3,238 over hard surfaces (23–25). Code 40 was absent. After the modeled exclusions, 8,095 of the remaining 19,328 points still have crown evidence. The finish table groups them by the surface below.

Where shade leaves the ground uncertain, retain the crown record and flag the substrate unknown. Infer a visual finish from context and withhold automatic trunks and scatter. Resolve the evidence with a reviewed override backed by independent field observations or dated photographs. A crown can extend over asphalt from a nearby planting site. Never place a trunk automatically through paving.

### Repeat the sample

1. Use [fred_51630_lulc_2021_2024-Edition.tif](https://prod-is-usgs-sb-prod-publish.s3.amazonaws.com/68011c16d4be0263cab100af/fred_51630_lulc_2021_2024-Edition.tif) (3,890,033 bytes, SHA-256 `96e1a64b2201ace55a0dd59b54170a450ec4dd471977218aa7bde7097a947f7c`) and the release's [CSV crosswalk in the visualization ZIP](https://prod-is-usgs-sb-prod-publish.s3.amazonaws.com/66d099c9d34e98e8a924e574/visualization_lulc_2024-Edition.zip). Retrieved 20 December 2026. Check independent coverage and dates across jurisdiction boundaries, especially [Stafford](https://www.sciencebase.gov/catalog/item/68011c32d4be0263cab10152) beyond the river.
2. Polygonize the distinct `pilot_blocks` link polylines in `Saved/roads5/plan/pilot.json`. Sample the union at local half-integer east/north metres. Keep points on `terrain` faces labeled `Terrain` in `Saved/roads5/geo/pilot/C2.json` (digest starts `b88a74b841d4`). Reject road and other terrain finishes, plus all projected `building*` triangles over 0.00001 m² from the plan's C2 publication (`adc0fefbd9af`), adding instance offsets. This conservative sample includes roof projections.
3. Transform from [4C TMERC](../phase4c/common.py) to the TIFF's NAD83 Albers grid (parameters match EPSG:5070). Read the containing pixel, nearest neighbour only. Upper left is (1589535, 1854793) m, rows increase south. Zero means no data. Compare against stable street interiors and large roofs before adjusting anything. Never shift the terrain to fit old pixels.

### Cross a jurisdiction line

Clip each cell to the zones and terrain owners it touches. Record area separately from sample counts. In R3, 27 streaming grid squares crossed a zone boundary and three small analysis-cell sections contained no one-metre sample center. Keep those sections in the inventory and hold their finish where the evidence is missing.

Match the year, projection, pixel spacing, grid alignment and class definitions before combining files. Read the containing pixel from each available source and record which supplies the class. One 128 m regional cell drew on Fredericksburg, Stafford and Spotsylvania. Assigning a county from the cell center would lose evidence along that seam. Ignore zero values and hold samples with no valid class or conflicting values. Test both sides of the boundary against the original rasters. Land-cover coverage alone says nothing about LiDAR coverage or safe planting.

## Check placement against walls and pavement

The following pilot checks measured overlap using painted cells. For R4a apply the geometry exclusions to placement. A potential planting site may be blocked even when its base finish is continuous.

Use actor bounds to find nearby geometry. For a verified, complete pavement mesh, exclude the projected faces and combine them with the other protected surfaces. The Market Square street extension covers about 4,518 m² inside a 68,283 m² bounding box. Treating that whole box as pavement would hide nearby yards. Recheck the face count and a protected point outside the pavement. For an open or incomplete assembly, keep the authored protection polygon or a conservative hold. An empty space between mesh faces can still be part of a protected site.

Check the area of each painted texel. Checking only the one-metre sample centers let about 144 m² of the first three-block mask cross projected buildings. At four texels per metre, a center 10 cm from a straight wall still lets the color extend 2.5 cm under it.

Inset the site and expand the projected buildings by half a texel diagonal at the output resolution. Run the [footprint check](landscape_ground_check.py) against the final mask and confirm that all excluded and unresolved sample centers remain clear. Check oblique views at several distances in Unreal too. Compression and filtering can mix neighboring colors even when the source texels pass.

At the back of a diagonal walk, using the placement test for color can leave a sawtooth strip of exposed ground. R4a applies the continuous finish only to the generic terrain material slot. Verify the sidewalk uses its own material before relying on it to conceal the ground. Check both the source mask and the final oblique view.

The Charles trial also blended adjacent finishes into 55 exposed points with historical road codes 20 or 23 within 1 m of paving. Record that visual inference separately. Retain original labels and restrictions on planting. Avoid filling missing shoreline data this way.

## Make one surface plan

1. **Fix ownership first.** Pin the adopted road and building versions. Start with retained terrain triangles from [regional_geo.py](regional_geo.py), including untouched areas from their publications. Collect exclusions across all neighboring owners. Subtract at-grade pavement, gutter, curb, walk, plaza, authored paths, stairs, occupied building bases, water, rail beds and protected Market Square work. Use installed geometry including adopted replacements and actual wall bases. Confirm courtyard holes, porches and gaps against [pinned VGIN footprints and 3DEP](../phase4c/PIPELINE.md). Keep the original supporting mesh beneath exclusions. Resolve decks and crossings by height, reserving uncertain overlaps. A deck overhead can have exposed soil underneath.
2. **Classify connected patches.** Group adjacent cells of the same proposed finish across owner boundaries before clipping. Keep holes and narrow access strips. Check abrupt changes against grade, entrances and dated, permitted references. Prioritize reviewed local edits, then corroborated patches, then raster estimates. A conflicting road, roof, water label, incomplete coverage or ambiguous shade stays unresolved. Never borrow the city's pavement data for this work. Its authorization covers sidewalk presence only.
3. **Refine at walking distance.** Replace stair-stepped outlines with reviewed edges tied to the modeled back of walk, wall or planting border. Straighten a drive only when the curb opening and lot agree. Carry a finish through a small canopy gap only with matching ground evidence on both sides and no intervening access, wall or grade break. Keep the confidence low. Use field notes or owner photos as private checks and log dates and rights. Keep corrections as stable, editable polygons separate from generated data.

| Finish | Evidence and limits |
|---|---|
| Parking, drives, courts, connecting paths | 22 and 25 suggest hardscape. Check access to alleys, garages and steps. Preserve an uninterrupted route. Choose asphalt for confirmed lots, concrete for observed aprons and brick only with local support. Hold 20/23 and 21/24 outside modeled roads and buildings for review. |
| Mown lawn or verge | 27 and 26 suggest turf. Check park and yard edges. Use short, quiet grass with restrained color variation. Shade alone does not establish woodland. |
| Rough grass and herbs | 37 and 43 suggest low growth. Check mowing and disturbance on slopes and along rights of way. Treat 38 and 44 as possible scrub with the natural objects team. |
| Woodland floor | 40 or a confirmed wooded part of 41. Look for connected stands and an unmanaged understory. Mix litter and soil, retaining trails and lawn openings. |
| Beds, mulch and tree pits | Require a visible border, planting layout or authored cutout. Record pits in paved walks for the street owner. Never paint through intact paving. |
| Bare soil or gravel | 28, 36 and 42 suggest disturbed or bare ground. Confirm aggregate independently on drives or parking. Bare soil can also be temporary construction. |
| Riverbank | Follow actual exposed grade above modeled water. Check bare shore (15), wetland groups (50–55, 60–65, 70–75) and field evidence for sediment, stones, herbs or woodland. The city file has no 15 pixels. Reserve open water (10–14) and review inconsistent banks. |

### Separate the visible finish from planting permission

Compare the [reviewed edges](landscape2_ground_edges.py) against the automatic result. On Charles Street, carrying every leftover hard-surface pixel into the finish left isolated strips of asphalt. Trace connected lots and approaches against the aerial image and current walls. Preserve a likely drive through a canopy gap if its entrance and garage agree. Keep uncertain connectors marked as estimates.

The second trial shows provisional yard at 1,509 one-metre sample points previously mapped as hard surface. All remain excluded from automatic planting. Allow a local override only with separate evidence, such as an authored tree well or a verified change of use. Keep bank interpretations separate. After an edge edit, rebuild the finish and [recheck tree clearance](landscape2_tree_edges_check.py) against the same polygons. Reject stale masks even if the texture looks plausible.

Inspect wall bases at walking height. Excluding the entire roof projection can leave a pale terrain fringe at a doorway even when overlap tests pass. Use verified ground-level wall lines for an exact finish there.

### Automate broad paving first

The [three-block test](landscape3_ground.py) estimates a street orientation from the local road links and closes short gaps along those axes. Generate candidates from hard-surface evidence. Use aerial color to help locate the edges. Gray roofs and shadows are ambiguous. Reserve existing tree bases first. Check orientation separately where the street grid changes.

A registration error beside an existing sidewalk can produce a long strip of asphalt across front yards. Within the trial's four-metre frontage band, look for evidence continuing into the lot or for a sustained stretch of visible hard surface. Keep independently verified parallel paths and offset drives. Check the result from above and at walking height.

[Score broad and narrow regions separately](landscape3_ground_compare.py). Report area overlap and how many connector samples the proposal covers. Both describe agreement with a local interpretation. A narrow path can disappear into a wider lot while all its samples stay paved. In a separate trial, extending paths to the nearest wall increased narrow overlap but introduced detached patches and paths to blank walls. Verify actual thresholds, walk connections and grade before accepting such links.

### Check opening type and grade before drawing a path

Use the [exterior generator's opening labels](../phase4b/procedural/blend.py) and verify the jambs against the published mesh. At Orchard, two workshop windows looked like garage doors because the terrain reached their sills. Regional02 supplies pedestrian doors only. A modeled door alone cannot justify a vehicle apron.

Sample terrain just outside both jambs and the center of the threshold. In the Charles trial only 43 of 75 doorways were within 15 cm of grade at all three points. Use this as a diagnostic. A deliberate stoop may explain a difference. Leave automatic connections on hold until the approach, grade and destination are supported.

### Test a new area before extending it

Use the [sample sites](landscape5_sites.py) and [ground generator](landscape5_ground.py) on a copy. Clip nearby roads, sidewalks, water, rail, decks and buildings with 15 m of context. Include the streamed building meshes. They excluded another 104 m² beyond the original volumes in the five samples. Check for geometry owned by neighboring areas before using the results near a boundary.

Derive the local axes from road lengths and directions, treating perpendicular streets as one grid. Hold new lots where the streets disagree or no direction is available. The [rotation and conflict checks](landscape5_ground_check.py) test both situations. Even a clear dominant road can give the wrong alignment for a side lot. Check the shape against an independent aerial view.

Reserve the strip between paired carriageways from lot and tree generation. On Blue Gray Parkway, [the plan check](landscape5_ground_highway.py) found all 107 midpoint samples inside the reserve. This does not resolve height under a deck. At ramps, merges and name changes, verify the pairing before releasing ground. Keep experimental edge fades and per-window material samples out of a citywide bake. Adjacent tiles need shared borders and a bounded texture cost.

Where an aerial confirms a continuous grass median, clip the [grass finish](landscape5_ground_finish.py) to the road and sidewalk edges. At eye level on Washington Avenue the one-metre cells produced visible steps. Keep this correction separate from planting eligibility. Check for unmodeled crossings and paved islands before extending the finish.

### Check adjoining ground textures

Address the noise and sampling grid in world coordinates. Read enough neighboring data to cover both the texture border and the filter radius. Fade only at the outside of the preview. The [woodland pair](landscape6_ground_finish.py) used 25 m of neighboring data for a 128-pixel border at six pixels per metre and a 3 m filter. All 262,144 overlapping pixels matched when baked in either order.

Check coarse mip levels separately. Averaging can reach beyond the shared pixels. The [two-page material](landscape6_ground_ue.py) blends across 8 m and uses one shared detail texture. Inspect the join from both directions in game.

At four-way corners include the diagonal neighbor when filtering ground and excluding paved areas. Combine the street, building and held-ground masks before cutting pages. The [Caroline Street test](landscape7_ground_check.py) compares all four edge strips and the shared 256 × 256 corner, reverses generation order and checks protected pixels. Its [material](landscape7_ground_ue.py) blends along both axes. The four pages still share one terrain mesh. Test grade and texture registration again where independently loaded meshes meet.

### Keep exclusions intact across terrain owners

Use one global sampling grid. Align page origins and pad every edge for the coarsest color mip the shader can sample. Include the full bilinear footprint and the source filter radius. R4 used 1 m cells, origins aligned to 32 m, at least 12 m of matching page margin and color mips 0–3. All 114 source overlaps matched, including 50 diagonals. Recheck the margins if the scale, filtering or maximum mip changes.

R4 sampled a full-resolution mask to decide whether to change the finish. A protected cell surrounded by 15 painted cells averages to 94% painted at mip 2. Keep this precision issue in mind for placement checks. R4a should use the full placement query independently of filtered ground color.

Test the whole footprint before placing an object. On the R4 Core page, the sample at local east −389.5 m, north 284.5 m was clear. A 0.5 m radius touched the next cell east, the building exclusion that produced the 94% average above. Use the pinned ground query for the footprint, then check the actual grade and clearance against neighboring owners.

## Render and verify a pilot

Export stable `surface_id`, `owner`, `grade_revision`, `polygon_en_m` including holes, `class`, `evidence`, `confidence`, `exclusions` and `scatter_allowed`. Record source, date, reuse terms and whether observed, inferred or proposed. Interpolate NAVD 88 height from the owning triangles. The natural objects team places trees, shrubs and large rocks and returns footprint and clearance discs. Apply these to low scatter only. Keep base cover under crowns. Block scatter on hard surfaces, unresolved ground, door approaches and clear routes. Reserve medians and traffic islands from automatic placement until reviewed.

For a first static-mesh trial, test **one opaque terrain material per owner** with a small locally baked class mask and shared repeating detail textures. Derive mask coordinates from local metres with edge padding. The retained terrain's current UVs repeat a unit triangle per face. Use a consistent world scale across batches, clamp hard edges and check distant mips for bleed. Compare against assigning shared material slots to broad regions split exactly on the original triangle planes. The mask avoids extra geometry but costs texture memory and shader samples. Splits preserve crisp close edges but add faces and sections. Reuse existing approved paving where it fits. Avoid overlapping sheets, per-cell actors and additional collision.

- First review an offline class and uncertainty map. Check independent examples of drives in shade, paths to steps, lawns and wooded patches. Count correct, wrong and unresolved cases separately by finish. Track unresolved area and lost access routes. Check the Fredericksburg bank near Chatham Bridge and the US 1 over William crossing. On divided Washington Avenue, check the median separately from both outer verges and verify no automatic scatter on crossing islands.
- In an isolated copy of `L_RegionalStream`, compare the same walking views on Hawke, Charles and Princess Anne, inspect seams after streaming and reload, and repeat relevant MS01–MS06 controls. Require no encroachment, new gaps, grade or collision changes. Check scale, repeat, lighting and continuity from oblique sidewalk views. Compare draw calls, resident texture memory and frame time before adding any instanced tufts. Archive versioned comparisons, sources and remaining exceptions under ignored `docs/`.
