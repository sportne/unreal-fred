# R8d · Stream trunk collision independently

**Keep the 180 m trial for gameplay evaluation.** Smaller collision groups substantially shortened the pauses in the woodland and downtown flights. Following owner review, the extreme flight is diagnostic only. The [R8b](R8b.md) native 1080p TSR package is the control. R8a was the reference at the time of this trial. The 180 m trial opens with `Saved/regional-rollout/R8d/Launch.cmd`.

## Change

The [R8c audit](R8c.md) traced several pauses to adding thousands of physics bodies at once, often far away. The [trial script](../trees/ue_collision_stream.py) moves just the hidden cylinders into a second World Partition grid with 150 m cells and a 180 m loading range around the streaming source. This is a cell selection distance. A selected cell can contain more distant trees. There is no directional predictor.

The original 600 m grid with 1,000 m range keeps the visuals. The cook placed every one of the 4,096 collision groups in its own finest-level cell with at most 316 cylinders per group. None became permanent or generated a distant proxy. The other 1,123 actor assignments matched the control. Distant visual groups identified in R8c can still load, without their old collision payloads. The staged build grew by 11.8 MiB.

## Collision checks

- Reloading the isolated world preserved all 337,813 trunk positions and scales. To keep groups spanning cell edges local, 410 hidden components had their reported bounds tightened by up to 0.273%. The bodies themselves retained their radii.
- Independent checks covered 5,881 trunks, including every group and all 1,792 cylinders extending beyond the tightened bounds. A capsule with 35 cm radius and 88 cm half-height reached the intended trunk on 22,984 of 23,524 approaches. The other 540 began inside terrain. All hit the right trunk on retry with the obstructing ground filtered out. Every trunk had at least two successful approaches with terrain enabled. All 8,764 sphere overlap checks passed.
- On the GTX, matching active levels to their collision owners gave 31,033 → 138 trunks at startup, 33,865 → 109 downtown and 29,447 → 1,313 in woodland. Back downtown, 109 remained in visible levels even though cached actors represented 2,496 trunks.
- A separate diagnostic matched visible levels to nearby trunk positions over 376 frames on a route reaching 900 m/s in simulated time, including pauses. The closest trunk in a level that had yet to become visible was 36 m away in plan, or 11 m when comparing against the next frame's position. This measures level visibility at sampled positions. It cannot prove collision readiness between 30 m steps.
- All 38 packaged probes per build landed within 0.4 cm of the predicted contact position. These used the pawn channel ray from the Teleport command in Ghost mode. They covered 14 settled contacts including returns, 16 early and settled contacts after warps, two reversals and six 660 m high-speed approaches. The capsule tests above were separate from these camera probes.

This is a local collision model. A distant AI or vehicle would need a streaming source or another collision strategy. Neither offscreen simulation nor navigation mesh generation was tested.

## GTX measurements

Packaged UE 5.9 Development, GTX 1650 SUPER, DX11, 1920 × 1080, TSR at 100% render and history resolution, two shadow cascades capped at 1024. Each pair used identical camera instructions, 30 fixed simulation steps per second and uncapped rendering. Each launch excluded warm-up. The 60 FPS budget is 16.67 ms. Diagnostic probes and screenshots ran separately.

### First pass at 180 m

Each pair reads R8b → R8d. Repeated routes use the total frames over total time and the worst single frame across both launches.

| Route | Frames | Average FPS | Over budget | Worst ms |
|---|---:|---:|---:|---:|
| Woodland, 600 m/s | 318 | 69.27 → 68.97 | 38 → 10 | 35.29 → 23.90 |
| Downtown, 369 m/s | 318 | 68.31 → 67.91 | 33 → 26 | 38.06 → 20.98 |
| Elevated slow crossing | 401 | 76.05 → 75.29 | 4 → 2 | 24.15 → 16.90 |
| Sidewalk boundary, twice | 760 | 83.18 → 82.43 | 2 → 0 | 26.29 → 15.86 |
| Market Square storefronts | 400 | 80.22 → 79.19 | 0 → 0 | 15.28 → 15.00 |
| Riverbank, reversed repeat order | 480 | 66.33 → 66.02 | 18 → 20 | 21.31 → 21.86 |
| Tree transition | 240 | 77.42 → 76.55 | 1 → 2 | 18.35 → 18.13 |
| 900 m/s stress, twice | 376 | 63.76 → 55.76 | 98 → 95 | 38.94 → 162.40 |

Woodland and downtown together spent 47.3 ms beyond budget, down from 318.7 ms. This sums only the portion of each late frame above 16.67 ms. Peak instance body creation time fell from 20.74 to 4.99 ms in woodland and 14.51 to 0.53 ms downtown. Across the two flights, completed level additions rose from 60 to 252. In woodland, peak process memory fell from 1,976 to 1,432 MiB while median GPU time barely changed (14.43 → 14.37 ms).

Average FPS was slightly lower on every ordinary route. Small changes are hard to distinguish from run variation. The riverbank reversed direction on repeat, with six versus thirteen late frames followed by twelve versus seven. There was no clear gain there.

**Extreme flight only.** At 900 m/s, streaming repeatedly reached critical status and both launches exceeded 162 ms. Their combined excess rose from 524 to 1,261 ms despite three fewer late frames. Those pauses are easily missed by averaging FPS or counting misses alone.

In a separate matched warp diagnostic with verbose logging and level queries, the first jump took 557 → 354 ms at peak. Later jumps peaked at 227–271 → 61–86 ms. Successful contact as early as two ticks after arrival still allows a visible blocking pause.

The 18 matched views approaching and leaving 70 m agreed within 0.000006 mean absolute channel difference on a 0–255 scale. Both exhibit the existing switch from a soft crown to brighter, sharper leaves. R8d leaves that visible transition alone.

### Follow-up at 900 m/s

The control's worst frame was 38.94 ms. Increasing just the collision range to 360 m at runtime brought the two peaks to 109.42 and 110.42 ms. Raising the simultaneous cell loading limit from four to sixteen still produced 164.35 ms at 180 m and 112.14 ms at 360 m. These are separate diagnostics.

UE 5.9's `GetStreamingPerformanceForCell` reads the stored grid distance when testing for blocking. We therefore packaged the 360 m change separately and ran the same 188 scored frames at the default loading limit. All 5,219 actor assignments matched the first trial. It averaged 61.58 FPS with 39 late frames, a 99th percentile of 99.42 ms and a 129.10 ms peak. The critical streaming events persisted.

This route advances up to 30 m per simulation tick at 900 m/s (3,240 km/h or 2,013 mph). We initially weighted this regression too heavily. Neither sidewalk run reproduced it. The [backlog](../../../REGIONAL_BACKLOG.md) retains the cause as an open question if similar stalls arise in ordinary travel. Use R8b unchanged for the independent terrain comparison.
