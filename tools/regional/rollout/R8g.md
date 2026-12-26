# R8g · Streaming 250 m terrain sections

**Keep experimental.** The GTX averaged 71.21 → 75.15 FPS. Late frames dropped 41%, but peak memory rose. The split alone in R8e gave similar gains at the joins. Test the same small sections with continuous collision and no streaming or distant surface before deciding whether independent loading is worth the extra cost. The adopted regional build remains unchanged.

## What changes

The [trial](ue_terrain_stream.py) replaces the visible surfaces of C314 and C320 in an isolated [R8b](R8b.md) copy. These two 2 km tiles account for 7.5 km² outside the core. The original meshes stay loaded for collision with rendering and shadows disabled. Buildings, trees, roads and the central pilot keep their previous loading rules. Curb and gutter detail stays intact.

- The 120 full-detail meshes match the hashes of the [R8e](R8e.md) sections. Together they contain 1,059,788 triangles and 2,764,698 render vertices. Each has a separate static mesh actor with collision disabled.
- World Partition loads them within 1 km using a separate grid. The geometry is divided at 250 m intervals. Whole triangles belong to the section containing their centroid, so the bounds can extend beyond the nominal cut. The largest square root of XY bounds area was 251.73 m. A 252 m grid accommodates all sections at level zero.
- The [distant terrain](terrain_backdrop.py) comes from the original terrain, road, riverbed and water surfaces. Its 10 m lattice uses a shared edge across the join. The [Unreal meshes](ue_terrain_backdrop.py) use the existing world-space ground materials. These 30 always-present patches add 150,000 triangles without collision or shadows. They approximate the ground under distant streets when the detailed sections leave view.
- A land-only trial passed clearance tests but filled part of the river with dry land in the C320 overhead view. Including the riverbed and water corrected 17 patches. An independent check of 4,523,072 sample incidences found at least 11.99 cm of clearance under the original surfaces, including at least 26.99 cm below water. The correction beyond the 12 cm design offset reached 1.31 m at the 99th percentile and 9.11 m at the extreme. Distant views of elevated roads and steep grades need particular attention.

Comparisons with R8b include finer culling, streaming and the distant surface together. R8e kept the split surfaces resident and changed collision. Neither comparison isolates the cost of streaming alone.

## Validation

The final package grew by 59.29 MiB. Its World Partition report shows 120 distinct level-zero terrain cells, with all 1,123 earlier actor assignments unchanged across the original 429 cells. After reloading, all 30 distant mesh vertex sets matched the corrected height data.

In the local packaged game, eight settled camera stops gave 48, 53, 52, 53, 48, 28, 0 and 48 visible detailed sections. Each set matched the predicted grid membership. All 120 appeared and had an unload event. The return to the first stop restored the identical set. The two full collision components stayed present.

The GTX diagnostic before the river correction showed the same sets. Unreal still held 28 of the detailed mesh objects when the camera had moved away and none were visible. Explicit garbage collection reduced that to zero. There were 48 on return. The diagnostic used a separate launch. No timed run forced garbage collection. The correction left every section, cell ID and collision actor unchanged.

All 6,629 vertical capsule contacts and 242 probes around the two R8e slope differences matched R8b exactly. Of the line traces along the joins, 92 chose the opposite source actor at the common boundary. Heights, walkability decisions and sweep distances matched. The sidewalk path reproduced 401 height readings and 800 clear sweeps. In both packages, downward teleport traces at the two disputed slopes ended at identical coordinates. This checks contacts, not a full character traversal.

## Visual review

The corrected GTX captures show the river again from above and on the horizon. The six Market Square views closely match R8b. In 18 close and street views, at most 0.011% of pixels in any view differed by 16 or more in any RGB channel. The largest remaining difference was in the C320 overhead view at 0.43%, concentrated along distant roads. The distant surface omits sidewalk and curb detail. These are settled images, so they cannot rule out a brief change as a section loads.

## GTX comparison

26 December 2026, packaged UE 5.9 Development on the GTX 1650 SUPER. Both builds used DX11, 1920 × 1080, TSR at native resolution with 100% history and two 1024 shadow cascades. Fixed 30 Hz simulation, uncapped rendering. Each row reads R8b → R8g. GPU time is the median, FPS is total frames divided by elapsed time and late frames took longer than 1/60 second.

The two R8b passes bracketed the first trial. Following the river correction, the team reran both trial passes using the same routes and reused those two controls. Only corrected trial timings appear below. The 90 m/s diagnostic is a single pair and excluded from the eight-route totals.

| Route | Frames per build | Average FPS | GPU ms | Late frames | p99 frame ms | Worst ms |
|---|---:|---:|---:|---:|---:|---:|
| C320 sidewalk join | 680 | 74.16 → 80.22 | 13.48 → 12.45 | 5 → 0 | 16.55 → 15.49 | 18.07 → 15.99 |
| Sidewalk boundary | 760 | 82.95 → 87.95 | 12.05 → 11.34 | 3 → 4 | 15.56 → 14.62 | 21.57 → 19.17 |
| Market Square shops | 800 | 79.82 → 84.00 | 12.52 → 11.89 | 0 → 0 | 14.99 → 14.08 | 15.80 → 15.06 |
| Terrain join at 15 m/s | 720 | 65.19 → 68.78 | 15.49 → 14.58 | 39 → 29 | 18.52 → 17.54 | 19.55 → 17.99 |
| Pilot at 15 m/s | 720 | 66.93 → 72.02 | 15.08 → 13.88 | 23 → 4 | 18.30 → 16.25 | 19.38 → 17.24 |
| Riverbank | 480 | 66.13 → 65.92 | 15.20 → 15.23 | 22 → 22 | 20.04 → 18.80 | 20.89 → 21.40 |
| Downtown stress | 636 | 67.19 → 71.07 | 14.61 → 13.89 | 75 → 33 | 35.28 → 35.16 | 39.58 → 38.69 |
| Woodland stress | 636 | 67.65 → 71.12 | 14.67 → 13.68 | 94 → 62 | 35.05 → 31.01 | 42.93 → 41.07 |
| Fast at 90 m/s | 1628 | 67.01 → 70.64 | 14.74 → 13.99 | 186 → 109 | 19.04 → 19.15 | 28.53 → 28.78 |

Across 5,432 frames per build, 261 → 154 missed the 60 FPS budget. The 95th percentile improved from 16.59 to 15.71 ms. The 99th percentile barely changed at 19.85 → 19.83 ms, and 16 → 14 frames exceeded 33.33 ms. The five walking and moderate routes alone averaged 73.37 → 78.12 FPS, with 70 → 37 late frames out of 3,680. Both stress routes still had long frames.

The 15 m/s terrain crossing removed about 3.37 million submitted primitives per frame across rendering passes and added 173 draw calls. Median GPU time improved in both runs on seven of eight routes. At the riverbank, primitive counts and GPU time were essentially unchanged.

Across the eight routes, peak reported physical memory increased from 1,998 to 2,100 MB and local GPU memory from 1,240 to 1,309 MB during scoring. Including warm-up, those peaks were 2,038 → 2,108 MB and 1,582 → 1,611 MB. Garbage collection during warm-up made the woodland trial look cheaper in the timed interval. The full launches show no overall memory saving.

Including the separate 90 m/s flight and warm-up raises the suite peaks to 2,229 → 2,347 MB of physical memory and 1,585 → 1,611 MB of local GPU memory. The flight had fewer late frames overall but went from one to four frames above 25 ms.
