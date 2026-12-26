# Regional rollout backlog

**First milestone — build and verify the combined region.** Bring buildings, roads, sidewalks, ground cover and vegetation together across the world in one isolated, playable build. Start performance testing only after R6 confirms regional coverage. That build becomes the reference for future changes.

**Work one item at a time in the order listed, including R3a.** The team implements, tests and independently reviews the current item. Report the result and any limitations to the owner, then wait for review before starting the next item.

## When to move on

- Attempt every area. For a local exception, keep the last safe representation, record its location, extent and reason, then continue. Skip further local pilots and cosmetic fixes before R7.
- Stop only the affected work if it risks protected content, prevents the run or makes the result misleading. Capture a reproducible failure and try the smallest correction that permits measurement. If generation or packaging fails, fix the blocker and resume the failed task. Keep R7 closed until R6 passes.
- Record build IDs, results and exceptions here. Review galleries and captures expire after review unless the owner requests retention. Give each map or package one writer.

## Prepare the regional build

- [x] **R1 · Protect the current world — coordinator.** Staged [L_RegionalStream](tools/phase4b/streaming/README.md) from `3266d1d` as `R1-5c3b3f61f7dbc99b`. Unreal 5.9 verified the adopted map, Sophia, 37 Germania and Elm exteriors, collision and distant meshes. An independent restore matched all 3,327 project files. Production and Market Square startup stayed unchanged.

  Use commit `3266d1d` with Git LFS for rollback. Its installed files matched all 3,327 entries of `Saved/regional-rollout/R1/manifest.json` before the redundant snapshot was removed.

- [x] **R2 · Integrate regional streets — integration owner, after R1.** Installed [Roads 06](tools/phase4roads/regional.md) as `R2-8dc3528e7a613419` in the working copy. Only 27 road and six terrain packages changed. All 1,024 routes and 15,533 surface probes matched the preview. Independent review found no regression across 23 views including MS01–MS06. Fixed approaches stayed intact.

  `Saved/regional-rollout/R2-test/gaps.json` records 662 breaks between paved ends, including 366 up to 10 m. Keep the Willis Street pinch, Day Street obstruction and existing perimeter contacts on record.

- [x] **R3 · Inventory the region — geography owner, after R2.** Verified `R3-d78f6808acc9f158` against the R2 working copy. The 115.5 km² inventory links 38 terrain owners and 49 meshes to 7,221 analysis cells and 342 streaming grid squares. It splits cells across the [playable area](PHASE_4C.md), the first 200 m of scenery and the remaining scenery. All 8,364 terrain grade samples passed independent checks.

  Use `Saved/regional-rollout/R3/handoff.json`. Query neighboring geometry and check ground evidence before placement. The 2021 land-cover data spans all three zones. Keep uncertain areas and the 662 sidewalk gap reserves on hold. Refresh the building exclusions after R3a.

- [x] **R3a · Extend modular buildings — buildings owner, after R3.** Installed 240 provisional [kit exteriors](BLOCK_WORKFLOW.md#choose-the-residential-assembly) in `R3a-f08663a5111bd537`. New kit / retained candidate shells by zone were 87 / 2,229 playable, 17 / 315 in the first 200 m and 136 / 7,040 beyond. Preserved 25 earlier kit and 12 custom exteriors, Sophia and authored sites. Of the 240 new sites, 233 keep estimated flat roofs. Use and appearance remain provisional.

  Use `Saved/regional-rollout/R3a/inventory/handoff.json` for R4 and R5. It binds `R3a-inventory-dfd952185476abfe` and `R3a-mask-1ca9cde6c50c50e7` to the revised building geometry. Keep the original R3 records as dependencies. All 1,024 regional routes matched R2. Three close step contacts remain.

## Generate ground and vegetation, then integrate

- [x] **R4 · Ground — surface owner, after R2, R3 and R3a.** Installed [ground cover](tools/phase4roads/ground-cover.md#keep-exclusions-intact-across-terrain-owners) in the isolated `R4-cf32c7765542a0bc` preview. Of 115.50 million 1 m cells, 91.13 million received an estimated finish, 20.38 million retained their terrain finish and 3.98 million had no terrain sample. The 37 pages and shared grain cover 49 terrain meshes. All 114 page overlaps, repeat generation, grade and route checks passed. Independent checks found zero protected overlap. The conservative 1 m edges leave visible pale strips and isolated squares.

  Preserve `R4-ground-8c2b533149f13ca1` and its footprint query as the comparison baseline for R4a. The 87 new packages total 195,556,045 bytes on disk.

- [x] **R4a · Continuous ground cover — surface owner, before R5.** Installed [continuous ground cover](tools/phase4roads/ground-cover.md#separate-ground-cover-from-planting-permission) in isolated preview `R4a-881ddf05b00d4516`. All 111,515,341 terrain samples received a finish, including 21,292,145 inferred samples. All 114 joins, 3,228 grade probes and 1,024 routes passed. Independent review checked 28 matched pairs including MS01–MS06. The four marked gaps are gone. The possible Bunker Hill path remains faint and the extent of paving at Charles and Chatham is estimated.

  R5 should pin `R4a-ground-b139919066c4b2d8` and `R4a-placement-4e543256b7af8b13` in `Saved/regional-rollout/R4a/ground/handoff.json`. Use the adjacent `surface.py` footprint query. Keep the R4 dependencies. All prior restrictions remain, plus 371,136 precautionary hard and bare cells. All 11,032 independent footprint checks agreed. Use `R4a/delivery.json` with the R3a parent for R6.

- [x] **R5 · Vegetation — tree owner, after R4a.** Staged [instanced trees](tools/phase4roads/natural-features.md#check-replacements-across-a-region) in `R5-8072e3e54802eb72`. Of 504,678 proposals, 252,488 received a near tree, a trunk and a matching distant instance. The playable area gained 4,764 trees, the first 200 m of scenery gained 2,785 and the outer scenery gained 244,939. Of the outer trees, 231,473 are estimated woodland placements without local height samples. C305 had no eligible stand. The model retains 20,213 of 23,599 coarse crowns. Some look suspended over the street. Distant foliage appears darker and more solid.

  All 1,024 routes matched R4a. The team checked 2,006 physical bases and 16 streaming positions. Distant groups remained loaded throughout. Keep the camera and streaming source together. See `Saved/regional-rollout/R5/trees/handoff.json` (`R5-trees-2feee820b37a522d`).

- [x] **R5a · Mature trees and placeholder removal — tree owner, after R5.** Built `R5a-542b193fdc8c338f` from R4a. Omitted all 15 generated groups, removing the last 20,213 placeholder crowns visible in R5. Preserved the authored trees and R5 comparison. The [new forms](tools/phase4roads/natural-features.md#size-mature-trees) account for 1,049 spreading shade trees and 61,087 tall woodland trees. Of 337,813 total placements, 15,651 are playable, 11,089 are in the next 200 m and 311,073 are farther out. Only the outer scenery includes placements without local height data (249,315).

  Against 2021 mapped canopy, projected coverage rose from 31.9% to 40.2% regionally but fell from 36.2% to 33.7% in the playable area. These estimates include R5's solid placeholders, exclude protected trees on both sides and ignore transparency within leaf cards. Across 13,116 common peaks the mean absolute difference from the input heights fell from 4.03 to 2.15 m. This measures fit to the input. Individual crown widths and positions remain estimates.

  See `Saved/regional-rollout/R5a/trees/handoff.json` (`R5a-trees-d244e54bee604fae`), `trees/projection.json`, `manifest.json` and `delivery.json`. All 1,024 routes and 15,533 surface probes matched R5. Checks passed at 2,009 sampled trunks and 16 streaming positions. The riverbank remains sparse and some woodland rows look repetitive.

- [x] **R6 · Verify regional coverage — integration owner.** Packaged `R6-5ea4b57b89739529` from the accepted `R5a-542b193fdc8c338f`. Use `Saved/regional-rollout/R6/Launch.cmd` and the adjacent Windows Development package (DX11, 41 files, 1,650,765,277 bytes). The game starts in `L_RegionalStream`. Production still starts in Market Square. Keep this package fixed for R7.

  All 36 geographic districts were checked against `R3a-inventory-dfd952185476abfe`, `R4a-ground-b139919066c4b2d8` and `R4a-placement-4e543256b7af8b13`. The build includes 264.70 km of in-scope road alignments, 99.29 km of sidewalk edges, 111,515,341 finished terrain samples and 337,813 generated trees. Of 23,140 active building records, 265 use the kit, 12 have custom shells with shared inserts, 22,766 are procedural and 97 are retained or authored. Only 11 of 27 districts with buildings received new kit sites. Treat R7 as a measurement of this mix.

  All 1,711 project references were present. All 2,203 actor descriptors were accounted for. Independent review checked 29 matched pairs and nine additional game views, including MS01–MS06, protected edges, street to woods, four adjoining terrain sections and the 750 m tree transition in both directions. The package passed 26 downward and four lateral collision probes. The 1,024 route comparisons and 535 existing contacts come from R5a. No continuous packaged walk was tested.

  Known exceptions include 662 sidewalk breaks, sparse planting at the river, no eligible tree proposals in C305 and denser distant trees. The earlier road export omits most outer local roads. Four links with midpoints outside the tiles leave about 1.269 km of visible highway approaches without road meshes. I-95 accounts for 608 m northbound and 611 m southbound across C300 and C306. Tidewater Trail and Kings Highway account for 48 m and 2 m. Their fallback is the existing ground finish. No playable alignment was lost. Check full-line intersections before the next geographic expansion.

  See the [rollout sources](tools/regional/rollout/README.md) and [package checks](practices/transfer.md#check-a-packaged-regional-build). The local R6 folder contains `delivery.json`, `coverage/summary.json` and `coverage/edge.json`.

## Measure before redesign

- [x] **R7 · Benchmark the integrated region.** [GTX 1650 SUPER results and flight conditions](tools/regional/rollout/R7.md). At 1080p Epic the six warmed flights averaged 4.36–6.60 FPS. A replacement overhead view averaged 14.92 FPS. The woodland GPU median was 241 ms. Streaming changed cells and all necessary tree groups were present in both directions at the 750 m transition. The distant crowns still looked denser.

- [x] **R8 · Isolate the dominant rendering cost.** [Controlled GTX results](tools/regional/rollout/R8.md). Detailed generated trees dominated the woodland and downtown flights. Moving the switch to 150 m in 3D with a 200 m cutoff raised woodland from 4.44 to 26.16 FPS and downtown from 5.83 to 35.84 FPS. The trial exposed angular crowns too close to the camera.

- [x] **R8a · Adopt intermediate trees.** [Shadowed tree comparison](tools/regional/rollout/R8a.md). The 14-triangle intermediate trees restored leafy silhouettes and shadows at 110–550 m. The GTX averaged 29.77 FPS in woodland and 36.69 downtown. R8a is now the rollback for R8i. Project startup remains Market Square.

- [x] **R8b · Test 60 FPS with TSR.** [GTX trial](tools/regional/rollout/R8b.md) averaged 67.94 FPS in woodland, 67.33 downtown and 66.02 at the riverbank. Native 1080p with tuned TSR history and cascaded shadows. Adopted in R8i.

- [x] **R8c · Audit loaded resources and slow frames.** [GTX audit](tools/regional/rollout/R8c.md). A diagnostic with generated trunk collision disabled reduced excess time over budget by 85% on two flights. Terrain showed the largest rendering cost outside trees among the tested asset groups. R8a was the reference for this test.

- [x] **R8d · Test shorter-range trunk collision.** [GTX results](tools/regional/rollout/R8d.md). All 38 packaged probes passed. Neither sidewalk crossing missed budget. Woodland and downtown excess time fell 85%. R8i uses the 180 m grid.

- [x] **R8e · Test terrain batching.** [GTX results](tools/regional/rollout/R8e.md). The sidewalk join improved from 74.3 to 80.2 FPS and the moderate crossing from 65.0 to 68.7. The riverbank was unchanged. R8i keeps the visual sections with original collision. R8a was the reference for this test.

- [x] **R8f · Simplify curbs and gutters.** [GTX comparison with R8b](tools/regional/rollout/R8f.md). Removing 44.9% of the two meshes’ curb and gutter triangles improved the 15 m/s terrain crossing from 64.68 to 66.03 FPS. Extra memory and close-up shading seams limit the use of this version. Keep experimental.
- [x] **R8g · Stream 250 m terrain sections.** [GTX results](tools/regional/rollout/R8g.md). All 120 sections unloaded independently. Keeping continuous collision resolved the R8e contact differences. Average FPS rose from 71.21 to 75.15 and late frames fell from 261 to 154. Peak memory increased and distant road edges changed. R8i uses the split on these two tiles only.
- [x] **R8h · Keep 250 m terrain sections resident.** [Three-way GTX comparison and R8 recommendations](tools/regional/rollout/R8h.md). R8b / R8g / R8h averaged 71.31 / 74.97 / 74.66 FPS. R8h preserved the original views. R8g used less memory than R8h and missed fewer frame deadlines. Keep R8h as a visual fallback.

- [x] **R8i · Combine the recommended changes.** [GTX comparison and movement checks](tools/regional/rollout/R8i.md). Use `Saved/regional-rollout/R8i/Launch.cmd` for regional performance reference `R8i-323d2031c3d3b3c2`. R8b → R8i improved 71.14 → 75.89 FPS and 260 → 53 late frames out of 5,432. Recheck riverbank frame times, the woodland spike and the existing C320 downhill slip. R8a remains available for rollback. Project startup stays on Market Square.

## After the first measurement

- [x] **R9a · Identify dense areas and recurring building needs.** [Building study](tools/regional/rollout/R9.md). Charles led the 600 m grid with 865 active records. Include Littlepage and Weedon for comparison.
- [x] **R9b · Extend the test kit.** Eleven additions to the seven existing shapes cover stepped rear wings, hipped and shed roofs, shop windows and porch treatments.
- [x] **R9c · Review representative sites.** [20 editable Blender estimates](Art/World/R9/README.md) plus 218 temporary assemblies. The expanded trial flags 280 openings for clearance review. Keep existing façade evidence holds.
- [x] **R9d · Benchmark 22, 44, 89 and 238 replacements.** [GTX results](tools/regional/rollout/R9.md#results). R8i → expanded averaged 76.18 → 74.89 FPS across five camera routes and 89.80 → 88.57 at street level. The 90 m/s flight accounted for 80 of 85 added late frames. R8i remains the reference.
- [x] **R10 · Present the regional adoption decision.** [Coverage, costs and recovery](tools/regional/rollout/R10.md). Recommend R8i for continued regional work, R8a for rollback and the R9 kit for prototyping only. Verified both packages and a separate local R8i source backup. Production promotion remains pending owner review. Market Square stays the startup map.

## Follow-up after the regional baseline

- [x] **R8d diagnostic · Check for streaming stalls at 90 m/s.** [Fresh paired flight](tools/regional/rollout/R8h.md#r8d-collision-diagnostic). R8b and R8d peaked at 28.62 and 21.55 ms respectively, with no critical streaming event during the scored flight. The retired 900 m/s pause did not recur in this run.

- [ ] **R11 · Gather façade evidence and improve residential coverage — reference and building owners.** Start with the 2,648 candidates in the playable area and first 200 m of scenery, including 104 new installations. Preserve the full R3a baseline of 9,824 regional candidate IDs and 240 new installations. Keep the first reason each candidate was held and verify residential use where possible.
  1. Gather additional permitted street or oblique views, identify the target and run the [one-shot façade review](practices/references.md#stage-3-image-trial). Record sources, dates, rights, confidence, roof form, wall finishes, openings and entrance orientation. Keep images local and preserve the procedural entrance when evidence is unclear.
  2. Measure the effect of improved evidence alone. Then test wings, setbacks and joined roofs with existing panels on the same IDs. Identify recurring shapes that warrant new kit parts and reserve custom work for exceptions.
  3. Report confirmed uses, installations, remaining rejection reasons and cost by zone. Compare representative street views, verify clearance and preserve authored work. Update ground and planting exclusions for accepted changes.

**Parked until reprioritized** — revisit playable canopy gaps without restoring generated placeholders, match distant crown brightness and opacity, revisit pale verges, sidewalk gaps, garage approaches, planting variety, rocks, other modular building types and landmark detail. Promote an item only if it blocks measurement, evidence makes it the next priority or the owner requests it.
