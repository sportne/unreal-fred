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

Across 98 building roots the visible parts grew from 98 to 198, source triangles from 3.94 to 16.30 million and material sections from 1,446 to 4,539. All roots cast shadows with no maximum draw distance. These counts exclude streets, retained components and hidden collision.

Lafayette median GPU time rose from 18.74 to 25.96 ms while level additions stayed at 117. Prepass and base times roughly doubled. IPorch shadow depth rose from 1.24 to 3.22 ms without additions. The riverbank stayed near 16.2 ms. Core level additions fell from 865 to 859. These results motivated [building distance levels](../../../r15/README.md) and [renderer trials](../../../r15/profile.md). Multiple asset classes changed in separate sessions, so the comparison cannot isolate a single cause.

The [core routes](../../hanover/gtx/README.md) include the jump from MS06 to Skyline, which stayed in World Partition Slow through scoring. MS01 missed 159 of 160 frames after expansion. MS05 met budget throughout.

The [outward tours](holds.py) replay nine source poses in opposite orders. Each jump had 180 ticks to settle before scoring 120 frames. Streaming returned to Good within one tick of each jump and no levels finished adding during scoring. EWShop varied from 63.08 to 56.24 FPS across the new passes. IPorch missed every frame on both. These tests cover short stationary visits.

## Scope and reproduction

The two-map Windows Development package grew from 1,724 to 2,553 MiB (41 files each). Both tests launched `/Game/World/Regional/L_RegionalStream` explicitly. The local city receipt passed source and file verification, and the GTX checked the manifest and each file before every batch.

| SHA-256 | Before | After |
|---|---|---|
| City inputs | `41ee0d4604bddbbc0e83030a8f184da5a4fd31bebd24cac037d907507ba355eb` | `a7d22b59e204d04817a92f2f5d3b4880d3a7fe79f954a472d55944aac567d080` |
| Package | `cc88894657ef1032252b3212cffe0b78072130e6f12f3fd25a45489efb0d5824` | `d18bc270c7d241f051863324204a2d3101cca0da37a372f76f9d3bd3ccb9bc30` |

Repeat the [Hanover procedure](../../hanover/gtx/README.md#repeat-the-measurement) on each verified cook. After generating the nine core schedules, run `python -B tools/regional/blocks/expansion/gtx/holds.py prepare`. Transfer the two extra JSON schedules too. After the core batches, run `outa` then `outb` with the same [bench.ps1](../../hanover/gtx/bench.ps1) and manifest. Retrieve all captures, run the core scorer and repeat the holds command with `score`. Preserve the first results separately for comparison before regenerating the schedules. This run matched all eleven schedule files byte for byte.

Use the [same hardware and native 1080p settings](../../hanover/gtx/README.md#method) for both builds. Keep the nine outward views separate from the core.
