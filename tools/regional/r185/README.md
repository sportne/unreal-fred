# R18.5 · City performance

**Both comparisons are complete.** The [matched DX11 results](results.md) use the same packaged `L_RegionalStream` build `973d63f4536b3e6e` with the revised footbridges and rocks on both PCs. The separate [4090 renderer study](renderers.md) covers DX12, virtual shadows, Lumen and the sustained slowdown at Lafayette. The reviewed build retains the original renderer.

## What matters

| System | Profile | Stationary core FPS | p95 / p99 ms | Over 16.67 ms | Outward FPS |
|---|---|---:|---:|---:|---:|
| GTX 1650 SUPER | GTX | 84.36 | 15.24 / 16.00 | 2 / 1,600 | 107.96 |
| GTX 1650 SUPER | Native | 55.54 | 22.25 / 26.72 | 966 / 1,600 | 65.50 |
| RTX 4090 | GTX | 261.67 | 5.87 / 7.22 | 0 / 1,600 | 355.50 |
| RTX 4090 | Native | 203.89 | 7.74 / 9.42 | 0 / 1,600 | 263.82 |

Keep the GTX profile on the smaller system. Market Square averaged 93.08 FPS across six views, but the skyline reached only 67.44 FPS and one Glide view reached 68.61. The two late core frames occurred at Lafayette. Native input missed the 60 FPS budget on 60% of the core sample. The 4090 has ample room **at 1080p on the existing renderer**. These measurements do not forecast the cost of new lighting effects or activity.

Both PCs completed two 4.8 km laps in a single flight session at 89.97–90.00 m/s and two 12 m camera walks at 1.50 m/s. No scored travel frame exceeded 36 ms. The immediate camera jump to the flight start still cost about 1.3–1.4 s. At the next travel review, investigate preloading destinations before instant jumps. The 30 Hz diagnostic measures streaming stability at these speeds. It cannot demonstrate 60 FPS while moving.

The 16 matched scene and lighting pairs showed no meaningful visual divergence. They cover Market Square, Skyline, Lafayette and the Falmouth rocks in clear daylight, at dusk, under overcast skies and at night. Capture these outside the timing runs. The largest rock still looks a little soft.

## Comparison design

- Compare **whole PCs** on the same profile. The GTX 1650 SUPER uses an i7-10700F. The RTX 4090 uses an i9-14900KF. Their processors, drivers and background workloads differ.
- Compare **profiles** within a PC. Both output 1920 × 1080 with TSR, DX11/SM5 and eight simultaneous cell loads. The [GTX launcher](../r15/profile.md) uses 1536 × 864 input, cheaper TSR settings, alternating shadow updates, half-resolution contact shading and grouped woodland beyond 1 km. The native control uses 1920 × 1080 input and the original woodland. This comparison cannot isolate resolution alone.
- Separate stationary throughput from travel. Keep the fast flight at 90 m/s of real elapsed time and the walks at about 1.5 m/s. Check distance against elapsed time and retain loading pauses. An engine timestep of 1/30 s alone cannot enforce a wall-clock speed. The existing full-suite commands include frame-stepped movement and are unsuitable for this comparison.
- Startup is engine initialization and the map load within it. Each visit starts a new process. No OS or driver caches were cleared. Before any camera movement the first game launch took 9.16 s on the GTX and 8.63 s on the RTX, including 7.44 s and 6.48 s for the city map. These were fresh processes with normal caches. The stationary process medians appear in the results.
- The initial full-suite attempt advanced 3 m per rendered frame without a real-time limiter. All such movement was excluded. Only separately launched stationary Square and Outside captures were reused. Six new holds sampled the city, William, Glide and Lafayette. The controls share identical cuts and scoring windows. The two profiles ran in separate sessions. An 80-frame settling interval is shorter in real seconds on the faster PC. No scored stationary frame reported a completed level addition or a streaming flush. The earlier 14,116-frame aggregate mixed movement and stationary samples and is not comparable.

## Repeat the measurement

Start with the [verified two-map playtest](../baseline/README.md#reviewed-package) and an empty, dedicated `FredPlaytest` folder on the approved host. Set `$gtx` to its SSH alias. Use fresh short labels. Run from the project root. The first command installs the package. The others reuse that exact installation. The owner must explicitly request any run on the daily driver.

```powershell
python -B tools/regional/r185/still.py base --host $gtx
python -B tools/regional/r185/still.py nat --host $gtx --replace base --native
python -B tools/regional/r185/walk.py walk --host $gtx --replace base
python -B tools/regional/r15/gtx/rhi.py fast dx11 --host $gtx --replace base --reuse --paced --profiles minimal80 --effects both
python -B tools/regional/r185/reference.py refs base --host $gtx
python -B tools/regional/r185/metrics.py base nat
```

For a matched 4090 comparison, use the approved reference alias and distinct labels, add `--reference-4090` to each of the five capture commands, and append `--rtx <reference-launcher> <reference-native>` to the local metrics command. The paired scorer verifies each stored schedule, camera positions, package identity, profile, hardware, driver and unique capture IDs. Check the initial placement delay separately from travel. Keep the summary and retire the temporary game and captures after review.

## Separate renderer trials

The normal game stays on DX11/SM5. The [experimental cook](cook_sm6.py) builds both SM5 and SM6 shader libraries, distance fields, both shadow paths and ray tracing support in a temporary project under `Saved/R185SM6`. The same two maps, assets and native plugin sources enter both renderer tests. Use that cook’s DX11 run as the control because the additional shader and mesh data can affect either path. The earlier DX11 comparison used the ordinary game.

Use the following commands only for a requested renderer study. The first creates the temporary build and the second checks the schedule offline. The remaining captures require explicit authorization to use the RTX 4090, its assigned SSH alias in `$reference` and the usual empty playtest location. No editor is required.

```powershell
python -B tools/regional/r185/cook_sm6.py
python -B tools/regional/r185/dx12.py dx11 dx12 dx11q base gi refl vsm allsw allhw
python -B tools/regional/r185/dx12.py dx11 dx12 dx11q base --host $reference --install
python -B tools/regional/r185/dx12.py gi refl vsm allsw allhw --host $reference
python -B tools/regional/r185/dx12.py allsw allhw --suffix hold --host $reference
python -B tools/regional/r185/dx12.py base --suffix end --host $reference
python -B tools/regional/r185/dx12_score.py fxdx11 fxdx12 fxdx11q fxbase fxgi fxrefl fxvsm fxallsw fxallhw fxbaseend fxallswhold fxallhwhold --save
```

Each main process visits 15 fixed cameras. After the opening warm-up, each cut has 144 settling frames, 96 measured frames and 16 more before the next cut. The separate `hold` diagnostic stays at Lafayette-300 for 2,400 frames after Skyline. Every frame of the scored windows contributes to total elapsed time. The [scorer](dx12_score.py) checks the actual camera on every frame, resolution, shader model, hardware, settings, manifest and capture identity. Per-camera comparisons exclude a pair if either run shows level additions, missing addition counts or a loading flush in that window. It flags disjoint or unavailable GPU budget ranges. Preserve those frames in the totals.

Still captures and the MS01 GPU profile come after all measurements. Verify shading and shadow passes in the [GPU event tree](features.py). Settings alone can request an unavailable path. One profile confirms that view, and static holds favor shadow caching. These trials cannot predict moving performance.
