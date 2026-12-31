# Woodland and ground on the GTX 1650 SUPER

**Woodland saved 0.88 ms per frame on both moving views.** Each of four Woodland launches beat the fastest control on its route. Lafayette still missed 60 FPS on 56 of 440 frames. Glide missed it on 2 of 720. The simplified ground reduced counted primitives but gave no consistent speedup. Adding it to Woodland saved 0.05 ms on Lafayette and cost 0.07 ms on Glide, both within control variation.

The [blind visual review](../../horizon/README.md#decision-and-visual-review) found a visible jump in canopy scale from above. The [GTX city profile](../profile.md) now uses woodland grouping. Native play keeps the original overhead appearance. Ground simplification stays out of the baseline.

## Packaged city check

The December 30, 2026 Windows Development build `b0def536cbc03cbc` averaged **66.99 → 70.91 FPS (+5.84%)** over the same two flights, pooling 1,160 frames per setting by elapsed time. All four enabled launches beat both controls on their respective routes. The [earlier full-city average](RENDERER.md) predates this change. These two routes cannot predict the gain for the full suite.

| Route | Frames per setting | FPS, off → on | Change | p95 ms, off → on | p99 ms, off → on | Frames over 16.67 ms, off → on |
|---|---:|---:|---:|---:|---:|---:|
| Lafayette | 440 | 64.45 → 71.70 | +11.25% | 21.31 → 19.25 | 26.48 → 27.25 | 124 → 57 |
| Glide | 720 | 68.65 → 70.43 | +2.60% | 15.95 → 15.79 | 16.87 → 18.76 | 9 → 19 |

The slowest 1% of frames took longer on both routes. Glide's second enabled run accounted for 16 of its 19 frames over budget. Across both flights, frames missing 60 FPS fell from 133 to 76. Startup took an extra 447–451 ms outside scoring.

The GTX 1650 SUPER used driver 617.24 and UE 5.9.0-61469031. We alternated Lafayette (220 frames) and Glide (360), running each pair with grouping off, on, on and off. The [launcher plans](rhi.py) used the same D3D11 SM5 settings, 80% TSR input, 1080p output and fixed 30 Hz simulation throughout. Only `fred.Woodland` changed. Startup and both status checks matched in every launch. A second scoring pass reproduced the results.

The enabled game built 81,605 distant instances in 142 batches from 337,813 originals across 1,597 components. All 17 local 1080p views, including MS01–06, matched the woodland trial within 0.002 mean absolute RGB levels on a 0–255 scale. Native launch left grouping disabled. Market Square had no setup. With instance culling disabled the game rejected the change before adding any batches.

## Moving views in the original experiment

Each row pools the launches of one mode on a single route. Elapsed and GPU are mean milliseconds per frame. Tail times are also milliseconds. The two late counts use the 70 and 60 FPS budgets. Calls and primitives are medians, with primitives in millions. Memory is the peak local video memory counter in MiB over scored frames.

| Route and mode | Frames | FPS | Elapsed / GPU | p95 / p99 | Late 70 / 60 | Calls / primitives (M) | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lafayette control | 660 | 66.96 | 14.94 / 14.84 | 21.03 / 25.77 | 262 / 115 | 5,320 / 9.224 | 1,595 |
| Lafayette woodland | 440 | 71.15 | 14.06 / 14.09 | 19.56 / 25.66 | 107 / 56 | 5,328 / 9.232 | 1,930 |
| Lafayette ground | 440 | 66.77 | 14.98 / 14.80 | 21.25 / 27.63 | 166 / 81 | 5,330 / 8.612 | 1,733 |
| Lafayette both | 440 | 71.39 | 14.01 / 13.96 | 20.49 / 27.39 | 103 / 61 | 5,322 / 8.603 | 1,924 |
| Glide control | 1,080 | 66.52 | 15.03 / 15.01 | 18.20 / 21.64 | 749 / 93 | 3,839 / 8.621 | 1,758 |
| Glide woodland | 720 | 70.65 | 14.15 / 14.16 | 15.39 / 16.07 | 289 / 2 | 3,832 / 8.626 | 1,756 |
| Glide ground | 720 | 66.93 | 14.94 / 14.93 | 16.73 / 18.64 | 527 / 38 | 3,839 / 8.406 | 1,924 |
| Glide both | 720 | 70.31 | 14.22 / 14.21 | 15.61 / 17.99 | 306 / 11 | 3,828 / 8.419 | 1,927 |

These are the FPS readings in launch order. Control spread reached 0.75 FPS on Lafayette and 1.89 FPS on Glide. Each Glide run recorded ten level additions in the scored frames. Lafayette recorded 35 except for Ground alone, which recorded 36 and 39.

| Route | Control | Woodland | Ground | Both | Control | Both | Ground | Woodland | Control |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Lafayette | 67.27 | 71.15 | 66.94 | 71.07 | 67.08 | 71.72 | 66.59 | 71.14 | 66.52 |
| Glide | 67.77 | 71.24 | 66.59 | 70.88 | 65.95 | 69.75 | 67.27 | 70.06 | 65.88 |

Woodland saved 0.32 ms in prepass and 0.41 ms in the base pass on Lafayette. The respective Glide savings were 0.15 and 0.57 ms. Counted primitives barely moved. D3D11 can omit indirect draws from this counter. Video memory varied substantially even within a mode. Woodland peaked at 1,625 and 1,930 MiB on Lafayette, so the 335 MiB gap between maxima does not isolate the cost of the new trees.

## Street and skyline checks

Ground ran **3.06 FPS faster on WilliamWalk** than the two controls pooled at 81.48 FPS. Each treatment had one launch on this walk. The gain did not repeat across the moving approaches. Across MS01–06 every frame met the 70 FPS budget, and the spread between modes was less than 1 FPS. Each row follows launch order.

| View | Control | Woodland | Ground | Both | Control |
|---|---:|---:|---:|---:|---:|
| WilliamWalk | 81.40 | 83.43 | 84.54 | 84.35 | 81.55 |
| MS01–06 | 95.49 | 95.86 | 94.95 | 95.41 | 94.78 |
| Skyline | 69.24 | 70.65 | 69.64 | 69.38 | 68.44 |

## What changed

Every active [woodland](../../horizon/Woodland.cpp) run covered 337,813 instances in 1,597 original components. Beyond 1 km it provided 81,605 proxies including 26,447 singles in 142 batches, with 30.97 m overlap. The [ground test](../../horizon/Ground.cpp) preloaded 148 reduced assets. It switched the visual when the whole source box cleared 260 m and switched back at 250 m. The original collision remained active. Woodland took 450–478 ms to prepare and Ground took 554–766 ms. These one-time pauses fell outside scoring. The adopted version pays the woodland cost once at regional map startup.

All four ground-enabled launches on each long route had identical readings at the two checks below. Each fraction counts changed components among loaded candidates of that kind. The triangle counts cover the changed components before and after simplification, independent of actual visibility. The last three columns count component arrivals, departures and switches since setup. Just two of six eligible road components switched on Glide and the street and skyline checks. This leaves the cost of roads elsewhere unresolved.

| Route and check | Terrain | Roads | City | Original / reduced triangles | Added | Removed | Switches |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lafayette before | 20/23 | 4/6 | 23/23 | 1,035,020 / 742,202 | 52 | 0 | 47 |
| Lafayette after | 31/37 | 5/6 | 28/31 | 1,514,950 / 1,096,152 | 74 | 0 | 90 |
| Glide before | 34/36 | 2/6 | 30/37 | 1,209,200 / 711,762 | 79 | 0 | 66 |
| Glide after | 32/34 | 2/6 | 32/37 | 1,234,309 / 740,599 | 82 | 5 | 73 |
| WilliamWalk before and after | 30/32 | 2/6 | 31/37 | 1,171,797 / 706,867 | 75 | 0 | 63 |
| Skyline before and after | 25/27 | 2/6 | 33/37 | 1,152,952 / 729,784 | 77 | 7 | 71 |

All 144 checks passed with zero ground errors or pending components. Each MS hold had matching counts before and after. The CSVs lacked level removal counters. The component departures above come from the ground code. A second local scoring pass reproduced the entire report byte for byte.

## How to repeat the screen

UE 5.9.0-61469031, driver 617.24. The input SHA-256 was `401c5867ac85f3fdb691f31979c6c7ecb1da8b666811b84ff515994beb2f6a60`. The trial game SHA-256 was `2e117d3d07e933b39bbc63c1bad9c5b1c5dfa5f0ba077d6bf3d6b528a514ace2`.

Use the [verified local city playtest](../../../../practices/transfer.md#local-playtests) with the trial code and assets installed, and the [dedicated GTX host](README.md#repeat) with an empty `FredPlaytest`. Set `$gtx` to its SSH alias. Use a fresh lowercase label of up to five letters or digits starting with a letter. Omit `--host $gtx` to rescore the local files before retiring them.

~~~powershell
python -B tools/regional/r15/gtx/horizon_test.py
python -B tools/regional/r15/gtx/horizon.py hz01 --host $gtx
~~~

The [runner](horizon.py) uses the [GTX launcher profile](../profile.md) and the unmodified camera tracks and scored intervals from the [daylight suite](CANOPY.md#how-to-repeat-the-measurements). It runs uncapped with a fixed 30 Hz simulation in a Windows Development game, offscreen on D3D11 SM5 with TSR at 80% input and 1920 × 1080 history and output. Each launch applies one mode at tick 60. The harness requires `Fred.Horizon.Status` before and after every scored interval, including each hold. A value of one for both integrity flags means both checks passed in the requested mode. The commands and all screenshots are outside timing.

The first batch alternates Lafayette (220 scored frames) and Glide (360). Each pair uses one mode in this order — control, woodland, ground, both, control, both, ground, woodland, control. The second batch uses the first five modes in that sequence, alternating WilliamWalk (240) with a tour of MS01–06 and Skyline (80 each). In total, 28 launches contribute 9,220 frames. The longer views deliberately have more repeats. These samples cannot establish a citywide average.

The scorer verifies the local package and remote receipt, startup and renderer settings, camera poses, CSV identities, driver and engine consistency, pass coverage and video memory budget. It pools FPS by dividing total scored frames by total elapsed seconds. Pass times are arithmetic means in milliseconds and can overlap. Shadow means include zeroes on reused frames. Percentiles use nearest rank. Late 70 counts frames taking longer than 1/70 second. Every frame inside each interval counts.
