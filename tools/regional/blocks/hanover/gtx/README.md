# Combined city on the GTX 1650 SUPER · 28 December 2026

**The city misses the 60 FPS target on south Caroline and in flight.** The [game tested](../../../baseline/README.md) includes three downtown blocks and 134 homes. It predates the two Hanover blocks and excludes the Lee planting trial.

Four 12 m walks at 1.5 m/s averaged **66.62 FPS**, with 320 of 1,920 frames over budget. The terrace walk averaged below 60 FPS on both passes, at 57.87 and 59.84 FPS. The gables walk averaged above 60 FPS on both passes, at 68.64 and 60.97 FPS. All 61 late frames on the gables walk came during the 240-frame repeat.

Across all 39 runs, including flights and stationary holds, 4,166 of 14,116 scored frames were late. Of those, 93 exceeded 25 ms and none exceeded 33.33 ms.

## Street and flight checks

Two passes reversed the route order. The Lafayette approach ran three times. Adds count completed streaming level additions, including revisits. MS01–06 use 80 settled frames per view and per pass. All six late frames occurred at MS05 on the second visit.

| Camera | FPS | Late / frames | Median ms | p95 ms | p99 ms | Worst ms | Adds |
|---|---:|---:|---:|---:|---:|---:|---:|
| MS01–06 | 70.99 | 6 / 960 | 14.09 | 15.60 | 16.17 | 18.85 | 0 |
| William shops walk | 66.09 | 0 / 480 | 15.07 | 15.88 | 16.23 | 16.51 | 0 |
| Caroline gables walk | 64.58 | 61 / 480 | 14.92 | 19.60 | 22.61 | 24.60 | 0 |
| Caroline terrace walk | 58.84 | 259 / 480 | 16.72 | 20.57 | 24.29 | 24.71 | 0 |
| Lee Avenue walk | 80.48 | 0 / 480 | 12.41 | 13.09 | 13.34 | 14.19 | 2 |
| Caroline toward Amelia, 12.5 m/s | 64.74 | 13 / 480 | 15.47 | 16.56 | 16.93 | 17.30 | 14 |
| Caroline from Amelia, 12.5 m/s | 66.62 | 54 / 480 | 14.48 | 18.34 | 22.89 | 24.31 | 8 |
| Caroline from George, 12.5 m/s | 56.92 | 403 / 480 | 17.27 | 20.98 | 24.81 | 27.88 | 12 |
| William downhill, 10 m/s | 66.73 | 9 / 480 | 14.83 | 16.10 | 17.34 | 20.29 | 8 |
| Lee row, 3.5 m/s | 79.51 | 0 / 480 | 12.43 | 13.71 | 14.64 | 15.07 | 6 |
| Above Caroline | 58.69 | 139 / 160 | 17.04 | 17.64 | 18.22 | 20.98 | 0 |
| 900 m through downtown, 90 m/s | 60.43 | 289 / 600 | 16.55 | 19.60 | 24.36 | 27.26 | 90 |
| Lafayette approach, 90 m/s | 51.37 | 654 / 660 | 18.88 | 23.22 | 27.08 | 28.43 | 117 |
| 4.8 km out and back, 90 m/s | 60.33 | 1,371 / 3,256 | 16.32 | 20.81 | 23.74 | 31.90 | 550 |

Both jumps from MS06 to the high view above Caroline changed the World Partition state to Slow. It stayed there through the measured hold and cleared during world cleanup. The continuous crossing completed 90 additions without entering that state during movement.

The long flight scored the second lap on each launch. It averaged 60.58 and 60.09 FPS. Both laps added 275 levels, with 42% of frames late overall. [R8i](../../../rollout/R8i.md#gtx-comparison) recorded 70.79 FPS and 90 late frames on one such lap.

Using the [M10](../../../buildings/combinations/README.md) convention of the median across three runs, Lafayette reached 51.52 FPS versus 53.83 in M10. The table pools all three runs.

## Historical comparison

Two passes over the six local [R8i routes](../../../rollout/R8i.md#gtx-comparison) repeated the original camera commands and scoring intervals in opposite route order. Relative to the published figures, FPS fell from 76.88 to 64.89, with 908 late frames instead of 37 in 4,160. These are different sessions and builds. R8i ran windowed and the current game used offscreen rendering as in [M10](../../../buildings/combinations/README.md). This comparison cannot isolate the cost of the new geometry.

| Camera | R8i FPS | City FPS | Late / frames | p95 ms | p99 ms | Worst ms |
|---|---:|---:|---:|---:|---:|---:|
| Sophia toward William | 84.27 | 64.69 | 52 / 800 | 18.98 | 21.49 | 23.59 |
| Sidewalk boundary | 88.60 | 82.31 | 0 / 760 | 12.88 | 13.35 | 14.34 |
| Sidewalk join | 80.62 | 74.99 | 1 / 680 | 14.08 | 15.43 | 17.67 |
| Terrain at 15 m/s | 69.18 | 60.62 | 210 / 720 | 19.79 | 21.56 | 25.67 |
| Central flight at 15 m/s | 72.35 | 51.94 | 615 / 720 | 25.60 | 26.64 | 27.81 |
| Riverbank | 66.23 | 62.36 | 30 / 480 | 16.71 | 17.54 | 23.77 |

The old Town profile was labeled Market Square. Converting [its positions](Town.csv) to the [local street grid](../../viewpoints.py) places it 93.2 m toward Sophia, running from 32.4 to 12.3 m north of William. The [Sophia sidewalk](../../../baseline/access.py) follows that line. MS01–06 cover the square itself.

## Where to look next

Start at the Caroline terrace. Its median GPU time was 16.71 ms, including 6.49 ms for TSR and 2.90 ms for shadow depth. The game thread took 2.10 ms. Neither walk there added a streaming level.

On the central 15 m/s flight, median GPU time was 18.44 ms, close to 18.40 ms elapsed. The game thread took 2.47 ms. From George along Caroline these readings were 17.28, 17.27 and 2.25 ms. TSR took 6.43–6.45 ms on both routes. The GPU base pass took 4.71 and 3.99 ms, against 0.95 ms on the Lee row. Profile that pass first on these approaches. Counters overlap and cannot identify a particular asset or explain every late frame.

## Method

Peak sampled process working set and local GPU use were 2,099 and 1,721 MiB including warm-up, or 2,068 and 1,453 MiB during scoring. The minimum positive GPU budget was 3,340.5 MiB. Of 26,743 samples, 78 lacked a valid GPU use and budget pair, all outside scoring. All scored frames had level-add counters, totaling 865 additions. Removal counters were unavailable.

The same local Windows Development game passed the source and package checks in [playtest.py](../../../playtest.py). The test host verified all 41 transferred files, 1,808,129,849 bytes, before each batch.

- Source digest `41ee0d4604bddbbc0e83030a8f184da5a4fd31bebd24cac037d907507ba355eb`
- Package digest `cc88894657ef1032252b3212cffe0b78072130e6f12f3fd25a45489efb0d5824`
- UE 5.9.0-61469031 on Windows 11, i7-10700F, GTX 1650 SUPER 4 GiB, driver 617.24. Explicit map `/Game/World/Regional/L_RegionalStream`. D3D11, native 1920 × 1080, 100% TSR and history, Epic groups, two 1024 shadow cascades. No VSync, frame cap, dynamic resolution, sound or timed screenshots.
- Scripted 78° camera at 30 fixed simulation ticks per second. Elapsed frame times use uncapped rendering. The scorer checks observed eye positions within 5 cm, orientation, quality settings, capture identity and CSV headers. FPS divides frames by summed elapsed time. Late means over 1/60 second. Percentiles use nearest rank. Camera movement bypasses character collision. These runs cover short visits with one streaming source.

## Repeat the measurement

1. From the checkout, run `python -B tools/regional/blocks/hanover/gtx/routes.py` after a verified city cook. This writes a manifest and camera schedules to `Saved/regional-rollout/Blocks02/gtx`. The three CSV inputs retain original R8i capsule positions in Unreal centimetres. New schedules use the project’s [downtown grades](../../street_ground.py), [Lee and square cameras](../../../streetscene/preview.py), [Lafayette approach](../../../buildings/rehearsal/routes.py) and [90 m/s flight](../../../rollout/fast_flight.py).
2. Use the dedicated GTX machine’s empty `FredPlaytest` directory. Copy `Saved/LocalPlaytest/Windows`, the manifest, schedules and [bench.ps1](bench.ps1) there. Pass the local SHA-256 of `package_files.json` as `-ManifestHash`. Run Windows PowerShell with `-NoProfile -NonInteractive -File FredPlaytest/bench.ps1 -Batch first -ManifestHash <hash>`. Repeat sequentially for `flight`, `citya`, `second`, `cityb`, `walka`, `flightb`, `walkb` and `repeat`. The long flight uses temporary command files beside the native game at `Fredericksburg/Binaries/Fast90`.
3. Copy the named result directories into the local schedule folder and run `python -B tools/regional/blocks/hanover/gtx/score.py`. Keep only the measurement summary after review. Retire the remote test files and local capture directory.
