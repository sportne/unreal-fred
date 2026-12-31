# R16 water and ground

The regional map uses one opaque, two-sided river material on the twelve existing water components. The C3 master, static meshes, original mesh slots, collision, tree cards and streaming grids stay as published. The regional ground master keeps its page selection, original page colors, grain and mip cap. Its new branch applies broad variation to colored ground with less effect on neutral paving. A damp margin darkens the immediate bank. Ground roughness stays at 0.87.

## What the maps mean

[river.py](river.py) rasterizes the published C1, C2 and C3 water triangles together at four times the final resolution. A diagonal frame along the reach gives the 4096 × 1024 map a pitch of about three metres. Red and green peak where the blurred river covers half of a narrow or wide neighborhood. Red controls the damp edge on land. Both channels tint the shallows on water. Blue adds broad streaks to the current. A second 512 × 512 periodic map holds ripple slopes and a separate field for 38 m ground variation. Together they occupy about 5.67 MiB at BC7 including mips, held resident for world projection. The water uses three texture samples, including two drifting scales of ripples. Ground adds two.

The [geographic ledger](../../phase4c/PIPELINE.md) records USGS NHD features dated 2004–2021 and 3DEP elevations flown 27 December 2022, retrieved 13 December 2026. The ledger presumes the NHD service is public domain and lists 3DEP as public domain. Ground retains the [regional ground sources](../rollout/README.md), including 2021 Chesapeake Bay land cover under CC0. All added patterns are generated locally. The estimated shallows, wet banks and prevailing downstream drift are artistic choices. The waves do not follow every bend. The opaque surface has a view-dependent sky tint and the earlier C3 solar backface fill. There is no modeled refraction, depth survey or moving geometry. The stepped shoreline outline remains visible in places.

## Rebuild

Run Python 3.12 with Pillow 13.0.0 and the local R9 NumPy 2.5.5 dependencies. The builder reads the original phase4c Blender publish caches under Saved. It signs the water subset across the twelve tiles. Generated PNGs and reports go under Saved/R16/river.

```powershell
python -B tools/regional/r16/river.py
python -B tools/regional/r16/river_test.py
```

Use [river_run.py](river_run.py) in two fresh UE PythonScript commandlets with rendering enabled. Set FRED_R16_RIVER_MODE to apply then verify. The installer checks original package digests, creates M_R16_River, T_R16_Shore and T_R16_Ripples under /Game/World/Regional/StreetFinish, extends /Game/RegionalGround/M_GroundPage and saves the twelve external actor packages with the regional river override. Verification checks material wiring, texture settings, package hashes, solar collection, component bindings, actor origins, GUIDs and streaming assignments. It compares the entire report to the apply pass. No generated file in Saved is needed by the game.

## Shoreline evidence

The original [Phase 4C boundary test](../../phase4c/boundary.py) sampled the far bank every 25 m. In `geo_b4`, 24 of 223 samples need a closer look. Twelve edges were over 2 m above the estimated water level, two were less than 15 cm above that level even 8 m inland, and ten differed from the mapped NHD shoreline by over 10 m. These are signs of uncertainty. They do not establish where the true shoreline lies.

With the [local geographic inputs](../../phase4c/PIPELINE.md#inputs-sources-and-recovery), look for `far_shore_uncertain` in `Saved/phase4c/builds/geo_b4/boundary/boundary_report.json` and the corresponding geometry in `boundary_local.geojson` or `boundary_wgs84.geojson`. The [shore check](../../phase4c/geo_b2.py) joins adjacent flags for comparison with USDA NAIP imagery. Its image count can differ from the sample count. It needs network access for uncached imagery.

Use these areas to check both banks, the stepped shoreline, the crease on the island, City Dock and boat launches. Preserve the [playable river and natural island access](../../phase4c/PIPELINE.md#world-boundaries), including the original wading detour 8 m south of a steep climb. Riverbed depths are estimates.

## Review

The R15 noon cloudy baseline used RiverBend, RiverSky and RiverBridge for distant water, Waterside for the woodland edge, and Skyline, Lafayette and IPorch for ground and foliage context. At FOV 78 the following additional BugItGo poses sample the published downtown bank and both channels. They are proposed ghost camera positions.

| Pose | Coordinates and rotation |
| --- | --- |
| BankClose | 10600 -15000 -715 -14 -25 0 |
| SideChannel | 12300 -15000 -850 -7 111 0 |
| MainChannel | 21500 -20000 -850 -6 -130 0 |

The four offline tests cover source and texture signatures, coverage on each mesh, bank falloff, the C1/C2 join and texture wrapping. Check the installed views for distant shimmer, repeated surface patterns, dark banks on paving and visible breaks at streaming boundaries. A still comparison cannot establish animation quality or GPU cost.
