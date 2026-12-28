# Trees, banks and large natural features

**Give a feature its own editable placement when moving it would change a walk, a recognizable view or a documented location.** Generate the interiors of groves from their boundaries, openings and height profiles. A script can place thousands of individual trees. Individual means a stable identity and control over that particular tree.

## What to place

| Setting | Fix individually or draw an edge | Generate inside reviewed areas |
|---|---|---|
| Streets, yards and plazas | Trunks and wells, specimen trees, intentional gaps, clipped hedge lines and gates | Shrub groups behind the frontage |
| Parks, rail margins and woods | Trail edges, isolated shade trees, skyline breaks, landmark snags and open lawns | Mixed tall and young crowns, saplings, understory clumps and occasional downed wood |
| River, islands and canal | Bank profile, exposed ledges, distinctive boulders, leaning trees and gaps at overlooks or launches | Floodplain stands, brush and small rock groups on confirmed bars |

Start with [StreetTree and BroadTree plus the two well shapes](../phase4a/placements.json). Add a spreading mature shade tree, tall irregular woodland tree, forked river tree, evergreen, young tree, hedge and loose shrub forms as evidence warrants. Vary branching and crown outline before tint. The [watershed plan, §3.1](https://www.fredericksburgva.gov/DocumentCenter/View/394/Fredericksburg-Watershed-Property-Management-Plan#page=18) suggests river birch, sycamore and rocky bars as regional references. Verify the reach and water stage before marking exposed rock. Keep sand, gravel finishes and low vegetation with [ground cover](ground-cover.md).

**A hedge floats even though its lowest vertex touches the soil.** An overhanging leaf can set the bottom of the bounding box. When fitting the [Lee planting forms](../regional/streetscene/lowplants.md), check the woody stem bases separately and limit the downward reach of folded leaf cards. Removing that limit raised stems by 2.72 cm in hedge seed 10. The seed 16 shrub alone hid the problem. [Test several seeds](../regional/streetscene/test_lowplants.py). Grass blades and trailing leaves can touch soil by design.

## What the sources can locate

- [Phase 4C](../phase4c/greybox.py) estimates cover from tall returns in 20 m cells. The 23,599 `canopy:i:j` IDs in the C1–C3 registries have deliberately offset crown centers. Each may represent several trees, part of one crown or a false detection.
- [Public-domain 2022 3DEP](../phase4c/PIPELINE.md) supplies height evidence. The two playable depth-9 caches (survey 2 in `d9_0_play`, 3 in `d0_9_play`) contain zero class 3–5 vegetation returns. [Class 1 is unclassified](https://www.usgs.gov/ngp-standards-and-specifications/lidar-base-specification-tables). Median density across 15,402 complete playable 20 m cells was 2 retained returns/m² before overlap removal.
- **Check for false matches.** Of 25 estimated 4A tree positions, 24 had a class 1 return within 3 m and 4–45 m above the local terrain model. Shifting all points 10 m east, west, north and south and resampling grade gave 13, 17, 14 and 16 matches out of 25 respectively. Buildings and other trees can explain hits. Only one original position had a return within 0.5 m and 0.5–2 m up. Neither test confirms a trunk.
- Compare [USGS Chesapeake Bay 2024 edition, CC0](https://www.usgs.gov/data/chesapeake-bay-land-useland-cover-lulc-database-2024-edition), [Fredericksburg 2021](https://www.sciencebase.gov/catalog/item/68011c16d4be0263cab100af), with current views. Across the [Roads 05 sample before surface exclusions](ground-cover.md#repeat-the-sample), 10,886 of 34,063 one-metre grid centers (32%) fell on mapped canopy or small woods ([codes 23–26 and 41](ground-cover.md#read-the-2021-codes)). Code 40, larger forest, was absent. Just 1,410 (4.1%) fell under projected C1/C2 greybox crown triangles and 705 under both. The closest C3 proxy was 41.7 m outside. This measures proxy coverage alone. It excludes authored trees and cannot establish 2026 counts. **3,238 mapped canopy samples were over roads, roofs or other hard surfaces.** Preserve the surface below.
- The [city's March 2025 Tree Viewer announcement](https://www.fredericksburgva.gov/DocumentCenter/View/29428/News-Release-Fredericksburg-Launches-Public-Tree-Inventory-Management-Program-31725) describes city-maintained trees and vacant planting sites. Private trees can be missing. Use the viewer and obliques only to flag questions. Sidewalk permission excludes tree data. Keep city records out of placement inputs. Record independent, permitted evidence, capture date, rights and confidence per feature or stand.

## Choose a placement

**Check the trunk independently of the crown.** At [713 Lee](../regional/streetscene/foliage.md), dropping a stem straight down from the highest return would put it on concrete. The visible planting strip is missing from the modeled street. The preview tests a position behind the walk and records that offset as an estimate. At 715 the peak falls off the concrete, but it still cannot prove the stem position. Recheck the scaled branches against the walk and facade in either case.

1. **Lock** authored planting first. Convert [4A street coordinates](../phase3m/pilot.py) to local east/north metres. Preserve existing IDs and every reviewed move or deletion.
2. **Screen individuals.** Start with every well, row, isolated crown and conspicuous silhouette, plus features within 5 m of a path, entrance or street edge or overhanging one. Check dated ground views against corners, well centers and curb stations. Confirm a base by a field measurement or a second independent view. Fit crown width and height separately. Flag hidden bases and conflicting dates for review. Leave uncertain pinch points empty. A distant tree framing a landmark still qualifies.
3. **Generate stands.** Subtract terrain from de-duplicated LiDAR heights, mask roofs, decks and wires, then compare local peaks and gaps with the 2021 outlines and newer permitted observations. Use peaks as crown candidates. Split off visible edges. Within remaining polygons, sample clustered stems with spacing scaled to crown size. Compare projected crown union, clearings and height bands against references. Preserve observed gaps even if density falls short.

## Check where branches can reach

Keep the trunk clear of paving. For the crown, test the rotated, scaled outline against walls and retained proxies. Compare the lowest branches that can reach a walk or road with the **highest** affected surface, including slopes. The [Charles Street trial](landscape_tree_overhang.py) used 2.4 m above walks and 4.6 m above roads as modeling thresholds. Overhead signs, wires and porches need separate checks.

Holding all 109 bases fixed, broader crowns with height checks increased projected cover from 8.2% to 12.2% of the three blocks. The [coverage comparison](landscape_tree_coverage.py) counts one-metre samples in the union of convex outlines and retained proxies. It fills gaps between leaves. Compare the result with the mapped 32% and check both directions from the sidewalk. A shortage of canopy alone is insufficient reason to invent trunks on pavement, water or unsupported terrain.

### Let high branches overhang

Check the trunk and root flare at the proposed base first. Then [fit the lower crown](landscape2_tree.py) against each obstacle up to its local height plus clearance. Include triangles that cross that height. The upper crown can extend over a short building where a full top-down outline would reject the whole tree. In the second Charles trial, preserving the 109 base locations, resizing crowns and adding seven bases raised projected cover from 12.2% to 17.9%. These figures include retained proxies.

Recheck the locked transforms against [the final drive polygons](landscape2_tree_edges_check.py) after any pavement edit. A convex outline spans gaps between branches. Test individual mesh faces before shrinking a flagged tree. Keep the same lateral margin and grade reference. A clear crown does not establish a safe trunk location or a usable route. Sweep paths separately, including the approaches to water.

Treat an aerial crown as evidence of a group. Record inferred bank stems separately from measured heights, check dry terrain under the entire flare and keep uncertainty visible where the cover map ends at the water.

### Improve coverage without duplicating trees

For a [crown refit](landscape3_tree.py), remove the current tree's contribution from a count of covering crowns. Score each replacement by the mapped points it uniquely adds and the off-map points it covers. Reinsert the winning crown before fitting the next tree. Order can affect neighboring choices, so compare the final union at the same sample locations. In the three-block trial, 62 refits added a net 543 mapped samples and reduced spill by 142. This measures fit to the 2021 target. Check the result against [other evidence](landscape3_tree_indicators.py) and street views.

Review a proposed new trunk near existing crowns for a separate high point. Three trial sites had elevated returns but no distinct peak within 2.7 m, and we left them open. This was a local review decision. Sparse sampling, a leaning trunk or interlocking crowns can hide a real tree. Keep stronger local evidence and editable positions.

For a finish-only revision, recheck the installed tree transforms against the revised paving. Keep the original transfer and link it to the new ground, clearance results and source hashes. On Charles Street one measured gap changed by 10 cm while all 126 transforms stayed fixed. Only the ground texture needed reimporting. If geometry, collision or transforms change, repeat the relevant placement and route tests in Unreal.

### Replace coarse trees in a small area

The [five-site test](landscape5_tree.py) keeps a whole proxy if it crosses the test boundary or touches the median. For an interior proxy, require replacement crowns to cover at least half its overlap with mapped canopy before removing it. Keep new crowns clear of retained proxies. This protects neighbors in isolated tests but can leave conspicuous rows of coarse trees. Reconcile shared edges jointly before applying this to adjoining areas.

Keep the entire LiDAR search neighborhood inside the available data. The trial used a 3 m radius for high points and 2.7 m around possible stems. A missing neighbor can turn an ordinary branch into a local maximum. Check that open land such as the clearing in the Rappahannock woods stays open. Review planted medians separately, even if the overall canopy total barely changes.

Check the same off-path lines before and after adding solid trunks. In the five-site test, 11 previously clear lines hit a trunk while all 55 road and sidewalk checks stayed clear. Identify the blocking object and inspect the aerial before accepting a hit. A trunk on an unmapped footpath still matters.

### Size mature trees

Check the upper tail of local LiDAR heights before scaling a small tree to fill a gap. Compare isolated shade trees and closed woodland separately. For isolated patches with one supported peak, estimate crown diameter from the area of the patch. In continuous woodland, stop each radial profile at a substantial height drop or halfway to a neighboring peak. Discard open ends. A straight run through connected leaves can cross many trees. Report the sampling limits and keep inferred woodland separate from trees with height evidence.

R5a used a 24 m high, 18 m wide spreading form and a 30 m high, 13 m wide woodland form. Among 89 isolated patches in the 20–28 m height band, the median and upper quartile of estimated diameter were 15.8 and 19.7 m. For 13,245 woodland peaks in the 25–35 m band, the equivalent profile widths were 11.5 and 13.4 m. Uninterrupted canopy runs hit the 35 m search limit at 11,489 of those peaks. These estimates guide proportions. They cannot identify a trunk, species or individual crown boundary. See `Saved/regional-rollout/R5a/trees/size.json`, `profile.json` and `R5a-test/dimensions.json`.

### Check replacements across a region

Use the convex crown outline for spacing. Also project the actual leaf triangles onto the same ground samples. In the [R5 rollout](../../REGIONAL_BACKLOG.md#generate-ground-and-vegetation-then-integrate), 964 of 3,386 retired placeholders passed the 50% replacement test with solid outlines but fell below half when gaps between leaf clusters counted. Both measures describe geometry. Check light, gaps and silhouettes in game.

Before relaxing the replacement rule, compare the union of old and new cover against mapped canopy in each zone. Count each covered sample once. A 42% threshold added 1,093 playable trees in a trial but reduced the overlap of the solid outlines with mapped canopy from 705,137 to 692,626 m². The first 200 m of scenery fell below its original coverage. Record the tradeoff alongside tree counts, including where old placeholders remain visible.

Separate candidates supported by local height returns from inferred woodland stands. Sample both sides of the height-data boundary for abrupt changes in density. Keep canopy over pavement in the reference area while checking the full trunk footprint against the [placement exclusions](ground-cover.md#separate-ground-cover-from-planting-permission).

When retiring an entire placeholder layer, omit its generated actors from a clean preview and remove their placement exclusions in the same pass. Preserve authored trees and shared meshes. Check both the gain and the loss against the previous visible scene, including the old solid crowns. R5a increased the playable area's detailed leaf projection from 155,979 to 640,651 m² on mapped canopy. Counting the old placeholders, R5 covered 688,324 m² there. Roughly half the lost samples could not accept a trunk with 1.5 m of clearance. A branch might still reach them. Keep root checks separate from overhead coverage.

### Stream neighboring tree groups

Use wide integer counters for trees in a loaded group. Check that the interior count plus the boundary count equals the number of unique stems. In R5a the near selection reached 433 in the transition test. An 8-bit subtotal could wrap above 255 even when every instance was present. Check the same positions again on the return trip.

Select trees and retire old crowns across the shared edge together. Give each trunk one owner by its base position and let the crown extend into the neighboring tile. The [woodland pair](landscape6_tree.py) had 18 such crowns. Reject duplicate IDs and check that editing one side leaves untouched placements stable. A joint two-tile selection alone cannot guarantee that a third neighbor will leave the same choices intact.

Place [spatial actors](landscape6_tree_ue.py) at their tile centers and save local instance transforms. Check the world positions again after reopening. Pick tiles on opposite sides of an actual World Partition cell boundary. In standalone play, compare active cells with visible and collision groups on the same frame. Object listings can include unloaded groups. The woodland trip saw up to six stale entries. Check each side alone, both, neither and the return trip. Check distant crowns separately when the near trees unload.

For [distant crowns](landscape7_tree_handoff.py), use the same trunk coordinates on both representations and switch per tree. In the four-tile trial, the camera and streaming source traveled together. A detached camera can leave the detailed tree unloaded while the distant crown is hidden. The 750 m horizontal switch assumes a 1 km cell loading range and a settled camera.

Compare the same patch from near, mixed and far distances, then return. Matching crown outlines alone missed the darker, solid appearance of the simplified trees on Caroline Street. Compare gaps between leaves and apparent brightness too. Record visibility separately from memory use. Both representations can be loaded while only one is drawn.

## Build and check a trial

Extend our offline generator first. Read `surface_id`, `grade_revision`, `owner`, `polygon_en_m`, class, evidence, confidence, exclusions and `scatter_allowed` from ground. Keep canopy observations even where shade hides the surface. Disable automatic placement on unknown or paved ground. A reviewer can confirm a base independently and record its local patch or well without resolving the entire yard. Hold new placement on medians and islands until approved. Fit root flares and rock edges to the owning triangles at NAVD88 elevations. Return footprint and clearance discs to suppress low scatter only. Permit branches above paving where clearance holds.

Seed editable Blender placements and stand outlines once. Key generated points by stand and fixed world sample, include neighboring candidates across boundaries, and assign each base to one owner. Promotion to a locked individual suppresses the old sample. Keep exclusions for deletions. Replace whole overlapping proxy IDs on a staged copy, retaining uncovered portions as separate residual cover. Rebuild only affected batches and verify neighbors. Keep shared originals intact.

Batch instances by mesh and streaming area. Test [Unreal PCG’s point spawner](https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine) in the editor on one stand using the same approved points and exclusions. Try [separate partition layers](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-with-world-partition-in-unreal-engine). Adopt it if iteration gets faster with repeatable results and comparable packaged frame times, shadows and memory. Preserve the [existing building HLODs](../phase4b/streaming/README.md).

On a copy of `L_RegionalStream`, trial one Charles frontage and 50 m of the Fredericksburg bank near Chatham Bridge with the ground team. Check both walking directions, river views, 417 William's dormers and applicable MS01–MS06 views. Sweep trunk cylinders and solid rocks against routes, ramps, doors and crossings. Check branch clearance at signs, wires and façades. Keep foliage nonblocking and preserve wading routes. Require zero duplicate proxies, floating bases or new route obstructions. Repeat a partial export after moving one tree and deleting another. Check both edits survive reload and unchanged neighbors match. Archive paired views, build IDs, held locations and timings under ignored `docs/`.
