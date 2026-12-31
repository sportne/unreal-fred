# R15 and R16 measurements on the GTX 1650 SUPER

## R16.7 · Native 1080p TSR

This page covers the earlier native R16.7 build and its controls. For the final city, see the [GTX launcher profile](../profile.md) and [full-day results](RENDERER.md), including frame-time tails and the separate [real-time flight comparison](RENDERER.md#fast-at-real-time-speed). The [distance experiments](DISTANCE.md) used separate Development builds.

**The daytime core averaged 53.10 FPS**, up from 49.04 in the control and 51.22 in D3. MS01–06 averaged 60.20 FPS, though 349 of 960 frames ran late. The four walks averaged 59.28 FPS and the 90 m/s flight reached 50.11 FPS. A steady 60 remains out of reach.

R16.7 added 709 triangles across two road segments, the College white stop bar facing William and the Washington turn. It also removed 132 SiteSlab triangles from two original surface meshes over the natural Hanover bank. Across 39 matched launches versus R16.6, the median shifts of +0.106 FPS, −0.005 ms GPU time, −12 primitives and zero calls were smaller than typical within-build ranges of 0.80 FPS, 0.147 ms, 6,620 primitives and 5.25 calls. This test cannot isolate the cost of either edit.

### Daylight

The last seven columns describe R16.7. GPU time, RHI primitives and calls are medians. Outward includes IPorch and is separate from the core. D3 and the control allowed four streaming cells at once. R16 used eight. The [method](#method) describes the matched routes and scoring.

| Daytime | Control FPS | D3 FPS | R16.6 FPS | R16.7 FPS | p95 ms | Worst ms | Late / frames | GPU ms | Primitives (M) | Calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Core | 49.04 | 51.22 | 52.95 | 53.10 | 24.69 | 40.40 | 10,491 / 14,116 | 18.03 | 7.683 | 3,245 |
| Walks | 55.50 | 56.40 | 59.32 | 59.28 | 19.35 | 25.90 | 933 / 1,920 | 16.65 | 7.475 | 2,834 |
| WilliamWalk | 52.18 | 53.15 | 60.39 | 60.36 | 17.86 | 23.42 | 139 / 480 | 16.47 | 7.387 | 2,729 |
| GablesWalk | 56.18 | 56.07 | 59.70 | 59.37 | 17.90 | 24.05 | 279 / 480 | 16.70 | 7.494 | 2,873 |
| TerraceWalk | 52.02 | 53.72 | 55.42 | 54.56 | 20.98 | 25.90 | 466 / 480 | 17.72 | 8.435 | 3,369.5 |
| LeeWalk | 62.96 | 63.85 | 62.19 | 63.53 | 17.05 | 24.91 | 49 / 480 | 15.49 | 5.996 | 1,531 |
| MS01–06 | 55.92 | 58.32 | 59.50 | 60.20 | 19.13 | 24.65 | 349 / 960 | 16.42 | 8.237 | 3,972.5 |
| Skyline | 37.91 | 41.58 | 44.01 | 45.82 | 24.80 | 30.92 | 160 / 160 | 21.52 | 12.699 | 7,061 |
| Legacy | 49.63 | 50.69 | 52.03 | 52.36 | 25.29 | 31.95 | 3,101 / 4,160 | 18.42 | 7.080 | 2,847 |
| Fast | 45.19 | 49.45 | 50.17 | 50.11 | 25.56 | 40.40 | 3,036 / 3,256 | 19.52 | 9.203 | 3,922 |
| Lafayette | 37.95 | 42.21 | 44.47 | 44.42 | 28.29 | 35.91 | 656 / 660 | 21.79 | 9.731 | 5,335.5 |
| Outward | 66.80 | 67.06 | 66.82 | 66.89 | 17.99 | 24.37 | 441 / 2,160 | 14.17 | 4.079 | 1,226 |
| IPorch | 56.16 | 56.17 | 55.65 | 56.29 | 19.61 | 23.47 | 239 / 240 | 17.55 | 6.213 | 2,057 |

The core spent 33.21 s over the 16.67 ms budget. Of 632 frames longer than 25 ms, 11 exceeded 33⅓ ms, up from one in R16.6. Six were on City, three on the flights and two on Lafayette. The worst frame was 40.40 ms on the first flight. Core median TSR time was 6.49 ms.

World Partition recorded 857 additions, 275 per flight. Both initial jumps entered Critical before movement. The scored flights entered Slow at ticks 1840 and 2040 and recovered by 1848 and 2055. The first also went Slow for one tick at 2654. Neither scored flight reached Critical. Skyline stayed Slow throughout both holds. Peak core working set and local GPU use were 3,987 and 1,932 MiB during scoring or 4,024 and 1,933 MiB including warm-up. The minimum positive GPU budget was 3,340.5 MiB. All 78 missing memory pairs fell outside scoring.

- R16.7 inputs SHA-256 `463750424054a0d3c379f2e38fb5693443a6812d0c6266ff6cd2a9345e7e694d`
- R16.7 package SHA-256 `035f481074ccce2bc4e48681abbaf1fe4bea5c3a7d3fd8d94a7676b0a272d0e3`

### Matched day and night

The same 1,280 core frames averaged **58.60 FPS in daylight and 63.74 at night with lamp pools enabled**. This comparison uses the first daytime visits only and omits the long flight, Lafayette and other daytime-only routes. It pools the six square views, Skyline and three walks. Outward adds a separate 1,080 frames.

| Route | Day FPS | Night on FPS | Night off FPS | Night on GPU ms | Night off GPU ms |
|---|---:|---:|---:|---:|---:|
| Core | 58.60 | 63.74 | 62.31 | 15.93 | 15.82 |
| MS01–06 | 60.35 | 64.77 | 62.51 | 14.94 | 15.62 |
| Skyline | 45.74 | 47.79 | 46.21 | 20.07 | 19.66 |
| Walks | 59.30 | 65.47 | 64.66 | 16.09 | 15.91 |
| WilliamWalk | 60.51 | 61.79 | 61.55 | 16.13 | 16.27 |
| TerraceWalk | 55.16 | 59.43 | 57.20 | 16.96 | 17.16 |
| LeeWalk | 62.75 | 78.05 | 78.96 | 12.74 | 12.59 |
| Outward | 67.29 | 80.09 | 80.14 | 11.97 | 11.99 |
| IPorch | 55.03 | 73.13 | 73.57 | 13.50 | 13.46 |

The enabled run averaged 0.36 ms less elapsed time per frame than the disabled run, reversing the [earlier pairs](#night-repeatability). Median GPU time rose by 0.11 ms. The order and variability of these sessions prevent a firm estimate of the lamp cost. Enabled / disabled p95 was 19.76 / 19.77 ms, worst frame 27.70 / 27.29 ms and late frames 379 / 518.

All 19 lighting samples matched earlier runs, including eight active pools at each square view and IPorch when enabled. None were pending. Explicit zero shadow samples numbered 301 / 297. Peak scored working set and local GPU use across both tours reached 3,593 and 1,844 MiB.

## R16.6 · Road paint and 218 William

Since R16.5 the city gained 10,317 paint triangles covering another 3.631 km in 38 local sections on seven streets, with 23 tiles updated and four added. Removing overlaps at the 218 William threshold and upper windows cut 72 triangles. The paired medians across 39 launches changed by +0.006 FPS, +0.0015 ms GPU time, +1,903 primitives and +2 calls. These shifts are smaller than typical within-build repeat ranges of 1.06 FPS, 0.204 ms, 8,714 primitives and 5.5 calls. The test cannot separate the cost of either edit from this variability.

Daytime averaged 52.95 FPS, with 10,469 late frames, p95 of 24.73 ms and a median GPU time of 18.15 ms. Across 14,116 core frames the total time beyond the 16.67 ms frame budget was 33.81 s. Of 624 frames longer than 25 ms, one exceeded 33⅓ ms, a 34.76 ms frame on the second flight. Core median TSR time was 6.49 ms. World Partition recorded 857 level additions, 275 per flight. Both initial flight jumps entered Critical before movement. The scored flights entered Slow at ticks 1840 and 2040 and recovered by 1849 and 2054. Neither scored flight reached Critical. Both Skyline holds stayed Slow throughout scoring.

Peak core working set and local GPU use were 3,933 and 1,931 MiB during scoring or 4,034 and 2,285 MiB including warm-up. The minimum positive GPU budget was 3,340.5 MiB. All 78 missing memory pairs fell outside scoring.

- R16.6 inputs SHA-256 `3cdb3df323fdeb5596cfdb2bf482ccb901fa985eaf4fc14df9888b72efec89f3`
- R16.6 package SHA-256 `f6b070c95c0b9a4ecfe08adc409f5e3f16174bc70b2c3ce2bff53aecf0ea9470`

At night the 1,280-frame core averaged 63.44 / 64.96 FPS with pools enabled / disabled, an observed difference of 0.37 ms per frame. Median GPU time was 15.46 / 15.35 ms, p95 was 19.88 / 18.70 ms and 425 / 267 frames ran late. All 19 lighting checks matched the earlier pairs with no requests pending. Explicit zero shadow samples numbered 277 / 276. Peak scored working set and local GPU use reached 3,536 and 1,843 MiB.

## R16 comparisons

The early lighting candidate `95f0c9953edbf419` averaged 50.46 FPS in daylight. R16.1 superseded it as the street lighting reference. All five builds below ran with eight concurrent streaming cells and the default cascade scale of zero. The route columns show FPS. The last four columns describe the 14,116-frame daytime core, which excludes the outward tour and IPorch.

| Build | Core | Walks | MS01–06 | Fast | Lafayette | Outward | IPorch | p95 ms | Worst ms | Late | GPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R16.1 | 50.81 | 55.54 | 57.12 | 48.82 | 42.22 | 66.46 | 56.76 | 25.48 | 41.59 | 12,253 | 18.93 |
| R16.2 | 52.94 | 59.27 | 59.16 | 49.85 | 43.86 | 67.88 | 57.18 | 24.84 | 42.30 | 10,402 | 18.06 |
| R16.3 | 53.04 | 59.60 | 58.89 | 49.76 | 45.22 | 66.73 | 56.73 | 24.44 | 36.87 | 10,606 | 18.07 |
| R16.4 | 52.75 | 59.11 | 58.60 | 49.37 | 44.32 | 67.06 | 54.61 | 24.82 | 39.21 | 10,612 | 18.15 |
| R16.5 | 52.88 | 59.82 | 58.88 | 49.62 | 44.04 | 65.85 | 56.03 | 25.00 | 34.08 | 10,482 | 18.11 |

- R16.2 retained the original near models and changed distant LODs on two street trees and one curb lantern. It also revised the Sunken turn and northbound US 1 paint, adding three net triangles.
- R16.3 added 509 paint triangles with no new slots, covering three southbound US 1 links and three northbound refits near Hanson and Cambridge. Median changes from R16.2 across 39 launches were −0.04 FPS, −0.002 ms GPU and zero primitives.
- R16.4 assigned separate meshes to three persistent actors for Cambridge bridge clearance and outside rails. The paint splice changed in one existing 250 m cell. Median changes from R16.3 were −0.19 FPS and +0.045 ms GPU. IPorch averaged 52.62 and 56.75 FPS on separate visits.
- R16.5 removed 12 overlapping triangles at the first 218 William sill, retaining materials and collision settings. Median changes from R16.4 were +0.073 FPS and −0.022 ms GPU, small against typical within-build ranges of 1.01 FPS and 0.111 ms.

None of these five builds required the scored flight stall allowance. Both R16.2 and R16.3 reached Critical during an unscored warm-up lap. The last two builds reached Critical only on the initial flight jumps. Skyline remained Slow during both holds in each of R16.2 through R16.5. A slow streaming state can persist without a blocking stall.

### Prop comparison

Each pair reads from R16.1 to R16.2. GPU times, RHI primitives and draw calls are medians across scored frames. Primitives include repeated draws across passes. The FPS column divides total frames by total elapsed time.

| Sample | FPS | GPU ms | Primitives (M) | Calls |
|---|---:|---:|---:|---:|
| Core | 50.81 → 52.94 | 18.93 → 18.06 | 7.706 → 7.686 | 3,012.0 → 3,241.0 |
| Walks | 55.54 → 59.27 | 17.57 → 16.60 | 7.475 → 7.475 | 2,651.0 → 2,828.0 |
| WilliamWalk | 52.76 → 60.48 | 18.67 → 16.40 | 7.369 → 7.374 | 2,565.0 → 2,719.0 |
| GablesWalk | 57.20 → 59.58 | 17.48 → 16.69 | 7.494 → 7.494 | 2,687.0 → 2,870.0 |
| TerraceWalk | 51.06 → 53.66 | 18.69 → 17.89 | 8.432 → 8.445 | 3,107.0 → 3,361.5 |
| LeeWalk | 62.48 → 64.36 | 15.87 → 15.44 | 5.992 → 5.993 | 1,377.0 → 1,522.5 |
| MS01–06 | 57.12 → 59.16 | 17.05 → 16.45 | 8.285 → 8.235 | 3,799.5 → 3,969.5 |
| Skyline | 40.98 → 45.32 | 24.06 → 21.52 | 12.925 → 12.696 | 6,777.0 → 7,051.5 |
| Fast | 48.82 → 49.85 | 20.08 → 19.67 | 9.312 → 9.210 | 3,685.5 → 3,912.0 |
| Lafayette | 42.22 → 43.86 | 23.03 → 22.04 | 9.795 → 9.743 | 5,148.0 → 5,347.0 |
| Legacy | 50.07 → 52.35 | 19.06 → 18.25 | 7.126 → 7.077 | 2,630.0 → 2,839.0 |
| Outward | 66.46 → 67.88 | 14.07 → 14.14 | 4.079 → 4.114 | 1,104.0 → 1,228.0 |
| IPorch | 56.76 → 57.18 | 17.51 → 17.40 | 6.174 → 6.169 | 1,882.0 → 2,052.5 |

Across 14,116 core frames, the number over budget fell from 12,253 to 10,402. Total time beyond the 16.67 ms budget fell from 44.01 s to 34.10 s. Frames over 25 ms fell from 876 to 661 and frames over 33⅓ ms from 13 to 5. The worst frame rose slightly, from 41.59 to 42.30 ms on Lafayette.

Of 39 matched launches, 34 improved in FPS and 36 had lower median GPU time. The median paired FPS gain was 2.39 and the median GPU reduction was 0.81 ms. For each of the 19 repeated routes we took the range across launches within each build. Those 38 ranges had medians of 0.55 FPS and 0.18 ms. The timing shift exceeded typical repeat variation. Tests of each build ran together, so a session-wide effect could also produce a consistent shift.

Median core primitives fell only 0.26% while calls rose 7.6%. Across the walks the median changed by just 18 primitives. On William the base pass went from 4.19 to 2.15 ms even though median primitives rose by 5,022. On MS06 the opposite pattern occurred, with 72,062 fewer primitives and a 0.44 ms slower GPU median. Core TSR time was 6.48 and 6.49 ms. GPU clocks, temperature and power were unavailable. The comparison supports a measured gain for this session but cannot assign that gain to reduced prop geometry alone.

### Night repeatability

Each pair shows pools enabled then disabled on the same 1,280-frame core. The mean difference is enabled minus disabled elapsed time per frame. The last column counts explicit zero shadow-depth samples across the core and the separate 1,080 outward frames. The night reader still requires a counter in every scored frame.

| Build | FPS | GPU ms | p95 ms | Late | Mean difference ms | Zero samples |
|---|---:|---:|---:|---:|---:|---:|
| R16.1 | 61.04 / 62.92 | 15.61 / 15.16 | 23.99 / 21.31 | 438 / 406 | 0.49 | 281 / 281 |
| R16.2 | 64.45 / 65.11 | 15.32 / 15.45 | 20.16 / 19.06 | 311 / 294 | 0.16 | 275 / 282 |
| R16.3 | 62.66 / 63.95 | 15.80 / 14.97 | 20.02 / 20.90 | 400 / 332 | 0.32 | 271 / 275 |
| R16.4 | 61.29 / 64.36 | 16.02 / 15.08 | 21.08 / 20.27 | 516 / 372 | 0.78 | 282 / 276 |
| R16.5 | 63.66 / 64.64 | 15.10 / 15.42 | 20.66 / 19.93 | 331 / 375 | 0.24 | 279 / 278 |

The core took longer on average with pools enabled in every pair. Route differences sometimes changed sign. For example, William ran at 60.07 / 67.51 FPS in R16.4 and 66.42 / 63.32 in R16.5. Each enabled run came first, so session effects could contribute. All five builds reported eight active pools at each square view, none at Skyline, eight on William and Terrace, seven on Lee and 0, 4, 0, 0, 3, 0, 0, 1, 8 on the outward tour. All 19 samples in each disabled run returned zero. No requests were pending at these checks.

<details>
<summary>Intermediate build fingerprints</summary>

| Build | Prefix | Inputs SHA-256 | Package SHA-256 |
|---|---|---|---|
| R16.1 | final | `7a6d3312e7139e28f352bb1b196bab6b0bde840c3022f40480903e23b67f6752` | `9e296f1e73698bc62ae9e49a1b28fa6503247ed46bd7ed752bd263f6e02583bf` |
| R16.2 | props | `6b2c57b78979a4479994db081057535874c7c675d6fc3efc5893aa2ffd5c731e` | `07a449fc5bd559cdd3e968b44fe94bbcefdea1266f20760a9b999cc54780116a` |
| R16.3 | ship | `9637d789dbc001274dbf214e49251403337a25ab9f7fb9609010674fcebc313e` | `3d3dc0cb91fb97fdd089feb9d3eaa71543d7c103e10619a8cbb26674b926d980` |
| R16.4 | cross | `9d11f1af36684a8b07f86ba5bdb15b6f8f549cdeba81cd2ceb9bedc04fb5bbc9` | `7f9ef02e695e97a5d005288e69863fd57f3a7f69757665692b9438942f3db3a8` |
| R16.5 | sill | `d002842a86fc32e455fbc38ce1149f7e2a8eb9a8554506a6e723dd655a16dd7a` | `5ec453b346b2ace05f66b673d499a80c07e1ef2930a53e66f9bf73b425847376` |

</details>

## Fresh control · 29 December 2026

The installed [outward city](../../blocks/expansion/gtx/README.md) repeated at 49.04 FPS across the 39 core runs. All 660 Lafayette frames missed the 16.67 ms budget. That approach ran at 38.10, 37.69 and 38.06 FPS. Both jumps from MS06 to Skyline put World Partition into Slow through the scored hold and back to Good during cleanup.

| Sample | Frames | FPS | p95 ms | Late | >25 ms | >33⅓ ms |
|---|---:|---:|---:|---:|---:|---:|
| Core | 14,116 | 49.04 | 27.16 | 12,384 | 1,811 | 43 |
| Walks | 1,920 | 55.50 | 21.39 | 1,455 | 16 | 0 |
| MS01–06 | 960 | 55.92 | 21.94 | 680 | 6 | 0 |
| Legacy | 4,160 | 49.63 | 25.99 | 3,547 | 383 | 6 |
| 4.8 km flight | 3,256 | 45.19 | 28.23 | 3,217 | 588 | 9 |
| Outward | 2,160 | 66.80 | 17.98 | 429 | 0 | 0 |

The core includes the four subsets below it. Across the core there were 858 level additions and no removal counters. Peak sampled working set and local GPU memory including warm-up were 3,630 and 2,025 MiB against a minimum positive GPU budget of 3,340.5 MiB. All 78 missing memory pairs occurred during warm-up.

The source receipt and all 41 files (2,677,309,274 bytes) passed local verification. The GTX verified its copy before each batch.

- Inputs SHA-256 `a7d22b59e204d04817a92f2f5d3b4880d3a7fe79f954a472d55944aac567d080`
- Package SHA-256 `d18bc270c7d241f051863324204a2d3101cca0da37a372f76f9d3bd3ccb9bc30`

## Matched subset of the control

The first five routes below make up the short core, with 3,151 of 3,328 frames late at 45.50 FPS and p95 of 28.97 ms. IPorch belongs to the separate outward tours. GPU, render thread, draw calls, primitives and shadow depth are medians.

| Route | FPS | p95 ms | Late / frames | GPU ms | Render ms | Draw calls | Primitives (M) | Shadow ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fast | 45.39 | 28.36 | 1,607 / 1,628 | 22.11 | 8.97 | 3,870 | 15.42 | 1.38 |
| MS01–06 | 56.10 | 21.63 | 334 / 480 | 17.31 | 5.94 | 3,629 | 7.96 | 2.69 |
| Skyline | 38.17 | 31.99 | 80 / 80 | 25.88 | 9.45 | 6,687.5 | 17.26 | 2.62 |
| Lafayette | 37.95 | 32.12 | 660 / 660 | 25.84 | 12.73 | 5,427.5 | 18.08 | 0.84 |
| TerraceWalk | 52.02 | 22.56 | 470 / 480 | 18.82 | 6.51 | 3,062.5 | 9.43 | 2.25 |
| IPorch | 56.16 | 18.92 | 239 / 240 | 17.61 | 5.51 | 1,878.5 | 6.15 | 3.22 |

Lafayette recorded median base pass and prepass times of 8.27 and 5.08 ms, with 117 level additions. Both TerraceWalk and IPorch had zero additions. IPorch averaged 55.53 and 56.81 FPS on the individual visits.

## A and C · Distance LOD and the second shadow cascade

A raised the matched core from 45.50 to 49.31 FPS. On Lafayette, median RHI primitives fell from 18.08 to 10.99 million, draw calls from 5,427.5 to 5,136, base pass from 8.27 to 6.80 ms and prepass from 5.08 to 4.06 ms. All 660 frames still ran late. On the 90 m/s flight, primitives fell from 15.42 to 9.77 million and GPU time from 22.11 to 19.66 ms. Both controls and trials recorded 117 additions on Lafayette and 275 in flight.

For C the GTX reused A's installed package. Query results confirmed the cascade scale at 0 in A and 1 in C for all nine launches per condition. Values below run from A to C.

| Route | FPS | p95 ms | Late | Median shadow depth ms |
|---|---:|---:|---:|---:|
| Short core | 49.31 → 49.07 | 27.20 → 26.56 | 2,991 → 2,916 | 1.41 → 1.28 |
| Fast | 49.78 → 48.84 | 25.42 → 25.53 | 1,528 → 1,542 | 1.30 → 1.17 |
| MS01–06 | 59.71 → 59.16 | 18.17 → 20.35 | 262 → 170 | 2.63 → 2.55 |
| Skyline | 40.75 → 41.82 | 30.24 → 27.50 | 80 → 80 | 2.55 → 2.22 |
| Lafayette | 41.29 → 42.21 | 29.66 → 29.26 | 660 → 660 | 0.77 → 0.69 |
| TerraceWalk | 54.53 → 54.41 | 22.10 → 22.41 | 461 → 464 | 2.12 → 1.97 |
| IPorch | 56.77 → 57.96 | 18.27 → 19.48 | 238 → 194 | 3.23 → 2.71 |
| Outward | 67.87 → 67.92 | 17.75 → 18.51 | 466 → 409 | 1.48 → 1.44 |

Both IPorch visits showed lower median shadow depth cost, from 3.21 and 3.29 ms to 2.73 and 2.68 ms. GPU time across the two visits went from 17.54 to 16.98 ms and render thread time from 5.81 to 4.93 ms. C had a slower IPorch p95 and no clear overall throughput gain. Short core render thread time was 8.75 ms in A and 8.80 ms in C.

- A and C inputs SHA-256 `7219f06daa02e5b58086ad0958f8083a60a9ec33ac0c77e3274abbefb2f493eb`
- A and C package SHA-256 `f781dea3302766103d39ef1a2116b013aa9af2660e0b234596c26ef1ed0ba5df`

## B · Consolidating material sections

Keep the original component boundaries for the next trial. B grouped sections on the original geometry, independently of A. Median draw calls fell 5.7% across the short core, yet only eight more frames met budget. Median render thread time changed from 8.74 to 8.78 ms. Primitives drawn rose from 13.82 to 13.88 million. Values below compare the matched control with B.

| Sample | FPS | p95 ms | Late | Median draw calls |
|---|---:|---:|---:|---:|
| Short core | 45.50 → 45.70 | 28.97 → 28.62 | 3,151 → 3,143 | 3,834 → 3,615.5 |
| Fast | 45.39 → 45.41 | 28.36 → 28.14 | 1,607 → 1,605 | 3,870 → 3,490.5 |
| Lafayette | 37.95 → 38.21 | 32.12 → 31.83 | 660 → 660 | 5,427.5 → 5,074 |
| TerraceWalk | 52.02 → 53.10 | 22.56 → 20.67 | 470 → 467 | 3,062.5 → 2,889 |
| MS01–06 | 56.10 → 56.00 | 21.63 → 21.93 | 334 → 331 | 3,629 → 3,578 |
| IPorch | 56.16 → 55.43 | 18.92 → 19.86 | 239 → 235 | 1,878.5 → 1,727 |
| Outward | 66.80 → 66.22 | 17.98 → 18.69 | 429 → 476 | 1,114 → 1,098 |

Lafayette render thread time fell from 12.73 to 12.15 ms pooled, but only the first pass improved. The three B runs reached 39.34, 37.55 and 37.77 FPS. Median GPU time went from 25.84 to 25.92 ms. At MS06, shadow depth rose from 4.10 to 6.22 ms on one 80-frame sample. These runs cannot distinguish small timing changes from run variation.

- B inputs SHA-256 `d58837c92f03e845052305545e2ca78ba2e8c86c27e023add1baf68ab5998233`
- B package SHA-256 `bca68c6657d49dade511b97535137a36d6ffa48d8db1751ed683739724fd82e6`

## Diagnostic only · Reduced TSR quality

On the same A package the probe kept native 1080p, TSR input and history at 100%, Epic groups and CascadeScale at 0. After applying Epic it changed `r.TSR.Resurrection` and `r.TSR.ReprojectionField` from 1 to 0 and `r.TSR.RejectionAntiAliasingQuality` from 2 to 1. All nine logs confirmed the overrides. The probe addressed pass cost only. Image quality in motion was untested.

| Sample | A → probe median TSR ms | A → probe FPS |
|---|---:|---:|
| Short core | 6.43 → 5.94 | 49.31 → 50.03 |
| Fast | 6.43 → 5.95 | 49.78 → 50.01 |
| Lafayette | 6.50 → 5.98 | 41.29 → 42.92 |
| TerraceWalk | 6.42 → 5.94 | 54.53 → 56.12 |
| IPorch | 6.39 → 5.77 | 56.77 → 58.68 |
| MS01–06 | 6.32 → 5.75 | 59.71 → 58.98 |

The short core still had 2,814 late frames out of 3,328. The smaller TSR cost alone did not close the gap. Use `--probe-tsr` in place of `--cascade` to repeat this diagnostic on A.

## D · Two distance levels

The [two-level trial](../README.md) improved average throughput but showed a repeatable stall on the 90 m/s flight. The full control and D each used 39 core runs and two outward tours. Timing includes the stalls.

| Sample | Control → D FPS | p95 ms | Worst ms | Late | >33⅓ ms |
|---|---:|---:|---:|---:|---:|
| Core | 49.04 → 51.59 | 27.16 → 25.80 | 37.38 → 149.40 | 12,384 → 11,755 | 43 → 9 |
| Walks | 55.50 → 56.45 | 21.39 → 21.75 | 27.79 → 28.26 | 1,455 → 1,433 | 0 → 0 |
| MS01–06 | 55.92 → 59.35 | 21.94 → 18.23 | 27.33 → 26.77 | 680 → 485 | 0 → 0 |
| Legacy | 49.63 → 50.86 | 25.99 → 26.49 | 35.49 → 33.07 | 3,547 → 3,539 | 6 → 0 |
| Fast | 45.19 → 49.51 | 28.23 → 25.42 | 34.78 → 149.40 | 3,217 → 3,037 | 9 → 3 |
| Outward | 66.80 → 67.82 | 17.98 → 18.17 | 24.34 → 24.81 | 429 → 371 | 0 → 0 |

Each scored flight registered 275 additions in both builds. The control went Slow at tick 2040 and returned to Good within seven ticks. Both D flights went Slow there and reached Critical at tick 2055 near local (−960, +189) m. The engine flushed async loading with 6 queued and 24 async packages on the first run and 0 queued and 27 async on the second. Both returned to Good in the same tick. The next elapsed samples measured 149.40 and 119.88 ms. Faster average rendering did not prevent the load stall.

The first flight's CSV recorded three draws and ten primitives on rows 2055 and 2056, with explicit zeros for TSR, prepass, base pass and shadow depth on row 2056. The standard scorer rejects a zero in those passes. The [opt-in check](measure.py) retains the row and all measured values only on Fast when both draw signatures match, all four counters are present and zero, the frame exceeds 1/30 s and the log confirms the Critical flush at the matching frame. The second flight reported positive counters through the stall. All other checks apply as usual.

Only the first 900 m city crossing differed in completed additions, 42 versus 41, giving 857 additions for D across the core. Both Skyline holds still scored in Slow. D's peak working set and local GPU use including core warm-up were 3,974 and 2,110 MiB. The timing runs cannot establish visible popping or physical access.

- D inputs SHA-256 `6f64b7aa63caa417d02c013f4eb437cf6d92fbeffbca2dfff6bb9a4a7610c494`
- D package SHA-256 `a2db7e5d685b1693cdde0dec5128b180ea05b6ea9c306c191aab4f02c64b4181`

### Matched short runs

DC repeats D with the cascade scale at 1. The table gives FPS except for the last row, which includes only the worst Fast frame on the scored second lap of the first launch.

| Sample | Control | A | B | C | D | DC |
|---|---:|---:|---:|---:|---:|---:|
| Short core | 45.50 | 49.31 | 45.70 | 49.07 | 49.47 | 49.94 |
| Fast | 45.39 | 49.78 | 45.41 | 48.84 | 49.92 | 49.78 |
| MS01–06 | 56.10 | 59.71 | 56.00 | 59.16 | 58.62 | 59.39 |
| Lafayette | 37.95 | 41.29 | 38.21 | 42.21 | 41.32 | 43.04 |
| TerraceWalk | 52.02 | 54.53 | 53.10 | 54.41 | 55.75 | 55.75 |
| IPorch | 56.16 | 56.77 | 55.43 | 57.96 | 55.52 | 57.83 |
| Outward | 66.80 | 67.87 | 66.22 | 67.92 | 67.82 | 69.39 |
| Fast worst ms | 34.78 | 31.97 | 35.02 | 77.65 | 149.40 | 139.28 |

At IPorch, D to DC reduced median shadow depth from 3.34 to 2.71 ms and p95 frame time from 19.23 to 18.10 ms. The short core still missed 2,949 frames in DC, against 2,997 in D. The 90 m/s stall at tick 2055 also occurred in C and the reduced-quality TSR probe (82.31 ms), which used A's package. This rules out a cause unique to D. DC recorded the same six draws and twenty primitives across the stall pair as D, split 0/0 then 6/20. The opt-in check accepts those two exact distributions.

## Revised transition distances and streaming

The [later thresholds](../README.md) postpone the visible change on broad façades. D2's full core averaged 51.17 FPS with p95 of 25.48 ms and 12,031 of 14,116 frames late. The nine outward stops averaged 67.28 FPS with 478 of 2,160 late. The short core alone averaged 49.13 FPS.

D3 moved the first transition farther away to preserve near detail. The full core reached 51.22 FPS with p95 of 25.51 ms and 12,189 late frames. Walks averaged 56.40 FPS, MS01–06 averaged 58.32 and the nine outward stops averaged 67.06. The matched short core scored 49.01 FPS. The 90 m/s flight met the same streaming bottleneck.

The table counts Critical transitions in the scored second lap at 90 m/s. Rows with several launches pool the frame timings. The last two columns give the peak process working set and local GPU use in MiB during scoring. All launches retained the same blocking policy and native rendering settings. The D repeat confirmed the original four-cell limit. The eight-cell tests verified the override in the log.

| Trial | Concurrent cells | Launches | Critical | FPS | p95 ms | Worst ms | RAM | GPU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Control | 4 | 2 | 0 | 45.19 | 28.23 | 34.78 | 3,463 | 1,934 |
| D | 4 | 2 | 2 | 49.51 | 25.42 | 149.40 | 3,871 | 1,932 |
| D repeat | 4 | 1 | 1 | 49.47 | 25.87 | 114.43 | 3,785 | 1,940 |
| D2 | 4 | 2 | 2 | 49.05 | 25.98 | 108.19 | 3,831 | 1,931 |
| D2 repeat | 8 | 1 | 0 | 49.11 | 25.94 | 33.98 | 3,781 | 1,937 |
| D3 | 4 | 2 | 3 | 49.45 | 24.91 | 126.05 | 3,831 | 1,937 |
| D3 repeats | 8 | 3 | 0 | 48.80 | 26.13 | 35.70 | 3,827 | 1,932 |

The two D2 flights at the original limit stalled at the same tick as D, for 73.82 and 108.19 ms. With eight, streaming returned from Slow to Good at tick 2049. All three D2 launches recorded 275 additions apiece.

The first D3 flight at four cells logged Critical at ticks 2055 and 2255, with frames of 126.05 and 77.45 ms. The second stalled at tick 2055 for 100.84 ms. With eight cells, both medians and p95 frame times were slightly higher, but the worst frames in three repeats were 32.17, 35.70 and 35.56 ms. Each lap completed 275 additions. The third repeat still went Critical on the unscored first lap at tick 427. The results support eight for reducing severe stalls. They do not establish uninterrupted streaming on a first visit.

- D2 inputs SHA-256 `c89bd021746708ee7dd029dc6dfec39c64fa60a3f10f43b2bbb66167a6b7ba18`
- D2 package SHA-256 `d6329b92d1a11108daa328e36e27002c253a48cd1a04f4f0c2d5e04bd5609c4b`
- D3 inputs SHA-256 `0b7682d8e9bc2e5895028d1644562f32f6fa94b06610ef26691315adeb295edd`
- D3 package SHA-256 `8b54af7e60fceb5628c9f0e9f07eeee283caa5a023dfe762e79f754071207357`

## Method

The [Hanover benchmark](../../blocks/hanover/gtx/README.md#method) runs the streamed city in a Windows Development game at 1920 × 1080, D3D11, Epic, 100% TSR input and history, two 1024 shadow cascades, uncapped and offscreen. The camera moves at 30 fixed simulation ticks per second and bypasses collision. The tests exclude screenshots. The [outward tours](../../blocks/expansion/gtx/README.md#scope-and-reproduction) add nine stationary views, each scored twice in opposite visit orders. The GTX had 4 GiB of VRAM and driver 617.24. The engine was UE 5.9.0-61469031.

The full test scores 14,116 frames across 39 core runs and a separate 2,160 frames in two outward tours. The shorter comparison uses these nine runs from the same schedules, in this order.

| Batch | Sample | Scored frames |
|---|---|---:|
| flight | Second 4.8 km lap at 90 m/s | 1,628 |
| citya | MS01–06, then Skyline | 480 + 80 |
| citya, cityb | Lafayette at 90 m/s | 440 |
| walka, walkb | TerraceWalk at 1.5 m/s | 480 |
| repeat | Lafayette | 220 |
| outa, outb | Nine outward views including IPorch | 2,160 |

Compare the same 3,328 core frames across short trials and the corresponding subset of each full test. The shorter sequence skips intervening game launches. Each route starts a separate game. Thermal state, streaming and session noise can still affect a run. FPS divides scored frames by summed elapsed time. Late means longer than 1/60 s. Percentiles use nearest rank. The GPU passes can overlap. RHI primitives include repeated draws.

UE 5.9 registers `r.Shadow.LODDistanceFactor.CascadeScale` with a default of 0 in `Renderer/Private/ShadowDepthRendering.cpp`. Trial C sets it to 1 during warm-up. With a regular shadow factor of 1, this leaves the first cascade at 1 and changes the second to 2. The renderer computes an independent LOD mask at a non-unit factor (`ShadowSetup.cpp`). Check render thread cost alongside shadow depth. Every scripted trial after the original baseline queries the scale at tick 25 and checks the log for the expected value.

## Repeat

Use [one local playtest](../../../../practices/transfer.md#local-playtests) and the dedicated GTX host's existing `FredPlaytest` directory. Supply its SSH alias as `$gtx`. Start with that directory empty and use a unique lowercase label for each run. The following commands assume the corresponding verified local city cook is present at each step.

~~~powershell
$measure = 'tools/regional/r15/gtx/measure.py'
python -B $measure control --host $gtx
python -B $measure control --focus
# After cooking A
python -B $measure triala --host $gtx --replace control --focus
python -B $measure trialc --host $gtx --replace triala --focus --cascade
# After cooking B
python -B $measure trialb --host $gtx --replace trialc --focus
# After cooking D
python -B $measure triald --host $gtx --replace trialb --allow-streaming-stalls
python -B $measure triald --focus --allow-streaming-stalls
python -B $measure trialdc --host $gtx --replace triald --focus --cascade --allow-streaming-stalls
python -B $measure trialdrecheck --host $gtx --replace trialdc --repeat-flight --allow-streaming-stalls
# After cooking D2
python -B $measure triald2 --host $gtx --replace trialdrecheck --allow-streaming-stalls
python -B $measure triald2eight --host $gtx --replace triald2 --repeat-flight --stream 8 --allow-streaming-stalls
# After cooking D3
python -B $measure triald3 --host $gtx --replace triald2eight --allow-streaming-stalls
python -B $measure triald3eight --host $gtx --replace triald3 --repeat-flight --stream 8 --allow-streaming-stalls
python -B $measure triald3eightb --host $gtx --replace triald3eight --repeat-flight --stream 8 --allow-streaming-stalls
python -B $measure triald3eightc --host $gtx --replace triald3eightb --repeat-flight --stream 8 --allow-streaming-stalls
~~~

To measure a single R16 build on an empty host directory, run the following sequence. For another revision, cook and verify the new package first. Use a fresh prefix for all three labels and add `--replace` with the previous off label to the day command. For a focused rescore of the day captures, omit the host and add `--focus`.

~~~powershell
$measure = 'tools/regional/r15/gtx/measure.py'
python -B $measure fineday --host $gtx --r16 day --allow-streaming-stalls
python -B $measure fineon --host $gtx --replace fineday --r16 on
python -B $measure fineoff --host $gtx --replace fineon --r16 off
~~~

With `--repeat-flight` the runner checks the installed game and repeats Fast alone. It queries `wp.Runtime.MaxLoadingStreamingCells` at tick 26. UE 5.9 defaults to four concurrent cells in `WorldPartitionSubsystem.cpp`. For a separate diagnostic label, add `--stream 8` to set the limit at tick 10. This keeps the existing blocking settings.

The R16 day suite adds the same query to each standard launch. The [night pair](night.py) reuses that installation and holds the night preset at tick 35 with the weather sequence still running. Both conditions replay the first square tour including Skyline, WilliamWalk, TerraceWalk, LeeWalk and the first outward tour. Only `Fred.Lighting.Pools` changes. The runner checks `Fred.Lighting.Status` 12 ticks before each scored interval and verifies the sky and pool state. Active counts describe those samples. Other night effects, including emissive windows and bulbs, stay enabled in both runs.

The [runner](measure.py) verifies the local city receipt and package before transfer. [Preflight](preflight.ps1) checks the previous manifest and every installed file before replacement. The [benchmark](../../blocks/hanover/gtx/bench.ps1) repeats the package check before each batch. With `--cascade`, only the schedules transfer and the previous package stays installed. Omit `--focus` for the full suite. Omit `--host` and `--replace` to rescore local captures in `Saved/R15/gtx/<label>`. Use `--original` to read the baseline recorded by the unmodified Hanover procedure. Preserve reports during comparison, then retire local captures and the remote game and test files after review.
