# R8e · Central terrain batching

**The split saved about 1 ms of GPU time at both joins.** Retain the visual batching for evaluation. Resolve two contact discrepancies before adoption. Launch the corrected local trial with `Saved/regional-rollout/R8e/Launch.cmd`.

The [R8c audit](R8c.md) found that hiding C314 and C320 saved about 0.73 ms of GPU time downtown. This test keeps the surfaces visible. It starts from [R8b](R8b.md), with its original tree rendering and collision. R8a was the reference at the time of this trial.

## What changed

The [terrain script](ue_terrain_batch.py) groups whole triangles by the 250 m square containing their centroid. Unreal can then skip drawing sections outside the view. Each of the two persistent actors has 60 occupied squares. The other four on each side already belong to the separate central pilot area. A triangle can extend beyond its assigned square. Its shape and the section bounds follow the original vertices.

The two meshes contain 1,059,788 triangles. The counts by surface explain why a general-purpose change to texture coordinates would be risky.

| Surface | Triangles |
|---|---:|
| World-projected ground | 286,942 |
| Curbs | 424,359 |
| Gutters | 141,265 |
| Site brick | 260 |
| Site slabs | 206,962 |

Curbs represent 40.0% of **these two terrain meshes**. Including gutters raises that share to 53.4%. The [regional road generator](../../phase4roads/regional_geo.py) creates separate strips for the curb face and top and follows terrain edges. Long, nearly straight runs are candidates for reducing subdivisions. Preserve changes of grade, curb ramps, corners and joins. R8e measured spatial batching and did not isolate the cost of curbs.

The trial keeps the five material slots, component overrides, texture coordinates, shading data and original transforms. A scan of the ground corners within these sections found 849,203 distinct combinations of position, normal, tangent, bitangent and UV. Ignoring UV alone reduced that to 831,513, about 2% fewer. This is a comparison of attributes before the build. The trial leaves welding and simplification out.

The first build used half-precision UVs by default. It changed the rendered coordinates on all 772,846 triangles outside the ground slot. We discarded it before benchmarking. The corrected version copies the original LOD build settings, including full-precision UVs and the original distance field scale. Its render vertex count increased by 301 to 2,764,698. The cook kept all 1,123 existing actor assignments in their previous streaming cells.

## GTX method

Packaged UE 5.9 Development on a GTX 1650 SUPER. DX11, native 1920 × 1080, TSR with 100% history and two 1024 shadow cascades. The cameras advance at 30 simulation steps per second while rendering uncapped. Each comparison uses the same poses and excludes warm-up. Average FPS uses total frames divided by elapsed time. Late frames exceed 16.67 ms. The GPU times are medians. Primitive counts include multiple passes.

The storefront and original sidewalk walks are east of the two modified meshes. The 15 m/s central flight at x = −125 m stays inside the pilot cutout. These views measure the effect of nearby terrain on rendering. The rapid downtown and woodland flights are streaming diagnostics. The 900 m/s route is outside the gameplay target and was omitted.

Two further paths sit over the modified terrain. A 17 m sidewalk walk crosses an internal C320 section boundary at 1.5 m/s. An elevated 180 m flight crosses C314 and C320 at x = −990 m and 15 m/s.

## Results

Pairs read R8b → R8e. Each row pools two matched launches per build except the elevated slow crossing, which ran once per build. Five extra R8b runs checked for drift and are excluded from the table.

| Camera route | Frames per build | FPS | GPU ms | Late frames | Worst ms |
|---|---:|---:|---:|---:|---:|
| C320 sidewalk join | 680 | 74.26 → 80.16 | 13.45 → 12.46 | 3 → 1 | 17.48 → 16.72 |
| Sidewalk boundary | 760 | 83.10 → 88.43 | 12.00 → 11.25 | 4 → 4 | 31.64 → 23.82 |
| Market Square shops | 800 | 79.90 → 84.42 | 12.50 → 11.83 | 0 → 0 | 15.35 → 15.26 |
| Terrain join at 15 m/s | 720 | 65.04 → 68.65 | 15.66 → 14.63 | 35 → 17 | 20.35 → 18.16 |
| Pilot at 15 m/s | 720 | 66.67 → 71.45 | 15.22 → 14.00 | 17 → 5 | 18.88 → 17.15 |
| Riverbank | 480 | 66.59 → 66.62 | 15.06 → 15.07 | 19 → 13 | 20.46 → 20.05 |
| Elevated slow crossing | 401 | 75.91 → 78.89 | 13.13 → 12.60 | 5 → 4 | 25.98 → 24.99 |
| Downtown stress | 636 | 67.45 → 71.22 | 14.53 → 13.88 | 69 → 36 | 44.18 → 45.32 |
| Woodland stress | 636 | 68.13 → 70.07 | 14.58 → 13.99 | 88 → 70 | 46.37 → 40.60 |

On the 15 m/s terrain crossing, median submitted primitives fell from 7.92 to 4.70 million despite draw calls rising from about 1,003 to 1,251. Both runs gained at least 0.99 ms of median GPU time. The riverbank showed no consistent GPU change. The 99th percentile worsened on both rapid stress flights, so the higher average does not establish a steady 60 FPS.

All 21 paired views including MS01–06 had mean absolute RGB channel differences below 0.004 on a 0–255 scale. The packaged build grew by 3.52 MiB.

## Collision review

**Keep experimental.** The corrected render data matched all triangle positions, normals, UVs, winding and effective materials. Three corners on two curb triangles differed by one packed tangent step. Ground heights and sweep distances matched at the tested joins. The 20 m sidewalk check had 401 equal ground samples and 800 clear sweeps.

At two of 6,629 edge samples, the capsule's impact normal crossed Unreal's default walkability threshold of about 44.8° even though the contact distance matched. The reported surface angle changed from 0.5° to 70.0° at the curb and from 31.3° to 45.9° on terrain. The change persisted at nearby points. Check actual character movement at the curb (−125002, 73847, 2995) and terrain (−34293, −150000, −780) in Unreal centimetres. If needed, keep the original continuous collision surface and batch only the visible mesh. No change to the adopted build.
