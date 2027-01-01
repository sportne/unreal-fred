# R18.5 · RTX 4090 renderer study

**Keep DX11 for the installed city.** Carry DX12 with virtual shadow maps alone into [R20G](../../../ROADMAP.md) for a moving comparison. It was the blind reviewer's first choice, and every sampled view cleared 60 FPS at 1440p. Full Lumen missed that target at Lafayette in both long holds. Defer optional 4K.

## Stationary measurements

The [experimental cook](cook_sm6.py) used UE 5.9, i9-14900KF, RTX 4090, driver 621.47 on 1 January 2027. Package `1052c3f3600bdf7f` contained the same two maps and 4,645 partition cells as the [reviewed city](../baseline/README.md#reviewed-package). Compiling SM5 and SM6, mesh distance fields, classic and virtual shadows and ray tracing support added 115.4 MiB to the package. Meshes stayed on the original non-Nanite path. The controls used that same package. See the [matching procedure](README.md#separate-renderer-trials).

Each row has 15 fixed views × 96 timed frames with native TSR. Extra effects were off in both renderer controls. All effect trials used 1440p. Full includes GI, Lumen reflections and virtual shadows. FPS uses total elapsed time. Late means over 16.67 ms. Missing memory samples remain in frame timing.

| Configuration | FPS | p95 ms | Late | Median GPU ms | Peak local MiB | Missing memory |
|---|---:|---:|---:|---:|---:|---:|
| DX11 / SM5 · 1080p | 200.41 | 8.25 | 0 | 4.61 | 3954 | 0 |
| DX12 / SM6 · 1080p | 288.50 | 4.72 | 0 | 3.02 | 4046 | 3 |
| DX11 / SM5 · 1440p | 175.07 | 8.95 | 0 | 5.38 | 4282 | 0 |
| DX12 / SM6 · 1440p | 241.50 | 5.43 | 0 | 3.76 | 4229 | 1 |
| DX12 + Lumen GI | 116.74 | 32.02 | 143 | 4.94 | 5298 | 0 |
| GI + Lumen reflections | 111.15 | 32.97 | 147 | 5.27 | 5500 | 0 |
| DX12 + virtual shadows only | 247.74 | 5.43 | 0 | 3.52 | 4811 | 2 |
| Full · software tracing | 110.61 | 31.47 | 160 | 5.33 | 6121 | 0 |
| Full · hardware tracing | 127.98 | 21.13 | 86 | 5.55 | 7449 | 0 |

DX12 cut median GPU time in all 15 paired views at both resolutions. The median difference across views was 1.38 ms at 1080p and 1.71 ms at 1440p. Camera holds favor cached shadows. The small difference between DX12 with and without virtual shadows is inconclusive. Unreal logged a non-Nanite shadow marking queue overflow at startup in virtual shadow trials. Check page updates in motion before adopting this option.

The 1440p DX12 end control returned **40.84 FPS**, p95 56.38 ms and 671 late frames. The reported local memory budget fell from 23,370 MiB across all nine trials and both long holds to 4,332–4,502 MiB. After the game exited the GPU was still at 91% utilization with 19,939 MiB in use. The owner reported concurrent Ollama work. Exclude this control from renderer deltas. There is no clean repeat to resolve small differences.

Two early setup runs reached dusk before GPU profiling. The scored trials fixed noon and clear weather and checked both twice. GPU event trees at MS01 confirmed the expected shading and shadow paths. No scored window recorded a level addition or streaming flush. Camera changes, startup, photos and profiling were outside the timing windows. These are static throughput measurements.

## Why Lafayette slows down

**Ordinary city rendering.** From the elevated approach the renderer handles a broad strip of overlapping tree crowns, city surfaces and buildings. Lafayette-300 averaged 6,050 draw calls and 10.59 million submitted primitives per frame in the DX12 control, versus 4,201 and 8.43 million at MS01. Depth and base passes together averaged 1.82 ms versus 1.10. Skyline still cost more overall. The [installed GTX profile](results.md) gave 82.17 and 70.72 FPS at the two Lafayette views, 93.08 across Market Square and 67.44 at Skyline.

In the [earlier GTX isolation](../r15/gtx/DISTANCE.md#fixed-views), a 250 m vegetation limit saved 2.80–3.94 ms at a nearby pose even though it cut under 1% of submitted primitives. Reducing building calls alone delivered little. A [projection study](../trees/experiment/README.md) found 90% of distant crown hits in a band just one tenth of the frame high. Many tiny overlapping shapes consume work for relatively little image detail. These were different builds and views. Their timings cannot be added to the current results.

**New lighting cost.** With GI alone Lafayette-300 fell from 219.28 to 28.03 FPS. Unreal spent 29.63 ms on average in `GPU/LumenSceneUpdate` out of 35.67 ms elapsed. That pass updates surfaces used for indirect lighting. At Skyline it averaged 0.14 ms, despite more submitted geometry. The two Lafayette views accounted for 120 of the 143 late frames with GI. Virtual shadows alone sustained 204.26 and 202.92 FPS there.

Each diagnostic made one cut from Skyline to Lafayette-300, then stayed still for 2,400 frames. Ranges exclude their upper endpoint. The last row summarizes the final four intervals. Update is mean GPU time in the Lumen scene update pass. SW and HW identify tracing mode.

| Frames since cut | SW FPS | SW p95 ms | SW update ms | HW FPS | HW p95 ms | HW update ms |
|---|---:|---:|---:|---:|---:|---:|
| 24–144 | 43.97 | 51.95 | 12.61 | 18.11 | 198.20 | 41.68 |
| 144–240 | 27.33 | 55.58 | 30.14 | 60.46 | 47.09 | 11.01 |
| 240–480 | 43.13 | 54.84 | 16.69 | 34.35 | 51.82 | 22.30 |
| 480–960 | 43.54 | 54.44 | 16.65 | 44.73 | 50.43 | 15.78 |
| 960–1440 | 44.29 | 53.56 | 16.12 | 44.54 | 51.44 | 16.10 |
| 1440–1920 | 43.64 | 51.96 | 16.57 | 44.09 | 50.96 | 16.26 |
| 1920–2400 | 41.79 | 50.36 | 17.30 | 43.22 | 51.35 | 16.27 |
| 480–2400 | 43.29 | 52.39 | 16.66 | 44.14 | 51.08 | 16.10 |

The short hardware lead disappeared as both traces settled near 44 FPS. Over the final 1,920 frames, 918 software and 1,130 hardware frames missed 60 FPS. Scene updates ran in bursts. Matching the GPU counter to elapsed time three CSV rows later gave correlations of 0.996 and 0.994 in those two holds. At under 1 ms of scene update the associated frames averaged about 7 ms. Above 20 ms they averaged 42.6 and 38.2 ms respectively. Depth, base shading and shadow times barely changed. The three-row offset describes these captures only.

The records identify the expensive pass. Its responsible meshes remain unknown. The nested GPU events were collected at MS01. Next time the reference GPU is available, profile a slow and a fast frame at Lafayette-300 itself. Compare mesh-card capture, its page and triangle counts, resampling and atlas copies. Isolate vegetation, ground or buildings only after locating the expensive operation. Avoid attributing this to trees solely from the older GTX results.

## Native 1440p FPS by view

| View | DX11 | DX12 | GI | GI + reflections | Virtual shadows only | Full SW | Full HW |
|---|---:|---:|---:|---:|---:|---:|---:|
| MS01 | 180.5 | 244.7 | 196.7 | 183.6 | 270.3 | 186.2 | 142.0 |
| MS02 | 168.6 | 252.7 | 194.3 | 177.1 | 275.6 | 179.5 | 183.2 |
| MS03 | 176.3 | 259.6 | 192.1 | 182.8 | 281.0 | 181.8 | 187.5 |
| MS04 | 189.7 | 260.8 | 205.3 | 195.8 | 285.9 | 194.8 | 165.4 |
| MS05 | 175.7 | 260.7 | 201.8 | 192.6 | 283.9 | 196.1 | 183.5 |
| MS06 | 215.9 | 252.7 | 197.7 | 188.4 | 271.9 | 189.2 | 187.7 |
| Skyline | 155.8 | 203.9 | 167.5 | 152.6 | 202.9 | 154.1 | 142.3 |
| Lafayette-300 | 133.3 | 219.3 | 28.0 | 27.5 | 204.3 | 27.5 | 66.7 |
| Lafayette-410 | 134.3 | 213.9 | 65.4 | 63.3 | 202.9 | 62.9 | 64.6 |
| Glide-220 | 169.4 | 206.9 | 164.6 | 151.8 | 211.3 | 156.0 | 153.4 |
| Glide-400 | 152.4 | 212.5 | 161.7 | 155.5 | 214.3 | 148.8 | 155.0 |
| City-384 | 161.1 | 228.5 | 191.7 | 184.4 | 235.6 | 181.1 | 170.0 |
| WilliamWalk-354 | 224.1 | 255.7 | 203.8 | 187.1 | 273.4 | 186.6 | 159.5 |
| RockRise | 332.5 | 350.8 | 96.7 | 88.0 | 326.7 | 85.6 | 81.4 |
| PondCross | 184.2 | 265.2 | 117.4 | 111.6 | 259.8 | 108.3 | 130.9 |

## Appearance

An independent blind review of matched stills preferred virtual shadows alone, followed by the DX12 control. Shadows on buildings and bridges gained definition while entrances remained readable. Lumen warmed a William Street storefront, but foliage and sheltered areas became too dark, especially with hardware tracing. Water still looked pale. The DX11 and DX12 controls preserved building shapes and materials. Stills cannot establish shimmer, ghosting or shadow stability in motion.
