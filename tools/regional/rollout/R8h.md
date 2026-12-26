# R8h · Keeping 250 m terrain sections loaded

**Prefer the river-corrected R8g for the next combined test.** Both splits delivered essentially the same local frame rate. R8g used 153 MB less peak process memory and 59 MB less peak GPU memory than R8h over the eight repeated routes. R8h most closely preserves distant streets. Neither split alone delivers a steady 60 FPS.

## What changed

This experiment covers C314 and C320, the two central 2 km tiles outside the separately authored core. They contain 48% of the region's terrain triangles. All three packages keep the same streets, full curb detail, tree visuals, tree collision and original continuous terrain collision.

| Build | Visible terrain on the two tiles | How it loads |
|---|---|---|
| [R8b](R8b.md) | Two original meshes | Always present |
| [R8g](R8g.md) | 120 sections and 30 coarse patches | Sections stream to 1 km. Coarse terrain stays present. |
| R8h | The same 120 sections, no coarse patches | All sections stay present. Unreal can still skip drawing individual sections outside the view. |

The [terrain script](ue_terrain_stream.py) uses the R8h mode in a separate staged R8b copy. Its two hidden source actors match R8g byte for byte, and all 120 section mesh hashes match. The 1,059,788 triangles use 2,764,698 render vertices. The package adds 56.06 MiB to R8b and saves 3.23 MiB against R8g. The difference between R8g and R8h includes both the streaming policy and the coarse terrain required for the distant view.

## Checks

- The cook added exactly 120 persistent actors and kept all 1,123 prior assignments in 429 streaming cells. A local packaged probe found all 120 components on the persistent level at each of eight stops, including a distant stop with zero active R8g sections. This verifies loading independently of the rendering counters.
- R8h matched R8b on 6,629 vertical capsule tests, 242 additional slope checks, 17,031 seam sweeps, 401 sidewalk heights and 800 clear sidewalk sweeps. The two packaged teleport probes at the [R8e](R8e.md) slope locations ended at identical positions.
- Of 46,403 line traces, 92 picked the adjacent source actor where the two tiles meet. Normals differed by up to 11.25° at those points. Heights and walkability at a 0.71 normal Z threshold were unchanged. R8g produced the same results as R8h. These probes do not test continuous character motion.
- The 28 fresh R8h images were compared with matched GTX captures of R8b and the river-corrected R8g. Against R8b, four pixels out of 58,060,800 differed by at least 16 in any RGB channel. Two were in MS04 and one each in the elevated east and west join views. The maximum mean absolute channel error was 0.00067 on a 0–255 scale. Against R8g, differences reached 0.429% of the C320 overhead view, mostly along distant streets. The river and bridge remained visible in all versions. These are settled images.

## GTX benchmark

Packaged Unreal Engine 5.9 Development, GTX 1650 SUPER, DX11, 1920 × 1080. Native rendering and 100% TSR history, two shadow cascades at 1024. Camera steps advance at 30 Hz in simulated time with uncapped rendering. FPS uses scored frames divided by elapsed time. Late frames exceed 1/60 second. The 99th percentile measures the slow end of the distribution. Memory peaks include warm-up where indicated.

The fresh timing passes used R8b, R8g, R8h, R8h, R8g, R8b. The second pass reversed the order of the eight routes. Each build had a separate 90 m/s diagnostic. The six local routes include the riverbank. The two stress flights advance at 369 m/s downtown and 600 m/s over woodland. Use those to identify stalls during rapid changes of scene. They do not represent travel on foot.

Each triple reads **R8b / R8g / R8h**. The first three rows summarize the next eight. The separate 90 m/s flight used one launch per build.

| Route | Frames each | Avg FPS | Late frames | p99 ms | Median GPU ms |
|---|---:|---:|---:|---:|---:|
| Eight repeated routes | 5,432 | 71.31 / 74.97 / 74.66 | 241 / 138 / 173 | 19.63 / 19.92 / 19.63 | 14.07 / 13.45 / 13.55 |
| Six local routes | 4,160 | 72.51 / 76.27 / 76.20 | 72 / 41 / 56 | 17.79 / 16.65 / 17.06 | 13.60 / 12.58 / 12.60 |
| Two stress routes | 1,272 | 67.63 / 71.00 / 70.03 | 169 / 97 / 117 | 32.51 / 34.06 / 34.77 | 14.70 / 13.81 / 14.08 |
| Market Square shops | 800 | 79.74 / 83.75 / 83.88 | 0 / 0 / 0 | 14.76 / 14.23 / 13.66 | 12.52 / 11.93 / 11.91 |
| Sidewalk boundary | 760 | 82.89 / 87.95 / 88.05 | 1 / 1 / 4 | 14.95 / 14.84 / 15.02 | 12.05 / 11.35 / 11.34 |
| C320 sidewalk join | 680 | 74.26 / 79.94 / 79.90 | 3 / 0 / 0 | 16.03 / 15.36 / 15.29 | 13.45 / 12.50 / 12.50 |
| Terrain crossing, 15 m/s | 720 | 65.19 / 68.42 / 68.48 | 28 / 21 / 26 | 19.10 / 17.69 / 17.92 | 15.50 / 14.65 / 14.65 |
| Central flight, 15 m/s | 720 | 67.04 / 71.78 / 71.29 | 21 / 6 / 12 | 17.49 / 16.58 / 16.85 | 15.08 / 13.92 / 14.03 |
| Riverbank | 480 | 66.40 / 65.89 / 65.77 | 19 / 13 / 14 | 19.05 / 20.05 / 19.45 | 15.11 / 15.24 / 15.27 |
| Downtown stress | 636 | 67.26 / 70.84 / 70.48 | 71 / 42 / 43 | 32.51 / 35.08 / 34.03 | 14.72 / 13.91 / 14.03 |
| Woodland stress | 636 | 68.01 / 71.17 / 69.59 | 98 / 55 / 74 | 31.05 / 29.67 / 34.77 | 14.70 / 13.62 / 14.09 |
| 90 m/s diagnostic | 1,628 | 66.88 / 70.53 / 70.35 | 207 / 111 / 116 | 19.77 / 18.78 / 18.88 | 14.75 / 14.03 / 14.03 |

| Across the eight routes | R8b | R8g | R8h |
|---|---:|---:|---:|
| 95th percentile frame time, ms | 16.53 | 15.67 | 15.89 |
| Worst frame, ms | 40.58 | 41.83 | 38.91 |
| Frames over 33.33 ms | 12 | 14 | 15 |
| Time spent over budget, ms | 747.83 | 683.03 | 687.68 |
| Peak process memory including warm-up, MB | 2,004 | 2,046 | 2,199 |
| Peak local GPU memory including warm-up, MB | 1,575 | 1,611 | 1,670 |
| Level additions while scoring | 134 | 342 | 134 |

GPU memory and budget counters dropped to zero together on 6 / 7 / 5 scored frames respectively. Peaks use the positive readings. The longer 90 m/s run reached 2,122 / 2,345 / 2,392 MB of process memory including warm-up. Streaming saved memory relative to R8h, but both variants still cost more than R8b.

### What carries forward

Both splits improved GPU time on both passes of seven routes. At the crossing, median primitives across passes fell from 7.92 million to 4.53 / 4.71 million. Median draw calls rose from 1,005 to 1,170 / 1,248, while median render-thread time fell from 13.63 to 12.96 / 12.94 ms. The rendering gain comes mostly from dividing the surfaces. Four routes reversed their R8g and R8h FPS ranking between launches. The 0.31 FPS difference alone is weak evidence.

On the six local routes, the sum of time above 16.67 ms fell from 107.63 ms to 51.54 / 70.04 ms. Neither split cured the long stress-flight pauses. The riverbank showed no GPU gain. The extra streaming activity in R8g makes the combined test with local trunk collision particularly important.

### R8d collision diagnostic

The same 90 m/s path also ran on the original 180 m trunk collision trial, with R8b terrain. In 1,628 scored frames, R8b → R8d averaged 66.88 → 66.97 FPS. Late frames were 207 → 186, time above budget 267.9 → 190.5 ms, p99 19.77 → 18.79 ms and worst frame 28.625 → 21.551 ms. Peak instance body creation time fell from 16.11 to 2.45 ms while level additions rose from 53 to 149. Both recorded a temporary critical streaming state during initial positioning, with none during scoring. The 162 ms pause from the retired 900 m/s run did not recur. This single comparison cannot exclude rare hitches or establish collision readiness for offscreen simulation.

## Recommendations across R8

These are recommendations for the next integrated trial. At the time, R8a was the reference and R6 was its rollback. The variants were measured separately. The numbers do not establish what a combined build will achieve.

| Experiment | Recommendation | Reason |
|---|---|---|
| [R8](R8.md) tree isolation | Keep the measurement technique. Retire the 150 m trial. | Rendering full trees across the region was the largest problem. The 150 m switch exposed solid angular crowns and woodland still averaged 26 FPS. |
| [R8a](R8a.md) intermediate trees | Retain the shadowed 14-triangle canopy and separate trunk collision. | It restored gaps between branches. Keep the full tree population and authored Market Square trees. R8b supersedes the old distance bands on the GTX. |
| [R8b](R8b.md) tuned TSR | Use as the GTX profile. | Extend the intermediate canopy to the horizon. Use full trees through 70 m, native 1080p, 100% TSR history and two 1024 shadow cascades. The crown switch is visible and shadows are softer. Keep the distances and shadow settings adjustable on faster hardware. Skip the tighter streaming update budget that worsened tails. |
| [R8c](R8c.md) resource audit | Retain the diagnostic approach. | Measure GPU, render thread, physics waits, collision activation and memory through return visits. Keep sky, roads, ground textures and authored assets. The disabled-layer trials measured sources of cost. They should stay out of production. |
| [R8d](R8d.md) trunk collision | Include the 180 m grid for nearby players. | The 180 m grid reduced excess time by 85% on the earlier downtown and woodland stress pair. Disabling collision, using 360 m and increasing concurrent loads are poor substitutes. Distant NPCs and vehicles need their own sources or a separate simulation model before they can depend on local trunk collision. |
| [R8e](R8e.md) section split | Keep the visual split. Drop split collision. | Small meshes let Unreal skip unseen parts of the two heavy tiles. Splitting collision changed walkability at two test sites. Both later variants avoid that problem. |
| [R8f](R8f.md) curb reduction | Retain full-detail curbs and gutters. | Removing 44.9% of their triangles gave only about 1.35 FPS at the crossing, added memory and left close-up shading seams. Reconsider only if distant curb cost becomes significant. |
| [R8g](R8g.md) streamed terrain | Use the river-corrected version for C314 and C320 in the integrated trial. | Slightly fewer late frames on local routes, lower peak memory and fewer submissions at the terrain crossing than R8h. Check distant road transitions in motion. The current version still holds both original meshes for collision. |
| R8h resident terrain | Keep as the visual reference and fallback for these two tiles. | Nearly identical to R8b visually. It avoids terrain loading transitions, but holding the detailed sections and the originals permanently cost more memory and yielded essentially the same FPS as R8g. |

### Long-term decision

First test the recommended pieces together on these same routes. Check a moving camera at the 70 m tree transition and the 1 km terrain transition, then verify near-trunk contacts, reversals and the two slope sites with a character. Roll back one change at a time if pauses recur. Keep the Market Square startup map unchanged.

Use R9 to test the cost of representative final façades and props in the busiest cells before multiplying the terrain changes across the landscape. Only 265 of 23,140 active building records currently use the kit. The two trial tiles have 48% of the terrain triangles, so extending a fine grid to every sparse tile may add work for little benefit. Track draw calls, game and render thread time, GPU time, long frames and peak memory on repeated visits. If memory becomes limiting, first investigate whether hidden collision sources can omit render buffers while preserving their original triangles and contacts.
