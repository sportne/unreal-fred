# City benchmarks on the GTX 1650 SUPER

Use the [launcher guide](../profile.md) for current settings and the same-build 900-frame comparison. The **80.62 FPS** run predates [grouped woodland](../../horizon/README.md#packaged-city-check). That later check covered only Lafayette and Glide. For a new city score use the [native schedules](#repeat) and [GTX launcher schedules](../profile.md#repeat-the-launcher-comparison) on one verified cook. Include access tests and captures separately.

## Daylight

The control repeated the [expanded city](../../blocks/expansion/gtx/README.md) on 29 December 2026. Control and D3 used four concurrent streaming cells. R16 used eight. The first three columns are native input. The fourth uses the 80% input profile on a later revision with the bridge corrections. These comparisons include city changes and session variation. The final two columns describe that fourth run. The four walks, MS01–MS06 and individual routes are subsets of the core. The outward views are separate.

| Route | Control FPS | D3 FPS | R16.7 FPS | GTX FPS | GTX p95 ms | Over 14.29 ms / frames |
|---|---:|---:|---:|---:|---:|---:|
| Core | 49.04 | 51.22 | 53.10 | 80.62 | 16.48 | 1,983 / 14,116 |
| Walks | 55.50 | 56.40 | 59.28 | 87.17 | 13.42 | 12 / 1,920 |
| MS01–MS06 | 55.92 | 58.32 | 60.20 | 95.47 | 11.96 | 0 / 960 |
| Skyline | 37.91 | 41.58 | 45.82 | 68.36 | 16.74 | 90 / 160 |
| Lafayette | 37.95 | 42.21 | 44.42 | 65.71 | 20.89 | 321 / 660 |
| Glide | 40.08 | 40.32 | 43.29 | 66.18 | 18.10 | 498 / 720 |
| Fast | 45.19 | 49.45 | 50.11 | 70.39 | 19.12 | 841 / 3,256 |
| Outward | 66.80 | 67.06 | 66.89 | 111.52 | 11.09 | 0 / 2,160 |

Package digest prefixes in order are `d18bc270c7d241f0`, `8b54af7e60fceb56`, `035f481074ccce2b` and `38a1a3851fe77d73`. R16.7 missed 60 FPS on 10,491 core frames with median GPU time of 18.03 ms. The GTX run missed on 670 frames with 11.81 ms median GPU time, p99 frame time of 21.00 ms and a worst frame of 509.92 ms. Peak memory including warm-up was 4,161 MiB process and 1,940 MiB local video against a minimum budget of 3,340.5 MiB.

### Which changes mattered

- [Building detail](../README.md) helped long views. On 3,328 matched frames trial A raised 45.50 to 49.31 FPS. Changing the second shadow cascade alone showed no clear gain. Combining material sections alone reduced median calls 5.7% but brought only eight more frames inside budget. D3 retained street detail with two reduced levels.
- On D3, raising concurrent loads from four to eight reduced the worst scored Fast frame from 126.05 ms to 32.17–35.70 ms in three repeats. A cold lap still hit Critical. Later accelerated runs stalled again. Use the [paced flight](../profile.md#fast-at-real-time-speed) to test travel speeds.
- [Distant props](../../r16/prop_lod.md) and a small paint revision accompanied 50.81 → 52.94 FPS from R16.1 to R16.2. Median GPU time fell 18.93 → 18.06 ms despite 7.6% more draw calls. Grouping runs by build leaves session effects unresolved. The 12-triangle sill correction at 218 William shifted paired median throughput by 0.073 FPS against about 1 FPS normal variation.
- Skyline stayed in World Partition Slow during both native R16.7 holds. The scored flights never entered Critical. Count blocking flushes separately and retain every slow frame. See [distance and canopy tests](DISTANCE.md) for why lower primitive counts alone can mislead.

## Matched day and night

R16.7 scored 1,280 matched frames across MS01–MS06, Skyline, WilliamWalk, TerraceWalk and LeeWalk. Day averaged **58.60 FPS**, night with pools enabled **63.74**, night without pools **62.31**. This excludes Fast, Lafayette and other daytime-only routes. Outward added 1,080 separate frames. Enabling pools lowered average elapsed time by 0.36 ms but increased median GPU time by 0.11 ms, reversing earlier elapsed comparisons. Session order and noise prevent a reliable lamp cost estimate.

## Method

The [Hanover benchmark](../../blocks/hanover/gtx/README.md#method) runs the streamed city in a Windows Development game at 1920 × 1080, D3D11, Epic, 100% TSR input and history, two 1024 shadow cascades, uncapped and offscreen. The camera moves at 30 fixed simulation ticks per second and bypasses collision. The tests exclude screenshots. The [outward tours](../../blocks/expansion/gtx/README.md#scope-and-reproduction) add nine stationary views, each scored twice in opposite visit orders. The GTX had 4 GiB of VRAM and driver 617.24. The engine was UE 5.9.0-61469031.

The full test scores 14,116 frames across 39 core runs and a separate 2,160 frames in two outward tours. The shorter comparison uses these nine runs from the same schedules, in this order.

| Batch | Sample | Scored frames |
|---|---|---:|
| flight | Second 4.8 km lap at 90 m/s | 1,628 |
| citya | MS01–06, then Skyline | 480 + 80 |
| citya, cityb | Lafayette at 90 m/s | 440 |
| walka, walkb | TerraceWalk at 1.5 m/s | 480 |
| repeat | Lafayette | 220 |
| outa, outb | Nine outward views including IPorch | 2,160 |

Compare the same 3,328 core frames across short trials and the corresponding subset of each full test. The shorter sequence skips intervening game launches. Each route starts a separate game. Thermal state, streaming and session noise can still affect a run. FPS divides scored frames by summed elapsed time. Late means longer than 1/60 s. Percentiles use nearest rank. The GPU passes can overlap. RHI primitives include repeated draws.

## Repeat

Use [one local playtest](../../../../practices/transfer.md#local-playtests) and the dedicated GTX host's existing `FredPlaytest` directory. Supply its SSH alias as `$gtx`. Start with that directory empty and a verified local city cook. Use a unique lowercase label for each run. For a new revision add `--replace` with the previous verified label to the day command and choose fresh labels throughout.

~~~powershell
$measure = 'tools/regional/r15/gtx/measure.py'
python -B $measure fineday --host $gtx --r16 day --allow-streaming-stalls
python -B $measure fineon --host $gtx --replace fineday --r16 on
python -B $measure fineoff --host $gtx --replace fineon --r16 off
~~~

For a short comparison rescore the day files with `python -B $measure fineday --r16 day --allow-streaming-stalls --focus`. The [reader](measure.py) accepts otherwise invalid idle counters only with matching Fast stall evidence in the game log. Leave unverified gaps unresolved.

For a separate test, replace `--r16 day` with `--repeat-flight` and supply `--replace` with the previous verified label. The runner checks the installed game and repeats Fast alone. It queries `wp.Runtime.MaxLoadingStreamingCells` at tick 26. UE 5.9 defaults to four concurrent cells in `WorldPartitionSubsystem.cpp`. For a separate diagnostic label, add `--stream 8` to set the limit at tick 10. This keeps the existing blocking settings.

The R16 day suite adds the same query to each standard launch. The [night pair](night.py) reuses that installation and holds the night preset at tick 35 with the weather sequence still running. Both conditions replay the first square tour including Skyline, WilliamWalk, TerraceWalk, LeeWalk and the first outward tour. Only `Fred.Lighting.Pools` changes. The runner checks `Fred.Lighting.Status` 12 ticks before each scored interval and verifies the sky and pool state. Active counts describe those samples. Other night effects, including emissive windows and bulbs, stay enabled in both runs.

The [runner](measure.py) verifies the local city receipt and package before transfer. [Preflight](preflight.ps1) checks the previous manifest and every installed file before replacement. The [benchmark](../../blocks/hanover/gtx/bench.ps1) repeats the package check before each batch. For a separate shadow check replace `--r16 day` with `--cascade` and reuse the previous verified game with `--replace`. Only the schedules transfer. The override sets `r.Shadow.LODDistanceFactor.CascadeScale=1` during warm-up, doubling the second cascade factor. Omit `--focus` for the full suite. Omit `--host` and `--replace` to rescore local captures in `Saved/R15/gtx/<label>`. Use `--original` to read the baseline recorded by the unmodified Hanover procedure. Preserve reports during comparison, then retire local captures and the remote game and test files after review.
