# Phase 4C · Fredericksburg world greybox

**Goal** — Explore the full area enclosed by Route 1, Route 3 and the far bank of the Rappahannock in Unreal, with visible surroundings and the accepted Market Square block intact.

**Current state, 14 December 2026.** The first [William Street pilot](README.md#explore-the-william-street-pilot) has its own editable Blender scene and saved Unreal map. Main is still the default. The rest of the city is offline in `geo_b4`, with 462 geographic files on a 500 m grid, plus barriers and a backdrop.

## Delivery order

1. **Keep the first pass coarse.** Check location, size, grade, clear routes, editability and protection of Market Square. Reserve individual street details, precise planting and architectural refinement for later passes. Keep one writer per scene, asset, map and build folder.
2. Review C1 before expanding in geographic batches. Give each area a stable owner, resolve its blocking B2 issues, then seed its Blender scene once. Use the William Street walk as a regression check.
3. Load the whole coarse world and benchmark it on the GTX before selecting a streaming strategy or expanding detailed production.
4. Complete **4A streetscape** and **4B nearby context** around the pilot in the expanded world. Refresh the protected inventory and retest the joins. Refine the wider geography, landmarks and access, then complete acceptance. A and B below are workstreams within 4C, separate from those earlier phases.

Check a box only after verification. Record the build, checks, assumptions and next open item in ignored local storage. Follow [project coordination](AGENTS.md), the [block workflow](BLOCK_WORKFLOW.md) and [source notes](data/README.md).

## Accepted direction

- Keep the entire river reach and both islands in bounds. Represent islands naturally without adding crossings or access restrictions. For now players can walk down the bed and underwater. Swimming and boating are future work.
- End road bridge access at the far abutments. Land beyond remains scenery. Close the rail bridge to pedestrians.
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
- [ ] Before scaling, review changes of grade near the retained ends of William Street. The largest difference from the bare-earth DEM was 1.24 m. This measures elevation disagreement, not a step in the joined surface. The wider B4 draft still uses lifted road strips.
- [ ] Resolve Route 1 / Route 3 interchange levels and propose stops for both mainlines and five ramps. Record owner decisions.
- [ ] Separate overpasses and underpasses from bare terrain. US 1 over William passed the sample checks. Resolve rail intersections with `VGIN:2316729` and `VGIN:2316747` near Caroline from evidence before cutting either mass. Record distant I-95 and other unresolved scenery crossings for later review.
- [ ] Review road widths, intersection proportions, bridge approaches and barriers at eye level. Add coarse piers and visible parapets where supported and important to recognition.
- [ ] Inspect provisional heights, missing or merged structures, and floating or buried foundations. Prioritize prominent outliers. The current playable area uses 946 fallback heights and flags 485 mixed LiDAR readings for review.
- [x] Rebuild into an isolated folder, rerun regression and partial-build checks and inspect fresh views. The B4 repeat fixed the low and duplicate barriers, closed the bridge edge gap and retained five previously lost small masses. Keep previous trials for comparison.
- [ ] Resolve remaining route and terrain findings for the first area before handing it to production. Keep wider scenery estimates separate from local route issues.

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
- [ ] Before scaling, verify a saved revision and recovery from interrupted publication in an isolated copy. Recheck ownership across adjacent batches and plan deliberate changes to object membership.
- [x] Review the pilot with the owner before expanding. The owner accepted the revised William pilot on 15 December 2026. The William Street grade check and interrupted publication test remain open.

### Wider world

- [ ] Apply the screen before seeding each new area. Inspect prominent rows for sustained roof steps, setbacks and distinct façades, including neighbors at equal height. Record evidence, date and estimates separately. Retain uncertain shapes under their footprint ID.
- [ ] Inventory live actors, dependencies, visibility, collision and sky bindings via Unreal MCP. Reconcile the offline ownership plan. Refresh the protected inventory after 4A/4B changes.
- [ ] Resolve decisions affecting the area first. Record the generator revision, input hashes, stable IDs and geographic ownership. Refuse a second seed into an existing assembly. Test that refusal on an edited copy. Route later geographic corrections through a separate comparison and an intentional Blender edit.
- [ ] Seed new Blender assemblies once from reviewed B2 data, starting with the pilot surroundings. Store editable originals and shared dependencies in LFS where applicable. Keep temporary transfers local.
- [ ] Create a separate level and generated content namespace. Keep the accepted Main map, source assets and startup settings unchanged.
- [ ] Scale the Blender export and Unreal import proven in C0. Preserve identity through batching, update changed assemblies and affected dependencies only, and retire obsolete exports without touching authored assets.
- [ ] Integrate the block, square, foliage, fixed road extensions and generated neighbors. Avoid duplicate ground, buildings, lighting and collision. Confirm joins and ownership in the level.
- [ ] Check both alley mouths, the four corners and William Street in both directions. Include roads crossing tile boundaries. Then load the entire coarse world and take the first performance baseline below.
- [ ] Bind one dynamic sky, sun, daylight and weather system to the new map. Verify player start, controls, orientation, horizon and lighting across the world.
- [ ] Implement ground, building, road, riverbed, bridge and parapet collision. Verify wading, underwater camera and visibility, navigation and island access. Water itself must not block walking.
- [ ] Test all 36 baseline exits, revised crossings, under-deck areas, perimeter gaps and return routes. Check for escapes and stuck points before and after streaming transitions.
- [ ] Reimport twice, compare actors and protected packages, exercise one replacement and demonstrate recovery to Main.
- [ ] Complete an independent technical, fidelity and artistic review of the integrated world.

## After integration

### 4A and 4B · Finish the pilot surroundings

- [ ] Test the [Phase 3M street recipe](tools/phase3m/README.md) on one neighboring block with its own ground and layout controls. Reuse curb, sidewalk, gutter and crossing treatments before expanding them.
- [ ] Complete the pilot streetscape with reusable street furniture and planting where supported by references. Check clear paths and sightlines. The broad 20 m LiDAR canopy cells represent cover only. Place individual trees from better evidence.
- [ ] Establish nearby context with recognizable massing, roof profiles and frontage rhythm. Replace temporary forms by stable ID. Refresh protection records, repeat the approach walk and recheck MS01–MS06 before broadening detail work.

### Landmarks and recognition

- [ ] Select landmarks and key sightlines using the boundary, street references and skyline. Include important district features, public spaces and vegetation.
- [ ] Add lightweight distinctive silhouettes and correct prominent rooflines. Review road approaches, park boundaries, river views and district transitions.
- [ ] Compare MS01–MS06 and entrances with the accepted block. Test unguided recognition separately from guided traversal.

### Performance and streaming

- [ ] Measure a full-world baseline before choosing streaming architecture. Record load time, RAM, VRAM, CPU/GPU frame times, draw calls, sections, actor counts, hitches and incremental build cost.
- [ ] Compare World Partition, HLODs and simpler tile streaming against measurements. Implement the chosen loading distances and detail policies. Retest transitions and collision.
- [ ] Run repeatable camera flights on the GTX PC after shader warm-up. Match Main's route and settings, then cover downtown, residential streets, bridges, elevated views and rapid travel. Compare day, night and weather. Keep walking tests separate.

### Acceptance and preservation

- [ ] Resolve Overture/OSM trail and height reuse, attribution and export restrictions. Keep city GIS layers excluded pending permission. Confirm no local references are packaged.
- [ ] Audit the clean-checkout and LFS footprint. Verify rebuild or load from a clean checkout. Retain useful tests and remove obsolete intermediates only after validation.
- [ ] Review the complete world independently from all three perspectives. Resolve significant defects and present the explorable world and remaining estimates for owner acceptance.
- [ ] Obtain explicit approval before changing the startup map. Commit, tag and push the milestone only when authorized.
