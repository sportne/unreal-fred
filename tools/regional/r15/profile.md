# 1080p on the GTX 1650 SUPER

Run `python -B tools/regional/playtest.py play --city --gtx` from the project root. Use `play --city` for the native comparison. Both run the same [two-map game](../baseline/README.md) on DX11. This option lasts for one launch. It leaves the project configuration and startup map alone.

## Distant woodland

The GTX launch sets `fred.Woodland 1` after the renderer settings. Beyond 1 km, groups of larger crowns replace individual trees in dense woods. The overlap at the transition is about 31 m. From above, the trees can appear to grow as you climb and patches of ground can become visible. Use native city play for the original canopy. Ground rendering stays unchanged.

The [packaged check](../horizon/README.md#packaged-city-check) measured 66.99 → 70.91 FPS across Lafayette and Glide. Both 99th percentiles got slower. Setup added 447–451 ms outside scoring.

In a Development game, run `Fred.Woodland.Status` after startup and look for `enabled=1 ok=1` in the log. The full and paced GTX launcher benchmarks check this during warm-up. The standalone canopy and horizon experiments still start with the original trees so each experiment can control its own comparison.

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

This 48.7% improvement isolates the settings on one bridge build. The short test weights MS01–MS06, Skyline, RiverBend and Lafayette heavily. At 80% input disabling flicker analysis saved about 1 ms of TSR time. The smaller gain from disabling resurrection was close to control variation. Check the actual shader path. UE 5.9 forces resurrection with flicker detection, and both features on the 16-bit path. These tests used D3D11 SM5 with 32-bit arithmetic.

The [full city suite](gtx/README.md) averaged **80.62 FPS** before grouped woodland on build `38a1a3851fe77d73`. Of 14,116 core frames, 1,983 missed 70 FPS and 670 missed 60 FPS. Skyline, Glide and Lafayette each averaged less than 70. Seven accelerated-flight stalls consumed 2.36 seconds with a worst frame of 510 ms. The later woodland check covered only two flights.

## What a player might see

A blind review of twelve 60 Hz crop pairs found eight ties and four slight preferences for native edges or lettering. Another test captured 64 consecutive frames of the William Street turn and 32 over Lafayette per profile, keeping the launcher’s normal motion blur. Independent review of nine three-frame comparisons, including the strongest temporal differences, found seven ties. Native gave one sign cleaner lettering and preserved shallow stone relief and thin parking lines better. Both profiles blur detail during a rapid turn. A separate comparison of twelve final stills, including MS01–06, tied at side-by-side size. Recheck fine detail in motion when changing the sky, adding moving actors or changing post-processing.

## Fast at real-time speed

On the bridge revision the uncapped benchmark advanced 3 m per frame, over 210 m/s on the wall clock. Four synchronous World Partition flushes cost 1.212 s on the first scored lap. They remain in the timings. Removing fixed-step simulation and setting `t.MaxFPS 30` allowed two laps at 90 m/s without on-route Critical events. The initial jump still took 1.28 s. This capped camera check cannot establish uncapped FPS or interactive travel performance. Repeat at intended vehicle speeds after content changes.

## Repeat the launcher comparison

Use the [GTX host and local cook procedure](gtx/README.md#repeat). Start with an empty dedicated host directory or supply the verified previous label with `--replace`. Use fresh labels. The [runner](gtx/rhi.py) applies the short test changes during warm-up. Today's full and paced runs use the launcher's actual startup settings, including woodland, and verify them again during warm-up. The historical runs above predate grouping.

~~~powershell
$run = 'tools/regional/r15/gtx/rhi.py'
python -B $run bridgeb dx11 --host $gtx --profiles epic scaled75 noflicker80 minimal80 --effects control both both both
python -B $run real dx11 --host $gtx --replace bridgeb --reuse --paced --profiles minimal80 --effects both
python -B $run gtx dx11 --host $gtx --replace real --reuse --full --launcher --profiles minimal80 --effects both
~~~

Omit `--host`, `--replace` and `--reuse` to rescore local captures. For native and night runs use the [city benchmark](gtx/README.md#repeat).
