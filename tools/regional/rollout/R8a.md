# R8a · Intermediate trees

**The shadowed revision is the adopted regional reference.** Launch `Saved/regional-rollout/R8a/Launch.cmd` for `R8a-92904848b54bc475` or use the adjacent R6 folder's launcher for rollback. The default project still opens Market Square. The manual launcher uses a 1600 × 900 window. Benchmarks run at 1920 × 1080.

The updated canopy restores branching, tonal variation and shadows on the opposite riverbank for a measured 0.47 FPS reduction from the first pass in woodland. The three woodland laps averaged 29.77, 29.84 and 29.70 FPS. Of 318 frames, 135 took longer than 33.3 ms.

The far crowns still look more angular at 550 m, especially from above. Intermediate leaves look softer than full geometry. The 19 matched stills per pass cannot rule out visible switching in motion. The largest mean RGB difference from R6 across MS01–MS06 was 0.114 on a 0–255 scale.

## GTX comparison

Packaged UE 5.9 Development, GTX 1650 SUPER, driver 617.24, Epic 1080p DX11. R6 and R8 figures come from the [previous comparison](R8.md). Each new row covers one launch with a warm-up lap discarded and 318 frames across three repetitions. FPS uses total elapsed frame time. Slow frames took longer than 33.3 ms.

| View | Build | FPS | Median ms | p95 ms | p99 ms | Median GPU ms | Slow frames |
|---|---|---:|---:|---:|---:|---:|---:|
| Woodland | R6 | 4.44 | 234.39 | 331.47 | 349.64 | 236.12 | 318 |
| Woodland | R8 | 26.16 | 37.02 | 45.85 | 49.03 | 37.09 | 298 |
| Woodland | First pass | 30.24 | 32.29 | 39.10 | 41.18 | 32.44 | 126 |
| Woodland | R8a | 29.77 | 32.66 | 40.04 | 41.85 | 32.87 | 135 |
| Downtown | R6 | 5.83 | 168.18 | 253.60 | 267.64 | 169.83 | 318 |
| Downtown | R8 | 35.84 | 27.25 | 38.22 | 39.11 | 27.36 | 38 |
| Downtown | First pass | 36.56 | 26.73 | 37.15 | 39.25 | 26.75 | 32 |
| Downtown | R8a | 36.69 | 26.66 | 37.38 | 39.38 | 26.79 | 33 |
| Stationary overhead | R6 | 14.92 | 66.96 | 69.82 | 70.65 | 66.99 | 318 |
| Stationary overhead | R8 | 70.45 | 14.19 | 15.30 | 17.08 | 14.19 | 0 |
| Stationary overhead | First pass | 71.58 | 13.94 | 14.45 | 16.13 | 13.95 | 0 |
| Stationary overhead | R8a | 71.33 | 14.00 | 14.56 | 17.56 | 14.00 | 0 |

## What changed

- Full trees remain within 110 m of the camera. From 110 to 550 m each tree uses three crossed cutouts and a shallow crown cap, 14 triangles total. Beyond 550 m the existing distant crowns take over. All ranges use 3D distance to the stem. Component culling ends at 150 m and 610 m for the two streamed layers.
- The [baker](../trees/intermediate.py) projects the four original tree meshes and their own bark and foliage into a shared 2048² atlas. The [Unreal importer](../trees/ue_intermediate.py) keeps the intermediate components on their detailed owners. After reloading we checked 337,813 intermediate transforms against their detailed trees, with 337,813 separate blocking trunks and no collision on the new visuals. The eight hand-placed Market Square trees are unchanged.
- The first pass used common lighting and cast no intermediate shadows. The second varied brightness by instance and enabled shadow casting. Their difference reflects both changes together. Comparisons with R8 also include a shorter detailed range and earlier culling. Small timing differences may be ordinary variation between launches.
- Both builds used the same scripted camera poses and settings. The stationary camera is above the intermediate range. Its timing provides a control. These tests cover the current regional building mix and daytime lighting.
- The revised package measured 1,593.61 MiB, up 19.32 MiB from R6. Peak woodland process RAM was 1,992 MiB and local GPU memory was 1,345 MiB, up about 44 and 10 MiB respectively. Streaming level additions stayed at 48 in woodland and 12 downtown. All 4,976 files in the original R5a regional project matched their recorded hashes.
