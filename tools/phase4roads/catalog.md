# Plan a street change offline

Run from the project root with the [Phase 4C inputs](../phase4c/PIPELINE.md) and adopted Elm scenes listed in the [pilot guide](README.md). Only refreshing stair controls requires the original adoption transfer.

```powershell
python -B tools/phase4roads/catalog.py --work roads2
python -B tools/phase4roads/catalog_check.py --work roads2
python -B tools/phase4roads/catalog.py --work roads2 --edits Saved/roads2/catalog/test/edits.json --label example --previous Saved/roads2/catalog/current/network.json
```

The first command writes `network.json`, `summary.json` and `recipe.json` to `Saved/roads2/catalog/current/`. The second creates a hypothetical driveway and marked crossing as a regression fixture. The last reports the changed Germania link and both endpoint junctions under `example/`. Use a separate label for each comparison. Keep the edits file outside generated outputs and supply it again on rebuild.

The `--work roads2` option keeps the earlier trial in `Saved/roads/` intact. To compare the new default design with that trial, append `--previous Saved/roads/catalog/current/network.json` to the first command. Pass the new recipe to `geometry.py` with `--out Saved/roads2/geo`.

The catalog covers all 4,494 cached VGIN Q3 2026 centerlines (CC0, retrieved 13 December 2026). Lengths inside the 4C outline total 79.778 km across 729 links. The source ID resolves the complete alignment in the pinned RCL pages. `FT` follows increasing station, `TF` reverses it and `B` permits both. Exact shared endpoints form the candidate movement graph. No turn restrictions, lane allocation or pedestrian routing have been inferred. Grade-separated lines stay distinct at interior crossings. The 4C crossing and deck estimates use public-domain USGS 3DEP data. Two unresolved crossings remain flagged. Widths use the 4C capped pavement estimate. Pilot meshes follow the installed ground and actual modeled road edges.

The profile suggests a treatment only. William's pilot interval uses the commercial profile. Explicit alley suffixes, divided flags and major-road codes or three or more lanes select their own defaults. Other links start with residential dimensions. Unknown side conditions may stay null. Perimeter and continuation edits are blocked. On William, the road ends at station 38.4 m before the fixed approach at 38.83 m. The separate `frontage.terrain_end` in the reviewed patch limits paving on adjacent C1 terrain. It cannot extend the road.

Use a JSON object keyed by `VGIN_RCL:<number>`. For example, this hypothetical change adjusts both curb heights on the Germania pilot and records planning widths in metres.

```json
{"VGIN_RCL:353920":{"dimensions":{"rise":0.11},"right":{"parking":2.1,"planting":0.8,"reserve":0.25}}}
```

The generated recipe feeds `geometry.py --recipe ... --out Saved/roads2/<comparison>`. Only the approved pilot patches generate meshes. Link `dimensions` (`walk`, `rise`, `cap`, `gutter`) and `exceptions` affect pilot geometry. See [the example fixture](catalog_check.py) for station ranges. An entrance uses the driveway fields with type `entrance`. Keep exceptions clear of end transitions. Distances and left/right follow the source line.

Other choices (`profile` outside a pilot, `lanes`, `surface`, `width`, side dimensions, parking and planting) are planning metadata. Curbside reserve candidates leave an estimated 1.5 m path and exclude end transitions and known access intervals plus 1 m. William has no proposed furnishing strip pending a check of individual shop entrances. Verify clearances and missing entrances before placing anything. The catalog identifies dependencies. The pilot generator still assembles an area transfer. Preserve accepted [Blender edits](blender.md) when comparing revisions.
