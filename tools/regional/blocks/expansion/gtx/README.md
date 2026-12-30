# Outward blocks on the GTX 1650 SUPER · 29 December 2026

**The integrated city misses 60 FPS at native 1080p TSR.** On the same 39 runs the three-block city already missed the 16.67 ms budget on 33% of frames. With the outward buildings, furniture and planting, that rose to 86%. Lee Avenue was the only one of four short walks to average over 60 FPS. Five of nine additional street views stayed within budget on every measured frame.

## Matched results

Before → after. Late means longer than 1/60 s. The last column counts frames longer than 1/30 s. Each build contributes the listed frame count. The first row includes the next four subsets. The outward holds are a separate test.

| Sample | Frames | FPS | p95 ms | Worst ms | Late | >25 ms | >33⅓ ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Core | 14,116 | 63.11 → 49.13 | 20.05 → 27.58 | 32.41 → 36.99 | 4,606 → 12,186 | 65 → 1,951 | 0 → 74 |
| Walks | 1,920 | 66.22 → 56.10 | 18.03 → 20.17 | 24.42 → 27.91 | 333 → 1,401 | 0 → 22 | 0 → 0 |
| MS01–06 | 960 | 69.74 → 58.10 | 16.07 → 19.41 | 20.79 → 25.97 | 20 → 535 | 0 → 2 | 0 → 0 |
| Legacy | 4,160 | 63.55 → 49.14 | 20.35 → 28.03 | 27.88 → 35.88 | 1,399 → 3,595 | 15 → 572 | 0 → 12 |
| 4.8 km flight | 3,256 | 60.79 → 44.99 | 19.59 → 28.05 | 32.41 → 36.99 | 1,329 → 3,213 | 12 → 591 | 0 → 20 |
| Outward | 2,160 | 78.98 → 66.32 | 17.51 → 18.03 | 22.09 → 25.29 | 227 → 494 | 0 → 1 | 0 → 0 |

Median core frame time went from 15.62 to 18.97 ms and p99 from 23.43 to 32.02 ms. The peak sampled process working set including core warm-up grew from 2,099 to 3,625 MiB and local GPU use from 1,719 to 1,977 MiB. The lowest positive GPU budget was 3,340.5 MiB both times. All scored core frames had valid memory pairs. Each build lacked 78 pairs during warm-up.

## What changed on screen

Counters below are medians over the same scored frames per route. Adds count completed level additions across all passes. RHI reports primitives drawn, which can include repeated passes. The CSV has no separate triangle count.

| Route | Adds | GPU ms | Game ms | Render ms | Draw calls | Primitives (M) |
|---|---:|---:|---:|---:|---:|---:|
| IPorch | 0 → 0 | 12.89 → 17.65 | 1.61 → 1.89 | 3.79 → 5.88 | 1,111.5 → 1,880 | 3.85 → 6.23 |
| TerraceWalk | 0 → 0 | 16.53 → 18.78 | 2.04 → 2.09 | 5.49 → 6.25 | 1,932 → 3,060.5 | 5.44 → 9.43 |
| Fast | 550 → 550 | 16.24 → 22.25 | 2.69 → 3.78 | 6.19 → 9.33 | 1,457 → 3,873.5 | 5.14 → 15.43 |
| Lafayette | 117 → 117 | 18.74 → 25.96 | 2.67 → 3.57 | 7.96 → 13.16 | 2,988 → 5,440.5 | 6.83 → 18.09 |
| Low (riverbank) | 12 → 12 | 16.13 → 16.18 | 1.94 → 2.05 | 4.24 → 4.60 | 198 → 201 | 1.15 → 1.15 |

The slowdown persists in stationary views without level additions. Across the core, additions fell from 865 to 859, all six fewer on the 900 m crossing. Removal counts were unavailable. Median GPU time tracked elapsed time closely. Median TSR time moved from 6.47 to 6.48 ms. Counters overlap and cannot isolate individual assets.

An independent Unreal LOD0 inventory of 98 replaced building roots found 98 → 198 visible parts, 3,935,113 → 16,299,871 source triangles and 1,446 → 4,539 material sections. Of the new total, 1,868 sections repeat a material on another part of the same owner. All root owners cast shadows and have no maximum draw distance. These asset counts exclude streets, retained components and hidden collision.

1. Profile distant detail and repeated material sections on Lafayette. Base pass grew from 4.36 to 8.27 ms and prepass from 2.61 to 5.08 ms. Compare a distance LOD against the same flight and a close sidewalk view.
2. Check which distant parts cast shadows at IPorch. Shadow depth grew from 1.24 to 3.22 ms. Recheck the silhouette and nearby shade before accepting any change.

## Route exceptions

The [core route descriptions](../../hanover/gtx/README.md) identify the streets and speeds. Skyline entered World Partition Slow on the jump from MS06 and remained there through scoring in both builds. Its result includes that transition. The long flight scores the second lap in each launch.

| Core route | FPS | p95 ms | Late | Frames |
|---|---:|---:|---:|---:|
| WilliamWalk | 64.46 → 53.01 | 16.82 → 21.05 | 34 → 478 | 480 |
| GablesWalk | 62.29 → 56.42 | 21.17 → 18.64 | 86 → 441 | 480 |
| TerraceWalk | 60.98 → 52.14 | 17.54 → 22.72 | 213 → 475 | 480 |
| LeeWalk | 80.38 → 64.37 | 13.15 → 16.30 | 0 → 7 | 480 |
| MS01–06 | 69.74 → 58.10 | 16.07 → 19.41 | 20 → 535 | 960 |
| Skyline | 58.22 → 36.92 | 18.07 → 34.13 | 141 → 160 | 160 |
| North | 64.96 → 54.40 | 17.55 → 20.75 | 39 → 455 | 480 |
| West | 68.12 → 48.42 | 16.12 → 22.72 | 11 → 480 | 480 |
| South | 57.01 → 51.45 | 20.76 → 24.26 | 347 → 476 | 480 |
| William | 66.56 → 57.23 | 15.97 → 18.91 | 1 → 394 | 480 |
| Lee | 79.47 → 59.77 | 13.88 → 18.59 | 0 → 258 | 480 |
| City | 58.65 → 45.07 | 21.90 → 28.89 | 333 → 561 | 600 |
| Lafayette | 51.57 → 37.96 | 24.10 → 32.86 | 653 → 658 | 660 |
| Fast | 60.79 → 44.99 | 19.59 → 28.05 | 1,329 → 3,213 | 3,256 |
| Town | 59.60 → 55.61 | 19.80 → 20.74 | 290 → 755 | 800 |
| Edge | 82.24 → 56.64 | 12.78 → 20.52 | 0 → 681 | 760 |
| Join | 74.85 → 47.42 | 14.00 → 26.77 | 5 → 675 | 680 |
| Cross | 58.59 → 44.20 | 20.14 → 28.88 | 401 → 720 | 720 |
| Glide | 52.55 → 38.95 | 22.67 → 31.53 | 656 → 720 | 720 |
| Low | 62.18 → 62.02 | 16.75 → 16.79 | 47 → 44 | 480 |

Of the six square views, MS01 fell from 65.94 to 52.43 FPS and missed 159 of 160 frames. MS05 stayed within budget on every frame. Late counts in MS01–06 order were 0, 0, 5, 5, 0, 10 before and 159, 147, 15, 118, 0, 96 after.

The [outward tours](holds.py) replay nine source poses in opposite orders. Each jump had 180 ticks to settle before scoring 120 frames. Streaming returned to Good within one tick of each jump and no levels finished adding during scoring. EWShop varied from 63.08 to 56.24 FPS across the new passes. IPorch missed every frame on both. These tests cover short stationary visits.

| Outward view | FPS | p95 ms | Late | Frames |
|---|---:|---:|---:|---:|
| JQGrove | 78.27 → 73.81 | 13.24 → 14.26 | 0 → 0 | 240 |
| FNWillis | 91.50 → 79.26 | 11.49 → 13.29 | 0 → 0 | 240 |
| IGBend | 88.39 → 71.99 | 11.99 → 14.90 | 0 → 0 | 240 |
| HVChatham | 57.62 → 58.49 | 17.80 → 20.22 | 226 → 122 | 240 |
| HVCarter | 71.82 → 62.18 | 14.52 → 17.99 | 1 → 59 | 240 |
| HSTerrace | 84.38 → 71.43 | 12.62 → 15.23 | 0 → 0 | 240 |
| DPVisitor | 87.04 → 71.77 | 12.09 → 14.55 | 0 → 0 | 240 |
| EWShop | 87.69 → 59.47 | 11.99 → 21.01 | 0 → 73 | 240 |
| IPorch | 77.46 → 56.42 | 13.57 → 18.55 | 0 → 240 | 240 |

## Scope and reproduction

The two-map Windows Development package grew from 1,724 to 2,553 MiB (41 files each). Both tests launched `/Game/World/Regional/L_RegionalStream` explicitly. The local city receipt passed source and file verification, and the GTX checked the manifest and each file before every batch.

| SHA-256 | Before | After |
|---|---|---|
| City inputs | `41ee0d4604bddbbc0e83030a8f184da5a4fd31bebd24cac037d907507ba355eb` | `a7d22b59e204d04817a92f2f5d3b4880d3a7fe79f954a472d55944aac567d080` |
| Package | `cc88894657ef1032252b3212cffe0b78072130e6f12f3fd25a45489efb0d5824` | `d18bc270c7d241f051863324204a2d3101cca0da37a372f76f9d3bd3ccb9bc30` |

Repeat the [Hanover procedure](../../hanover/gtx/README.md#repeat-the-measurement) on each verified cook. After generating the nine core schedules, run `python -B tools/regional/blocks/expansion/gtx/holds.py prepare`. Transfer the two extra JSON schedules too. After the core batches, run `outa` then `outb` with the same [bench.ps1](../../hanover/gtx/bench.ps1) and manifest. Retrieve all captures, run the core scorer and repeat the holds command with `score`. Preserve the first results separately for comparison before regenerating the schedules. This run matched all eleven schedule files byte for byte.

GTX 1650 SUPER 4 GiB, i7-10700F, driver 617.24, UE 5.9.0-61469031, D3D11 offscreen at 1920 × 1080, TSR and history 100%, Epic, two 1024 shadow cascades. VSync, cap and dynamic resolution off. Simulation ran at 30 fixed ticks/s. FPS divides scored frames by summed uncapped elapsed time. Scorers checked settings, capture IDs, poses and orientations. The camera bypasses collision. Reversing the order of routes reduces order bias within each build. Separate sessions and changes across multiple asset classes limit causal attribution.
