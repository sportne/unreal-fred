# R8i · Regional performance reference

The [combined city](../baseline/README.md) incorporated R8i at `d2919d66` and kept Market Square as startup. Use `python -B tools/regional/playtest.py play --city` today. The R10 review verified the historical standalone builds, since retired. These figures apply to the [original region](README.md#regional-coverage) before the later buildings, surface work and [optional GTX profile](../r15/profile.md).

## GTX comparison

R8i combined R8b tree rendering and settings, R8d local trunk collision and R8g streamed terrain. It added 71.14 MiB to R8b. The Windows Development package `R8i-323d2031c3d3b3c2` contained 41 files totaling 1,726,780,545 bytes. No [R9 prototype](R9.md) placements were included.

The historical test used UE 5.9, DX11, GTX 1650 SUPER 4 GiB, i7-10700F and 16 GB RAM. Both builds ran windowed at native 1920 × 1080 TSR. Rendering was uncapped with 30 Hz simulation steps. Run each route twice, switching from control to trial and back in reverse order. Match poses after warm-up. Divide total frames by elapsed time and count frames over 1/60 s as late. Each pair below reads **R8b / R8i**. The two stress flights reached 369 and 600 m/s in simulation.

| Routes | Frames each | FPS | Late frames | p99 ms | Worst ms |
|---|---:|---:|---:|---:|---:|
| All eight | 5,432 | 71.14 / 75.89 | 260 / 53 | 20.63 / 16.55 | 37.21 / 22.15 |
| Six local | 4,160 | 72.39 / 76.88 | 86 / 37 | 17.84 / 16.36 | 23.57 / 20.52 |
| Two stress | 1,272 | 67.34 / 72.83 | 174 / 16 | 34.78 / 17.39 | 37.21 / 22.15 |
| Separate 90 m/s flight | 1,628 | 67.04 / 70.79 | 208 / 90 | 19.50 / 17.72 | 24.91 / 20.21 |

Time over budget fell from 835 to 89 ms. Median GPU time fell from 14.09 to 13.30 ms. Peak local GPU memory including warm-up rose from 1,575 to 1,611 MB. The stress flights had full event coverage. Additions rose from 120 to 684 as peak body creation fell from 29.24 to 5.47 ms. Local runs had gaps in event counters. Removals needed separate probes.

Recheck the riverbank (17 → 20 late frames out of 480 despite 66.23 FPS), a recurring 22 ms woodland frame, tree and road transitions and the C320 downhill slip. These one-player results cannot predict a densely populated city.

## Trees and shadows

At 1080p Epic on 21 December 2026, six warmed R7 flights averaged 4.36–6.60 FPS. Woodland's median GPU time was 241 ms, mostly depth and base shading. In a matched R8 repeat, hiding detailed generated trees raised woodland from 4.44 to 37.54 FPS. Moving the switch from 750 m horizontal to 150 m in 3D with a 200 m cutoff yielded 26.16 FPS but exposed solid angular crowns across the river.

The [baker](../trees/intermediate.py) projects the four original shapes, bark and foliage into a shared 2048² atlas. [R8a](../trees/ue_intermediate.py) restored shadows and branching at 110–550 m using three crossed cutouts and a shallow cap, 14 triangles in all. [R8b](../trees/ue_horizon.py) extended these to the horizon. Full trees switch at 70 m from the stem in 3D and cull at 80 m. The eight authored Market Square trees stay intact. Check both directions across 70 m for changes in crown shape and brightness.

R8b reduced `r.TSR.History.ScreenPercentage` from 200 to 100, kept input and output at 1080p, set `r.Shadow.CSM.MaxCascades=2` and `r.Shadow.MaxCSMResolution=1024`. Riverbank shadow depth fell from 8.14 to 2.83 ms with softer leaves. Woodland, downtown and riverbank averaged 67.94, 67.33 and 66.02 FPS. A tighter 2 ms streaming update budget with registration granularity 1 worsened slow frames.

## Trunk collision

In R8c traces, creating and clearing bodies took about 91% of game-thread level updates. Match elapsed frame time to the preceding tick's exclusive CPU scopes after checking the offset in Insights. Disabling trunk collision cut time over budget by 85% across the two stress flights but allowed walking through trees.

[R8d](../trees/ue_collision_stream.py) achieved a similar reduction (318.7 → 47.3 ms) with all 337,813 cylinders intact. The 150 m grid selects cells within 180 m of the streaming source. The 4,096 groups each occupy a finest-level cell with at most 316 trunks. The separate visual grid uses 600 m cells and a 1 km range. Distant vehicles and AI need their own collision strategy.

Check serialized bounds and cooked assignments. Hidden instances can report empty bounds after a cold reload. Tightening 410 component bounds by up to 0.273% left cylinder radii intact. Of 23,524 capsule approaches to 5,881 sampled trunks, terrain blocked 540. All hit on retry without terrain and each trunk had two unfiltered hits. All 8,764 overlaps and 38 packaged teleport probes passed. Restore `Walk` after `BugItGo` before testing actual pawn stops, reversals and arrivals.

Measure delay separately. A 900 m/s diagnostic hit 162 ms and critical streaming. Wider loading ranges and higher concurrency still left stalls. On one matched 90 m/s comparison, peaks fell from 28.62 to 21.55 ms, with critical streaming only during positioning.

## Terrain and curbs

C314 and C320 account for 1,059,788 triangles, 48% of regional terrain. [R8e](ue_terrain_batch.py) assigns whole triangles to 250 m squares by centroid. Copy full-precision UVs and original LOD settings. Default half precision changed all 772,846 UV-mapped triangles. Splitting collision changed walkability at two points despite matching distances. Keep the original continuous collision under the visible sections.

- [R8g](ue_terrain_stream.py) streams 120 visual sections within 1 km. A 252 m grid accommodates triangles crossing the cuts. The 30 persistent [backdrop patches](terrain_backdrop.py) use a 10 m lattice without collision or shadows. Include water and riverbed in the [Unreal transfer](ue_terrain_backdrop.py). A land-only fit filled the river from above.
- R8h mode keeps the same sections resident without a backdrop. Use it as a visual fallback if distant roads shift too much. In a three-way test R8b / R8g / R8h averaged 71.31 / 74.97 / 74.66 FPS. R8g used 153 MB less peak process memory and 59 MB less GPU memory than R8h, though both exceeded R8b.
- Keep detailed curbs. The [R8f reducer](curb_reduce.py) removed 44.9% of curb and gutter triangles for only 1.35 FPS at the 15 m/s crossing and added 43.34 MiB. Vertical edge errors within 1 mm hid interior changes up to 16.44 mm and visible shading seams on slopes.

All sections loaded and unloaded across eight stops. Check object counts separately after collection. The C320 overhead view differed most from R8b (0.43% of pixels by at least 16 channel levels). MS01–MS06 matched corrected R8g within one channel level. Recheck distant street edges in motion. The two slope probes at Unreal cm `(-125002,73847,2995)` and `(-34293,-150000,-780)` matched after restoring continuous collision. In both builds the pawn briefly lost ground farther downhill and returned about 60 cm to one side.

For broader natural areas, [Unreal Landscape](https://dev.epicgames.com/documentation/en-us/unreal-engine/landscape-technical-guide-in-unreal-engine) offers heightfield components with local detail levels. A switch under urban blocks would require rebuilding and verifying precise joins at streets, steps and ramps.

For offline curb trials use a separate R8perf project in the local R8f directory. Run [ue_curbs.py](ue_curbs.py) as an Unreal commandlet with `R8F_MODE=dump`. Clear that variable for system Python with NumPy. Run `ue_curbs.py convert`, `curb_reduce.py` on C314.npz and C320.npz, then `ue_curbs.py pack`. Preserve triangle order. Use commandlet modes `install` and `verify` in separate processes before cooking.

## Current Fast route

[Fast](fast_flight.py) advances 3 m per tick, 800 ticks each way on the 2.4 km path. At 30 Hz this represents 90 m/s. Uncapped wall-clock travel can be much faster. Discard the first lap and score the second. Use the short command files in `Engine/Binaries/Fast90` to stay under Unreal's command-line limit. Compare positions and directions including turns against the expanded `timeline`. Re-run both builds with identical scheduling and sky progression. See the [paced test](../r15/profile.md#fast-at-real-time-speed) for actual travel speed.
