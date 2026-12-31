# 1080p on the GTX 1650 SUPER

Run `python -B tools/regional/playtest.py play --city --gtx` from the project root. Use `play --city` for the native comparison. Both run the same [two-map game](../baseline/README.md) on DX11. This option lasts for one launch. It leaves the project configuration and startup map alone.

## Distant woodland

The GTX launch sets `fred.Woodland 1` after the renderer settings. Beyond 1 km, groups of larger crowns replace individual trees in dense woods. The overlap at the transition is about 31 m. From above, the trees can appear to grow as you climb and patches of ground can become visible. Use native city play for the original canopy. Ground rendering stays unchanged.

In the [GTX comparison](gtx/HORIZON.md), grouping saved 0.88 ms per frame on two moving views. Lafayette rose from 66.96 to 71.15 FPS and Glide from 66.52 to 70.65 FPS, about 6% on each. The [packaged city check](gtx/HORIZON.md#packaged-city-check) measured 66.99 → 70.91 FPS (+5.84%) across those two flights, with longer 99th-percentile frames on both. The one-time setup took 447–451 ms outside scoring.

In a Development game, run `Fred.Woodland.Status` after startup and look for `enabled=1 ok=1` in the log. The full and paced GTX launcher benchmarks check this during warm-up. The standalone canopy and horizon experiments still start with the original trees so each experiment can control its own comparison.

## Earlier full-city result before woodland grouping

**80.62 FPS** on game `38a1a3851fe77d73`. The first full test with this profile was 80.03 FPS. The earlier city at native input was 53.10 FPS. The final run averaged 12.40 ms per frame, leaving 4.26 ms on average before the 60 FPS budget. Reserve varies by route. The four walks averaged 87.17 FPS and Market Square 95.47, but the skyline averaged 68.36 and Lafayette 65.71. The test predates moving crowds, vehicles and wildlife.

The 39 core launches included 14,116 frames. Of these, 1,983 missed 70 FPS and 670 missed 60 FPS. The 95th percentile took 16.48 ms and the 99th took 21.00 ms. Seven long waits in the accelerated flight account for 2.36 seconds, with a worst frame of 510 ms. The [full results](gtx/RENDERER.md) include those waits. Use the separate paced run below to gauge actual travel.

## What the option changes

- **TSR.** Give the renderer 1536 × 864 input, or 64% of the original pixel count. Keep the history and output at 1920 × 1080. Keep Epic history update, rejection antialiasing and reprojection. Disable the extra flicker analysis and older-frame recovery. Fixed resolution and view distances make runs comparable.
- **Shadows and contact shading.** Reuse directional shadow depths on alternating frames. Keep two 1024 cascades. Use half-resolution ground-truth ambient occlusion. Check moving shadows, the bases of columns, stair risers and planted edges when lighting or traffic changes.
- **Both profiles.** Four existing intermediate tree shapes gain a six-triangle level when their screen-size estimate falls below 40/1024, about 42 pixels at 1080p under the nominal projection. Each uses two upright planes and a top. The original 14 triangles remain in the closer level. The 337,813 instances stay in place. Building distance settings stay at [D3](README.md#keeping-window-trim-visible).

## How we chose the combination

The [distance experiments](gtx/DISTANCE.md) pointed to high tree cost on long views. Reducing distant canopy geometry helped on Lafayette. Regrouping 14 building parts and collapsing 891 material sections to 113 in another test each cut submitted work but changed frame time little. We discarded an instance occlusion test after a turning camera repeatedly exposed missing trees. We kept D3D11 because the D3D12 trials had similar speeds and only 68–93 MiB of video memory budget left.

For each winning candidate, test nearby settings against the same control. Return to previously rejected changes in combination when two GPU passes interact. Screen the winners in motion before measuring the whole route. In particular, reducing all TSR quality together damaged lettering. Keeping the expensive history update and targeting two features worked better.

| Same 900-frame screen, game `d4d1341d65d2f85c` | FPS | p95 ms | Median GPU ms | Median TSR ms |
|---|---:|---:|---:|---:|
| Native input, default effects | 56.10 | 22.73 | 16.75 | 6.35 |
| 75% input, full TSR, both effect changes | 79.44 | 16.57 | 11.73 | 3.90 |
| 80% input, flicker analysis off, both effects | 81.32 | 16.31 | 11.46 | 3.35 |
| 80% input, older-frame recovery also off | 83.40 | 15.82 | 11.10 | 3.13 |

This 48.7% improvement isolates the launcher on one game. The [full suite](gtx/RENDERER.md#final-city-across-the-full-day) compares the actual city updates together. The [renderer tests](gtx/RENDERER.md) include alternatives and the command lines. Walks, the six square views and the moving flight are subsets of the daytime core. Nine outward viewpoints are measured separately. Compute FPS as total scored frames divided by elapsed seconds, retaining slow frames.

## What a player might see

A blind review of twelve 60 Hz crop pairs found eight ties and four slight preferences for native edges or lettering. Another test captured 64 consecutive frames of the William Street turn and 32 over Lafayette per profile, keeping the launcher’s normal motion blur. Independent review of nine three-frame comparisons, including the strongest temporal differences, found seven ties. Native gave one sign cleaner lettering and preserved shallow stone relief and thin parking lines better. Both profiles blur detail during a rapid turn. A separate comparison of twelve final stills, including MS01–06, tied at side-by-side size. Recheck fine detail in motion when changing the sky, adding moving actors or changing post-processing.

The [90 m/s comparison](gtx/RENDERER.md#fast-at-real-time-speed) separates streaming from rendering. The benchmark advances 3 m per frame uncapped, over 210 m/s on the wall clock in the winning profile. Scored world loads can stall for several tenths of a second. Two 30 Hz paced laps traversed the same path at 90 m/s without an on-route synchronous flush. The initial teleport still took about 1.28 s. A paced run tests streaming at that speed and cannot establish a 60 or 70 FPS result. Recheck traversal at the intended vehicle speed as more content is added.
