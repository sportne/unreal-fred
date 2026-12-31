# Renderer comparisons on GTX 1650 SUPER

## Final city across the full day

**The GTX profile averaged 80.62 FPS** over all 14,116 matched daytime frames, including streaming stalls. It renders at 80% input with 1920 × 1080 output and full-resolution TSR history, two-frame shadow reuse, half-resolution GTAO and TSR flicker rejection and resurrection off. This result uses the [opt-in GTX launcher](../profile.md) before the [distant woodland change](HORIZON.md#packaged-city-check). The control, D3 and R16.7 columns are earlier native 1080p Epic TSR results on different city revisions. For a comparison on identical content within one build, see the [bridge revision screen](#short-comparison-on-the-bridge-revision).

Bridge and Final used identical launch settings. The final cook removed 24 bridge triangles and lowered 21 terrain samples for track clearance. The difference between these runs includes normal run-to-run variation. The five build columns are FPS. The remaining columns cover the final run. Elapsed p95 and worst are in milliseconds. Game thread (GT), render thread (RT), GPU and TSR times are median milliseconds and can overlap.

| Route | Control | D3 | R16.7 | Bridge | Final | p95 | Worst | Late 70 / frames | GT | RT | GPU | TSR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Core | 49.04 | 51.22 | 53.10 | 80.03 | 80.62 | 16.48 | 509.92 | 1,983 / 14,116 | 1.94 | 5.48 | 11.81 | 3.17 |
| Walks | 55.50 | 56.40 | 59.28 | 87.29 | 87.17 | 13.42 | 15.90 | 12 / 1,920 | 1.87 | 4.93 | 11.49 | 3.18 |
| WilliamWalk | 52.18 | 53.15 | 60.36 | 79.87 | 80.57 | 13.78 | 15.90 | 4 / 480 | 1.90 | 4.89 | 12.30 | 3.19 |
| GablesWalk | 56.18 | 56.07 | 59.37 | 81.15 | 81.98 | 13.30 | 13.76 | 0 / 480 | 1.82 | 4.99 | 12.43 | 3.18 |
| TerraceWalk | 52.02 | 53.72 | 54.56 | 89.42 | 87.79 | 12.99 | 15.32 | 8 / 480 | 1.87 | 5.40 | 11.35 | 3.19 |
| LeeWalk | 62.96 | 63.85 | 63.53 | 102.07 | 101.17 | 11.07 | 12.61 | 0 / 480 | 1.90 | 4.54 | 9.74 | 3.17 |
| MS01–06 | 55.92 | 58.32 | 60.20 | 95.15 | 95.47 | 11.96 | 12.85 | 0 / 960 | 1.58 | 5.11 | 10.40 | 3.10 |
| Skyline | 37.91 | 41.58 | 45.82 | 69.07 | 68.36 | 16.74 | 17.97 | 90 / 160 | 1.79 | 8.09 | 14.86 | 3.14 |
| Lafayette | 37.95 | 42.21 | 44.42 | 66.42 | 65.71 | 20.89 | 28.97 | 321 / 660 | 2.71 | 8.08 | 14.18 | 3.21 |
| Fast | 45.19 | 49.45 | 50.11 | 70.33 | 70.39 | 19.12 | 509.92 | 841 / 3,256 | 3.00 | 7.29 | 12.93 | 3.19 |
| Legacy | 49.63 | 50.69 | 52.36 | 83.29 | 85.07 | 15.48 | 23.76 | 515 / 4,160 | 1.87 | 4.95 | 11.44 | 3.16 |
| Cross | 44.90 | 47.76 | 47.99 | 80.38 | 81.08 | 13.71 | 15.98 | 6 / 720 | 1.99 | 5.61 | 12.23 | 3.21 |
| Join | 47.79 | 50.60 | 53.47 | 77.90 | 85.61 | 13.02 | 15.10 | 1 / 680 | 1.93 | 4.54 | 11.70 | 3.16 |
| Glide | 40.08 | 40.32 | 43.29 | 65.48 | 66.18 | 18.10 | 23.76 | 498 / 720 | 2.01 | 6.12 | 14.80 | 3.21 |
| Town | 55.63 | 57.02 | 59.71 | 91.45 | 92.83 | 12.24 | 14.17 | 0 / 800 | 1.80 | 4.71 | 10.60 | 3.14 |
| Edge | 56.44 | 54.65 | 54.68 | 94.03 | 93.11 | 11.74 | 16.83 | 10 / 760 | 1.80 | 4.65 | 10.63 | 3.13 |
| Low | 62.03 | 61.81 | 61.55 | 108.24 | 108.64 | 10.25 | 11.25 | 0 / 480 | 1.68 | 3.63 | 9.12 | 3.16 |
| North | 54.33 | 55.78 | 56.99 | 85.44 | 85.36 | 13.23 | 14.14 | 0 / 480 | 1.85 | 5.09 | 11.29 | 3.17 |
| West | 47.00 | 46.84 | 54.22 | 81.40 | 81.62 | 13.43 | 14.25 | 0 / 480 | 1.86 | 5.74 | 12.32 | 3.16 |
| South | 51.17 | 52.51 | 53.03 | 84.81 | 86.95 | 12.59 | 13.69 | 0 / 480 | 1.86 | 5.49 | 11.52 | 3.17 |
| William | 57.23 | 56.17 | 60.86 | 88.95 | 89.46 | 12.51 | 13.49 | 0 / 480 | 1.86 | 5.00 | 11.13 | 3.16 |
| Lee | 59.20 | 58.14 | 60.78 | 95.56 | 95.93 | 12.00 | 16.49 | 4 / 480 | 1.83 | 4.58 | 10.44 | 3.15 |
| City | 43.83 | 46.56 | 47.64 | 73.10 | 74.22 | 18.46 | 21.95 | 200 / 600 | 2.20 | 6.64 | 13.28 | 3.20 |
| Outward | 66.80 | 67.06 | 66.89 | 111.42 | 111.52 | 11.09 | 12.57 | 0 / 2,160 | 1.57 | 4.17 | 8.59 | 3.10 |
| IPorch | 56.16 | 56.17 | 56.29 | 93.20 | 93.28 | 11.48 | 12.57 | 0 / 240 | 1.65 | 4.44 | 10.81 | 3.12 |

The core includes 39 launches. Outward is another two. Each column gives the number of late core frames and their share of elapsed time, including the budget itself. The rows overlap.

| Threshold exceeded | Bridge | Final |
|---|---:|---:|
| 70 FPS | 2,095 (21.23%) | 1,983 (20.12%) |
| 60 FPS | 763 (9.78%) | 670 (8.73%) |
| 33 ms | 10 (1.45%) | 8 (1.37%) |
| 50 ms | 8 (1.41%) | 7 (1.35%) |
| 100 ms | 8 (1.41%) | 7 (1.35%) |

On the final run median elapsed time was 11.80 ms and p99 reached 21.00 ms. Game, render and GPU p95 were 5.21, 13.24 and 16.13 ms. The core peak including warm-up was 4,161 MiB process memory and 1,940 MiB local video memory against a minimum budget of 3,340.5 MiB. Budget or usage was absent on 39 warm-up rows. All scored core rows reported both. Driver 617.24 and UE 5.9.0-61469031 were constant.

- Final inputs SHA-256 `7b8cea3e1fb724d98bb9e584904ffa64a159b71596c8f55b57ffdaa433f5c337`
- Final package SHA-256 `38a1a3851fe77d73a2ecccd64021d1a56c506e4c9a175db6fcbeb0a9cb2d3f7f`

## Short comparison on the bridge revision

**Native 1080p Epic TSR delivered 56.10 FPS.** On the same D3D11-only build with the distant tree LOD and revised bridges, 80% input with shadow reuse, GTAO and both temporal options disabled reached 83.40 FPS. This is a 48.7% gain on the 900-frame screen. It includes the benefit of upscaling from a nominal 1536 × 864 to 1920 × 1080. All conditions retain full 1080p history and output. Each profile ran once here. The earlier dual-target run found the same ranking.

The control uses default shadow and AO settings. Both means two-frame CSM depth reuse plus half-resolution GTAO. `scaled75` uses 75% input and Epic TSR. `noflicker80` uses 80% and disables flicker rejection. `minimal80` also disables resurrection. Logs confirmed the flicker and resurrection pairs in the order 1/1, 1/1, 0/1 and 0/0. The combined change could affect contact shading, shadow updates, shimmer or recovery after motion. Timing alone cannot judge those tradeoffs.

| Run | TSR | Effects | FPS | p95 | Worst | GT | RT | GPU | TSR ms | Late 70 | MS01–06 | Skyline | River | Lafayette |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bridgeb | epic | control | 56.10 | 22.73 | 34.15 | 1.82 | 6.87 | 16.75 | 6.35 | 900 | 61.19 | 46.58 | 61.19 | 48.67 |
| bridgeb | scaled75 | both | 79.44 | 16.57 | 27.30 | 1.69 | 5.63 | 11.73 | 3.90 | 216 | 89.58 | 66.38 | 89.40 | 64.27 |
| bridgeb | noflicker80 | both | 81.32 | 16.31 | 33.82 | 1.67 | 5.85 | 11.46 | 3.35 | 187 | 92.27 | 67.91 | 91.45 | 65.19 |
| bridgeb | minimal80 | both | 83.40 | 15.82 | 31.72 | 1.63 | 5.59 | 11.10 | 3.13 | 144 | 95.30 | 69.29 | 93.55 | 66.32 |

Late 70 counts frame times over 14.286 ms. The last four columns are FPS. GT, RT, GPU and TSR are median milliseconds. The 144 late frames on the fastest profile were all in Skyline (45 of 80) and Lafayette (99 of 220). Neither averaged 70 FPS. Even within this sample there is no uniform budget for pedestrians or traffic.

- Inputs SHA-256 `7f6c50ad3e25aa0e0d8986c5428bca847fdc43f5cbab45367492fccf41d26a15`
- Package SHA-256 `d4d1341d65d2f85c2ad96260a7696448a99b55907c59ec2de15ea86ac0e9d860`

### Fast at real-time speed

**Two paced laps on the bridge revision at 90 m/s had no on-route Critical events.** The uncapped benchmark follows the same path at over 210 m/s of wall-clock travel. Four Critical stalls consumed 1.212 s, or 5.24% of the first scored lap. The repeat also had four stalls at the same rows. Those frames remain in the full-day result.

| Timing | Lap | Wall-clock m/s | Lap seconds | p95 ms | Worst ms | >33 ms | >50 ms | >100 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed simulation | Warm | 221.50 | 21.990 | 18.35 | 447.77 | 1 | 1 | 1 |
| Fixed simulation | Scored | 210.23 | 23.150 | 19.84 | 433.10 | 4 | 4 | 4 |
| Fixed repeat | Warm | 220.68 | 22.066 | 18.38 | 479.43 | 1 | 1 | 1 |
| Fixed repeat | Scored | 210.32 | 23.144 | 19.79 | 482.68 | 4 | 4 | 4 |
| Final | Warm | 220.18 | 22.112 | 17.86 | 465.02 | 3 | 2 | 2 |
| Final | Scored | 210.10 | 23.163 | 19.04 | 464.22 | 4 | 4 | 4 |
| Final repeat | Warm | 217.68 | 22.371 | 17.83 | 462.73 | 2 | 2 | 2 |
| Final repeat | Scored | 210.75 | 23.095 | 19.25 | 509.92 | 4 | 3 | 3 |
| Real time, 30 Hz | First | 90.00 | 54.267 | 33.35 | 33.49 | 1,628 | 0 | 0 |
| Real time, 30 Hz | Second | 90.00 | 54.267 | 33.35 | 33.47 | 1,628 | 0 | 0 |

On the bridge revision the uncapped warm lap stalled at row 428. The scored lap stalled at 1856, 2056, 2256 and 2670 for 231, 433, 346 and 202 ms. In the repeat the warm stall took 479 ms and the four scored stalls took 207, 483, 361 and 222 ms. Each event coincided with a World Partition synchronous flush. The initial teleport before travel in the first pair went Critical for 1.24 s uncapped and 1.28 s paced.

On the final build both uncapped warm laps stalled near rows 428 and 628. The scored laps repeated seven Critical stalls in total. The first reached 265, 464, 368 and 253 ms at 1856, 2056, 2256 and 2670. The repeat reached 250, 510 and 249 ms at 1856, 2056 and 2670. These stalls account for all seven core frames longer than 50 ms. The slowest frame was about half a second despite an average above 70 FPS on Fast. The paced trial used the prior bridge revision only.

For two final stalls, render counters resumed on the long frame. The [reader](measure.py) matched an idle draw packet, a long game-thread sample, the CSV flush marker and a synchronous flush between the Critical and recovery events in the same log. On the second launch at 2670 recovery followed one tick later. The reader checked both consecutive full camera frame numbers. The elapsed-time totals include all frames, irrespective of the stall classification.

Each lap spans 1,628 frames. Speed uses two 800-frame straight legs of 2.4 km each. Elapsed time and tails also include the two stationary turns. With the limiter each interval should take 33.33 ms, so exceeding exactly 33 ms is expected. The engine bypasses its tick limiter during fixed-step simulation (`UnrealEngine.cpp`, UE 5.9, lines 3005–3067). Removing fixed-step timing and setting `t.MaxFPS 30` allowed streaming more real time per metre. This separate test uses a scripted camera. It cannot establish hitch-free performance during interactive travel.

### Repeating the bridge comparison

Use the dedicated GTX SSH alias and fresh labels. The first command assumes an empty host playtest directory and a verified local city cook. When updating an installed build, add `--replace` with the previous verified label. Use the same runner throughout. For local rescoring omit the host and reuse options.

~~~powershell
$run = 'tools/regional/r15/gtx/rhi.py'
python -B $run bridgeb dx11 --host $gtx --profiles epic scaled75 noflicker80 minimal80 --effects control both both both
python -B $run real dx11 --host $gtx --replace bridgeb --reuse --paced --profiles minimal80 --effects both
python -B $run gtx dx11 --host $gtx --replace real --reuse --full --launcher --profiles minimal80 --effects both
# After cooking and verifying the final city in the same local playtest location
python -B $run city dx11 --host $gtx --replace gtx --full --launcher --profiles minimal80 --effects both
~~~

Current `--launcher` runs enable grouped woodland and verify it in the log. The full runs above preceded this option. The short screen makes changes during warm-up. The full and paced tests use the assignments returned by `playtest.launch_args(city=True, gtx=True)` at startup and check settings again during warm-up. Benchmark controls include off-screen rendering, CSV profiling, the original route schedules and unchanged streaming settings. Only the paced diagnostic removes fixed-step timing and limits rendering to 30 FPS.

## Renderer choice on the six-triangle dual-target build

**D3D11 SM5 retained the most memory headroom.** At native 1080p Epic TSR, D3D12 SM5 was 1.2% faster on average. All three runs missed a 70 FPS frame budget on 898 of 900 frames. D3D12 SM6 selected the 16-bit wave path but ran more slowly overall. None of these changes alone yielded the sought 10% gain.

The same package ran with three explicit targets. The [opt-in runner](rhi.py) checked the selected RHI, feature level, shader platform, GTX adapter, driver and output resolution. Its first untimed tour on each path ran `ProfileGPU` at Skyline with the profiler UI disabled. The TSR event evidence below is from that tour. Timings come from separate launches without profiling commands. The timed screen covers the six square views, Skyline, RiverBend and the Lafayette approach. GT, RT, GPU and TSR are median milliseconds. Late 70 counts elapsed times over 14.286 ms. The last four columns show route FPS.

| Run | TSR | Effects | FPS | p95 | Worst | GT | RT | GPU | TSR ms | Late 70 | MS01–06 | Skyline | River | Lafayette |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| duala | epic | Default | 55.80 | 23.29 | 29.25 | 1.79 | 6.55 | 16.79 | 6.32 | 898 | 61.49 | 47.48 | 57.18 | 48.47 |
| dualb | epic | Default | 54.38 | 22.08 | 47.58 | 2.68 | 17.79 | 17.45 | 6.93 | 898 | 57.20 | 46.22 | 60.71 | 49.43 |
| dualc | epic | Default | 56.47 | 21.48 | 32.49 | 2.54 | 17.09 | 16.74 | 6.17 | 898 | 59.83 | 47.53 | 63.86 | 50.54 |

| Run | RHI | Shader platform | RejectShading wave size | VALU | Peak local MiB | Minimum budget MiB | Least spare MiB |
|---|---|---|---:|---|---:|---:|---:|
| duala | D3D11 | PCD3D_SM5 | 0 | 32-bit | 1,930 | 3,341 | 1,411 |
| dualb | D3D12 | PCD3D_SM6 | 32 | 16-bit | 3,233 | 3,326 | 93 |
| dualc | D3D12 | PCD3D_SM5 | 0 | 32-bit | 3,258 | 3,326 | 68 |

Memory includes startup and untimed passes. Least spare is the smallest paired difference between positive budget and local use. Each path ran once, with D3D11 first, so small differences could reflect run order. The Windows cook added SM6 support with Nanite and Lumen disabled. It kept the same six-triangle horizon LOD across targets.

- Inputs SHA-256 `9fdccb98e7a1f1f89845130e215d84eb209596df317e8273df565d8cc51efd6f`
- Package SHA-256 `69f39d2e3bfaa464ecf5ac195afbf3d4ca54e0b5f7b7e41bbfb7f038240755a6`

## Input and TSR quality on D3D11

The short target is 70 FPS with margin for a broader test. `epic` and `medium` use native input. `scaled83` means Epic TSR at 83% input, `medium83` means Medium TSR at 83%, and `twothirds` requests 66.667% with Epic TSR. Output and history remain 1080p. All percentages are console settings, subject to internal buffer rounding.

| Run | TSR | Effects | FPS | p95 | Worst | GT | RT | GPU | TSR ms | Late 70 | MS01–06 | Skyline | River | Lafayette |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| duald | epic | Default | 56.04 | 21.64 | 36.37 | 1.81 | 6.71 | 17.00 | 6.42 | 898 | 60.71 | 47.64 | 61.19 | 48.77 |
| duald | medium | Default | 61.60 | 21.43 | 32.96 | 1.82 | 6.50 | 15.24 | 4.54 | 641 | 68.02 | 51.88 | 66.62 | 52.26 |
| duald | medium83 | Default | 74.22 | 17.89 | 26.61 | 1.69 | 5.99 | 12.61 | 3.32 | 273 | 81.88 | 60.30 | 85.29 | 62.32 |
| duald | scaled83 | Default | 67.75 | 18.81 | 33.43 | 1.72 | 5.89 | 13.85 | 4.65 | 364 | 74.02 | 55.43 | 75.88 | 58.28 |
| duald | twothirds | Default | 79.50 | 16.70 | 29.94 | 1.65 | 5.81 | 11.54 | 3.24 | 195 | 89.47 | 65.54 | 87.80 | 65.30 |
| duale | scaled75 | Default | 73.98 | 17.16 | 33.45 | 1.64 | 5.98 | 12.52 | 3.93 | 266 | 81.71 | 60.54 | 84.39 | 62.01 |
| duale | scaled80 | Default | 69.77 | 17.93 | 32.35 | 1.72 | 6.16 | 13.55 | 4.38 | 316 | 76.63 | 57.55 | 76.69 | 59.77 |

Native Medium was 9.9% faster than native Epic in this sample. Lowering input to 83% with Medium improved average FPS another 20.5%, but the moving-sign review found less legible lettering. Epic at 80% fell short of the target. Epic at 75% preserved a four-FPS margin and both wide views still averaged over 60. Even at two-thirds input the two most demanding views stayed below 70.

### Effects at 75% input

Each change starts from Epic TSR at 75%. Shadow reuse enables `r.Shadow.CSMShadowDepthReuse` with interval two, leaving separate dynamic shadows and CSM caching off. GTAO sets `r.AmbientOcclusion.Method` and `r.GTAO.Downsample` to one. Temporal and spatial filters stay on and AO compute remains off. Both switches took effect during the unscored warm-up.

| Run | TSR | Effects | FPS | p95 | Worst | GT | RT | GPU | TSR ms | Late 70 | MS01–06 | Skyline | River | Lafayette |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dualf | scaled75 | control | 73.41 | 17.84 | 35.16 | 1.67 | 5.96 | 12.59 | 3.93 | 275 | 81.84 | 60.51 | 81.37 | 61.16 |
| dualf | scaled75 | shadows | 77.84 | 17.10 | 35.31 | 1.66 | 5.42 | 11.85 | 3.93 | 257 | 88.64 | 63.80 | 88.37 | 62.22 |
| dualf | scaled75 | gtao | 75.62 | 16.78 | 30.95 | 1.65 | 5.96 | 12.31 | 3.92 | 237 | 83.47 | 62.09 | 85.98 | 63.46 |
| dualf | scaled75 | both | 79.18 | 16.77 | 27.00 | 1.70 | 5.74 | 11.78 | 3.91 | 210 | 88.51 | 66.60 | 89.73 | 64.60 |

In MS01 the median SSAO pass took 0.58 ms with 0.04 ms setup. With GTAO enabled the SSAO counter read zero and the four GTAO pass medians were 0.18, 0.14, 0.03 and 0.04 ms for horizon search, spatial filter, temporal filter and upsample. Across the full sample the combined changes cut median shadow depth from 2.22 to 0.76 ms and improved FPS by 7.9%. Neither change removes the need to check shadows and contact shading in motion.

### Rejection test at 80% input

`noflicker80` disables only flicker rejection relative to `scaled80`. `minimal80` also disables resurrection. All other TSR settings stay at Epic. UE 5.9's RejectShading permutation remap forces resurrection when flicker detection is active and forces both features in the 16-bit path. This D3D11 test used 32-bit arithmetic. Disabling both raised FPS by 9.7%, mostly from the first switch. The timing test cannot assess shimmer or recovery of newly revealed detail.

| Run | TSR | Effects | FPS | p95 | Worst | GT | RT | GPU | TSR ms | Late 70 | MS01–06 | Skyline | River | Lafayette |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dualg | scaled80 | Default | 69.84 | 18.13 | 28.19 | 1.70 | 6.06 | 13.60 | 4.38 | 313 | 76.69 | 57.76 | 78.31 | 59.29 |
| dualg | noflicker80 | Default | 75.03 | 17.35 | 27.29 | 1.68 | 5.82 | 12.45 | 3.38 | 246 | 83.09 | 61.32 | 85.50 | 62.67 |
| dualg | minimal80 | Default | 76.61 | 16.98 | 31.07 | 1.64 | 5.91 | 12.20 | 3.15 | 224 | 84.71 | 62.07 | 88.39 | 64.06 |

### Repeats and interactions

With both effects active and input at 75%, the repeat delivered 78.55 FPS against a new 73.78 control. At 80% input the three runs with both effects and all Epic TSR features averaged 74.38, 74.39 and 76.05 FPS. Removing flicker rejection produced 81.04 FPS in the bracketed test. Disabling resurrection as well lifted this to 83.08. That last gain of 2.04 FPS is close to the 1.66 FPS difference between controls. The more reliable change was the 1 ms drop in median TSR time when flicker rejection was disabled.

| Run | TSR | Effects | FPS | p95 | Worst | GT | RT | GPU | TSR ms | Late 70 | MS01–06 | Skyline | River | Lafayette |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dualh | scaled75 | control | 73.78 | 18.79 | 30.99 | 1.66 | 5.77 | 12.51 | 3.94 | 266 | 81.94 | 58.85 | 85.26 | 61.57 |
| dualh | scaled75 | both | 78.55 | 17.31 | 28.18 | 1.68 | 5.55 | 11.79 | 3.93 | 229 | 90.19 | 66.38 | 83.71 | 62.92 |
| dualh | scaled80 | both | 74.38 | 19.34 | 29.91 | 1.67 | 5.70 | 12.32 | 4.36 | 283 | 85.41 | 62.43 | 84.93 | 58.11 |
| dualj | scaled80 | both | 74.39 | 18.35 | 28.64 | 1.67 | 5.67 | 12.40 | 4.38 | 296 | 85.37 | 63.53 | 82.70 | 58.42 |
| dualj | noflicker80 | both | 81.04 | 17.55 | 29.24 | 1.66 | 5.51 | 11.22 | 3.36 | 208 | 93.41 | 65.95 | 93.80 | 63.33 |
| dualj | minimal80 | both | 83.08 | 16.77 | 28.66 | 1.66 | 5.60 | 11.11 | 3.13 | 160 | 95.52 | 69.39 | 93.63 | 65.21 |
| dualj | scaled80 | both | 76.05 | 16.97 | 29.79 | 1.65 | 5.45 | 12.23 | 4.37 | 275 | 85.94 | 63.95 | 85.50 | 61.21 |

### Fast streaming at 80% input

`duali` paired two launches at Epic 80% with both effects and both temporal features on. The first applied `wp.Runtime.OverrideRuntimeLoadingRange -grid=TrunkGrid -range=24000` at tick 9. The second used the normal 180 m. Both kept the eight-cell limit and blocking behavior. At rows 80 and 90 the larger radius had six extra actors and six extra world settings, with no levels loading in either run. Larger coverage could make a cell available sooner even if increasing concurrent loads had failed.

| Range | FPS | p95 ms | Late 70 / 1,628 | Peak local MiB | Scored Critical stalls by row, ms |
|---|---:|---:|---:|---:|---|
| 240 m | 68.39 | 18.43 | 764 | 1,948 | 2056 at 393 |
| 180 m | 65.57 | 20.47 | 756 | 1,898 | 1856 at 177, 2056 at 429, 2256 at 309 |

Each second lap includes every stalled frame. At row 2056, the prior game-thread samples were 341 and 374 ms respectively. The reader additionally accepts one idle draw packet (three calls, ten counted primitives) paired with a zero packet in either order only when all four pass counters are zero on a long frame and the exact Critical, synchronous flush, recovery and matching camera command appear in the log. This pair suggests an improvement in the tail, but the large middle stall persists. The unchanged 180 m setting keeps the comparison consistent.

The uncapped run advances three metres every rendered frame, nominally 90 m/s at a fixed 30 simulation ticks per second. The actual render rate is much higher. This shortens wall time available for streaming. A separate paced test is needed to evaluate travel near real-time 90 m/s.

Sparse read-only GPU samples taken during effects and rejection trials at over 90% utilization showed graphics clocks of 1,830–1,860 MHz, memory at 6,000 MHz and temperatures of 69–76 °C. They do not establish constant clocks throughout any comparison.

## Native TSR on the six-triangle tree build

With 100% input, output and history at 1920 × 1080, **Medium TSR raised the short screen from about 55 to 61.46 FPS**. It still missed a 60 FPS budget on 341 of 900 frames and a 75 FPS budget on 870. The later full-city target is 70 FPS. High ran close to the Epic controls. These experiments leave the packaged defaults unchanged.

The same Medium run averaged 68.46 FPS across MS01–06, 65.00 at the river bend, 49.52 at Skyline and 52.76 on the Lafayette approach. Median GPU time was 15.06 ms against a 13.33 ms target. The render thread also exceeded that budget at p95. On Lafayette alone, p95 reached 7.24 ms game thread, 21.35 ms render thread and 23.82 ms GPU. These can overlap and include waits. Subtracting the game-thread median from the frame budget would overestimate time available for simulation.

| Label | TSR | View | FPS | GT | GT p95 | RT | RT p95 | GPU | GPU p95 | TSR ms | Frame p95 | Worst | Late 60 | Late 75 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| treesf | epic | Core | 54.76 | 1.88 | 4.79 | 6.98 | 16.28 | 17.10 | 23.73 | 6.38 | 24.11 | 30.32 | 520 | 900 |
| treesf | high | Core | 54.98 | 1.91 | 4.38 | 7.25 | 15.13 | 17.53 | 22.41 | 6.41 | 22.66 | 39.22 | 601 | 899 |
| treesf | medium | Core | 61.46 | 1.79 | 4.79 | 6.67 | 15.15 | 15.06 | 21.23 | 4.54 | 21.54 | 38.99 | 341 | 870 |
| treesf | epic | Core | 54.82 | 1.80 | 4.74 | 6.29 | 17.87 | 16.98 | 25.15 | 6.43 | 25.18 | 37.78 | 519 | 899 |

### Separate upscaling diagnostic

At 83% input with Epic TSR, the display and history remained at 1920 × 1080. This one run averaged 66.52 FPS. The river bend reached 76.23 FPS but Skyline and Lafayette remained below 57. It cannot establish how acceptable the image looks in motion.

| Label | TSR | View | FPS | GT | GT p95 | RT | RT p95 | GPU | GPU p95 | TSR ms | Frame p95 | Worst | Late 60 | Late 75 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| treesi | scaled83 | Core | 66.52 | 1.70 | 4.59 | 6.23 | 13.79 | 13.83 | 19.56 | 4.63 | 19.77 | 34.73 | 226 | 615 |

## Method

The [Trees package](DISTANCE.md#changes-to-actual-geometry-and-materials) runs on D3D11 SM5. Each [screen](renderer.py) replays MS01–06 and Skyline in the existing order, then jumps to `BugItGo 23400 -18650 1850 -12 -136 0` at tick 1304, waits 180 ticks and scores 120 ticks of RiverBend. A separate launch scores 220 frames on Lafayette at 90 m/s. This 900-frame sample weights the square and two wide views heavily. It cannot replace a citywide score.

GT, RT, GPU and TSR are medians in milliseconds. The p95 columns and worst frame are also milliseconds. Late counts compare elapsed frame time against 1/60 and 1/75 s. No screenshots run during timing. Each condition has one sample except the Epic brackets. Weather continues advancing at fixed simulation ticks. The test preserves the native [GTX method](README.md#method) except for the named switches.

Only TSR variables in the UE 5.9 `BaseScalability.ini` presets change with quality. The AA group stays at Epic, AA method 4 and dynamic resolution off. On the Trees screen readbacks confirm history 100%, packed history and resurrection enabled. The later dual-target comparisons explicitly vary resurrection. The remaining settings are as follows.

| Preset | History update | Flicker rejection | Rejection AA | Reprojection field |
|---|---:|---:|---:|---:|
| Epic | 3 | 1 | 2 | 1 |
| High | 2 | 1 | 1 | 1 |
| Medium | 1 | 0 | 1 | 0 |

~~~powershell
$screen = 'tools/regional/r15/gtx/renderer.py'
python -B $screen treesf --host $gtx --reuse treese
python -B $screen treesi --host $gtx --reuse treesh --profiles scaled83
~~~

The reuse label identifies the previous verified run on the installed package. In the recorded sequence two additional Fast launches intervened. To repeat the pair directly, reuse the first label in the second command.
