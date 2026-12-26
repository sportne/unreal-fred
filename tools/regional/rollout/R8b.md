# R8b · 60 FPS with TSR on the GTX

The tuned trial averaged more than 60 FPS on all three routes. It still missed the 16.67 ms frame budget on 95 of 876 measured frames. [R8a](R8a.md) remains the adopted regional build. Use `Saved/regional-rollout/R8perf/Launch.cmd` to try R8b locally with the tuned settings and FPS display. The project startup map stays unchanged.

## Matched test results

Packaged UE 5.9 Development, GTX 1650 SUPER, driver 617.24, DX11, 1920 × 1080 at 100% render scale. All rows below use TSR. Each run excludes a priming lap, then pools three laps. Woodland and downtown each use 318 frames from the [R7 flights](R7.md). Riverbank uses 240 frames on a 10.5 m lateral camera move and return near the shore. These are warmed daytime tests of the current building mix.

| Average FPS | R8a Epic | R8b Epic | R8b history only | R8b tuned |
|---|---:|---:|---:|---:|
| Woodland | 29.90 | 57.01 | 63.43 | 67.94 |
| Downtown | 36.64 | 55.36 | 61.64 | 67.33 |
| Riverbank | 34.41 | 44.02 | 48.09 | 66.02 |

| Tuned route | Median GPU ms | Frame p95 ms | Frame p99 ms | Worst ms | Frames over budget |
|---|---:|---:|---:|---:|---:|
| Woodland | 14.69 | 19.33 | 29.23 | 48.78 | 46 / 318 |
| Downtown | 14.67 | 18.25 | 31.35 | 35.59 | 37 / 318 |
| Riverbank | 15.21 | 16.55 | 20.34 | 22.74 | 12 / 240 |

## Where the time went

1. **Trees.** Hiding just the 671 distant owners in R8a saved 10.85 ms of median GPU time in woodland and 9.61 ms downtown. The [trial](../trees/ue_horizon.py) uses R8a's shadowed, 14-triangle cutouts all the way to the horizon, replacing the old 86–426 triangle crowns. Full detail switches at 70 m and culls at 80 m. The Epic column measures these changes together. Reload verified transforms, counts and separate collision for all 337,813 placements. The eight original Market Square trees are unchanged.
2. **TSR.** Changing only `r.TSR.History.ScreenPercentage` from 200 to 100 reduced median TSR time from 8.26–8.38 ms to 6.42–6.53 ms. This changes the resolution of prior-frame data. The input and output resolution stayed at 1080p.
3. **Shadows.** The tuned profile also caps `r.Shadow.CSM.MaxCascades` at 2 and `r.Shadow.MaxCSMResolution` at 1024. At the riverbank, median shadow depth fell from 8.14 to 2.83 ms. Leaf shadows are softer under the canopy. The paired views at 70.6 and 69.4 m show a change in crown shape. Stills cannot establish temporal stability.
4. **Streaming.** The three worst tuned woodland frames and six worst downtown frames coincided with level additions. A separate 2 ms update limit and registration granularity of 1 kept the same 48 and 12 additions, but increased p95 to 21.39 and 19.49 ms. Keep the defaults. Trace the repeated game-thread spikes during cell activation before making further quality changes.

Local timings are in `Saved/regional-rollout/R8b/bench/tsr.json`. Some queued job names retained an earlier diagnostic label. The qualifying runs were checked for method 4, 100% input, a positive GPU TSR pass, matched poses and applied settings. TAA and hidden-layer tests are excluded from the comparison.
