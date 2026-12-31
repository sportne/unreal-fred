# Distance experiments on the GTX 1650 SUPER

These runs use an experimental Development package with runtime controls. The [R16.7 measurements](README.md) cover the unmodified game. Removing whole categories at a distance can expose empty streets and missing silhouettes. A speedup here identifies where to investigate, without establishing an acceptable viewing distance.

## Changes to actual geometry and materials

**The distant tree change showed the clearest improvement in the open Lafayette view.** Its three fixed samples averaged 49.76–52.35 FPS individually, above the 43.37–47.12 control range. The moving samples reached 47.30–48.70 versus 43.96–46.99 FPS. Prepass time fell by about 0.9 ms in both cases. The native tree change alone still fell short of 60 FPS here. The [later renderer tests](RENDERER.md) measured the 70 FPS target over the full unloaded city.

These four packages change one family of assets at a time. All use the control mode with no distance overrides. The first two diagnostic brackets supply four 250 m control launches per fixed view. The moving bracket supplies three control launches. Each new package has three launches on each route. They ran sequentially, so differences in session state remain a confound. The hardware queries in the four variant packages confirmed GPU LODs and instance culling enabled with instance occlusion disabled.

- **Palette** reduced 891 material sections to 113 across 45 LOD2 parts. Typical moving draw calls fell by 762. Median GPU cost and FPS remained inside control ranges.
- **Trees** added one six-triangle LOD with a cap and two upright cards to each of four distant tree assets, switching at 40/1024 screen size. More calls were recorded even as the Lafayette prepass got cheaper.
- **Compact** regrouped 1,269,247 LOD0 triangles within four of 98 district actors. The same 14 of 198 parts remained in actors 0135, 0167, 0174 and 0175, with switch sizes recalculated for the new bounds. Moving primitives fell from 9.73 to 8.88 million and shadow depth from 0.73 to 0.59 ms. Moving GPU time barely changed.

- **Tight** kept 14 triangles and the same atlas and collision for each of the four horizon assets. Two of three upright planes followed the canopy more closely and the top became flat. Prepass time on the approach rose from 3.29 to 3.32 ms. The timing difference was small against repeat variation.

<details>
<summary>Variant medians, ranges and package fingerprints</summary>

Approach is the moving Lafayette pass. Other rows are static. Medians are over launches. Timing columns are milliseconds, including median p95 across launches. RHI primitives are in millions.

| View | Package | FPS | FPS range | GPU | GPU range | p95 | Render | Prepass | Base | Shadow | TSR | Calls | Prim. M |
|---|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Lafayette | probe | 45.81 | 43.37–47.12 | 20.57 | 20.20–21.79 | 27.41 | 9.78 | 3.27 | 5.58 | 0.71 | 6.31 | 5,417.5 | 9.547 |
| Lafayette | palette | 47.66 | 45.97–47.71 | 20.79 | 20.28–20.88 | 25.65 | 10.51 | 3.25 | 5.03 | 0.72 | 6.33 | 4,606.5 | 9.557 |
| Lafayette | trees | 51.38 | 49.76–52.35 | 18.74 | 18.66–18.84 | 22.90 | 9.15 | 2.38 | 4.81 | 0.71 | 6.28 | 5,506.0 | 9.555 |
| Lafayette | compact | 45.45 | 43.00–45.63 | 20.68 | 20.66–21.63 | 27.02 | 10.03 | 3.23 | 5.98 | 0.59 | 6.33 | 5,256.0 | 8.820 |
| Lafayette | tight | 44.58 | 43.74–45.47 | 20.65 | 20.61–20.67 | 29.77 | 10.46 | 3.35 | 5.60 | 0.71 | 6.27 | 5,417.5 | 9.558 |
| Skyline | probe | 43.40 | 40.30–45.06 | 22.08 | 21.30–24.21 | 27.71 | 11.12 | 2.94 | 5.01 | 2.84 | 6.34 | 7,127.0 | 12.829 |
| Skyline | palette | 44.98 | 44.24–46.15 | 21.62 | 21.55–21.73 | 26.15 | 11.67 | 2.96 | 5.03 | 2.35 | 6.41 | 6,332.0 | 12.830 |
| Skyline | trees | 46.00 | 43.99–47.91 | 21.01 | 20.63–23.40 | 24.28 | 9.41 | 2.60 | 4.67 | 2.33 | 6.29 | 7,243.5 | 12.832 |
| Skyline | compact | 44.98 | 43.87–45.82 | 21.47 | 21.25–21.52 | 27.10 | 9.75 | 2.89 | 4.90 | 2.33 | 6.37 | 7,110.0 | 12.294 |
| Skyline | tight | 44.26 | 42.34–45.74 | 21.60 | 21.34–22.45 | 25.43 | 10.28 | 2.96 | 5.04 | 2.33 | 6.32 | 7,122.0 | 12.830 |
| William | probe | 61.93 | 61.53–63.17 | 15.86 | 15.65–16.03 | 17.83 | 6.14 | 1.08 | 2.20 | 2.11 | 6.34 | 2,938.0 | 7.571 |
| William | palette | 62.86 | 62.05–62.92 | 15.91 | 15.79–15.95 | 16.64 | 6.37 | 1.08 | 2.21 | 2.12 | 6.37 | 2,912.0 | 7.571 |
| William | trees | 62.67 | 62.48–63.80 | 15.74 | 15.68–15.80 | 17.13 | 6.44 | 1.06 | 2.18 | 2.10 | 6.29 | 2,990.0 | 7.573 |
| William | compact | 63.47 | 62.81–63.63 | 15.60 | 15.60–15.76 | 17.46 | 6.21 | 1.04 | 2.11 | 2.08 | 6.32 | 2,879.0 | 7.069 |
| William | tight | 62.84 | 62.77–63.27 | 15.77 | 15.68–15.90 | 16.84 | 6.04 | 1.08 | 2.20 | 2.10 | 6.30 | 2,939.0 | 7.571 |
| Approach | probe | 44.60 | 43.96–46.99 | 21.71 | 20.57–21.78 | 27.57 | 10.95 | 3.29 | 5.74 | 0.73 | 6.54 | 5,340.0 | 9.730 |
| Approach | palette | 45.52 | 44.81–45.58 | 21.34 | 21.30–21.75 | 27.28 | 9.67 | 3.30 | 5.39 | 0.85 | 6.55 | 4,578.0 | 9.742 |
| Approach | trees | 47.98 | 47.30–48.70 | 20.23 | 19.97–20.62 | 25.66 | 10.15 | 2.40 | 5.48 | 0.73 | 6.50 | 5,412.5 | 9.745 |
| Approach | compact | 45.02 | 43.26–45.79 | 21.60 | 21.26–21.92 | 27.25 | 10.02 | 3.31 | 5.67 | 0.59 | 6.54 | 5,250.0 | 8.882 |
| Approach | tight | 44.15 | 43.69–45.50 | 21.80 | 21.40–22.18 | 29.27 | 11.03 | 3.32 | 5.91 | 0.71 | 6.49 | 5,344.5 | 9.739 |

| Build | Inputs SHA-256 | Package SHA-256 |
|---|---|---|
| palette | 00e68334fa38e8700a7197ce5cfd4b3776f7482ab5b6b8db8e0f485bd8b0959a | 7e764db0a389fbad01b5c71433ad8def3b087cd9d0ae822843c7767421435174 |
| trees | e01ee0e6b996cf633cac956c8ac158d8ce075139f33da4f0bbb0e3f3c9befae5 | 46c0b0eb91a43c86b837d840fd3e1ae15bb6968a08ca5906f4e98f755a7c27e3 |
| compact | 7ac25189f0c9c27b588a514f531bcfe28931cd4c6c1e09d6d966f207835f7b10 | 4278bd4282f95a93b1f0e272bf0ba83b0c98054ebafae44212350d12bcd2788d |
| tight | f5aa2f96613551d5e75e66f137da564200201ece8f5f0b0898c65cf9d936a8b5 | b4df02cfbd569cb9b38d16f0f944db621c9b5250ec51f686fe74f879d1c1d381 |

Use a new prefix at each verified cook. These commands illustrate the first pair after the diagnostic flight.

~~~powershell
python -B $test palettea --host $gtx --replace probeh --query-instances --modes control control control
python -B $test paletteb --host $gtx --replace palettea --reuse --travel --query-instances --modes control control control
~~~

</details>

## Fast flight and streaming

The 90 m/s flight scores the second 4.8 km lap, including synchronous stalls. These are individual flights. Both tree runs with the standard range and eight loading cells beat the first probe run on average. The first encountered a 243 ms interruption. Neither lowering GPU time nor increasing concurrency alone reliably eliminated that hitch.

| Build | Cells | TrunkGrid | FPS | GPU ms | Prepass ms | p95 ms | Worst ms | Critical near 427 / 2055 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Probe | 8 | Default | 49.38 | 19.87 | 2.36 | 26.35 | 34.77 | No / No |
| Trees | 8 | Default | 52.64 | 18.54 | 1.92 | 23.70 | 243.28 | Yes / Yes |
| Trees, occlusion on | 8 | Default | 52.49 | 18.38 | 1.68 | 24.54 | 248.53 | Yes / Yes |
| Trees repeat | 8 | Default | 51.69 | 18.81 | 1.92 | 25.24 | 37.55 | Yes / No |
| Trees | 12 | Default | 50.92 | 18.88 | 1.92 | 25.82 | 166.95 | No / Yes |
| Trees | 8 | 240 m | 51.91 | 18.80 | 1.92 | 24.46 | 34.72 | No / No |

At 8 cells the OFF / ON / OFF runs reported game-thread times of 166.95 / 169.42 / 11.62 ms at row 2055 and 15 / 15 / 0 additions. The elapsed spikes appeared at row 2056. The first run's paired RHI samples were (6 calls, 20 primitives) then (3, 10). The Fast reader accepts that exact pair under the [same Critical flush guards](measure.py) as the earlier two signatures. The moving Lafayette occlusion sample took 20.25 GPU ms at 47.50 FPS, within the tree control ranges. Its prepass fell to 2.13 ms.

The 240 m TrunkGrid run used the frame 9 override with the configured eight cells. At both frames 80 and 90 the generic actor counter rose from 1,024 to 1,030 and WorldSettings from 189 to 195 with no levels loading. Working set and local GPU peaks including warm-up reached 4,088 and 1,959 MiB versus 4,045 and 1,932 MiB on the first eight-cell tree flight. Range and concurrency trials left the blocking settings unchanged. The launch jump is separate from both laps.

## What the 250 m tests showed

**Trees had the clearest individual effect on the Lafayette GPU time. Buildings accounted for far more draw calls.** Limiting all five groups together took the Lafayette hold from 45.77 / 43.37 FPS in the surrounding controls to 76.63 FPS, with GPU time at 13.03 ms. Skyline reached 55.77 FPS even with the same cuts. William stayed close to its controls.

At Lafayette the tree test took 17.85 ms on the GPU versus 20.65 / 21.79 ms in its controls. It reduced prepass time from 3.25 / 3.30 to 1.79 ms despite removing only about 86,000 of 9.55 million median RHI primitives. Median prepass calls fell from 2,419.5 / 2,436 to 2,352 and base-pass calls from 2,430.5 / 2,444.5 to 2,364. Shadow calls held at 296, shadow time stayed within 0.71–0.73 ms and TSR within 6.31–6.39 ms. This supports a prepass effect, though these counters cannot attribute every draw to an individual mesh.

The separate building test reduced Lafayette calls from an average 5,413 to 2,164. The render thread took 6.55 ms versus 8.78 / 9.25 ms. Simplifying distant materials affected 77 building parts and 1,832 slots at Lafayette, 87 parts and 1,849 slots at Skyline and 80 parts and 1,707 slots at William. Forcing the lowest authored LOD changed 76, 87 and 80 parts respectively. Neither result stood clearly apart from repeat variation. These two tests covered only part of the building population.

Skyline's shadow pass varied from 2.30 to 5.15 ms in the first control pair. GPU clocks and temperature were unavailable. The reported group 0 CPU frequency on Lafayette was 2,291 / 2,001 MHz in the controls and 2,930 MHz with trees limited. Differences in processor state could affect elapsed and render-thread timing. Pass medians can overlap and category effects need not add up.

## Fixed views

Each launch visits three stationary cameras from the [daylight schedules](README.md#method). The first holds the 90 m/s Lafayette approach at tick 353. The second uses the Skyline pose from tick 1124 of the square tour. The third uses the William street camera at tick 353. Each retains FOV 78, native 1920 × 1080 TSR, Epic settings, two 1024 shadow cascades, cascade scale zero and eight concurrent streaming cells.

The game waits 120 ticks at each pose before applying a mode and 70 more before timing 100 frames. Status checks bracket each interval. The mode resets before the next jump. The [reader](distance.py) verifies the pose throughout each capture, checks that level and group counts stay constant across each hold and rejects any recorded additions or removals within it. A single run scores 300 of 1,004 frames. The remaining frames cover startup, movement, settling and status checks.

Distances use the near edge of the component bounding sphere. Large merged meshes may extend well beyond the cutoff. Eligible counts include components whose sphere lies entirely beyond the threshold, excluding those already limited or skipped by the probe. A component may receive a new maximum distance while still close enough to draw. Counts describe loaded candidates before frustum, occlusion and per-instance tests. RHI primitives count repeated draws.

The control records the same populations without changing the components. Each category test tightens distance limits on that group. The combined mode covers buildings, trees, roads, terrain and fixtures, leaving the unclassified group unchanged. Two additional static tests affect only eligible CityBlocks building parts. `simple` assigns an existing opaque material to compatible slots on visual shells. `lowlod` forces the last authored level on parts with multiple levels. Their coverage differs.

## Experimental build

The [distance command](../../../../Plugins/FredLighting/Source/FredLighting/Private/FredDistanceProbe.cpp) is for Windows Development builds. The [harness](distance.py) runs the same executable in each condition of a comparison.

### Reproduction

Start with a verified local package and an empty dedicated playtest directory using the [GTX transfer procedure](README.md#repeat). Each command below assumes the previous one completed. Omit `--host`, `--replace` and `--reuse` to recheck retained captures. To measure a new package in the same directory, name the last verified label with `--replace` and omit `--reuse`. Use short unique labels for new runs.

~~~powershell
$test = 'tools/regional/r15/gtx/distance.py'
python -B $test probea --host $gtx --modes control buildings control
python -B $test probeb --host $gtx --replace probea --reuse --modes control trees roads terrain fixtures all simple lowlod control
python -B $test probec --host $gtx --replace probeb --reuse --meters 125 --modes control trees buildings roads all control
python -B $test probed --host $gtx --replace probec --reuse --travel --modes control trees buildings control trees+buildings all control
python -B $test probee --host $gtx --replace probed --reuse --occlusion 0 1 0
python -B $test probef --host $gtx --replace probee --reuse --travel --occlusion 0 1 0
python -B $test probeg --host $gtx --replace probef --reuse --meters 125 --modes control lowlod control
python -B tools/regional/r15/gtx/measure.py probeh --host $gtx --replace probeg --repeat-flight --allow-streaming-stalls
~~~

- Inputs SHA-256 `005ce0b9f340dd8b9a3bcc124b847f14fc063179c7d3653110b6f36403b8b1d4`
- Package SHA-256 `7d759393fc3e34728bbfbed3a47832d076c3c4b5c132c426344ac1b07e6eb35f`

## Lafayette in motion

The original approach moves at 90 m/s. The game applies the mode at tick 60, checks its status at 215 and 475 and scores ticks 243–462 inclusive. The 220 scored frames retain all elapsed time. The static material and forced LOD modes cannot run on this route.

**Limiting distant trees raised this run to 53.75 FPS against a three-control mean of 45.18.** Prepass time fell from 3.28–3.29 ms to 1.81 ms. Median prepass draws fell from 2,371–2,387 to 2,302. The shadow pass stayed around 0.72 ms and TSR around 6.54 ms. Tree-only still had 206 frames over budget. Limiting both trees and buildings cut calls much further but gave similar elapsed time. The all-group run had 26 late frames and 35 level additions during scoring. Every other run had 39 additions. Across the full 489 frames all seven runs had 79 additions. Four fell after the scoring window in the combined test compared with their timing in controls. At both ends the eligible tree counts matched across conditions, 1,610 before motion and 1,636 afterward. No removal samples were available.

Times below are in milliseconds. The control mean averages the three individual controls. Changes count overrides at the first status check.

### Approach at 250 m

| Mode | FPS | p95 | GPU | Render | Prepass | Base | Shadow | TSR | Calls | Prim. M | Changed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 44.60 | 27.57 | 21.71 | 10.95 | 3.29 | 5.74 | 0.72 | 6.54 | 5,340.0 | 9.730 | 0 |
| trees | 53.75 | 22.42 | 18.37 | 8.24 | 1.81 | 4.23 | 0.72 | 6.54 | 5,076.5 | 9.729 | 2257 |
| buildings | 48.82 | 24.21 | 20.04 | 6.48 | 3.01 | 5.00 | 0.70 | 6.52 | 2,145.0 | 7.826 | 762 |
| control | 46.99 | 26.66 | 20.57 | 7.61 | 3.28 | 5.22 | 0.73 | 6.53 | 5,328.5 | 9.738 | 0 |
| trees+buildings | 53.48 | 22.86 | 18.46 | 8.58 | 1.43 | 5.13 | 0.69 | 6.52 | 1,855.0 | 7.698 | 3019 |
| all | 70.89 | 18.36 | 13.38 | 4.54 | 0.63 | 1.30 | 0.69 | 6.51 | 797.5 | 3.086 | 3718 |
| control | 43.96 | 28.15 | 21.78 | 11.07 | 3.29 | 6.00 | 0.73 | 6.54 | 5,353.5 | 9.719 | 0 |
| Control mean | 45.18 | 27.46 | 21.35 | 9.88 | 3.29 | 5.65 | 0.72 | 6.54 | 5,340.7 | 9.729 | 0 |

## Shorter distances

At 125 m, trees alone reduced the Lafayette prepass to 1.65 ms against 3.36 / 3.29 ms in the controls and lifted the hold to 57.16 FPS. Limiting buildings cut the call count by over 3,400 yet the GPU still took 21.19 ms. The combined test averaged 81.41 FPS at Lafayette and 61.53 at Skyline. William dropped to 57.98 FPS with the combined limit, with a base pass of 3.76 ms versus 2.21 / 2.23 ms. Large gains from cutting distant content on an open vista do not guarantee a gain at sidewalk level.

The 125 m forced LOD test affected Skyline more than Lafayette. Skyline primitives fell from 12.83 to 12.09 million with a GPU median of 21.37 ms versus 21.64 / 21.70 ms. Lafayette moved from 9.55 to 9.38 million primitives with GPU time inside the control spread.

## Instance occlusion

Separate 0 / 1 / 0 runs changed only `r.InstanceCulling.OcclusionCull` at tick 10 on top of the population control. Queries confirmed each setting and `r.CullInstances=1`. The fixed tests and the approach all showed a lower median prepass cost when enabled. On the moving approach the median dropped from 3.29 / 3.36 ms to 2.51 ms. The p95 result fell between the controls. Each enabled condition ran only once. These offscreen logs do not establish visual stability on turns or at disocclusions.

Off columns show both controls. Timings are median milliseconds.

| View | Off FPS | On FPS | Off GPU | On GPU | Off prepass | On prepass |
|---|---|---:|---|---:|---|---:|
| Lafayette | 45.14 / 45.20 | 49.23 | 21.04 / 21.75 | 20.49 | 3.26 / 3.40 | 2.46 |
| Skyline | 43.53 / 43.42 | 45.73 | 22.05 / 22.78 | 21.14 | 2.95 / 2.99 | 2.63 |
| William | 62.90 / 62.10 | 65.80 | 15.89 / 15.96 | 15.19 | 1.08 / 1.09 | 0.71 |
| Approach | 43.94 / 43.69 | 45.68 | 22.31 / 21.87 | 20.78 | 3.29 / 3.36 | 2.51 |

## Coverage and counters

In the 21 launches at 250 and 125 m all fixed holds had zero addition events across 100 reported frames and identical population snapshots on either side. Removal counts were absent. The snapshots cannot exclude every transient change. The D3D11 indirect draw path in UE 5.9 (`D3D11Commands.cpp`, around line 1174) increments the draw count without adding corresponding primitive totals. RHI primitives therefore undercount indirect instanced draws and cannot establish the amount of foliage removed. Draw calls, prepass time and eligible instances provide complementary evidence.

<details>
<summary>Population checks by group and camera</summary>

The table uses the first control at each distance. Far counts spheres wholly beyond the cutoff. Limited counts far components already subject to an effective limit. Straddling spheres cross the cutoff. Large means a radius at least as large as the cutoff. Box far counts retained straddlers whose axis-aligned bounding box lies wholly beyond the cutoff.

| m | View | Group | Components | Far | Limited | Eligible | Eligible instances | Straddle | Large | Box far |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 250 | Lafayette | buildings | 779 | 766 | 5 | 761 | 5,585 | 8 | 223 | 3 |
| 250 | Lafayette | trees | 2,275 | 2,209 | 572 | 1,637 | 333,781 | 59 | 1,597 | 0 |
| 250 | Lafayette | roads | 213 | 192 | 62 | 130 | 130 | 21 | 42 | 5 |
| 250 | Lafayette | terrain | 120 | 108 | 0 | 108 | 108 | 12 | 87 | 3 |
| 250 | Lafayette | fixtures | 463 | 458 | 370 | 88 | 239 | 3 | 0 | 0 |
| 250 | Skyline | buildings | 864 | 699 | 0 | 699 | 5,378 | 22 | 229 | 2 |
| 250 | Skyline | trees | 2,564 | 2,394 | 772 | 1,622 | 335,441 | 77 | 1,738 | 6 |
| 250 | Skyline | roads | 222 | 152 | 38 | 114 | 114 | 31 | 42 | 3 |
| 250 | Skyline | terrain | 111 | 105 | 0 | 105 | 105 | 6 | 87 | 0 |
| 250 | Skyline | fixtures | 526 | 246 | 159 | 87 | 532 | 35 | 0 | 0 |
| 250 | William | buildings | 864 | 682 | 0 | 682 | 5,317 | 31 | 229 | 5 |
| 250 | William | trees | 2,564 | 2,382 | 751 | 1,631 | 335,535 | 78 | 1,738 | 5 |
| 250 | William | roads | 222 | 145 | 36 | 109 | 109 | 35 | 42 | 7 |
| 250 | William | terrain | 115 | 109 | 0 | 109 | 109 | 6 | 87 | 0 |
| 250 | William | fixtures | 526 | 228 | 158 | 70 | 423 | 33 | 0 | 5 |
| 125 | Lafayette | buildings | 779 | 775 | 5 | 770 | 5,634 | 4 | 362 | 2 |
| 125 | Lafayette | trees | 2,275 | 2,237 | 581 | 1,656 | 334,774 | 35 | 1,830 | 14 |
| 125 | Lafayette | roads | 213 | 202 | 62 | 140 | 140 | 11 | 127 | 2 |
| 125 | Lafayette | terrain | 120 | 112 | 0 | 112 | 112 | 8 | 119 | 4 |
| 125 | Lafayette | fixtures | 463 | 462 | 370 | 92 | 253 | 1 | 64 | 1 |
| 125 | Skyline | buildings | 864 | 806 | 0 | 806 | 5,485 | 42 | 387 | 2 |
| 125 | Skyline | trees | 2,564 | 2,488 | 777 | 1,711 | 337,517 | 56 | 2,046 | 17 |
| 125 | Skyline | roads | 222 | 181 | 38 | 143 | 143 | 33 | 138 | 10 |
| 125 | Skyline | terrain | 111 | 105 | 0 | 105 | 105 | 6 | 110 | 0 |
| 125 | Skyline | fixtures | 526 | 446 | 159 | 287 | 998 | 31 | 97 | 8 |
| 125 | William | buildings | 864 | 701 | 0 | 701 | 5,380 | 25 | 387 | 3 |
| 125 | William | trees | 2,564 | 2,431 | 755 | 1,676 | 338,349 | 58 | 2,046 | 1 |
| 125 | William | roads | 222 | 167 | 36 | 131 | 131 | 35 | 138 | 4 |
| 125 | William | terrain | 115 | 109 | 0 | 109 | 109 | 6 | 114 | 0 |
| 125 | William | fixtures | 526 | 279 | 158 | 121 | 909 | 34 | 97 | 0 |

</details>

### Fixed-view comparisons

Each control pair gives the surrounding FPS readings. Other entries show **FPS · median GPU ms · median RHI primitives in millions**. Control means average each measurement before rounding. Each hold covers 100 frames.

| Radius | Mode | Lafayette | Skyline | William |
|---|---|---|---|---|
| 250 m | Controls | 47.12 / 45.85 | 45.06 / 40.30 | 63.17 / 62.15 |
| 250 m | buildings | 50.72 · 19.00 · 7.913 | 47.83 · 20.67 · 11.564 | 63.55 · 15.67 · 7.425 |
| 250 m | Control mean | 46.49 · 20.34 · 9.536 | 42.68 · 22.76 · 12.829 | 62.66 · 15.76 · 7.571 |
| 250 m | Controls | 45.77 / 43.37 | 42.48 / 44.31 | 61.53 / 61.71 |
| 250 m | trees | 53.47 · 17.85 · 9.467 | 47.25 · 20.15 · 12.778 | 63.07 · 15.87 · 7.604 |
| 250 m | roads | 48.05 · 20.07 · 7.892 | 46.41 · 21.24 · 11.857 | 62.45 · 15.94 · 7.568 |
| 250 m | terrain | 45.63 · 20.29 · 7.395 | 44.42 · 21.61 · 11.842 | 62.42 · 15.94 · 7.522 |
| 250 m | fixtures | 43.72 · 21.00 · 8.812 | 45.25 · 21.65 · 12.332 | 61.77 · 16.00 · 7.562 |
| 250 m | all | 76.63 · 13.03 · 3.097 | 55.77 · 17.90 · 8.969 | 63.09 · 15.86 · 7.357 |
| 250 m | simple | 46.20 · 20.20 · 9.548 | 44.52 · 21.71 · 12.830 | 62.51 · 15.92 · 7.573 |
| 250 m | lowlod | 46.36 · 20.62 · 9.557 | 42.97 · 21.96 · 12.785 | 62.07 · 16.01 · 7.573 |
| 250 m | Control mean | 44.57 · 21.22 · 9.553 | 43.40 · 22.08 · 12.828 | 61.62 · 15.94 · 7.571 |
| 125 m | Controls | 47.87 / 45.20 | 45.90 / 42.34 | 63.03 / 62.33 |
| 125 m | trees | 57.16 · 17.20 · 9.487 | 50.66 · 19.33 · 12.272 | 61.80 · 15.94 · 7.604 |
| 125 m | buildings | 46.67 · 21.19 · 7.663 | 48.40 · 20.54 · 10.602 | 63.01 · 15.85 · 7.425 |
| 125 m | roads | 46.93 · 19.76 · 7.862 | 45.99 · 21.38 · 11.837 | 62.13 · 16.02 · 7.566 |
| 125 m | all | 81.41 · 12.24 · 2.756 | 61.53 · 16.23 · 6.878 | 57.98 · 17.36 · 7.328 |
| 125 m | Control mean | 46.53 · 20.89 · 9.550 | 44.12 · 21.91 · 12.831 | 62.68 · 15.95 · 7.571 |
| 125 m | Controls | 45.65 / 44.02 | 44.55 / 44.88 | 62.65 / 61.69 |
| 125 m | lowlod | 46.70 · 20.78 · 9.376 | 45.99 · 21.37 · 12.087 | 62.66 · 15.95 · 7.572 |
| 125 m | Control mean | 44.83 · 20.90 · 9.552 | 44.71 · 21.67 · 12.830 | 62.17 · 15.92 · 7.570 |
