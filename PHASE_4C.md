# Phase 4C · Fredericksburg world greybox

**Goal** — Explore the full area enclosed by Route 1, Route 3 and the far bank of the Rappahannock in Unreal, with visible surroundings and the accepted Market Square block intact.

**Current state, 19 December 2026.** Main is still the default. The [full greybox](README.md#world-expansion) combines the 1 km Downtown square, the approved [William Street pilot](README.md#explore-the-william-street-pilot) and the wider region. The installed [streamed level](tools/phase4b/streaming/README.md) includes the Sophia Street correction and [both Germania blocks](#germania-pilot). Keep `Regional02` locally as the fully loaded procedural comparison.

## Delivery order

1. **Keep the first pass coarse.** Check location, size, grade, clear routes, editability and protection of Market Square. Reserve individual street details, precise planting and architectural refinement for later passes. Keep one writer per scene, asset, map and build folder.
2. Review C1 before expanding in geographic batches. Give each area a stable owner, resolve its blocking B2 issues, then seed its Blender scene once. Use the William Street walk as a regression check.
3. Load the whole coarse world and benchmark it on the GTX before selecting a streaming strategy or expanding detailed production.
4. Complete **4A streetscape** and **4B nearby context** around the pilot in the expanded world. Refresh the protected inventory and retest the joins. Refine the wider geography, landmarks and access, then complete acceptance. A and B below are workstreams within 4C, separate from those earlier phases.

Check a box only after verification. Record the build, checks, assumptions and next open item in ignored local storage. Follow [project coordination](AGENTS.md), the [block workflow](BLOCK_WORKFLOW.md) and [source notes](data/README.md).

## Accepted direction

- Keep the entire river reach and both islands in bounds. Represent islands naturally without adding crossings or access restrictions. For now players can walk down the bed and underwater. Swimming and boating are future work.
- End road bridge access at the far abutments. Land beyond remains scenery. Close the rail bridge to pedestrians.
- At the US 1 and Route 3 interchange, keep both main roads playable about 75 m past the crossing. Stop at each departing ramp entrance. Continue the roads visually. Check actual forks against the road network rather than relying on the five original exit groups.
- Keep Market Square, its streets and their existing continuations fixed. Fit new surrounding buildings and terrain to them. Preserve Main as the fallback, with no change to startup settings during development.
- Generate the initial geometry once per area. After handoff, Blender owns geometry and architectural placement. Keep the geographic pipeline for provenance, new areas and deliberate recovery into a separate location. Ordinary changes start in Blender. Never overwrite edited scenes with a fresh geographic build.

## Offline baseline · 14 December 2026

The following figures describe the local build against `0ab96c5`. The new tools and outputs were still local at this checkpoint. Offline checks do not establish playability in Unreal.

- [x] Define the 6.31 km² playable polygon, two islands, visual buffer and 36 exits.
- [x] Inventory source coverage and validate the city coordinate transform at Market Square.
- [x] Record 748 protected file hashes and extract existing street and terrain edges.
- [x] Generate the full 464-file offline world with terrain, water, roads, rail, trees and buildings. The baseline counted 8,303 playable and 17,372 surrounding building records. Of the total, 2,570 had no faces. See B2 for the updated geometry count.
- [x] Retain fixed streets, replace 55 old context silhouettes in the offline assembly and test for overlaps.
- [x] Implement the four owner decisions above. Check bridge heights, approaches, widths and stops, island access rules, estimated bed geometry and scenery sightlines.
- [x] Address all seven self-review findings and complete independent technical, geographic and artistic review. Record estimates and unresolved limitations.
- [x] Pass all 58 offline checks together, including sampled repeat builds, building replacement and protection checks.

Local evidence lives in `docs/phase4c/review/` (overview, viewer, source register and findings) and `Saved/phase4c/` (inputs, transfers, tests and checkpoint). Keep review packages and photographs out of Git.

## A · Pipeline engineering

See [tools/phase4c/PIPELINE.md](tools/phase4c/PIPELINE.md) for the method. Local evidence is in `docs/phase4c/review/pipeline/`.

- [x] Inventory production, diagnostic and experimental scripts. Separate reusable code from local exploration without losing source data or useful tests. *`pipeline.py inventory`: 31 tracked-candidate files; 25 exploration scripts moved to ignored `Saved/phase4c/scratch/`.*
- [x] Document supported Python environment, pinned dependencies, caches, source dates, checksums, credits and recovery of missing inputs. *Python 3.12.10 and 10 pinned packages; 16 SHA-256-locked input groups, about 1.2 GB; `verify` passes. Overture, city outline and WESM have no recovery script.*
- [x] Provide a single documented entry point for the full build, plus individual layer and tile builds with dependencies and stable IDs. *`pipeline.py` provides stage stamps, `tiles` and the stable-ID audit. Two duplicate rail IDs were fixed.*
- [x] Regenerate into a clean, isolated output folder from pinned inputs. Compare every tile, placement and normalized manifest against the baseline. Explain intentional differences. *`builds/iso_a`, offline. All 464 tiles were byte-identical and the 58/58 checks passed. Explained differences: a stale baseline `coordinates/` and the rail-ID suffix, which leaves geometry identical.*
- [x] Test partial rebuilds, stale outputs, failed builds, replacement persistence and preservation of neighboring tiles. Retain regression coverage. *`test_partial.py --world iso_a`: 28/28 on the final code, covering 21 mechanics and guard checks plus 7 world-tile checks. After the replacement was reverted, the tiles were byte-identical to the original.*
- [x] Specify which tools, source data, recipes and eventual UE packages belong in Git or LFS. Verify caches, reviews, imagery, tokens and temporary outputs stay local. *`pipeline.py gitplan` OK.*
- [x] Complete independent review, correct material findings and record a reproducible handoff before B. *1 material and 11 minor findings were dispositioned. The final-code `iso_a` rebuild passed the quick checks 54/54. Its tiles matched the pre-review build 464/464 (`tilediff`). Against the baseline, 459 tiles were identical and 5 differed only in rail IDs. There were 0 duplicate IDs among 53,525 objects. `verify` and `gitplan` passed. Handoff: `Saved/phase4c/checkpoint.md`.*

## B · Geography and infrastructure

### B1 · Street-level reference coverage

Tools: `tools/phase4refs/` (kept apart from `tools/phase4c` so A's inventory and gitplan checks are unchanged). Local evidence: `docs/phase4c/references/` and `Saved/phase4c/references/`.

- [x] Build a persistent inventory of **every building**, including the authored block, ordinary buildings and surrounding scenery. Link stable building IDs to source footprints and group parts of the same structure. Distinguish buildings from generated masses. Report playable and scenery coverage separately. *The initial inventory covers 25,675 source records and 26,083 units including authored entries. The 380 entries labeled `storefront` are candidate outlines within 107 larger footprints. Their use and identity need verification. There are 19,012 photo targets across 5,464 playable, 5,613 near scenery and 7,935 far scenery targets.*
- [ ] Refresh the photo inventory against the B2 ID crosswalk before production. Keep source targets even where a footprint is too small for the first greybox.
- [x] Inventory available local photographs and assess street-level sources. Record dates, source IDs, terms, attribution and capture direction where available. The initial inventory found 70 unique project-local images. See the local `sources.md` for limitations.
- [ ] Seek one clear, locally retained street-level exterior photo per building where permitted. Prioritize visible façades and verify street, orientation and footprint. Keep candidates separate from verified matches. Resume Commons only when rate limits allow.
- [ ] Test oblique views on a varied residential and commercial sample. Keep coordinate links, dates, directions and occlusions separate from street-photo coverage. Use the city viewer for visual checks only pending reuse clearance. Prioritize ground evidence for thresholds, signs and recessed entrances.
- [x] Store photos, thumbnails, private source links, metadata and coverage reports only under ignored local paths. Never embed photographs in the game, upload them or commit them. Verify Git exclusion. Keep the acquisition process resumable and respect source limits. *`check.py` 14/14: ignored paths, SHA-256 and licence sidecars, no tracked changes and no personal contact in the UA. Requests are serial, cached and logged, and the client backs off on 429.*
- [x] Report verified matches, candidates, missing coverage, ambiguous buildings and unavailable rights. Produce a local gap map and list for future photography. A missing photo does not block the greybox. *`report.py`: `crosswalk.csv`, `attribution.csv`, `coverage.json`, `gaps.csv` (fieldwork order), `gap_map*.png` and `viewer.html`.*

### B2 · Terrain, buildings and transport

The `geo_b4` build passed 75 offline checks. It contains 51,732 distinct object IDs. All 25,675 earlier building records reconcile to 23,162 shapes and 2,513 small exclusions. It restores 57 empty records without losing any previously visible mass. Local evidence is under `Saved/phase4c/builds/geo_b4/` and `docs/phase4c/geography/b4/`.

- [x] Test the 2D crossing calculation and summary on both road and river pier records. Check support footprints against the lower roads and tracks, including skewed crossings. Omit unsupported guesses that obstruct travel.
- [x] Split building batches by collision policy. Verify the exported flags independently of object order. All 7,290 playable masses block and all 15,872 scenery masses have collision off. Check actual player movement in C.
- [x] Compare a multi-tile overpass with its full build, including adjacent deck dependencies, trees, barriers and supports. All 30 partial-build checks passed. The override changed only its intended tile and reverting restored the original bytes.
- [ ] Check the 24 uncertain far-shore samples against imagery or field evidence. Review banks, City Dock, islands, launches and river approaches. Keep bed depths labeled as estimates unless measured data is available.
- [x] Check terrain continuity at protected joins. All 664 exterior vertices match, including the two raw elevation differences above 25 cm. The fixed street ends differ from adjoining generated roads by at most 13 mm. Recheck steep faces during integration.
- [x] Test one ordinary street and junction against the terrain. In C1 the road and ground share 2,249 edges. The blanket 15 cm lift is gone here. The bridge rises separately. Compare the fitted elevations with 3DEP and keep the original street ends fixed.
- [x] Check grades at all eight retained street ends. The largest William Street mismatch was 1.24 m about 25 cm past the west end, and east George Street differed by 2.42 m. The saved street extensions and their joins remain continuous. Both discrepancies fade within 15 m. Keep the fixed ends and review the slopes during streetscape work. The wider B4 draft still uses lifted road strips.
- [x] Resolve Route 1 / Route 3 levels and choose stops. LiDAR and the bridge inventory place US 1 above William. Ramps follow their embankments. The owner approved the mainline and ramp limits above on 15 December. Include the additional departure 353678 in the collision checks.
- [x] Separate overpasses from bare terrain for the playable draft. Preserve platform roofs over Caroline on elevated supports. Keep the full 2316729 canopy and the deck-supported 145 m² of 2316747. Model the Eagle Landing footbridge above US 1. Revisit uncertain stair and station volumes and distant scenery crossings including I-95 during refinement.
- [ ] Review road widths, intersection proportions, bridge approaches and barriers at eye level. Add coarse piers and visible parapets where supported and important to recognition.
- [ ] Inspect provisional heights, missing or merged structures, and floating or buried foundations. Prioritize prominent outliers. The current playable area uses 946 fallback heights and flags 485 mixed LiDAR readings for review.
- [x] Rebuild into an isolated folder, rerun regression and partial-build checks and inspect fresh views. The B4 repeat fixed the low and duplicate barriers, closed the bridge edge gap and retained five previously lost small masses. Keep previous trials for comparison.
- [x] Verify the first area and its neighboring terrain in the integrated greybox. Retain estimated heights and grades for later streetscape review.

## C0 · Prove the Blender handoff

The [handoff trial](tools/phase4handoff/README.md) used three frozen `iso_a` samples, then a separate `geo_b4` crossing. Local comparisons are in `docs/phase4c/c0/index.html`. These experiments used a disposable Unreal level. Production packages, player movement and citywide performance remain untested.

- [x] Seed selectable Blender buildings from face ranges. Verify IDs, source links, pivots, meters, orientation, elevations, separate site layers and buildings spanning a tile edge.
- [x] Edit a roof and place a linked window on two buildings in a sandbox. Save, reopen and verify shared geometry, a single local variant and a shared finish. Preserve the production library.
- [x] Restrict Unreal writes to a disposable namespace. Check geometry, materials, placement, collision, ID lookup and protected hashes. An unchanged repeat rebuilt zero meshes. A roof edit rebuilt one batch. All 748 protected files remained unchanged.
- [x] Measure Blender sizes, timings, export and import costs, actual sections and editor memory. Review technical correctness, fidelity and artistic quality. Start with compact scenes and batch static geometry by role and collision. Finer splits raised placed sections from 32 to 42 in the sample. Revisit scale after measuring the wider world.
- [x] Repeat on the corrected US 1 crossing. Reconcile the frozen sample and verify supports, blockers and the same 214 IDs after regrouping. Carry two-sided sheet collision and visible deck undersides into C. Default one-sided collision missed half the barrier and support queries.

## C · Editable world and separate Unreal map

### C1 · William Street pilot

This is one 500 × 500 m area centered on William and Caroline. It spans parts of four source tiles. Keep those source IDs and avoid importing the same surfaces again when adding neighbors. Eleven buildings straddle the boundary and stay whole. Local checks and comparisons are under `docs/phase4c/c1/` and `Saved/phase4c/c1/`.

- [x] Inventory Main and preserve the original streets and block. Replace 55 temporary context shapes, the apron and the old walk limit only in the separate pilot.
- [x] Seed [the editable scene](Art/World/WilliamPilot/WilliamPilot.blend) with 221 building masses, 38 road segments, 43 canopy patches and site geometry. Keep the portable registry, input hashes and source credits with it. Check all 376 IDs, simulate export without GIS files and refuse a second seed.
- [x] Save and reload `/Game/World/WilliamPilot/L_WilliamPilot`. Verify sky bindings, four corners, both alleys, William in both directions and the four temporary sample boundaries.
- [x] Walk from the player start to the near part of Chatham Bridge and back in Play in Editor. All 12 checkpoints passed over 315.92 m. The entire bridge and far bank are outside this test.
- [x] Preview and rehearse an edit using the existing IDs, materials and batches. A copied roof edit changed one building batch. An interruption before saving returned to Main cleanly. The unchanged repeat rebuilt nothing. All 748 protected files matched.
- [x] Review the pilot independently for technical correctness, geographic fit and visual legibility. Preserve approximate grades, canopy shapes and boundary limits as open review notes.
- [x] Investigate lost roof variation opposite Market Square. On Caroline (`VGIN:2317350`), Main used eleven estimated roof sections inside one outline. C1 used one elevation. The parcel and address checks flag 41 of 164 primary footprints, including all seven previously divided examples. A separate LiDAR check adds six possible cases across the 221 masses. These 47 warrant inspection. Keep the local comparison under `docs/phase4c/c1/divisions/`.
- [x] Stage Caroline on a copy of the saved Blender scene. Compare Main, the pilot and LiDAR. Preserve the low frontage and the taller roof behind it. Test a single roof change, a shared edge and a second migration on edited copies.
- [x] Review all 47 flagged footprints and publish the accepted revision. Keep 25 grouped. The other 22 have 87 separately editable sections in 62 estimated groups. Original parent IDs remain stable. Two building batches changed. Verify saved Unreal lookup, both alleys, street routes and unchanged reimport. See the [editing guide](tools/phase4handoff/README.md#reviewed-divisions-in-an-existing-scene).
- [x] Provide a [screen for future areas](tools/phase4c/DIVISIONS.md) using deduplicated Virginia parcels, National Address Database points and distinct USGS returns. Require reviewed decisions. Skip previously divided or modified geometry. Keep Overture building comparisons private and separate.
- [x] Verify the saved revision and rehearse interrupted publication in isolated package copies. Stops after writing one mesh, saving the map and writing the pending registry all recovered to the verified earlier package set. Recheck ownership across adjacent batches in C2.
- [x] Review the pilot with the owner before expanding. The owner accepted the revised William pilot on 15 December 2026.

### C2 · Downtown

- [x] Push the C1 checkpoint, including portable registries, source scenes and playable packages. Keep evidence and caches local.
- [x] Join a 0.75 km² ring around C1. All 357 shared edges align. Keep whole buildings and canopy patches under one owner and give clipped continuations distinct IDs. Recheck all 976 foundations after fitting ordinary roads to terrain.
- [x] Screen merged rows and verify the first [adjacent Blender assembly](tools/phase4handoff/c2.md). Divide 16 of 75 candidates into 50 editable sections in 30 estimated groups. Keep 59 grouped. Test repeat export, refusal to reseed and recovery of interrupted publication. The installed [William Ring](Art/World/WilliamRing/WilliamRing.blend) adds 1,563 IDs with no changes to the pilot.
- [x] Reopen `/Game/World/C2/L_Downtown`. Verify 17 route joins, both alleys, rail barriers, six sky bindings and the Chatham stop. The 889 m return walk passed all 20 legs. Reimport wrote nothing. All 780 protected files matched.
- [x] Review matched views and the geographic evidence. Preserve the stepped Caroline roofs. Carry estimated Chatham piers, the outer crop and distant horizon into the wider pass. Review the short Sophia grade change near Wolfe during street refinement. Local comparisons are in `docs/phase4c/c2/index.html`.

### C3 · Wider world

- [x] Screen 6,092 ordinary playable buildings outside Downtown and review all 285 flags. Approve 45 sections across 17 parents. Only 864 of the 6,092 had enough LiDAR coverage for a full directional window. Retain uncertain shapes under their footprint ID and revisit same-height neighbors during refinement.
- [x] Reproduce 36 regional groups and one global group independently. The geographic draft joins all 623 Downtown edges. Verify full-width clearance around all six ramp barriers, both Route 1 carriageways near Hanson and the shore below Route 3. Keep the riverbed, station canopies and Chatham supports marked as estimates.
- [x] Inventory live actors, dependencies, visibility, collision and sky bindings via Unreal MCP. Reconcile geographic ownership and verify all 174 regional batches after reloading. Refresh the inventory again after 4A and 4B.
- [x] Pin the geographic inputs, IDs and [regional ownership](tools/phase4handoff/c3.md). Verify refusal to reseed, interrupted installation and export recovery, and rejection of an edit disabling barrier collision. Route future corrections through deliberate Blender edits.
- [x] Install 37 [regional Blender assemblies](Art/World) with 49,855 additional IDs. All 151 source and registry files matched the approved stage. Reopening and exporting every scene changed nothing. Keep the scenes in LFS and temporary transfers local.
- [x] Save and reopen `/Game/World/C3/L_Fredericksburg`. The first 179 C3 packages and 952 protected files matched their recorded hashes. The Alvey Drive correction then changed one C320 canopy, raising minimum clearance from 0.21 to 2.96 m without moving its top. One new mesh and two C3 material overrides bring the inventory to 182 packages. Main, the two earlier maps and startup settings remain unchanged.
- [x] Scale [incremental publication](tools/phase4handoff/ue_c3.md) to 37 groups. A 25 cm roof edit on a copy changed one batch, then zero on repeat. Rebuild all 174 transfers byte for byte from the artist sources without the geographic cache. Rehearse interrupted Blender and Unreal updates in isolation. Retain prior packages while maps depend on them.
- [x] Integrate the block, square, foliage, fixed road extensions and generated neighbors. Confirm 25,761 terrain joins and verify the installed group identities. Remove temporary pilot limits only in the expanded map.
- [x] Verify the revised map at both alley mouths, all four corners, 17 joins and 1,911 samples in each direction on William. Load the entire world and run the camera benchmark below.
- [x] Bind a single dynamic sky with six day and weather bindings. Check player controls and the horizon in the editor, then verify lighting changes in the standalone flight. The scenery edge remains visible at high altitude.
- [x] Verify pedestrian collision and wading to both islands. One steep bank blocked a climb. The route 8 m south passed both directions. The revised map passed 94 samples on the successful wading paths. The water is nonblocking with an opaque blue underside. Bed depths remain estimates.
- [x] Audit all 36 baseline exit groups plus eight supplemental IDs. Probe under decks and both perimeter loops. Two ray misses near short barrier tips passed all 176 capsule tests. Recheck these routes if streaming changes.
- [x] Verify unchanged imports on both builds, replace the Alvey canopy batch and confirm 174 active regional mesh batches. Recovery tests restored all packages after interruption on copies. Main remains available as the unchanged fallback.
- [x] Complete independent technical, geographic and artistic review for the initial greybox. Keep the measured cuts on Hanover and William. The two hillside samples agreed with the elevation model within 0.7 m. Recheck the Alvey canopy for future vehicles. The local review is in `docs/phase4c/c3/index.html`.

## After integration

### 4A and 4B · Finish the pilot surroundings

- [ ] Test the [Phase 3M street recipe](tools/phase3m/README.md) on one neighboring block with its own ground and layout controls. Reuse curb, sidewalk, gutter and crossing treatments before expanding them.
- [ ] Complete the pilot streetscape with reusable street furniture and planting where supported by references. Check clear paths and sightlines. The broad 20 m LiDAR canopy cells represent cover only. Place individual trees from better evidence.
- [ ] Supplement tree checks with the city's four oblique views. Compare dates, seasonal cover, overlaps and likely hidden trees. Keep viewer links and review questions local. Confirm trunk locations against independent LiDAR, permitted imagery or ground photos before changing Blender placements. Preserve authored Market Square planting.
- [ ] Establish nearby context with recognizable massing, roof profiles and frontage rhythm. Replace temporary forms by stable ID. Refresh protection records, repeat the approach walk and recheck MS01–MS06 before broadening detail work.

### Landmarks and recognition

- [ ] Select landmarks and key sightlines using the boundary, street references and skyline. Include important district features, public spaces and vegetation.
- [ ] Add lightweight distinctive silhouettes and correct prominent rooflines. Review road approaches, park boundaries, river views and district transitions.
- [ ] Close the visible gaps under the ends of the US 1 bridge fascia without changing William Street below. Revisit provisional station canopy ends and Chatham pier spacing against closer references.
- [ ] Compare MS01–MS06 and entrances with the accepted block. Test unguided recognition separately from guided traversal.

### Performance and streaming

- [x] Measure the fully loaded map on the 2022 GTX 1650 SUPER. With Epic settings, DX11 and 1080p, three warmed 48 s flights per map averaged 73.5 FPS on Main and 63.4 FPS in the first full world. The revised map measured 63.1 FPS in one repeat. Keep cold builds and flight diagnostics separate. Local timing and memory records are in `docs/phase4c/c3/gtx/index.html`.
- [x] Keep the initial greybox loaded together. Hiding 126 distant actors changed mean frame time by 0.11 ms in one pair, within observed run variation. This tested visibility only. Peak process private memory rose from 3,748 to 5,303 MiB. Shadow depth rendering accounted for about 1.36 ms of the 2.16 ms frame-time increase.
- [x] Adopt World Partition for the regional procedural buildings. Use 600 m cells with a 1 km loading range and simplified distant buildings out to 6 km. Validate collision, travel and the return to Market Square after loading changes. On the 2022 GTX, the earlier warmed Development comparison of Regional02 and StreamProxy01 recorded no frames over 33.33 ms in 12 flights. Use packaged results for performance decisions. The comparison is local at `docs/stream02/gtx/index.html`.
- [ ] Profile near and middle-distance shadow costs on matched flights before changing quality.
- [x] Compare matched camera flights on Main and the first full greybox across daylight, night and clearing weather. Run a separate 6.58 km elevated and rapid route across downtown, the river and residential streets. Keep walking tests separate.

### Germania pilot

- [x] Test [11 editable exteriors](Art/World/GermaniaPilot/README.md) in a copy of `L_RegionalStream`. All 135 retained neighbors in batch 0149 matched the original near and distant geometry and materials. Three settled views confirmed the detailed batch at the block, the proxy at distance and the detailed batch on return.
- [x] Compare warmed Development packages on one GTX 1650 SUPER. Four continuous flights covering 1.2 km each way stayed under 20 ms per frame. An abrupt 1.2 km jump produced a 59.59–61.37 ms frame in all three original pilot runs and no comparable stall in the baseline. A separate trace attributed 50.16 ms of a 61.07 ms frame to opening and closing the streaming pause screen.
- [x] Repeat the jump with temporary component removal budgets. Both pilot jumps at 4 ms avoided the stall. The baseline stalled once at 0.15 ms. Keep the 1 ms project default pending wider tests. See the local results in `Saved/germania/hitch/`.
- [x] Test one hidden collision mesh in the Germania C2 copy. Collision faces fell from 41,668 to 39,902 with the visible kit unchanged. All 20 door traces and 60 capsule approaches preserved existing contacts. At 2405 Charles the +12 cm probe still hit the wall return. Both walks reached the door, with maximum path differences of 0.00047 cm on center and 0.0144 cm at +12 cm.
- [x] Recheck batch bounds, 135 neighbors and the near and distant handoff. Both versions stayed below 19 ms during continuous GTX flights. With the 1 ms setting unchanged, three of five jumps paused on the original pilot and none of five on the combined mesh. Separate traces showed the revised cell finished removal in one pass.
- [x] Install [Germania in L_RegionalStream](tools/phase4b/streaming/README.md#germania) with one hidden collision mesh for 522 solid placements. Keep individual Blender sources and the unpartitioned comparison intact.
- [x] Check combined collision and streaming with two adjacent blocks. Install the [26 Elm exteriors](Art/World/ElmPilot/README.md) and adopt the [residential block process](BLOCK_WORKFLOW.md#residential-block-process) for future work. Keep interactive parts separate. The original Market Square, Sophia and Germania edits remain in place.
- [ ] If instant travel is introduced, test loading the destination before a camera cut. The GTX returned smoothly by continuous flight, but jumping back after memory cleanup stalled in both builds. See [streaming checks](practices/transfer.md#check-a-streamed-copy).

### Acceptance and preservation

- [ ] Resolve Overture/OSM trail and height reuse, attribution and export restrictions. Keep city GIS layers excluded pending permission. Confirm no local references are packaged.
- [ ] Audit the clean-checkout and LFS footprint. Verify rebuild or load from a clean checkout. Retain useful tests and remove obsolete intermediates only after validation.
- [ ] Review the complete world independently from all three perspectives. Resolve significant defects and present the explorable world and remaining estimates for owner acceptance.
- [ ] Obtain explicit approval before changing the startup map. Commit, tag and push the milestone only when authorized.
