# Distant scenery comparison

One optional Windows Development build runs four modes on `L_RegionalStream`. The comparison starts with production grouping off to avoid applying it twice. The ordinary playtest and project content are restored after the comparison.

| Mode | What changes |
|---|---|
| `control` | Unchanged game rendering, including the existing six-triangle distance level. |
| `woodland` | Fit overlapping groups to high tree crowns within a local 24 m radius. Keep shade and street tree positions separate. At 1 km introduce the groups. Keep the prior representation through the largest center displacement plus 1 m of overlap. The grouped layer approximates a continuous skyline with the original leaf materials. |
| `ground` | When the nearest point of a complete component box clears 260 m, hide its visual and draw the reduced one. Switch back inside 250 m. The original keeps collision. The low river backdrop stays intact. |
| `both` | Both changes with the same distances. |

## Decision and visual review

The [GTX city launch](../r15/profile.md) now uses the [woodland code](../../../Plugins/FredLighting/Source/FredLighting/Private/FredWoodland.cpp). The native city and Market Square keep their original trees. The ground and combined modes remain experiments. The grouped trees gained about 6% on each of two repeated flights. The simplified ground gave no consistent improvement on those flights. The combined mode kept the canopy problem and added a second preload. These were targeted comparisons, separate from the full city score.

Two independent reviewers (Astra and Claude Opus 5.6) compared masked views before seeing which letter represented each mode. A was the current city, B both changes, C ground and D woodland. Both considered the four versions close on William Street, MS01 and the usual oblique flights. The downtown skyline and road continuity held. The existing stepped riverbank remained visible across versions.

Both preferred A and C for unrestricted flight. In the overhead view between the highway and the running track, B and D replaced irregular foliage with large round patches and exposed ground. In the 60-frame climb, larger crowns appeared at the top of the central wood by frame 13, spread down the roadside by frames 24–29 and covered most of the wood by frame 40. The trees appeared to grow as the camera climbed. The defect would be easy to miss in the street views alone.

The local game captured 17 stills and two 60-frame sequences per mode at 1920 × 1080 and 80% TSR input. The independent reviews used selected stills and frame crops. Timing excluded image capture.

## Packaged city check

The December 30, 2026 Windows Development build `b0def536cbc03cbc` averaged **66.99 → 70.91 FPS (+5.84%)** over the same two flights, pooling 1,160 frames per setting by elapsed time. All four enabled launches beat both controls on their respective routes. The [earlier full-city average](../r15/gtx/README.md) predates this change. These two routes cannot predict the gain for the full suite.

| Route | Frames per setting | FPS, off → on | Change | p95 ms, off → on | p99 ms, off → on | Frames over 16.67 ms, off → on |
|---|---:|---:|---:|---:|---:|---:|
| Lafayette | 440 | 64.45 → 71.70 | +11.25% | 21.31 → 19.25 | 26.48 → 27.25 | 124 → 57 |
| Glide | 720 | 68.65 → 70.43 | +2.60% | 15.95 → 15.79 | 16.87 → 18.76 | 9 → 19 |

The slowest 1% of frames took longer on both routes. Glide's second enabled run accounted for 16 of its 19 frames over budget. Across both flights, frames missing 60 FPS fell from 133 to 76. Startup took an extra 447–451 ms outside scoring.

The GTX 1650 SUPER used driver 617.24 and UE 5.9.0-61469031. We alternated Lafayette (220 frames) and Glide (360), running each pair with grouping off, on, on and off. The [launcher plans](../r15/gtx/rhi.py) used the same D3D11 SM5 settings, 80% TSR input, 1080p output and fixed 30 Hz simulation throughout. Only `fred.Woodland` changed. Startup and both status checks matched in every launch. A second scoring pass reproduced the results.

The enabled game built 81,605 distant instances in 142 batches from 337,813 originals across 1,597 components. All 17 local 1080p views, including MS01–06, matched the woodland trial within 0.002 mean absolute RGB levels on a 0–255 scale. Native launch left grouping disabled. Market Square had no setup. With instance culling disabled the game rejected the change before adding any batches.

## Geometry checks

| Replacements | Count | Original triangles | Reduced triangles |
|---|---:|---:|---:|
| Terrain | 85 | 1,483,830 | 694,442 |
| Street and site surfaces | 57 | 907,186 | 709,588 |
| Regional roads | 6 | 257,907 | 253,031 |
| All changed assets | 148 | 2,648,923 | 1,657,061 |

These totals describe whole assets. Only distant, loaded and visible sections can contribute to frame savings. The trial preloads all reduced visuals in the enabled modes during warm-up, keeping their memory cost in those runs. Foreground terrain, roads, street paint, materials, actors and colliders stay in the existing project. No map is resaved.

The reducer locks borders, checks the directed perimeter and draws replacement corners from the original material and UV data. UE reloaded all 148 meshes with the expected materials, winding and positions. Some generated meshes had near-zero tangent notices. Render geometry checks do not certify shading. Checks on the six modified roads found a maximum vertical change of 1.994 mm or less. Two candidate roads and incompatible portions of the others retain the old geometry for paint clearance. See [the crossing test](GroundCheck.py) for why a corner check alone can miss errors. At stacked crossings, leave ambiguous changes out.

In the separate comparison (`2e117d3d07e933b3`), [woodland](Woodland.cpp) saved 0.88 ms per frame on both repeated flights. Adding [ground](Ground.cpp) to woodland saved 0.05 ms on Lafayette but cost 0.07 ms on Glide, within normal variation. Ground setup took 554–766 ms. Only two of six eligible roads switched on Glide, so costs elsewhere remain uncertain.

## Trial lifecycle

- `trial.py snapshot` checks the existing playtest and records the starting file manifests under an unused `Saved/Horizon/original`. Keep the verified `Saved/LocalPlaytest` directory at `Saved/Horizon/original/Game` for restoration, moving it only when no client is using it. The trial uses the same launch path.
- With the editor closed, use the UE 5.9 PythonScript commandlet on [GroundAssets.py](GroundAssets.py), first with `FRED_GROUND=dump`. Run [GroundReduce.py](GroundReduce.py) with desktop Python, NumPy 2.6.0 and meshoptimizer 0.2.30a0. It also writes `GroundList.inl`. Use two fresh commandlets with `FRED_GROUND=build` and then `verify`. Use an empty `Content/HorizonGround` for the build. Run `GroundCheck.py` on desktop Python. The synthetic crossing test alone is `GroundCheck.py --test`.
- `trial.py install` verifies the new assets against the readback and stages three source files plus the include in FredLighting. `trial.py cook` packages both maps and the trial folder. `photos.py smoke both` exercises setup and status in flight. Use `views`, `climb` and `approach` with `control woodland ground both` for the separate visual comparison. Use [the GTX runner](../r15/gtx/horizon.py) for timings. The runner checks the mode at launch and around scored frames.
- After both machines finish, verify the trial game, source and original game receipts. `trial.py restore` retires only the staged source and meshes. Restore the original local package and its matching World Partition cook log separately. Rebuild the regular game and editor modules. Recheck the source, project and game manifests, the startup map and the [baseline package](../baseline/package.py) before discarding trial output.

This comparison used the existing city geometry and materials. The generated meshes, package copies, build products and review pictures are temporary.

## Repeat the four modes

Use a verified trial cook with production grouping off, an empty `FredPlaytest` on the [dedicated GTX host](../r15/gtx/README.md#repeat) and a fresh label up to five characters. Set `$gtx` to that host's SSH alias. Omit the host option to rescore locally before cleanup.

~~~powershell
python -B tools/regional/r15/gtx/horizon_test.py
python -B tools/regional/r15/gtx/horizon.py hz01 --host $gtx
~~~

The runner applies one mode at tick 60 and checks `Fred.Horizon.Status` before and after each scored interval. The 28 launches include repeated Lafayette and Glide flights plus WilliamWalk, MS01–MS06 and Skyline. Keep the 9,220 frames separate from the [full city score](../r15/gtx/README.md).
