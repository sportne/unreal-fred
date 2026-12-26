# R8c · GTX resource and frame-time audit

The [R8b trial](R8b.md) is the test subject. R8a was the reference at the time of this trial. No settings, gameplay or artwork changes are included in this audit.

**Prioritize trunk collision streaming for pauses and terrain batching for GPU headroom.** The GTX completed 35 timing captures, two CPU traces, two memory runs and one street-view check. All five matched collision tests used the same camera instructions and visual settings. Neither problem warrants lowering TSR or reducing the tree population.

## Test conditions

Packaged UE 5.9 Development on the GTX 1650 SUPER, D3D11, 1920 × 1080 at 100%, TSR method 4 with 100% history, two shadow cascades capped at 1024. The frame budget at 60 FPS is 16.67 ms. Each stress flight uses 318 frames across three laps after warm-up. The cameras advance at 30 fixed simulation steps per second, uncapped in real time. Downtown moves 369 m and woodland 600 m per simulated second. Both deliberately exercise streaming and rapid changes of view. Treat the ground tests separately.

### Street-level checks

Three launches on a 20.1 m storefront path near Market Square averaged 80.11, 79.62 and 79.28 FPS. All 1,200 measured frames met budget. This path stayed in loaded cells. A second 19 m sidewalk path crossed a streaming boundary at 1.5 m/s. It averaged 82.94 FPS but missed budget twice, reaching 22.45 ms. Both paths use scripted cameras at eye height over the verified street grades. They exclude player movement and input costs. The low riverbank repeat averaged 66.34 FPS with seven misses in 240 frames.

In the matched controls for these paths, the elevated slow crossing and the two fast flights, process RAM peaked at 1,966 MiB and local GPU memory reached 1,234 MiB against a reported 3,340.5 MiB budget. Texture streaming reported 100% of requested data loaded with no pending requests during scoring. These observations apply to today's building mix and short runs.

## Rendering cost beyond trees

Median GPU milliseconds from independent launches with one group hidden. The first and last controls bracket the series. Lower is faster.

| Hidden group | Downtown | Woodland |
|---|---:|---:|
| None, first control | 14.54 | 14.54 |
| 27 regional roads including sidewalks | 14.40 | 14.25 |
| 49 terrain meshes | 12.89 | 13.29 |
| 206 Market Square and context actors | 14.21 | 14.69 |
| Streamed buildings, partial | 14.26 | 14.31 |
| Distant building proxies | 14.72 | 14.57 |
| 14 retained building groups | 14.46 | 14.78 |
| Sky dome only | 14.71 | 14.66 |
| None, last control | 14.79 | 14.80 |

Terrain had the largest effect. Relative to the first control, median primitives submitted across passes fell from 7.70 to 3.18 million downtown and 3.64 to 1.18 million in woodland. Hiding the retained groups reduced downtown draw calls from about 1,978 to 1,118 with little change in GPU time. The sky test leaves lighting active. TSR itself took about 6.3–6.6 ms, the largest individual GPU pass in the controls.

A separate downtown control measured 14.54 ms. Hiding just C314 and C320 brought it to 13.81 ms. These two terrain meshes span about 2 km each and account for 1,059,788 of the region's 2,207,567 terrain triangles. In a geometry trial, start here. Check redundant vertex splits on the world-projected ground material and test smaller sections for culling. Preserve existing grades, normals, material boundaries, UV-dependent paving and collision.

The storefront walk confirmed the terrain result. Median GPU time fell from 12.46–12.60 ms to 10.86 ms with terrain hidden. Hiding all 41 loaded regional detail actors on the same walk measured 12.43 ms and reduced median draw calls from 2,125 to 1,814. The authored block remained visible for that test.

The controls vary by about 0.25 ms. Small differences are inconclusive. Visibility changes occlusion, shading and shadows together. These numbers cannot be added or treated as recoverable savings. Hiding leaves resources loaded. Start and end checks confirmed the persistent groups. Buildings arriving after the hide could still draw. At the end, 41 of 44 enumerated detail actors downtown and 27 of 78 in woodland were hidden. Proxy counts were 178 of 178 and 170 of 178. Enumeration can include actors awaiting collection.

## What stayed loaded

Separate memory and object probes visited downtown, woodland and downtown again, then repeated in reverse. Unreal's full memory report performs garbage collection. Compare equivalent points in the collection cycle. The figures below are per-class Unreal resource estimates in MiB, separate from process and video memory counters.

| Group present at both locations | Mesh resources | BodySetup resources |
|---|---:|---:|
| Terrain | 180.61 | 130.29 |
| Roads and sidewalks | 33.89 | 22.26 |
| Market Square and surroundings | 26.58 | 16.87 |
| Retained buildings | 7.64 | 5.04 |
| Riverbed and water | 10.43 | 7.32 |
| Rail and bridges | 4.88 | 2.94 |

These columns describe different resource types. Stored physics data does not establish active collision. For example, the distant building components have collision disabled. Before collection all 323 proxy meshes were listed, with 51.77 MiB in meshes and 22.02 MiB in BodySetup data.

Detailed building meshes accumulated from 41 to 68 before collection. After collection the same trip showed 41 → 27 → 41 with distinct downtown and woodland sets. Kit collision meshes followed 27 → 10 → 27. Distant proxy meshes were 323 → 310 → 323. This is evidence of working detail streaming and deferred reclamation. It cannot establish long-session behavior.

The 38 non-streaming ground textures used 96.17 MiB across the probes. The source check found no matching file hashes among 111 project texture inputs. This excludes byte-identical copies only. Preserve ground resolution while investigating geometry.

### GPU allocations

Three complete tracked-resource dumps after collection totaled 1,022 → 1,094 → 1,026 MiB on the reverse trip. These GPU allocations overlap with the asset inventory. They cover a subset of total video memory use.

| Selected allocations in MiB | Woodland | Downtown | Woodland return |
|---|---:|---:|---:|
| TSR resources | 211.60 | 211.60 | 211.60 |
| Terrain buffers | 177.84 | 177.84 | 177.84 |
| Ground textures | 96.17 | 96.17 | 96.17 |
| Road buffers | 33.84 | 33.84 | 33.84 |
| Near building buffers | 50.13 | 99.80 | 50.13 |
| Distant building buffers | 31.94 | 32.36 | 31.94 |
| Kit collision mesh buffers | 5.95 | 21.56 | 5.95 |
| Market Square textures | 46.08 | 46.08 | 46.08 |

The kit collision meshes are hidden, yet they have GPU buffers. Check whether render data can be omitted on a test batch while retaining collision. The first object probe counted 527 material instances, including 304 in MarketStreets. Instance count by itself does not indicate shader cost.

## Streaming and collision

Separate Unreal Insights traces include named CPU scopes. Timing these launches as normal gameplay would include profiling overhead. In UE 5.9 the elapsed frame time belongs with the preceding tick's exclusive CPU scopes. Matching to the traced game frames verified the alignment.

Creating and clearing instanced bodies accounted for about 91% of game-thread level update time on each traced flight. Some ticks also waited for the Chaos physics solver. For example, two repeated downtown stalls added groups of 1,506 and 2,026 trunks. Their nearest trunks were roughly 1 km away. A woodland tick created 2,638 bodies including one group of 2,233. A return stall spent about 26 ms in the end-of-physics phase without creating bodies on that tick.

The same pattern does not explain every miss. In the original R8b CSV measurements, 46 of the 95 late frames spent at least 5 ms in either body creation or waiting for physics, measured separately. Those frames accounted for about 81% of total time over budget. The other 49 include all 12 riverbank misses. This threshold describes overlap and is not a causal estimate.

The reverse memory probes confirmed 31,033 trunk instances across 168 loaded groups downtown and 29,447 across 109 in woodland. Matching the actor IDs to placement coordinates found 11,677 downtown instances in groups entirely more than 2 km from the camera. All 106 of those groups were made from the outer 12 m of 600 m placement cells. The nearest member of one group was 7.6 km away. There were 49 trunk groups directly in the persistent level. These counts describe loaded component instances. They do not count live physics bodies or trees drawn.

### Paired collision test

An independent diagnostic copy changed only the hidden trunk collision profile from BlockAll to NoCollision. Verification found the expected 671 changed owner packages among 4,982 source files. All 337,813 placements and visual mesh pairs remained. This test lets players pass through generated trees and was discarded after measurement.

| Route | Frames | FPS, normal → disabled | Frames over 16.67 ms | Worst frame, ms |
|---|---:|---:|---:|---:|
| Woodland flight | 318 | 67.43 → 69.27 | 46 → 11 | 36.83 → 23.24 |
| Downtown flight | 318 | 66.86 → 68.05 | 40 → 25 | 36.31 → 21.01 |
| Sidewalk crossing | 380 | 82.94 → 82.61 | 2 → 0 | 22.45 → 16.21 |
| Elevated slow crossing | 401 | 74.94 → 75.26 | 3 → 1 | 24.79 → 16.81 |
| Storefront walk | 400 | 79.28 → 79.64 | 0 → 0 | 15.47 → 16.39 |

Across the two fast flights, time beyond the frame budget fell from 362.0 to 53.6 ms, an 85% reduction. Each pair recorded 48 woodland and 12 downtown level additions. The two slow crossings each added two levels and showed matching streaming requests between builds. The completion frames shifted, as expected with asynchronous loading. The sidewalk stalls occurred near activation and during a later physics wait on unload. The storefront walk showed no streaming transition in the logs.

This isolates a large source of pauses. It does not demonstrate a sustained 60 FPS or predict what a shorter collision range will recover. Thirty-six fast-flight frames still missed budget. Check those GPU and render waits and the riverbank path separately. A single run per condition cannot establish a stable worst case.

## Recommended sequence

1. Test independent, smaller collision groups around the player. Inspect the 49 persistent groups and split the long edge groups. Prefetch along the direction of travel. Keep placements, rendering and nearby collision intact. Verify contact at cell edges, reversals, fast travel and spawn before accepting the change.
2. Test the two central terrain meshes with identical visible surfaces and tighter culling. Repeat the same walks, flights and riverbank path. Check joins, ground contacts and views from Market Square.
3. Recheck residual late frames with TSR enabled. Revisit texture streaming or the hidden kit buffers if memory pressure grows as buildings mature. Keep sky, roads, distant buildings and the authored block unchanged for now.
