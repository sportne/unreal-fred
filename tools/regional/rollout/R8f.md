# R8f · Curb and gutter simplification

**Keep the original curb detail near the player.** The strongest repeated improvement was on the terrain crossing, about 1.35 FPS. Sloped faces picked up a shading seam at close range. Test simplified geometry as an option for distant sections if smaller visible terrain pieces still need it.

This experiment changes the two busiest regional terrain meshes, C314 and C320. It starts from [R8b](R8b.md) and keeps the tree collision, streaming grid, camera paths and graphics settings fixed. It excludes the [R8e section split](R8e.md). R8a was the reference at the time of this trial.

## Geometry

The [reducer](curb_reduce.py) removes samples along the two internal edges of the curb profile where position, grade, surface direction and texture mapping permit a longer straight span. It leaves the boundaries against adjacent surfaces intact. Each replacement span is at most 6.5 m. The two original terrain components still handle collision. Each has one visible, collision-disabled child with the reduced surface. All 1,123 existing actor assignments stayed in their original streaming cells.

| Visible geometry | R8b | R8f |
|---|---:|---:|
| Curbs | 424,359 | 234,232 |
| Gutters | 141,265 | 77,166 |
| Ground, slabs and brick | 494,164 | 494,164 |
| Total triangles | 1,059,788 | 805,562 |
| Total vertices | 2,764,397 | 2,299,199 |

That removes 44.9% of curb and gutter triangles and 24.0% of all triangles in the two meshes. Retaining both source and visual assets for this test **increased** the package by 43.34 MiB.

## Checks

- The perimeters matched exactly. Every removed edge sample fell within 0.5 mm horizontally and 1 mm vertically of its replacement line. This limit applies along the edges. Inside retriangulated faces, the largest difference measured perpendicular to the original surface was 6.97 mm. A vertical comparison reached 16.44 mm on a steep curb face.
- Rebuilt triangle positions and material IDs matched the intended output. One rendered UV scalar differed by 0.000031. The number of curb and gutter triangles with at least one zero tangent rose from 39 to 128. These triangles cover about 0.093 m² in the trial. Check those narrow faces before adopting the reducer.
- All 6,629 vertical capsule contacts and 242 probes around the two R8e discrepancies matched R8b exactly. Across 92 line traces at the common boundary, the selected terrain actor changed with no height or walkability change. Sweep distances matched. The 20 m sidewalk path retained all 401 height readings and 800 clear sweeps.

## GTX comparison

Packaged UE 5.9 Development, GTX 1650 SUPER, DX11, native 1920 × 1080, TSR with 100% history and two 1024 shadow cascades. Both builds used the same camera poses. Simulation advanced at 30 ticks/s with uncapped rendering. FPS uses total frames divided by elapsed time after warm-up. GPU time is the median. Late frames exceed 16.67 ms.

The 26 December 2026 measurements read R8b → R8f. Each row pools two launches per build with R8b repeated last, except the single paired 90 m/s diagnostic. The 90 m/s runs used R8b tree collision and do not resolve the separate R8d question.

Across the eight repeated routes, 5,432 scored frames per build averaged 71.23 → 71.90 FPS. Late frames fell from 281 to 232. The 99th percentile was nearly unchanged at 20.16 → 20.22 ms, with 15 → 16 frames above 33.3 ms. The five walks and moderate flights alone averaged 73.27 → 74.34 FPS with 85 → 60 late frames out of 3,680.

| Route | Frames per build | Average FPS | GPU ms | Late frames | p99 frame ms | Worst ms |
|---|---:|---:|---:|---:|---:|---:|
| C320 sidewalk join | 680 | 74.11 → 75.37 | 13.50 → 13.26 | 3 → 4 | 16.33 → 16.57 | 17.14 → 17.61 |
| Sidewalk boundary | 760 | 82.91 → 84.07 | 12.06 → 11.89 | 2 → 2 | 15.06 → 15.21 | 23.19 → 20.23 |
| Market Square shops | 800 | 79.91 → 80.49 | 12.52 → 12.42 | 0 → 0 | 14.71 → 14.53 | 15.42 → 15.52 |
| Terrain join at 15 m/s | 720 | 64.68 → 66.03 | 15.74 → 15.29 | 61 → 38 | 18.90 → 19.06 | 22.15 → 21.76 |
| Pilot at 15 m/s | 720 | 67.04 → 67.94 | 15.08 → 14.82 | 19 → 16 | 18.46 → 17.27 | 19.46 → 17.73 |
| Riverbank | 480 | 66.42 → 66.11 | 15.08 → 15.21 | 19 → 14 | 19.06 → 20.21 | 20.63 → 21.52 |
| Downtown stress | 636 | 67.29 → 67.33 | 14.66 → 14.68 | 83 → 67 | 34.73 → 37.73 | 39.28 → 43.22 |
| Woodland stress | 636 | 67.94 → 68.13 | 14.69 → 14.57 | 94 → 91 | 34.29 → 31.94 | 36.70 → 38.08 |
| Fast at 90 m/s | 1628 | 67.24 → 67.94 | 14.66 → 14.50 | 203 → 163 | 19.18 → 18.92 | 26.32 → 26.23 |

The 15 m/s terrain crossing submitted about 929,000 fewer primitives per frame across rendering passes. Its GPU median improved by 0.48 and 0.31 ms in the two matched runs. Other routes showed smaller gains or little change. The trial still missed the 60 FPS budget. Across routes, reported peak local GPU memory rose by 48–95 MB and physical memory by 92–201 MB. The extra visible components kept a second copy of the terrain resident.

The 26 matched views covered Market Square MS01–06, corners, straight runs, grades and two locations selected for large changes on sloped curb faces. Mean absolute channel differences in Market Square stayed below 0.007 out of 255. At the two sloped close-ups a brightness seam crossed the face. The largest mean difference fell from 1.29 to 0.082 out of 255 at walking height. The small average hides the local seam.

## Terrain options

The two test meshes account for [48% of regional terrain triangles](R8c.md). Their approximately 2 km bounds make a single distance threshold a poor way to switch curb detail. R8e could skip drawing individual 250 m sections but kept every section loaded. For an independent loading test, make visual sections separate spatial actors, keep a lightweight distant surface in view, and check memory, crossing pauses, collision and distant gaps in the packaged build. Keep continuous collision for the first comparison.

[Unreal Landscape](https://dev.epicgames.com/documentation/en-us/unreal-engine/landscape-technical-guide-in-unreal-engine) divides heightfield terrain into components and supports local levels of detail. It is a candidate for broad natural terrain if the mesh approach proves expensive. The existing urban surfaces share precise boundaries with streets, steps and ramps. Replacing the terrain under them would require new joins and validation.

## Trial inputs

Use a separate staged R8perf project under the local R8f directory. The [Unreal script](ue_curbs.py) runs as a Python commandlet with R8F_MODE set to dump, install or verify. Between dump and install, use system Python with NumPy to run ue_curbs.py convert, then curb_reduce.py on the C314.npz and C320.npz exports, then ue_curbs.py pack. Clear R8F_MODE for these offline commands. Verify in a fresh process and cook the regional map. Keep source triangle ordering fixed between dump and install.
