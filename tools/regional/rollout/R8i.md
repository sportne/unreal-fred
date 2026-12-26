# R8i · Regional performance reference

Run `Saved/regional-rollout/R8i/Launch.cmd` on the build machine. The packaged map is `/Game/World/Regional/L_RegionalStream`. Use [R8a](R8a.md) for rollback and [R8b](R8b.md) to isolate the combined effect of collision and terrain. The main project still opens Market Square. The [R10 review](R10.md) covers source recovery and the scope of a future integration.

## What changed

- [R8b](R8b.md) keeps the full population and shadowed intermediate trees to the horizon. The GTX profile uses full trees through 70 m, native 1080p TSR with 100% history, and two 1024 shadow cascades.
- [R8d](R8d.md) loads generated trunk collision in 150 m cells within 180 m of the player. Distant simulation that depends on trunks will need its own streaming sources or collision model.
- [R8g](R8g.md) streams 120 visible sections on a 252 m grid with a 1 km range on C314 and C320 only. Original continuous terrain collision stays loaded. Thirty coarse patches preserve the distant ground and riverbed. Keep full curbs and gutters. [R8h](R8h.md) is the resident alternative if distant road changes become distracting.

The cooked build preserved all 5,219 streaming assignments from R8d and all 1,078 persistent assignments. The 120 terrain cell IDs matched R8g. The package has 41 files, 1,726,780,545 bytes, 71.14 MiB more than R8b. File manifest digest starts with `323d2031c3d3b3c2`. The local staged source is `Saved/regional-rollout/R8i/region`. Keep the source and package separate from scratch captures.

## Movement and appearance

All 120 detailed terrain sections loaded and unloaded in the packaged test. Eight stops produced 48, 53, 52, 53, 48, 28, 0 and 48 visible sections. Returning to the start restored the same set. Both original collision sources stayed present. Offline, 6,629 vertical capsule tests, 242 slope checks, 17,031 sweeps, 46,403 line contacts, 401 sidewalk heights and 800 clear sweeps matched R8b. The earlier adjacent-actor differences at the seam depend on which actor wins an equal-height hit.

All 337,813 trunk transforms matched R8d. Of 23,524 approaches to 5,881 sampled trunks, 22,984 reached the target directly and 540 began obstructed by terrain. Those 540 hit when retested without terrain. Every sampled trunk had at least two unfiltered hits. All 8,764 overlap checks and 38 packaged teleport probes passed, including quick arrivals and reversals.

The packaged character followed the same positions as R8b for 1,370 frames and matched all 390 movement-mode samples. With walking restored after each camera placement, it stopped at the expected trunk radii, backed away and repeated the first stop on return. Short reversals at 0.4 simulation speed crossed both disputed slope points within 1.22 cm going each way. At normal speed both builds briefly lost contact farther downhill on C320 and returned about 60 cm to one side. This pre-existing behavior remains open.

Two local 720p camera sequences compared R8i with R8b. All 15 tree samples matched exactly. Four far-bank trees crossed 70 m on a 4 m approach. The foliage visibly changes shape and brightness. Three sections activated during a 60 m aerial approach. Distant street edges changed, with at most 0.33% of pixels differing by 16 or more in any RGB channel across 15 samples. No gap was evident in those views.

The 28 new GTX stills used the same poses as the earlier R8b and corrected R8g captures. Against R8g, MS01–MS06 differed by at most one channel level. Across all views, 1,290 of 58,060,800 pixels changed by at least 16 levels in any RGB channel. The largest difference against R8b was the C320 overhead view (0.43%). The river remained visible. Existing abrupt sidewalk ends near the western join remain.

## GTX comparison

Packaged UE 5.9 Development on GTX 1650 SUPER, DX11, native 1920 × 1080 TSR. Scored camera poses matched. The eight routes ran twice per package, in R8b, R8i, R8i, R8b order with reversed route order on the return pass. Simulation steps advance at 30 Hz with rendering uncapped. The two synthetic flights reach 369 and 600 m/s. A separate 90 m/s diagnostic ran once per package.

Each pair reads **R8b / R8i**. The first three rows summarize the next eight. Average FPS divides total frames by elapsed time. Late frames exceed 1/60 second. The 99th percentile shows the slow end of the distribution.

| Route | Frames per build | Average FPS | Late frames | p99 ms | Worst ms |
|---|---:|---:|---:|---:|---:|
| Eight routes | 5,432 | 71.14 / 75.89 | 260 / 53 | 20.63 / 16.55 | 37.21 / 22.15 |
| Six local routes | 4,160 | 72.39 / 76.88 | 86 / 37 | 17.84 / 16.36 | 23.57 / 20.52 |
| Two stress flights | 1,272 | 67.34 / 72.83 | 174 / 16 | 34.78 / 17.39 | 37.21 / 22.15 |
| Market Square | 800 | 79.71 / 84.27 | 0 / 0 | 14.69 / 13.16 | 15.81 / 15.16 |
| Sidewalk boundary | 760 | 82.82 / 88.60 | 2 / 0 | 15.33 / 13.17 | 22.69 / 15.19 |
| Sidewalk join | 680 | 74.03 / 80.62 | 1 / 0 | 16.22 / 14.54 | 16.71 / 15.88 |
| Terrain crossing at 15 m/s | 720 | 65.16 / 69.18 | 48 / 10 | 19.28 / 17.20 | 23.57 / 18.27 |
| Central flight at 15 m/s | 720 | 66.94 / 72.35 | 18 / 7 | 17.47 / 16.53 | 18.52 / 18.55 |
| Riverbank | 480 | 66.07 / 66.23 | 17 / 20 | 18.37 / 19.74 | 19.73 / 20.52 |
| Downtown stress | 636 | 67.04 / 72.67 | 79 / 7 | 34.99 / 17.06 | 36.75 / 19.23 |
| Woodland stress | 636 | 67.66 / 72.99 | 95 / 9 | 33.78 / 17.42 | 37.21 / 22.15 |
| Separate 90 m/s flight | 1,628 | 67.04 / 70.79 | 208 / 90 | 19.50 / 17.72 | 24.91 / 20.21 |

Across the eight routes, time over budget fell from 835 to 89 ms and frames over 25 ms fell from 26 to zero. Both passes improved average FPS. The [earlier R8g test](R8h.md) recorded 74.97 FPS, 138 late frames and a 19.92 ms 99th percentile on the same routes. R8g was measured in a different session.

- Median GPU time fell from 14.09 to 13.30 ms. Peak local GPU memory including warm-up rose from 1,575 to 1,611 MB. GPU and budget counters were both missing on 13 and 7 scored frames respectively. Peak process memory was similar at 1,975 and 1,971 MB. Including the 90 m/s flight raised process peaks to 2,238 and 2,043 MB.
- The two stress flights had full event coverage. R8b added 120 levels and R8i added 684, while the largest recorded instance body creation cost fell from 29.24 to 5.47 ms. No scored route reported a streaming performance state change. The control missed some event counters on local runs. Neither timing set included a completed-removal counter. The separate eight-stop test checked unloading.
- The riverbank still missed 20 of 480 frames, up from 17. Both R8i woodland passes had a roughly 22 ms frame at the same point, following a busy render thread with no measured body creation that tick. Include both sites in future comparisons. The results apply to the current building mix and a single player.
