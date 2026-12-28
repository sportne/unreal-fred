# Regional rollout backlog

**First milestone — build and verify the combined region.** Bring buildings, roads, sidewalks, ground cover and vegetation together across the world in one isolated, playable build. Start performance testing only after R6 confirms regional coverage. That build becomes the reference for future changes.

**Work one item at a time in the order listed, including R3a.** The team implements, tests and independently reviews the current item. For R11A through R11F the owner authorized sequential work with an update after each milestone. Stop at the budget limit or a decision requiring the owner. For other items wait for owner review.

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

- [x] **R6 · Verify regional coverage — integration owner.** Packaged `R6-5ea4b57b89739529` from the accepted `R5a-542b193fdc8c338f`. R7 used this DX11 build with 41 files and 1,650,765,277 bytes. The R6 package has been retired. Use [R8i](tools/regional/rollout/R10.md) for the working region. Production still starts in Market Square.

  All 36 geographic districts were checked against `R3a-inventory-dfd952185476abfe`, `R4a-ground-b139919066c4b2d8` and `R4a-placement-4e543256b7af8b13`. The build includes 264.70 km of in-scope road alignments, 99.29 km of sidewalk edges, 111,515,341 finished terrain samples and 337,813 generated trees. Of 23,140 active building records, 265 use the kit, 12 have custom shells with shared inserts, 22,766 are procedural and 97 are retained or authored. Only 11 of 27 districts with buildings received new kit sites. Treat R7 as a measurement of this mix.

  All 1,711 project references were present. All 2,203 actor descriptors were accounted for. Independent review checked 29 matched pairs and nine additional game views, including MS01–MS06, protected edges, street to woods, four adjoining terrain sections and the 750 m tree transition in both directions. The package passed 26 downward and four lateral collision probes. The 1,024 route comparisons and 535 existing contacts come from R5a. No continuous packaged walk was tested.

  Known exceptions include 662 sidewalk breaks, sparse planting at the river, no eligible tree proposals in C305 and denser distant trees. The earlier road export omits most outer local roads. Four links with midpoints outside the tiles leave about 1.269 km of visible highway approaches without road meshes. I-95 accounts for 608 m northbound and 611 m southbound across C300 and C306. Tidewater Trail and Kings Highway account for 48 m and 2 m. Their fallback is the existing ground finish. No playable alignment was lost. Check full-line intersections before the next geographic expansion.

  See the [rollout sources](tools/regional/rollout/README.md) and [package checks](practices/transfer.md#check-a-packaged-regional-build). The local R6 folder contains `delivery.json`, `coverage/summary.json` and `coverage/edge.json`.

## Measure before redesign

- [x] **R7 · Benchmark the integrated region.** [GTX 1650 SUPER results and flight conditions](tools/regional/rollout/R7.md). At 1080p Epic the six warmed flights averaged 4.36–6.60 FPS. A replacement overhead view averaged 14.92 FPS. The woodland GPU median was 241 ms. Streaming changed cells and all necessary tree groups were present in both directions at the 750 m transition. The distant crowns still looked denser.

- [x] **R8 · Isolate the dominant rendering cost.** [Controlled GTX results](tools/regional/rollout/R8.md). Detailed generated trees dominated the woodland and downtown flights. Moving the switch to 150 m in 3D with a 200 m cutoff raised woodland from 4.44 to 26.16 FPS and downtown from 5.83 to 35.84 FPS. The trial exposed angular crowns too close to the camera.

- [x] **R8a · Adopt intermediate trees.** [Shadowed tree comparison](tools/regional/rollout/R8a.md). The 14-triangle intermediate trees restored leafy silhouettes and shadows at 110–550 m. The GTX averaged 29.77 FPS in woodland and 36.69 downtown. The R8a package was retired on 27 December 2026. Project startup remains Market Square.

- [x] **R8b · Test 60 FPS with TSR.** [GTX trial](tools/regional/rollout/R8b.md) averaged 67.94 FPS in woodland, 67.33 downtown and 66.02 at the riverbank. Native 1080p with tuned TSR history and cascaded shadows. Adopted in R8i.

- [x] **R8c · Audit loaded resources and slow frames.** [GTX audit](tools/regional/rollout/R8c.md). A diagnostic with generated trunk collision disabled reduced excess time over budget by 85% on two flights. Terrain showed the largest rendering cost outside trees among the tested asset groups. R8a was the reference for this test.

- [x] **R8d · Test shorter-range trunk collision.** [GTX results](tools/regional/rollout/R8d.md). All 38 packaged probes passed. Neither sidewalk crossing missed budget. Woodland and downtown excess time fell 85%. R8i uses the 180 m grid.

- [x] **R8e · Test terrain batching.** [GTX results](tools/regional/rollout/R8e.md). The sidewalk join improved from 74.3 to 80.2 FPS and the moderate crossing from 65.0 to 68.7. The riverbank was unchanged. R8i keeps the visual sections with original collision. R8a was the reference for this test.

- [x] **R8f · Simplify curbs and gutters.** [GTX comparison with R8b](tools/regional/rollout/R8f.md). Removing 44.9% of the two meshes’ curb and gutter triangles improved the 15 m/s terrain crossing from 64.68 to 66.03 FPS. Extra memory and close-up shading seams limit the use of this version. Keep experimental.
- [x] **R8g · Stream 250 m terrain sections.** [GTX results](tools/regional/rollout/R8g.md). All 120 sections unloaded independently. Keeping continuous collision resolved the R8e contact differences. Average FPS rose from 71.21 to 75.15 and late frames fell from 261 to 154. Peak memory increased and distant road edges changed. R8i uses the split on these two tiles only.
- [x] **R8h · Keep 250 m terrain sections resident.** [Three-way GTX comparison and R8 recommendations](tools/regional/rollout/R8h.md). R8b / R8g / R8h averaged 71.31 / 74.97 / 74.66 FPS. R8h preserved the original views. R8g used less memory than R8h and missed fewer frame deadlines. Keep R8h as a visual fallback.

- [x] **R8i · Combine the recommended changes.** [GTX comparison and movement checks](tools/regional/rollout/R8i.md). Use `Saved/regional-rollout/R8i/Launch.cmd` for regional performance reference `R8i-323d2031c3d3b3c2`. R8b → R8i improved 71.14 → 75.89 FPS and 260 → 53 late frames out of 5,432. Recheck riverbank frame times, the woodland spike and the existing C320 downhill slip. Project startup stays on Market Square.

## After the first measurement

- [x] **R9a · Identify dense areas and recurring building needs.** [Building study](tools/regional/rollout/R9.md). Charles led the 600 m grid with 865 active records. Include Littlepage and Weedon for comparison.
- [x] **R9b · Extend the test kit.** Eleven additions to the seven existing shapes cover stepped rear wings, hipped and shed roofs, shop windows and porch treatments.
- [x] **R9c · Review representative sites.** [20 editable Blender estimates](Art/World/R9/README.md) plus 218 temporary assemblies. The expanded trial flags 280 openings for clearance review. Keep existing façade evidence holds.
- [x] **R9d · Benchmark 22, 44, 89 and 238 replacements.** [GTX results](tools/regional/rollout/R9.md#results). R8i → expanded averaged 76.18 → 74.89 FPS across five camera routes and 89.80 → 88.57 at street level. The 90 m/s flight accounted for 80 of 85 added late frames. R8i remains the reference.
- [x] **R10 · Present the regional adoption decision.** [Coverage, costs and recovery](tools/regional/rollout/R10.md). R8i is the regional reference with a verified local source backup. The R9 kit remains a prototype. Production promotion remains pending owner review. Market Square stays the startup map.

## Follow-up after the regional baseline

- [x] **R8d diagnostic · Check for streaming stalls at 90 m/s.** [Fresh paired flight](tools/regional/rollout/R8h.md#r8d-collision-diagnostic). R8b and R8d peaked at 28.62 and 21.55 ms respectively, with no critical streaming event during the scored flight. The retired 900 m/s pause did not recur in this run.

### R11 · Residential production decision complete

**Finish line** — A measured production decision with an isolated neighborhood in Unreal, costs per attempted and accepted building, and an explicit exception queue. R11 covers development and trials. Production across the region follows the decision. Preserve the 9,824 R3a IDs, original holds and 240 installations. The priority inventory has 2,316 playable and 332 nearby candidates including 104 installations. They are not all confirmed houses.

**Budget** — Start 27 December 2026 UTC at 4% weekly Codex use. Reassess at 9% used and stop at 19% used (15 percentage points total). This is a rounded account meter. Track incremental research, implementation, review and validation separately where possible. Report after each milestone. Keep R8i isolated as the comparison and Market Square intact. No production promotion.

| Milestone | Deliverable and stopping condition | Review cycles planned |
|---|---|---:|
| [x] R11A · Validate | Freeze the current rules and score eight unseen sites, including negative and ambiguous cases. Record false additions, holds, entrance, floors, roof, finish and blind appearance. Allow at most one corrective pass. Park the other exceptions. | 1–2 |
| [x] R11B · Interpret references | Test a low-cost single observation per address against independent evidence. Measure identification, unknowns, feature agreement, time and tokens. Save the structured description, source dates, confidence and usage terms. Keep an entrance if uncertain. | 2–3 |
| [x] R11C · Automate | Run inventory → description → assembly → technical checks → review or explicit hold. Replay the batch without touching saved work. Test missing data and failed components, keep every ID accounted for and preserve the last safe representation. | 2–3 |
| [x] R11D · Produce a block | Lock a contiguous 30–50 building inventory before research. Process every site, including hard cases. Compare street views and report improvements, manual interventions, exceptions, time, cost and recurring gaps. | 2–3 |
| [x] R11E · Test integration | Target 100–200 replacements in an isolated Unreal level. Check identity, nearby and distant geometry, routes, collision, ground, vegetation and MS01–MS06. Compare matched packaged GTX flights with R8i. Report any shortfall without counting estimates as accepted buildings. | 2–3 |
| [x] R11F · Decide | Report actual throughput, costs, quality, performance and coverage by zone. Forecast remaining effort with uncertainties. Recommend production, limited use or deferral. Finish even if the results argue against expansion. | 1 |

**Decision targets** — Aim for ≥80% clearly improved ordinary homes, ≥90% correct entrance orientation, ≥90% correct floor count, ≥80% recognizable main roof, ≤20% requiring substantial intervention and zero serious defects in accepted work. Show the denominators, missing evidence and held sites. Measure the proposed 0.10–0.25 weekly points per building against a real batch. Missing a target calls for a decision, not another automatic round of changes.

**A · Completed 27 December 2026 UTC.** [Locked evidence and independent scoring](tools/regional/buildings/r11/validation_observations.json). From 24 screened, eight viable starting drafts and four detached homes. One porch fitted, then two after the sole correction widened the obstacle search from 12 to 20 m. Six unchanged. Both changes preferred blind. No known negative entered the projection branch. No installation. Elapsed 15 min, approximately one account point (4→5).

**B · Completed.** [Independent one-shot results](tools/regional/buildings/r11/README.md#r11b--single-reading). Repeated roof form and front porch presence 8/8, floors 7/7, finish 5/6 and street edge 5/7. No overlapping direct door evidence. Zero changed drafts. Use broad features selectively and keep uncertain doors procedural. The observer used 158,925 uncached tokens. Account remained at 5% on the rounded meter.

**C · Completed.** [Offline pipeline](tools/regional/buildings/r11/README.md#r11c--offline-batch). Twelve inputs, eight Blender drafts and four holds. Both runs matched outside timing. Six finish changes and one hip roof survived. All entrances stayed put. Independent review preferred the drafts for appearance 8/8 and resemblance 5/8 with three ties. Zero production acceptances. Meter at 6% used.

**D · Completed.** [Block evidence and outcomes](tools/regional/buildings/r11/README.md#r11d--hawke-to-pitt). The locked block contains 32 buildings plus 15 attached parts. Of 13 confirmed detached houses, eight were eligible and four produced drafts. All four improved in appearance, three in resemblance. Both observed street porches were missed. Zero approved. Inventory and reference costs dominated fitting. Meter at 7% used.

**E · Completed.** [Isolated build, paired flights and limits](tools/regional/rollout/R11.md#r11e--unreal-integration). Loaded the four Charles Street drafts and 110 procedural estimates. Zero promoted. All six Market Square controls held. GTX 1650 SUPER, native 1080p TSR, 76.27 → 76.18 FPS across 8,440 scored frames each. Static probes passed after seam checks. Distant roofs change visibly near 1 km. Meter at 8% used.

**F · Completed.** [Decision and costs](tools/regional/rollout/R11.md) · [Exception queue](tools/regional/buildings/r11/rollout_queue.json). Recommend using the kit for individual drafts and deferring residential production. Of 2,544 priority fallbacks, 682 meet the current input checks and 381 have no C/D/E fit attempt. On the locked block, at most 4/13 detached homes improved in appearance and 3/13 on both measures. No accepted-unit cost is available. About 2.89 million uncached Codex tokens through review. The weekly meter moved from 4% to 8% used across R11A–F. R8i remains the working region.

**Carry forward** — Check separate projection IDs and enclosure before removing any solid. Review entrances, grade, side clearance, adjoining eaves, low rails and distant geometry before installation. Compare evidence alone with wall, wing and roof changes. Retain checks on 1615 Charles, 611 Caroline, the post office and central IDs 2317128, 2317412 and 2317560 in the exception queue. Keep inaccurate or uncertain components editable. Revisit planting and ground exclusions where geometry changes. Use the [reference workflow](practices/references.md#stage-3-image-trial).

#### Development history before R11A

  - [x] [Initial evidence pass at Amelia and Caroline](tools/regional/buildings/r11/README.md). Validated the queue and reviewed three held sites. Two houses need roof and footprint work. Check the possible accessory building separately. No placements changed.
  - [x] [Two-house kit trial](tools/regional/buildings/r11/README.md#two-house-kit-trial). Separated address guesses from the four-view instructions, checked roof sections and fitted both houses in Blender with existing parts. Both remain on hold. The suspected carport still needs identification.
  - [x] [Automatic fit trial](tools/regional/buildings/r11/README.md#automatic-fit-trial). Both controls and 9 of 24 new sites assembled offline. Five new roofs improved the height fit, two of those were consistent across refits. Keep all on hold.
  - [x] [Shared edges, lower wings and corner porches](tools/regional/buildings/r11/README.md#shared-edges-lower-wings-and-corner-porches). Replayed 54 sites including a northwest sample and four simple controls. Four additional drafts cleared geometry checks. The dedicated art review favored one of those four. No installations.
  - [x] [Reference-assisted façades](tools/regional/buildings/r11/README.md#reference-assisted-facades). Six researched examples changed four drafts. Blind art review favored three visually and the fourth for fidelity. No installations.
  - [x] [Eight previously unseen buildings](tools/regional/buildings/r11/README.md#eight-unseen-buildings). Compared 8 of 15 candidates. Five façades changed. Only one building passed provisional art review and it was unchanged.
  - [x] Test correcting floor counts and street-facing roof and porch shapes on the same eight. [Three Blender passes](tools/regional/buildings/r11/README.md#eight-building-shape-trial) corrected three floor counts and added five porches. No installations.
  - [x] [Test eight unseen sites](tools/regional/buildings/r11/README.md#second-holdout). Only one shape changed and its height fit regressed. Keep this trial offline.
  - [x] [Separate entrance, floor and roof corrections](tools/regional/buildings/r11/README.md#independent-fits) from optional porches and openings. Replayed the second eight. Five street faces recovered, one full porch fitted and the post office kept its tall hall.
  - [x] [Try approximate porch silhouettes on the second eight](tools/regional/buildings/r11/README.md#porch-silhouettes). Four mapped porches and three individual entrance covers. Blind review preferred six revisions visually and seven for resemblance. Stuart was unchanged.
  - [x] [Test the four-house porch method on eight new targets](tools/regional/buildings/r11/README.md#porch-holdout). Three street fronts improved visually. Zero porches fitted. Individual covers were excluded.
  - [x] [Retest independent frontage and variable porch fitting](tools/regional/buildings/r11/README.md#street-front-and-porch-retest) on the same eight in Blender. Eight conditional fits, four art passes, one provisional and three holds.

### Next procedural work

- [x] [R11 walking-height review](tools/regional/rollout/R11.md#walking-height-review). Two art reviewers found 111 of 114 trial drafts usable. A separate blind comparison preferred the trial 79 times and R8i 30 times, with five ties. Keep visual plausibility, reference accuracy and player access separate. No installed buildings changed.
- [x] [Entrance walks pilot](tools/regional/approaches/README.md) · Nine paths and three unchanged sites compared in a separate R11E build. All eleven sites with a sidewalk start passed both walking speeds. Regional assets remain unchanged.
- [x] [Five entrance experiments](tools/regional/approaches/README.md#five-combined-experiments--27-december) · Tested offset joins, paving evidence, short landings, finishes and driveway options. The isolated trial reached 62 of 114 entrances, up from 51. The working region stays unchanged pending review.

- [x] [Narrow houses and porch variations](tools/regional/buildings/manhattan3/README.md) · Fourteen more local references. Both reviewers preferred all six direct fits. On the original twelve, keep two agreed improvements and one split decision in the prototype. Retain the previous canopy at 1718 College. No installed buildings changed.
- [x] [Parametric tools and development set](tools/regional/buildings/catalog/README.md) · 48 buildings on 20 streets. The existing fitter produced 18 basic drafts, five with yard access only. Five fits failed and 25 sites were outside the trial. Selected 1216 Caroline and 415 William for the first comparison.
- [x] [Eight-building vision pilot](tools/regional/buildings/vision/README.md) · Compared direct Luna Low, local vision and assisted reads on oblique and street photos. Direct reading won all eight aerial likeness votes. One full ground-floor row was visible from the air. Retain the procedural entrance fallback and target street references to uncertain frontages. No installation.
- [x] [Milestones 1 and 2 · Shared building description and adjustable shops](tools/regional/buildings/storefronts/README.md) · Two development sites, three approaches from sidewalk to door. The blind reviewer preferred Detailed at both. Light retained the layout with 60% fewer triangles combined. Both still rely on interpreted site records. Transfer to new sites and Unreal cost remain untested.
- [x] [Milestone 3 · Residential forms](tools/regional/buildings/residential/README.md) · Four houses share the shop placement format. Variable entrances, a projecting window bay, wraparound and recessed porches, clipped and gambrel roofs, dormers and chimneys. The comparison covers the actual earlier fits, Light and Detailed in Blender. Roof and approach checks use the original sites. The examples informed the rules.
- [x] [Milestone 4 · Corners and larger buildings](tools/regional/buildings/urban/README.md) · Four interpreted examples share controls for two street elevations, stepped wings, arches, galleries and independent entrances. Compared earlier, Light and Detailed models in Blender. The study leaves the original regional buildings in place.
- [x] [Milestone 5 · Ten unfamiliar buildings](tools/regional/buildings/transfer/README.md) · The frozen kit produced ten interpreted fits in 18 passes. Light tied Detailed on eight street views and used 51% fewer triangles. Detailed led on the porch roofs at 320 and 324 Wolfe. Keep 1087 Winchester, 518 Sophia and 520 Caroline unchanged pending checks. No installation.
- [x] [Milestone 6 · Wolfe Street in Unreal](tools/regional/buildings/wolfe/README.md) · The blind reviewer preferred all four replacements. After correcting the sidewalk joins, all 24 packaged round trips passed. The two GTX flights averaged about 82 fps with Light and 81 with Mixed. Favor Light and add seams where visible. The plain blue neighbor, exposed hip ends and the 16–18% rise in draw calls matter before expansion. Trial only. The regional and startup maps remain unchanged.

### Deferred production sequence

- R12 · Ordinary residential production from Market Square outward. The 13 known houses remain useful for future matching work.
- R13 · Commercial, mixed-use and institutional buildings.
- R14 · Remaining candidates in the 200 m scenery band.
- R15 · Regional integration, coverage and performance.
- R16 · Streetscape, environmental refinement and exceptions.
- R17 · Distinctive landmarks and individually authored architecture.

**Parked until reprioritized** — revisit playable canopy gaps without restoring generated placeholders, match distant crown brightness and opacity, revisit pale verges, sidewalk gaps, garage approaches, planting variety, rocks, other modular building types and landmark detail. Promote an item only if it blocks measurement, evidence makes it the next priority or the owner requests it.
