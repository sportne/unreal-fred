# Distance and canopy tests on the GTX 1650 SUPER

The [city benchmark](README.md) measures complete routes. These Windows Development probes show where changes might help. Hiding whole categories opens gaps, exposes surfaces and changes occlusion. Savings from different categories can overlap or interact.

## Changes to actual geometry and materials

**The distant tree change showed the clearest improvement in the open Lafayette view.** Its three fixed samples averaged 49.76–52.35 FPS individually, above the 43.37–47.12 control range. The moving samples reached 47.30–48.70 versus 43.96–46.99 FPS. Prepass time fell by about 0.9 ms in both cases. The native tree change alone still fell short of 60 FPS here. The [later renderer tests](../profile.md) measured the 70 FPS target over the daytime core.

These four packages change one family of assets at a time. All use the control mode with no distance overrides. The first two diagnostic brackets supply four 250 m control launches per fixed view. The moving bracket supplies three control launches. Each new package has three launches on each route. The sequential runs leave room for changes in clock speed and machine load. The hardware queries in the four variant packages confirmed GPU LODs and instance culling enabled with instance occlusion disabled.

- **Palette** reduced 891 material sections to 113 across 45 LOD2 parts. Typical moving draw calls fell by 762. Median GPU cost and FPS remained inside control ranges.
- **Trees** added one six-triangle LOD with a cap and two upright cards to each of four distant tree assets, switching at 40/1024 screen size. More calls were recorded even as the Lafayette prepass got cheaper.
- **Compact** regrouped 1,269,247 LOD0 triangles within four of 98 district actors. The same 14 of 198 parts remained in actors 0135, 0167, 0174 and 0175, with switch sizes recalculated for the new bounds. Moving primitives fell from 9.73 to 8.88 million and shadow depth from 0.73 to 0.59 ms. Moving GPU time barely changed.
- **Tight** kept 14 triangles and the same atlas and collision for each of the four horizon assets. Two of three upright planes followed the canopy more closely and the top became flat. Prepass time on the approach rose from 3.29 to 3.32 ms. The timing difference was small against repeat variation.

## Fixed views

On the native 1080p control (`7d759393fc3e3472`), capping vegetation at 250 m on Lafayette reduced median GPU time from 20.65–21.79 to 17.85 ms, yet removed only 86,000 of 9.55 million reported primitives. Limiting buildings cut calls from about 5,413 to 2,164. A combined 125 m limit reached 81.41 FPS on Lafayette but only 57.98 on William. Compare street and skyline views separately.

Each launch visits three stationary cameras from the [daylight schedules](README.md#method). The first holds the 90 m/s Lafayette approach at tick 353. The second uses the Skyline pose from tick 1124 of the square tour. The third uses the William street camera at tick 353. Each retains FOV 78, native 1920 × 1080 TSR, Epic settings, two 1024 shadow cascades, cascade scale zero and eight concurrent streaming cells.

The game waits 120 ticks at each pose before applying a mode and 70 more before timing 100 frames. Status checks bracket each interval. The mode resets before the next jump. The [reader](distance.py) verifies the pose throughout each capture, checks that level and group counts stay constant across each hold and rejects any recorded additions or removals within it. A single run scores 300 of 1,004 frames. The remaining frames cover startup, movement, settling and status checks.

Distances use the near edge of the component bounding sphere. Large merged meshes may extend well beyond the cutoff. Eligible counts include components whose sphere lies entirely beyond the threshold, excluding those already limited or skipped by the probe. A component may receive a new maximum distance while still close enough to draw. Counts describe loaded candidates before frustum, occlusion and per-instance tests. RHI primitives count repeated draws.

The control records the same populations without changing the components. Each category test tightens distance limits on that group. The combined mode covers buildings, trees, roads, terrain and fixtures, leaving the unclassified group unchanged. Two additional static tests affect only eligible CityBlocks building parts. `simple` assigns an existing opaque material to compatible slots on visual shells. `lowlod` forces the last authored level on parts with multiple levels. Their coverage differs.

## Lafayette in motion

The 90 m/s approach scores ticks 243–462. Capping vegetation at 250 m reached 53.75 FPS against a 45.18 control mean. Prepass time fell from 3.28–3.29 to 1.81 ms. In UE 5.9's D3D11 indirect draw path (`D3D11Commands.cpp`) the call counter increments without adding GPU-selected instance triangles to `RHI/PrimitivesDrawn`. Look at depth, base pass, total GPU time and actual motion alongside the counters.

The separate 0 / 1 / 0 test of `r.InstanceCulling.OcclusionCull` lowered moving median prepass time to 2.51 ms against 3.29 / 3.36 ms. Turns exposed missing trees. Keep instance culling enabled with this extra occlusion option off. For fast loading compare [uncapped and paced runs](../profile.md#fast-at-real-time-speed). A lower GPU time or a wider trunk range alone did not remove all stalls.

## Canopy

The later [tree comparison](../../trees/experiment/README.md) used package `7ed2d4309543aad8` with 80% TSR input and 1080p output. The city kept the six-triangle crown. Across the 14,116 daytime frames including stalls, the original trial control averaged 81.18 FPS against Sprite 80.68, Groves 80.64 and Directional 80.19. These sequential suites cannot resolve small differences. Pairing trees at 450 m helped Lafayette in five matched launches (66.50 → 68.58 FPS) but crowns merged abruptly overhead. The later [1 km woodland option](../../horizon/README.md) uses different grouping.

Removing the persistent layer entirely raised throughput by 2.9% and saved 0.37 ms mean GPU time across the core, 1.43 ms on Lafayette and 0.04 ms on walks. This diagnostic left a bare ridge. Even at 1 km the component test found 319,787 instances beyond the cutoff before visibility tests. See the [projection checks](../../trees/experiment/README.md#how-far-the-trials-reach) for how little screen area many of them occupy.

**Check depth and velocity together.** On moving Lafayette the camera-facing tree cut depth from 2.35 to 1.81 ms but added 0.68 ms of motion-vector work. With `r.VelocityOutputPass=0` and `r.EarlyZPass=3` the velocity pass can write depth. A missing timing counted as zero only when all 220 frames also showed zero velocity draws. Check total GPU time because passes can overlap. The global `r.Velocity.EnableVertexDeformation 0` diagnostic moved work back without a consistent gain.

Roads and terrain together showed similar potential to vegetation on Lafayette, less on Glide and little on William. Reducing input from 80% to 60% did not proportionately reduce prepass and base savings. The material probe replaced under 60% of eligible road components and 30% of terrain components. Geometry and shading costs remain entangled. The [later ground simplification](../../horizon/README.md) yielded no repeatable flight gain. Four-frame shadow reuse also stayed within control variation. Check moving shadows before extending the two-frame interval.

## How to repeat the measurements

Use a verified local Windows Development game and an empty [dedicated GTX directory](README.md#repeat) for each independent recipe. Set `$gtx` to its SSH alias. Use fresh lowercase alphanumeric labels beginning with a letter. The canopy runner limits labels to five characters. Reuse one installed game per comparison. For a new verified cook provide the previous label but omit `--reuse`. Omit all remote options when rescoring local captures.

### Native probes

The [distance command](../../../../Plugins/FredLighting/Source/FredLighting/Private/FredDistanceProbe.cpp) is for Windows Development builds. The [harness](distance.py) runs the same executable in each condition of a comparison.

~~~powershell
$test = 'tools/regional/r15/gtx/distance.py'
python -B $test probea --host $gtx --modes control buildings control
python -B $test probeb --host $gtx --replace probea --reuse --modes control trees roads terrain fixtures all simple lowlod control
python -B $test probec --host $gtx --replace probeb --reuse --meters 125 --modes control trees buildings roads all control
python -B $test probed --host $gtx --replace probec --reuse --travel --modes control trees buildings control trees+buildings all control
python -B $test probee --host $gtx --replace probed --reuse --occlusion 0 1 0
~~~

Use `--query-instances --modes control control control` to verify GPU LOD and instance settings on each variant. Add `--travel` for the moving comparison. Check fixed holds for unchanged camera, level and population snapshots and no recorded loading events. Missing removal counters limit this check.

### GTX probes

[canopy.py](canopy.py) takes the launcher settings with production grouping off. Use `--previous` here in place of the native runner's `--replace`. The 1,260-frame short test covers Lafayette, MS01–MS06, Skyline, RiverBend, JQGrove and WilliamWalk. Use `day` for the [full core and outward holds](README.md#method). Keep the offscreen flight and image captures separate.

~~~powershell
$test = 'tools/regional/r15/gtx/canopy.py'
python -B $test cand0 short original --host $gtx
python -B $test cand1 moving control trees buildings roads terrain fixtures all control --host $gtx --previous cand0 --reuse
python -B $test cand2 fixed control trees buildings roads terrain fixtures all simple lowlod control --host $gtx --previous cand1 --reuse
python -B $test cand3 moving control roads+terrain control --host $gtx --previous cand2 --reuse
~~~

Install and verify the separate [comparison cook](../../trees/experiment/README.md#running-the-comparison) locally before the next transfer. Follow its restoration instructions when done. The [image check](canopy_shots.py) uses the same four smoke poses at fixed 60 Hz. Timing uses fixed 30 Hz simulation and uncapped rendering.

~~~powershell
python -B $test cap0 short control --host $gtx --previous cand3
python -B tools/regional/r15/gtx/canopy_shots.py cshot cap0 control sprite directional groves --host $gtx
python -B $test cap1 approach directionalNoVel spriteNoVel shamNoVel controlNoVel batched groves directional sprite sham control --host $gtx --previous cap0 --reuse
python -B $test cap2 day control --host $gtx --previous cap1 --reuse
python -B $test cap3 day groves --host $gtx --previous cap2 --reuse
python -B $test cap4 glide control trees roads+terrain control roads+terrain trees control --host $gtx --previous cap3 --reuse
python -B $test cap5 pixel control roads+terrain control60 roads+terrain60 roads+terrain60 control60 roads+terrain control --host $gtx --previous cap4 --reuse
~~~

Repeat the day comparison one mode per fresh label. Bracket trials with controls, verify `Fred.Canopy` counts and keep all accelerated stalls in the elapsed totals. Use [canopy_test.py](canopy_test.py) to check the reader's handling of idle draws and synchronous flush evidence.
