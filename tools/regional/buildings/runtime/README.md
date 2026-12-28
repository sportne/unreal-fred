# Milestone 7 · Wolfe Street rendering cost

28 December 2026 UTC · [Production roadmap](../../../../REGIONAL_BACKLOG.md) · [Milestone 6](../wolfe/README.md)

**Keep the four Light houses separate and share the paint material.** Pairing provided no useful gain along the row, made per-address picking ambiguous and drew more primitives in the overhead test. The additional distant level reduced submitted geometry but did not improve measured frame times and lost slate variation. The recommendation applies to the next pilot. The regional and startup maps remain unchanged.

## Packaged GTX results

Each cell gives **FPS / p95 frame time in ms / draw calls**. Median run statistics, six flights per route for Light and three for the others. Counted 19,800 frames in 90 flights, the middle 220 of each 240 poses. The interrupted stills were discarded. All flight settings and camera sequences matched.

| Version | Dense row | Overhead | 317 and 319 | 320 and 324 | Approach |
|---|---:|---:|---:|---:|---:|
| R8i · Original | — | — | 81.4 / 13.52 / 735 | 81.4 / 13.05 / 500 | 53.2 / 21.52 / 2,971 |
| Light | 83.8 / 13.36 / 1,500 | 56.7 / 20.53 / 6,210 | 81.0 / 13.55 / 858 | 80.9 / 13.15 / 578 | 50.7 / 25.44 / 3,037 |
| Shared paint | 90.7 / 11.77 / 612 | 56.1 / 22.59 / 3,844 | 80.8 / 13.86 / 807 | 80.7 / 13.21 / 535 | 52.8 / 24.21 / 2,992 |
| Paired | 90.7 / 11.75 / 625 | 52.7 / 24.03 / 3,721 | 80.9 / 13.68 / 799 | 80.9 / 13.13 / 535 | 52.5 / 25.31 / 2,989 |
| Distance model | 90.4 / 11.74 / 604 | 54.1 / 22.30 / 3,704 | 80.6 / 13.50 / 807 | 80.6 / 13.12 / 535 | 51.4 / 25.14 / 2,984 |
| Ground only | 94.9 / 11.26 / 243 | 53.5 / 23.31 / 2,880 | — | — | — |

- The GTX 1650 SUPER ran Windows Development packages in UE 5.9, D3D11, 1920 × 1080, Epic, 100% TSR and the R8i shadow settings. The camera advanced through 30 fixed poses per simulated second with uncapped rendering. We captured pictures separately. On the dense row, shared paint saved 0.90 ms, cut draw calls by 59% and kept all 660 measured frames under 16.67 ms. Wolfe itself changed little.
- **The 60 FPS target remains open.** Overhead, 570 of 660 shared-paint frames exceeded 16.67 ms. Even the identical surface with zero test houses missed on 596. It drew 5.14 million primitives compared with 5.58 million for the painted houses. Removing houses changes occlusion and shadows, so subtracting those two times would misstate building cost. The fast 90 m/s regional approach ends more than 1 km from Wolfe and missed 60 even on R8i. No scored frame exceeded 33.3 ms.
- Mean process working set for shared paint ranged from 1,373 to 1,675 MiB. Peak reported local GPU memory was 1,252 MiB. No consistent material memory gain. All four street houses left Unreal's component list at the far checkpoint and returned. Field objects still appeared after the immediate return but cleared in a separate check 70 simulated seconds later. Object presence alone does not establish visibility.
- All four versions passed 48 packaged round trips in total, six doors at 1.5 and 4.5 m/s per version, plus approach, neighbor and tree checks. These are exterior door tests. No visible change in MS01–MS06. R8i project and package hashes matched. The first and final Light installs matched across placements, materials and templates.

## Independent art review

Astra and Claude Opus 5.6 high each reviewed 16 shuffled pairs before reading earlier aerial observations. Both preferred the four replacements to the unmodified block and found no meaningful visual difference between Light and shared paint. The two peaked door covers at 319 were especially recognizable. At 324 the new lower openings clear the ground. Both judged the four fronts plausible for the intended resemblance. This was a check against written observations, not a new photo match.

Astra tied the other variants. Opus marginally favored separate houses for a handle in one view. The two uncompressed frames differ by at most six channel levels out of 255, so the handle observation is inconclusive. Opus also saw slate lose mottling and turn bluer in the distance version. Distant geometry uses flat lead paint in place of slate. Settled stills cannot rule out flicker in motion.

Remaining issues include the plain blue neighbor, dark door panels in shade, the pale red roof at 320 and inherited gable ends at 317, 320 and 324 where the evidence indicates hips. The trial did not change those designs. If distant geometry becomes necessary later, retain slate on exposed roofs and compare costs again.

## Method

Four address descriptions from [the transfer exercise](../transfer/README.md) feed the [Wolfe meshes](../wolfe/README.md). These fits preserve the five paths, six entrances and individual building IDs. Each profile restores only two scratch actor packages before installation. The four original owners leave batch 0196. The other 172 near owners retain 59,437 triangles, and the five earlier replacements keep their component fingerprint. Batch 0127 hosts a flat test surface about 3.9 km away. Neither the Market Square startup map nor the R8i reference is edited.

The field places 144 houses on six parallel streets. Every rendered house, or pair, has a separate mesh asset to prevent automatic instancing of repeated designs. That represents unique render resources, not 144 independent architectural designs. Some path ends sit above or below the artificial surface. Judge walking and thresholds on the real street.

| Version | Unreal components per four | Material sections | Triangles | Change |
|---|---:|---:|---:|---|
| Light | 4 | 42 | 5,576 | Milestone 6 exterior, ordinary material slots |
| Shared paint | 4 | 12 | 5,576 | Store linear red and green in UV1 and blue and roughness in UV2. Preserve UV0, textured siding, brick and slate. |
| Paired | 2 | 10 | 5,576 | Combine 319 with 317 and 320 with 324 at export. A hit identifies the pair. |
| Distance | 4 | 12 near, 9 far | 5,576 near, 2,576 far | Keep shared paint up close. At projected screen size 0.15, use simplified trim, openings and roof details. Keep LOD0 collision. |

The distance test checks Unreal's switch using the actual authored model. A [transfer note](../../../../practices/transfer.md#baking-a-modular-house-into-one-mesh) covers the engine's automatic reduction setting. The simpler model retains the doors and paths but substitutes solid colors for slate and some brick. Existing long-range regional proxies remain unchanged.

### Source and limits

Visual observations come from January and March 2026 City EagleView obliques, [four dated descriptions](../transfer/fits) and the earlier Wolfe comparison. The images were for reference only. VGIN Q4 2026 footprints and Q3 roads are CC0. USGS 3DEP dated 27 December 2022 is public domain. No imagery entered an asset. No new reference research or building descriptions were needed. Rendered fixtures, derived buffers and temporary captures are disposable. The generators and decision remain in source control.

## Test inputs

Run the existing [Wolfe preparation](../wolfe/README.md) through geometry and the retained-neighbor export. Use desktop Python for `distance.py`, `routes.py` and `stage_trial.py seed`. The latter makes one scratch world from the checked R8i inputs. Each profile uses the same project and local playtest location.

1. Set `WOLFE6_PROFILE` to `light`, `palette`, `pairs`, `lod` or `empty`. Run `ue_trial.py` in two fresh commandlets using `WOLFE6_MODE=install`, then `verify`. Run the Wolfe probe in mode `probe` for the four house profiles.
2. Cook in the local playtest location. Use `stage_trial.py snapshot <profile>` and the Wolfe packaged walk in both speed modes. Before a different profile, use `stage_trial.py restore <profile>` for the current one.
3. Run [bench.ps1](../wolfe/bench.ps1) with the matching manifest and camera plan from `Saved/regional-rollout/M7`. Use the original R8i package with `reference.json`, the field-only control with `empty.json`, and the closing Light control with `repeat.json`. Use `approach.json` for untimed stills and `settle.json` for the additional residency check.
4. With the captures in local `<label>_gtx` directories, run `results.py light palette pairs lod reference empty repeat` and `resident.py light palette pairs lod empty`. Audit the reference with `stage_trial.py audit`. The scripts compare poses, build metadata and frame intervals. Estimates of differences between runs do not establish statistical significance.

## Usage

Through 04:16 UTC, eight Astra workers and coordination used 1,009,108 tokens excluding cache hits, including 154,875 output tokens, and 83,559,988 cached input tokens. The rounded weekly meter moved from 8% to 10% used. Opus 5.6 high used 32,038 tokens excluding cache reads and 36,892 cached input tokens. This is trial development and benchmarking effort, not a cost per house.
