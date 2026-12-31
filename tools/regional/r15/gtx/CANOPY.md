# Distant trees and other costs on the GTX 1650 SUPER

**Keep the existing distant trees.** None of the [three alternatives](../../trees/experiment/README.md) beat the same-game control across the city. Grouping trees did help on one long approach. Five matched Lafayette launches averaged 68.58 FPS for Groves against 66.50 for the control. On Glide, Groves reached 65.45 FPS. That was 2.58 FPS below the trial control but only 0.77 below the original game at 66.22. The two controls differed by 1.81 FPS, so the size of the Glide effect is uncertain. There is no reliable citywide gain. The [projection study](../../trees/experiment/README.md#how-far-the-trials-reach) shows how much canopy each treatment can affect.

**Hiding the persistent tree layer raised citywide FPS by 2.9%.** Off is a diagnostic. The original foreground trees remain, but distant cover disappears. On the full suite the average elapsed saving was 0.35 ms per frame. Mean GPU savings were 0.37 ms citywide, 1.43 ms on Lafayette, 0.62 ms on Skyline, 0.52 ms on Glide and 0.04 ms across the walks. These are net differences including newly exposed surfaces. The potential benefit is concentrated on long views.

## Full daylight comparison

Each row is one 41-launch suite from the same Windows Development package. All use the unmodified GTX startup settings, including 80% TSR input and 1920 × 1080 output. The main score uses 14,116 frames across 39 core launches, including every stall. Outward is separate. The last column checks sensitivity to the accelerated Fast route by omitting that whole route. FPS is always scored frames divided by elapsed seconds.

| Mode | Core | Walks | MS01–06 | Lafayette | Skyline | Glide | Fast | Outward | Core except Fast |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sprite | 80.68 | 88.56 | 95.84 | 66.57 | 68.77 | 66.34 | 70.60 | 111.26 | 84.29 |
| Groves | 80.64 | 88.68 | 95.01 | 68.68 | 69.54 | 65.45 | 70.83 | 110.32 | 84.14 |
| Control | 81.18 | 88.67 | 95.08 | 66.65 | 69.11 | 68.03 | 71.21 | 111.46 | 84.74 |
| Directional | 80.19 | 88.70 | 94.77 | 65.01 | 68.28 | 66.39 | 69.37 | 109.47 | 84.12 |
| Off | 83.54 | 88.99 | 95.76 | 74.26 | 72.14 | 70.56 | 74.65 | 110.89 | 86.64 |

The next table gives core elapsed frame times in milliseconds, late-frame counts against two frame budgets, and the count and combined elapsed time of the verified synchronous streaming stalls on Fast.

| Mode | p95 | p99 | Worst | Late 70 | Late 60 | Fast stalls | Stall ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sprite | 16.06 | 21.43 | 426.23 | 2048 | 556 | 8 | 2284.56 |
| Groves | 16.54 | 21.78 | 448.32 | 2068 | 673 | 6 | 1892.62 |
| Control | 15.86 | 21.58 | 451.56 | 1917 | 538 | 6 | 1972.62 |
| Directional | 16.38 | 21.32 | 429.86 | 2252 | 618 | 8 | 2346.18 |
| Off | 15.18 | 19.77 | 501.26 | 1141 | 385 | 8 | 2844.94 |

GT and RT are median game- and render-thread times. GPU and pass columns are arithmetic means in milliseconds. Both combines prepass and velocity. A dash marks an absent GPU velocity scope and zero observed velocity draws across all 14,116 rows. Sums use unrounded values. GPU scopes and thread times can overlap.

| Mode | GT | RT | GPU | Prepass | Velocity | Both | Base | Both + base | Shadow depth | TSR | Velocity draws |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sprite | 1.89 | 5.40 | 12.27 | 1.25 | 0.23 | 1.49 | 3.42 | 4.91 | 1.02 | 3.19 | 32.10 |
| Groves | 1.94 | 5.57 | 12.27 | 1.41 | — | 1.41 | 3.50 | 4.91 | 1.05 | 3.18 | 0.00 |
| Control | 1.90 | 5.40 | 12.18 | 1.44 | — | 1.44 | 3.42 | 4.85 | 1.03 | 3.18 | 0.00 |
| Directional | 1.90 | 5.48 | 12.32 | 1.26 | 0.25 | 1.51 | 3.47 | 4.98 | 1.03 | 3.19 | 31.92 |
| Off | 1.90 | 5.24 | 11.82 | 1.28 | — | 1.28 | 3.34 | 4.61 | 1.02 | 3.17 | 0.00 |

The full suites ran sequentially in the order shown. Off ran after the supplemental probes. The original delivered game repeated at 80.38 FPS and the trial control at 81.18. Build and run order can both contribute to that difference. Small citywide gaps do not establish a reliable ranking. Each realistic candidate and the control have five matched Lafayette launches, combining the initial short screen, its reverse-order repeat and three daylight launches. These gave 65.36–67.45 FPS for Sprite, 68.14–69.08 for Groves, 66.23–67.06 for control and 64.37–65.93 for Directional. Three Groves and one Sprite launch included 39 level additions instead of 35. The extra control screens below show additional drift.

## How much the persistent canopy costs

One experimental Development game (`7ed2d4309543aad8`) ran every mode. The original foreground trees stayed in place. The [trial command](../../trees/experiment/Canopy.cpp) operated on 337,813 instances in 1,597 original components, checking the original components before and after scoring. Off hid this entire proxy layer. Cut capped only these instances at 250 m. Both are diagnostic. The earlier component-distance probes also target other vegetation, and act on component bounds instead of individual trees.

Use the **1.43 ms mean GPU saving on Lafayette from the full comparison** as the main estimate. The short screen suggested 1.57–2.35 ms against the surrounding controls. Its upper estimate depends on a slower closing control at 63.35 FPS. The per-instance cap saved 1.07–1.85 ms. On the 1,260-frame screen, removing the layer saved 0.56–0.68 ms. This is the observed net change after removing the proxies, including any extra work on surfaces they had obscured. The 2.88 FPS spread between Lafayette controls limits what a single run can establish.

The first seven numeric columns give FPS in run order. The final three are Lafayette mean GPU times in milliseconds.

| Mode | Screen | Lafayette | Skyline | RiverBend | JQGrove | MS01–06 | WilliamWalk | GPU | Depth | Base |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Control | 86.00 | 66.23 | 69.40 | 94.55 | 129.34 | 95.86 | 80.76 | 14.97 | 2.34 | 5.58 |
| Sham | 86.17 | 64.77 | 69.56 | 96.96 | 128.30 | 95.82 | 82.95 | 15.19 | 2.35 | 5.71 |
| Sprite | 86.80 | 67.12 | 68.97 | 96.11 | 127.57 | 95.11 | 84.42 | 14.92 | 1.81 | 5.09 |
| Directional | 85.71 | 65.93 | 68.66 | 91.26 | 127.55 | 96.44 | 80.94 | 15.09 | 1.82 | 5.26 |
| Groves | 86.99 | 68.69 | 70.04 | 88.00 | 128.26 | 96.61 | 83.59 | 14.41 | 2.26 | 4.79 |
| Batched | 85.93 | 67.43 | 69.04 | 90.86 | 126.81 | 94.73 | 82.55 | 14.71 | 2.26 | 5.31 |
| Off | 90.48 | 74.40 | 71.97 | 100.38 | 127.81 | 95.94 | 88.22 | 13.40 | 1.82 | 4.68 |
| Cut | 87.27 | 70.50 | 71.48 | 92.03 | 126.11 | 95.88 | 81.73 | 13.90 | 1.88 | 5.20 |
| Control | 85.24 | 63.35 | 69.31 | 95.47 | 128.55 | 95.66 | 81.44 | 15.75 | 2.34 | 6.10 |

Sham re-registered the originals with the same meshes. The [two grouping modes](../../trees/experiment/Groves.inl) both replaced 733 components. Their 69,538 pairs and 198,737 singles would use 268,275 proxies if every tree were in the distant range. The switch is at 450 m, with 12 m overlap and 8.338 m maximum center offset. New groups were checked at creation only. Groves registered 2,199 new components including 733 proxy batches. Batched registered 1,639 including 173 proxy batches. Median Lafayette draw calls fell from 6,391 to 5,562 with larger batches, but Groves was faster in this screen. We selected Groves for the full suite. Grouping took 495–510 ms during warm-up, excluded from timing. A runtime grouping step of that duration would visibly stall play.

Sparse samples taken between these nine launches showed 57–60 °C, 405 MHz graphics, 5,000 MHz memory and 0–1% GPU utilization. They show idle conditions only. The game used driver 617.24 and UE 5.9.0-61469031.

## Why the prepass result is misleading on its own

The two replacement meshes saved about half a millisecond of prepass time on moving Lafayette. They also introduced 35 velocity draws per frame on average. With `r.VelocityOutputPass=0` and `r.EarlyZPass=3`, geometry that needs velocity can write depth in the velocity pass. The sum of the two scopes rose slightly. The base pass varied enough to obscure much of this difference in total GPU time.

The NoVel diagnostic set `r.Velocity.EnableVertexDeformation 0` at tick 38, before the canopy change at tick 60, and verified it at tick 69. This affects all vertex deformation in the scene. It removed the extra draws but increased prepass work again. The FPS effect changed sign between launches for both alternatives. There is no consistent case here for using the global override.

Each pair below gives the first moving Lafayette screen and a separate reversed run of the same 220 scored frames. Times are arithmetic means in milliseconds. Calls count velocity draws only. A dash means that the GPU velocity column was absent. The comparison sums assume no velocity pass only when the separate draw counter was present and zero on every scored frame. The sums are indicators of work across related scopes. They are not additional times to add to total GPU time.

| Mode | FPS | Calls | Prepass | Velocity | Both | Both + base | GPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Control | 66.23 / 66.35 | 0 / 0 | 2.34 / 2.36 | — | 2.34 / 2.36 | 7.92 / 7.75 | 14.97 / 14.91 |
| Sham | 64.77 / 66.22 | 0 / 0 | 2.35 / 2.35 | — | 2.35 / 2.35 | 8.05 / 7.82 | 15.19 / 15.01 |
| Sprite | 67.12 / 66.53 | 35.43 / 35.23 | 1.81 / 1.82 | 0.68 / 0.68 | 2.49 / 2.50 | 7.58 / 7.72 | 14.92 / 14.92 |
| Directional | 65.93 / 65.93 | 34.79 / 35.14 | 1.82 / 1.82 | 0.74 / 0.74 | 2.57 / 2.56 | 7.83 / 7.92 | 15.09 / 15.21 |
| Groves | 68.69 / 68.14 | 0 / 0 | 2.26 / 2.26 | — | 2.26 / 2.26 | 7.05 / 7.01 | 14.41 / 14.53 |
| Batched | 67.43 / 66.77 | 0 / 0 | 2.26 / 2.28 | — | 2.26 / 2.28 | 7.57 / 7.78 | 14.71 / 14.70 |
| Control NoVel | 66.31 / 66.50 | 0 / 0 | 2.34 / 2.36 | — | 2.34 / 2.36 | 7.78 / 7.85 | 15.08 / 14.96 |
| Sham NoVel | 65.79 / 66.26 | 0 / 0 | 2.34 / 2.35 | — | 2.34 / 2.35 | 7.83 / 7.81 | 14.90 / 14.94 |
| Sprite NoVel | 64.44 / 67.86 | 0 / 0 | 2.18 / 2.19 | — | 2.18 / 2.19 | 8.12 / 7.41 | 15.34 / 14.69 |
| Directional NoVel | 67.05 / 65.37 | 0 / 0 | 2.23 / 2.23 | — | 2.23 / 2.23 | 7.64 / 7.78 | 14.82 / 15.32 |

The two renderer queries ran on a separate normal control, every NoVel screen and every reversed launch. The extra control measured 65.30 FPS on Lafayette. Each 489-frame launch recorded 79 level additions. The scored window contained 35 except for the first Sham NoVel and the reversed Groves and Sprite passes, which included 39 each. This variation can affect comparisons of short elapsed times.

## Repeat on the delivered city

The [original profile](../profile.md) repeated at **80.38 FPS** against 80.62 previously. Of 14,116 daytime core frames, 2,226 took longer than 1/70 second and 655 took longer than 1/60. The 95th percentile was 16.49 ms and the 99th was 21.47 ms. Seven accelerated Fast stalls lasted 207–486 ms. These are included. The [timing method](#how-to-repeat-the-measurements) uses scripted movement and is independent of visual capture.

GPU and pass columns are arithmetic means in milliseconds. The core counters had all 14,116 samples each. Rows overlap. Outward is separate.

| 38a1 route | Frames | FPS | GPU | Base | Prepass | Shadow depths | TSR | Motion blur | Postprocessing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Core | 14,116 | 80.38 | 12.31 | 3.52 | 1.44 | 1.04 | 3.18 | 0.45 | 0.34 |
| Walks | 1,920 | 88.68 | 11.28 | 2.90 | 1.07 | 1.06 | 3.19 | 0.46 | 0.33 |
| MS01–06 | 960 | 95.45 | 10.47 | 2.27 | 0.99 | 1.34 | 3.11 | 0.27 | 0.33 |
| Lafayette | 660 | 65.72 | 15.10 | 5.54 | 2.35 | 0.48 | 3.21 | 0.49 | 0.37 |
| Skyline | 160 | 69.25 | 14.45 | 4.54 | 2.61 | 1.15 | 3.14 | 0.29 | 0.34 |
| Glide | 720 | 66.22 | 15.09 | 4.81 | 2.48 | 1.27 | 3.23 | 0.48 | 0.35 |
| Fast | 3,256 | 70.63 | 13.62 | 4.48 | 1.74 | 0.77 | 3.20 | 0.46 | 0.36 |
| Outward | 2,160 | 111.48 | 8.97 | 1.59 | 0.70 | 0.92 | 3.10 | 0.27 | 0.33 |

TSR changed little from the quickest to the slowest routes. Base and prepass varied much more with the view. Other core pass means included buffer uploads at 0.41 ms, translucent lighting at 0.24, reflections at 0.21, deferred lighting at 0.14 and shadow projection at 0.12. The four GTAO stages averaged 0.14, 0.16, 0.04 and 0.04 ms. The renderer's Postprocessing counter here is a single named scope.

### Checking the Fast stalls

All elapsed frames stay in the result. At CSV row 2256 of the second Sprite flight the draw calls and counted primitives were explicitly zero on two consecutive samples. The 321.28 ms frame also had four zero GPU passes. The previous game thread sample reached 251.12 ms, and the previous CSV event recorded a synchronous load. [The canopy reader](canopy.py) accepts this additional idle signature only with both long samples, the exact CSV flush event and the [standard checks](measure.py) for a matching Critical transition, flush, recovery and full camera frame number. Missing counters, a cancelled load or only a match on the wrapped three-digit frame number fail the [regression checks](canopy_test.py).

## What the original game spends on distance

These comparisons use city `38a1a3851fe77d73` and the original [GTX profile](../profile.md). They hide distant geometry for diagnosis. That can leave roads, hills or blocks missing. It also changes occlusion. These numbers do not predict the gain from a visually acceptable replacement.

Trees produced the largest single improvement on the moving Lafayette approach. Applying a 250 m component cap to vegetation raised FPS from 66–67 to 75. Mean GPU time fell by about 1.6 ms. The prepass saved 0.56 ms, the base pass about 0.90 ms and deferred command building about 0.28 ms. TSR stayed within 3.17–3.19 ms in the three runs. The tree probe tightened 2,257 components. At the first status check, 1,610 components with 333,277 instances were entirely beyond the threshold and eligible for culling before visibility tests. The canopy-only diagnostics below isolate the four persistent tree assets more closely.

Roads were the next strongest single change. Distant buildings accounted for many more draw calls. Their cap dropped median calls from 5,308 / 5,343 to 2,139 on the moving approach, while FPS stayed between controls. Removing all five groups together saved about 5.8 ms per frame there, considerably more than the sum of their individual elapsed savings. One group's cost depends on what else is visible.

The moving columns give FPS and mean GPU pass times in milliseconds over 220 frames per condition. The three fixed columns give FPS over 100 frames per hold. Each side of a slash is one control launch bracketing the series. Simple and Low LOD apply only to eligible distant CityBlocks building components on the fixed route.

| 250 m probe | Moving FPS | GPU | Prepass | Base | Shadow depth | Fixed Lafayette | Skyline | William |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Control | 67.31 / 66.26 | 14.73 / 14.99 | 2.34 / 2.34 | 5.34 / 5.56 | 0.46 / 0.48 | 73.89 / 74.22 | 69.11 / 68.50 | 83.78 / 84.63 |
| Trees | 75.13 | 13.29 | 1.78 | 4.55 | 0.51 | 83.90 | 73.65 | 88.03 |
| Buildings | 67.11 | 14.87 | 2.00 | 5.67 | 0.52 | 77.95 | 71.73 | 86.97 |
| Roads | 70.49 | 13.86 | 2.05 | 4.55 | 0.66 | 79.89 | 71.08 | 84.22 |
| Terrain | 68.33 | 14.60 | 1.97 | 5.20 | 0.53 | 78.08 | 69.93 | 84.85 |
| Fixtures | 69.36 | 14.38 | 2.22 | 4.91 | 0.56 | 75.09 | 69.82 | 84.24 |
| All five | 108.47 | 9.29 | 0.67 | 1.36 | 0.63 | 130.56 | 85.13 | 90.07 |
| Simple | — | — | — | — | — | 76.05 | 69.18 | 83.04 |
| Low LOD | — | — | — | — | — | 74.37 | 68.78 | 84.40 |
| Second control pair | 66.13 / 66.57 | 15.00 / 14.89 | 2.35 / 2.35 | 5.41 / 5.46 | 0.50 / 0.48 | 71.91 / 74.57 | 68.82 / 68.49 | 85.74 / 86.46 |
| Roads and terrain | 75.34 | 13.10 | 1.70 | 3.71 | 0.88 | 84.20 | 72.07 | 84.48 |

**Roads and terrain together cost about as much as distant vegetation on this approach.** The second control pair surrounded the combined probe. Its base pass saved 1.7 ms and its prepass about 0.65 ms, while shadow depths cost about 0.4 ms more. This points to testing cheaper distant surfaces while preserving the grade and coverage. The benefit did not extend to the William street hold.

The moving series recorded 35 level additions in each scored window except the all-group run, which recorded 34. Each fixed hold reported zero additions and stable group and level populations. Removal counts were unavailable. These short single-factor runs can flag a promising direction. Small differences need repeated comparisons.

## Additional distance checks on the trial game

**On Glide the tree cap helped more than the road and terrain cap.** Seven launches used the standard moving Glide camera and scored all 360 frames of its usual window. The probe applied at tick 60, with status checks at 116 and 497, outside the scored interval. Each launch recorded 10 level additions during scoring, with no removal column. Rows follow launch order. Times are arithmetic mean milliseconds. Only the named component categories received a new 250 m limit.

| Glide mode | FPS | GPU | Prepass | Base | Late 70 |
|---|---:|---:|---:|---:|---:|
| Control | 67.58 | 14.80 | 2.47 | 4.54 | 250 |
| Trees | 73.07 | 13.69 | 2.13 | 4.04 | 91 |
| Roads and terrain | 69.78 | 14.33 | 2.30 | 4.27 | 160 |
| Control | 67.98 | 14.71 | 2.49 | 4.43 | 245 |
| Roads and terrain | 70.02 | 14.28 | 2.31 | 4.19 | 164 |
| Trees | 72.83 | 13.73 | 2.14 | 4.02 | 97 |
| Control | 67.43 | 14.83 | 2.49 | 4.56 | 261 |

### How much vegetation is beyond the cutoff?

Both Lafayette tests still improved when the cap moved out to 1 km. At the first moving status check, 1,508 eligible components containing 319,787 instances lay beyond that distance. Another 178 component spheres straddled the cutoff. Eligibility describes loaded candidates before the renderer applies other visibility tests. Even the 1 m case can retain large components. It also removes some foreground details outside the four persistent tree assets. The [estimated projected sizes](../../trees/experiment/README.md#how-far-the-trials-reach) give useful context for the result.

Each cell is FPS followed by mean GPU milliseconds. Controls bracket the tree series. The moving series had a third control between 250 and 500 m, at 66.91 FPS and 14.60 GPU ms. All moving runs reported 35 level additions during scoring. Fixed holds showed zero additions and unchanged status counts. The late fixed Skyline control had a higher shadow mean, 1.68 ms against 1.24, so use caution interpreting small differences.

| Cap | Moving Lafayette | Fixed Lafayette | Skyline | William |
|---|---:|---:|---:|---:|
| Control | 65.10 / 15.13 | 70.22 / 13.91 | 68.39 / 14.62 | 85.10 / 11.76 |
| 1 m | 77.31 / 12.93 | 89.02 / 11.23 | 86.74 / 11.54 | 94.28 / 10.61 |
| 250 m | 75.16 / 13.29 | 83.79 / 11.93 | 72.87 / 13.72 | 86.14 / 11.61 |
| 500 m | 73.04 / 13.61 | 82.38 / 12.14 | 71.43 / 13.99 | 87.17 / 11.47 |
| 1,000 m | 73.03 / 13.68 | 82.13 / 12.18 | 70.81 / 14.12 | 86.93 / 11.50 |
| Control | 66.30 / 14.99 | 69.47 / 13.95 | 66.54 / 15.05 | 85.54 / 11.69 |

A repeat of the fixtures cap at 250 m gave 68.22 and 66.61 FPS on moving Lafayette. Mean GPU time was 14.68 and 14.91 ms, both within the 14.60–15.13 ms control range. The evidence for a net saving is weak.

### Distant road and terrain materials

The fixed `ground` probe tested a simpler opaque material on eligible road and terrain surfaces beyond 250 m. The game retained geometry. The checks count components with changed slots, which can cover different amounts of visible ground. Less than 60% of eligible road components and 30% of eligible terrain components received replacements. This sample cannot resolve the overall shading cost of [the distant ground](../../trees/experiment/README.md#geometry-beyond-trees).

| Hold | Roads changed / eligible | Road slots | Terrain changed / eligible | Terrain slots | Control GPU ms | Ground GPU ms |
|---|---:|---:|---:|---:|---:|---:|
| Lafayette | 73 / 125 | 395 | 26 / 108 | 26 | 13.61 / 13.91 | 13.44 |
| Skyline | 65 / 112 | 404 | 30 / 105 | 30 | 14.51 / 14.62 | 14.52 |
| William | 63 / 107 | 388 | 30 / 109 | 30 | 11.73 / 11.76 | 11.70 |

### Does the ground saving scale with input pixels?

The first Lafayette hold ran at normal 80% and diagnostic 60% input, with and without the 250 m road and terrain cap, then again in reverse order. Only the two 60% conditions changed input at tick 60. A readback at tick 69 confirmed 60%. Output and TSR history stayed at 1920 × 1080. Each hold scored 100 frames after the cap took effect. All had zero recorded additions and unchanged population snapshots.

The table shows sums of mean prepass and base times in milliseconds, followed by the saving from the cap averaged over the two runs per condition. Total GPU savings include other changes such as extra shadow work.

| Input | Control sum | Capped sum | Prepass saved | Base saved | Sum saved | GPU saved |
|---|---:|---:|---:|---:|---:|---:|
| 80% | 6.930 / 7.257 | 5.364 / 4.859 | 0.699 | 1.284 | 1.983 | 1.507 |
| 60% | 6.828 / 7.040 | 4.554 / 4.618 | 0.693 | 1.655 | 2.348 | 1.796 |
| 80% repeat | 6.929 / 7.208 | 4.859 / 4.839 | 0.686 | 1.534 | 2.220 | 1.840 |

A purely pixel-proportional saving would fall to 56.25% of its former size at 60% input. The actual combined saving was 118% of the original 80% result. The original control and capped pairs differed by 0.327 and 0.505 ms, both over the 0.3 ms ambiguity threshold. A separate control / cap / cap / control bracket reduced that spread to 0.279 and 0.021 ms, giving a revised ratio of 106%. The prepass saving was consistent across all three comparisons. Investigate geometry submission and depth work as well as shaders. The base variation, occlusion changes and limited material coverage prevent assigning the whole saving to geometry.

## Shadow reuse on the original game

The existing two-frame interval remains the control. Reusing shadow depths for four frames saved about 0.5 ms of mean shadow work on the short screen. Some of that coincided with more base-pass time. The difference in overall FPS between the two controls was larger than the four-frame gain over the first control. The longer interval would need a repeat and a moving shadow review before any recommendation.

| Reuse interval | Screen FPS | p95 ms | Late 70 / 1,260 | Mean GPU ms | Mean shadow ms | Mean base ms | Lafayette FPS | Skyline FPS | MS01–06 FPS | WilliamWalk FPS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 87.97 | 15.09 | 114 | 11.34 | 1.00 | 3.07 | 67.61 | 70.18 | 97.41 | 84.34 |
| 3 | 87.29 | 15.39 | 145 | 11.42 | 0.70 | 3.39 | 66.70 | 70.98 | 95.48 | 84.44 |
| 4 | 88.66 | 15.06 | 117 | 11.25 | 0.53 | 3.37 | 68.12 | 72.10 | 95.75 | 87.20 |
| 2 | 86.06 | 15.50 | 143 | 11.61 | 1.04 | 3.17 | 66.25 | 69.31 | 95.12 | 82.25 |

## How to repeat the measurements

Rescoring all six full suites from the raw CSV files, logs and receipts with the final reader reproduced the complete reports exactly. These are the two checked receipts.

| Game | Input SHA-256 | Package SHA-256 |
|---|---|---|
| Delivered | `7b8cea3e1fb724d98bb9e584904ffa64a159b71596c8f55b57ffdaa433f5c337` | `38a1a3851fe77d73a2ecccd64021d1a56c506e4c9a175db6fcbeb0a9cb2d3f7f` |
| Comparison | `3be09351ad54ce347dd51b6872c3d2a2fa0143174d42ba4443b97e7b4f6421df` | `7ed2d4309543aad8b75322103c02ccbc68933b5eff840106751c668668d07f91` |

Use the [verified playtest and dedicated GTX host](README.md#repeat). Start with the installed city and the host’s empty playtest folder. Use a fresh label of at most five characters per transfer. The [runner](canopy.py) takes startup assignments from [the launcher](../../playtest.py) and reuses the [D3D11 measurement harness](rhi.py). It checks the package manifest, CSV capture IDs, GPU, driver consistency within a batch, RHI, feature level, output size, scalability, TSR, shadows, GTAO, instance settings, streaming limit, camera track and video memory budget on scored frames. Commands use the dedicated machine’s SSH alias in `$gtx`.

~~~powershell
$test = 'tools/regional/r15/gtx/canopy.py'
python -B $test cand0 short original --host $gtx
python -B $test cand1 moving control trees buildings roads terrain fixtures all control --host $gtx --previous cand0 --reuse
python -B $test cand2 fixed control trees buildings roads terrain fixtures all simple lowlod control --host $gtx --previous cand1 --reuse
python -B $test cand3 moving control roads+terrain control --host $gtx --previous cand2 --reuse
python -B $test cand4 fixed control roads+terrain control --host $gtx --previous cand3 --reuse
python -B $test cand5 short reuse3 --host $gtx --previous cand4 --reuse
python -B $test cand6 short reuse4 --host $gtx --previous cand5 --reuse
python -B $test cand7 short original --host $gtx --previous cand6 --reuse
python -B $test cand8 day original --host $gtx --previous cand7 --reuse
~~~

Install the comparison cook before the next commands. These use Windows Development only. Each new timing launch applies a single treatment at frame 60, after the first camera jump. Frame numbers in the photo schedule differ. The [photographs](canopy_shots.py) use the [same four smoke poses](../../trees/experiment/capture.py), frame numbers, the `FOV 78` command, fixed 60 Hz simulation and noon cloud preset in four separate launches. The picture checks use the package, mode, command events, position, rotation and actual output size.

~~~powershell
$previous = 'cand8'
$modes = 'control','sham','sprite','directional','groves','batched','off','cut','control'
for ($i = 0; $i -lt $modes.Count; $i++) {
    $label = "cap$i"
    $extra = if ($i -gt 0) { '--reuse' }
    python -B $test $label short $modes[$i] --host $gtx --previous $previous $extra
    if ($LASTEXITCODE) { throw 'Inspect the capture before proceeding' }
    $previous = $label
}
python -B tools/regional/r15/gtx/canopy_shots.py camgtx cap8 control sprite directional groves --host $gtx
python -B $test vel0 inspect control --host $gtx --previous cap8 --reuse
python -B $test vel1 short controlNoVel --host $gtx --previous vel0 --reuse
python -B $test vel2 short shamNoVel --host $gtx --previous vel1 --reuse
python -B $test vel3 short spriteNoVel --host $gtx --previous vel2 --reuse
python -B $test vel4 short directionalNoVel --host $gtx --previous vel3 --reuse
python -B $test vel5 approach directionalNoVel spriteNoVel shamNoVel controlNoVel batched groves directional sprite sham control --host $gtx --previous vel4 --reuse
python -B $test day1 day sprite --host $gtx --previous vel5 --reuse
python -B $test day2 day groves --host $gtx --previous day1 --reuse
python -B $test day3 day control --host $gtx --previous day2 --reuse
python -B $test day4 day directional --host $gtx --previous day3 --reuse
python -B $test agld glide control trees roads+terrain control roads+terrain trees control --host $gtx --previous day4 --reuse
python -B $test amov moving control fixtures trees1 trees control trees500 trees1000 fixtures control --host $gtx --previous agld --reuse
python -B $test agrd fixed control ground control trees1 trees trees500 trees1000 control --host $gtx --previous amov --reuse
python -B $test apix pixel control roads+terrain control60 roads+terrain60 roads+terrain60 control60 roads+terrain control --host $gtx --previous agrd --reuse
python -B $test apxb pixel control roads+terrain roads+terrain control --host $gtx --previous apix --reuse
python -B $test dhide day off --host $gtx --previous apxb --reuse
~~~

Omit all three remote options to rescore local captures. To replace a verified host game with a newly cooked local playtest, supply the prior label and host and omit only `--reuse`. Keep the same runner throughout.

- **Daylight** uses the [39 core launches](RENDERER.md#final-city-across-the-full-day) with 14,116 scored frames, including accelerated Fast streaming stalls. Two additional tours cover nine outward holds separately. No screenshots run during timing.
- **Short screen** scores 1,260 frames. The moving Lafayette approach contributes 220. MS01–06 and Skyline contribute 80 each. RiverBend and JQGrove follow Skyline, with 180 ticks to settle and 120 scored ticks each. WilliamWalk contributes 240 at 1.5 m/s in simulation. This small screen weights those views differently from the citywide suite.
- **Distance probes** reuse the [fixed and moving schedules](DISTANCE.md#fixed-views) with the GTX profile. The moving run follows the same Lafayette path. The stationary holds are Lafayette, Skyline and William. The 250 m cap acts on component bounding spheres. It can retain broad meshes well past 250 m. Level and component counts must match across each fixed hold. Any available level addition and removal counters must show no events there. Indirect draws can omit primitive counts in this D3D11 path.
- **Shadow probes** change only the shadow-depth reuse interval during warm-up. Launches start at two. The new value is set at tick 60 and queried at tick 69. These are timing diagnostics. Longer reuse could show delayed shadows with changing light or moving subjects.

The 30 Hz fixed simulation runs uncapped and offscreen on Windows Development, D3D11 SM5, [GTX settings](../profile.md), nominal 1536 × 864 input and 1920 × 1080 output and history. The scripted camera bypasses collision. Compute FPS from total frames divided by total elapsed time. The p95 and p99 columns use nearest rank. GPU passes can overlap. Pass means cover both reused and updated shadow depths, including any recorded zeroes. We report sample counts for optional counters when incomplete. A camera or distance probe can expose surfaces behind removed objects, changing several passes at once. These results measure net changes and cannot assign exclusive costs to individual meshes.
