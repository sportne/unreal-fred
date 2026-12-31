# Trees, banks and large natural features

For the city inventory and unresolved canopy gaps see [regional coverage](../regional/rollout/README.md#regional-coverage). Use [Lee Avenue](../regional/r16/lee.md) for current street planting and [R16 water and ground](../regional/r16/river.md) for bank shading. The older pilot measurements below describe placement methods and their limits.

**Give a feature its own editable placement when moving it would change a walk, a recognizable view or a documented location.** Generate the interiors of groves from their boundaries, openings and height profiles. Keep a stable ID for each tree, even within a generated stand.

## What to place

| Setting | Fix individually or draw an edge | Generate inside reviewed areas |
|---|---|---|
| Streets, yards and plazas | Trunks and wells, specimen trees, intentional gaps, clipped hedge lines and gates | Shrub groups behind the frontage |
| Parks, rail margins and woods | Trail edges, isolated shade trees, skyline breaks, landmark snags and open lawns | Mixed tall and young crowns, saplings, understory clumps and occasional downed wood |
| River, islands and canal | Bank profile, exposed ledges, distinctive boulders, leaning trees and gaps at overlooks or launches | Floodplain stands, brush and small rock groups on confirmed bars |

Use [StreetTree, BroadTree and the two wells](../phase4a/placements.json), the [mature forms](../../Art/World/R5a/README.md) and [low plants](../regional/streetscene/lowplants.md) where supported. Forked river trees, evergreens and young trees need local evidence. Vary branching and crown outline before tint.

The [watershed plan, section 3.1](https://www.fredericksburgva.gov/DocumentCenter/View/394/Fredericksburg-Watershed-Property-Management-Plan#page=18) suggests river birch, sycamore and rocky bars as regional references. Verify reach and water stage before placing exposed rock. A darkened margin or tinted shallow in the game reflects an artistic choice. Water depth and stem locations remain estimates. Check dry ground under the whole root flare. Where the canopy map ends at water, distinguish a measured height from the inferred bank position. Coordinate sand, gravel and low growth with [ground cover](ground-cover.md).

**A hedge floats even though its lowest vertex touches the soil.** An overhanging leaf can set the bottom of the bounding box. When fitting the [Lee planting forms](../regional/streetscene/lowplants.md), check the woody stem bases separately and limit the downward reach of folded leaf cards. Removing that limit raised stems by 2.72 cm in hedge seed 10. The seed 16 shrub alone hid the problem. [Test several seeds](../regional/streetscene/test_lowplants.py). Grass blades and trailing leaves can touch soil by design.

## What the sources can locate

- [Phase 4C](../phase4c/greybox.py) estimates cover from tall returns in 20 m cells. The 23,599 `canopy:i:j` IDs in the C1–C3 registries have deliberately offset crown centers. Each may represent several trees, part of one crown or a false detection.
- [Public-domain 2022 USGS 3DEP](../phase4c/PIPELINE.md), retrieved 13 December 2026, supplies height evidence. The two playable depth-9 caches (survey 2 in `d9_0_play`, 3 in `d0_9_play`) contain zero class 3–5 vegetation returns. [Class 1 is unclassified](https://www.usgs.gov/ngp-standards-and-specifications/lidar-base-specification-tables). Median density across 15,402 complete playable 20 m cells was 2 retained returns/m² before overlap removal.
- **Check for false matches.** Of 25 estimated 4A tree positions, 24 had a class 1 return within 3 m and 4–45 m above the local terrain model. Shifting all points 10 m east, west, north and south and resampling grade gave 13, 17, 14 and 16 matches out of 25 respectively. Buildings and other trees can explain hits. Only one original position had a return within 0.5 m and 0.5–2 m up. Neither test confirms a trunk.
- The [2021 land-cover sample](ground-cover.md#repeat-the-sample) from the USGS Chesapeake Bay 2024 edition (CC0) mapped canopy over 32% of the blocks. Projected greybox crowns covered 4.1%, excluding authored trees. The [class codes](ground-cover.md#read-the-2021-codes) distinguish canopy over roads, roofs and hard ground. Preserve those surfaces. Neither source establishes 2026 counts.
- The [city's March 2025 Tree Viewer announcement](https://www.fredericksburgva.gov/DocumentCenter/View/29428/News-Release-Fredericksburg-Launches-Public-Tree-Inventory-Management-Program-31725) describes city-maintained trees and vacant planting sites. Private trees can be missing. Use the viewer and obliques only to flag questions. Sidewalk permission excludes tree data. Keep city records out of placement inputs. Record independent, permitted evidence, capture date, rights and confidence per feature or stand.

## Choose a placement

**Check the trunk independently of the crown.** The [Lee pilot](../regional/streetscene/foliage.md) placed a tree behind the walk at 713 because the modeled street lacked the planting strip and the highest return fell on concrete. At 715 the peak fell off the concrete. The [integrated block](../regional/r16/lee.md) revealed a driveway at the trial stem. The revised position moved about 2.05 m. Verify both the base and scaled branches against the latest surfaces.

1. **Lock** authored planting first. Convert [4A street coordinates](../phase3m/pilot.py) to local east/north metres. Preserve existing IDs and every reviewed move or deletion.
2. **Screen individuals.** Start with every well, row, isolated crown and conspicuous silhouette, plus features within 5 m of a path, entrance or street edge or overhanging one. Check dated ground views against corners, well centers and curb stations. Compare the city’s [four oblique views](../../practices/references.md#mark-the-right-building-in-an-oblique-view) for overlapping crowns, seasonal gaps and hidden trunks. Keep viewer links local. Before moving a tree, confirm its base with independent LiDAR, a field measurement or another permitted view. Fit crown width and height separately. Flag hidden bases and conflicting dates for review. Leave uncertain pinch points empty. A distant tree framing a landmark still qualifies.
3. **Generate stands.** Subtract terrain from de-duplicated LiDAR heights, mask roofs, decks and wires, then compare local peaks and gaps with the 2021 outlines and newer permitted observations. Use peaks as crown candidates. Split off visible edges. Within remaining polygons, sample clustered stems with spacing scaled to crown size. Compare projected crown union, clearings and height bands against references. Preserve observed gaps even if density falls short.

## Check where branches can reach

- Keep trunk and flare off paving. [Test the rotated, scaled crown](landscape_tree_overhang.py) against walls and neighboring crowns. Compare the lowest branch reaching a walk or road with the highest affected grade. The Charles trial used 2.4 m above walks and 4.6 m above roads as modeling thresholds. Check wires, signs, porches and slopes separately.
- [Clip the lower crown](landscape2_tree.py) at obstacle height plus clearance, including triangles crossing that height. This permits overhang above short buildings. Convex outlines fill gaps between branches. Test actual faces before shrinking a flagged tree. Keep the same grade reference and lateral margin.
- [Recheck transforms](landscape2_tree_edges_check.py) after paving edits. Link the original tree transfer to the revised ground, hashes and clearance results. A ground-only change on Charles moved one measured gap by 10 cm without moving a tree. Repeat route and placement tests in Unreal whenever geometry, transforms or collision change.

### Improve coverage without duplicating trees

For a [crown refit](landscape3_tree.py), remove the tree from a count of covering crowns. Score candidates by uniquely added mapped points and spill beyond mapped cover. Reinsert the winner before refitting the next tree. Order matters. Compare the final [projected union](landscape_tree_coverage.py) at the same one-metre samples, including retained proxies. Check against [independent evidence](landscape3_tree_indicators.py) and both sidewalk directions.

Review a new trunk near existing trees for a distinct high point. The [five-site test](landscape5_tree.py) used 3 m for peak searches and 2.7 m around potential stems. Require the full search neighborhood to be covered. A missing neighbor can create a false peak. Sparse returns, leaning trunks or interlocking crowns can hide a real tree. Keep stronger local observations and visible clearings. Review medians separately.

### Size mature trees

Check the upper tail of local LiDAR heights before scaling a small tree to fill a gap. Compare isolated shade trees and closed woodland separately. For isolated patches with one supported peak, estimate crown diameter from the area of the patch. In continuous woodland, stop each radial profile at a substantial height drop or halfway to a neighboring peak. Discard open ends. A straight run through connected leaves can cross many trees. Report the sampling limits and keep inferred woodland separate from trees with height evidence.

R5a used a 24 m high, 18 m wide spreading form and a 30 m high, 13 m wide woodland form. Among 89 isolated patches in the 20–28 m height band, the median and upper quartile of estimated diameter were 15.8 and 19.7 m. For 13,245 woodland peaks in the 25–35 m band, the equivalent profile widths were 11.5 and 13.4 m. Uninterrupted canopy runs hit the 35 m search limit at 11,489 of those peaks. These estimates guide proportions. They cannot identify a trunk, species or individual crown boundary. See `Saved/regional-rollout/R5a/trees/size.json`, `profile.json` and `R5a-test/dimensions.json`.

### Check replacements across a region

R5a removed the generated placeholder groups. Preserve authored trees, reviewed edits and shared meshes. For a partial replacement in an older study, retain whole proxies across boundaries and medians until both sides can be reconciled. Retire the matching exclusions at the same time as the replaced geometry.

Measure [projected union](landscape_tree_coverage.py) by zone with both solid outlines and actual leaf triangles. Count each sample once. In R5, 964 of 3,386 retired placeholders passed a 50% replacement test with outlines but fell below half with leaf gaps. Relaxing the threshold to 42% added trees while reducing overlap in play and in the first 200 m of scenery.

Keep candidates supported by local heights separate from inferred woodland. Sample both sides of the height-data boundary. R5a raised detailed leaf projection in play from 155,979 to 640,651 m² on mapped canopy. Counting old placeholders, R5 covered 688,324 m². About half the lost samples could not accept a trunk with 1.5 m clearance. Branches may still reach them. Preserve canopy over pavement in the reference area while testing the whole [trunk footprint](ground-cover.md#separate-ground-cover-from-planting-permission).

### Stream neighboring tree groups

Give each trunk one owner by base position. Select both sides of a boundary together, letting crowns cross edges. Reject duplicate IDs and check unchanged neighbors after editing either side, including a third adjoining group. The [woodland pair](landscape6_tree.py) tested only two tiles. Use wide counters for interior and boundary subtotals. The R5a transition reached 433 near trees, enough to overflow an 8-bit count.

Place [spatial actors](landscape6_tree_ue.py) at tile centers with local instance transforms. Recheck world positions after reopening. Cross a real partition boundary, checking each side alone, both, neither and the return trip. Compare active cells, visible groups and collision in the same frame. An object list can retain unloaded groups.

Keep [near and far trunks](landscape7_tree_handoff.py) coincident. The four-tile trial's 750 m horizontal switch assumed a 1 km cell loading range and a settled camera traveling with the streaming source. A detached camera can hide both versions. Compare gaps and brightness from near, mixed and far distances, then return. Measure residency separately from visibility. In the [GTX profile](../regional/r15/profile.md) larger groups replace distant woodland beyond 1 km. Use native play to inspect individual crowns overhead.

## Handoff and access checks

Read the [ground handoff](ground-cover.md#handoff-and-review), preserving its grade revision, evidence, class, restrictions and confidence. Hold automatic placement on unknown or paved sites, medians and islands. A reviewer can independently verify a local well or bare patch. Fit bases and rock edges to the owning triangles in NAVD 88. Return clearance discs for low scatter. Keep foliage nonblocking.

Seed editable placements and stand outlines once. Key generated points by stand and fixed world sample. Locking an individual suppresses the old sample. Keep deletion exclusions. Rebuild affected batches only. Move one tree and delete another in a disposable copy, then verify persistence and unchanged neighbors on reload. Preserve [building HLODs](../phase4b/streaming/README.md). An [Unreal PCG point spawner](https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine) with [partition layers](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-with-world-partition-in-unreal-engine) remains an unverified alternative. Compare identical approved points and exclusions for repeatability, iteration time, packaged frame time, shadows and memory.

Sweep trunk cylinders and solid rocks against ramps, doors, crossings, paths to water and wading routes. Include unmarked paths. In the five-site test, 11 previously clear off-path lines hit trunks despite all 55 road and sidewalk checks passing. Inspect the obstacle and permitted views before accepting a hit. On a staged `L_RegionalStream` change, useful controls include Charles frontage, 50 m of the Fredericksburg bank near Chatham Bridge, 417 William's dormers and relevant MS01–MS06 views. Compare both walking directions and river views. Keep captures under ignored `docs/` during review. Record the build, locations held and remaining uncertainty.
