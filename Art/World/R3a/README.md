# R3a residential sources

Search [scenes.json](scenes.json) by stable ID, for example `VGIN:2305455` in [0028.blend](scenes/0028.blend). The 85 scenes contain 240 estimated exteriors from 79 streamed batches. The seven `_extra` scenes own later additions. The [selection](selected.json) records fitted corners, entrance, road and sampled grade in local ENZ meters. The full candidate inventory used for R11 stays local under `Saved/regional-rollout/R3a/buildings/`.

## Edit and export

Run `git lfs pull` first. Edit the owning scene. Preserve the root, batch, placement IDs and seven shared mesh shapes. Adjust upright placements or assign existing finishes at object level. Use `d_` finishes on wall panels. The [exporter](../../../tools/regional/buildings/export.py) refreshes wall UVs in memory and never saves or reseeds a scene.

From the project root, use `verify` before editing. It compares the source files, ten texture maps and all 14,319 placements to the [baseline](baseline.json). Use `export` after editing.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = 'tools/regional/buildings/export.py'
& $blender -b --factory-startup --python-exit-code 1 --python $script -- verify
& $blender -b --factory-startup --python-exit-code 1 --python $script -- export
```

The output in `Saved/regional-export/R3a/buildings/` includes `transfer.json` and updated scene hashes. No Unreal assets change. Collision follows the exported placements. The distant silhouettes follow [recipes.json](recipes.json). Reconcile wall, roof, paint or footprint changes in the recipes and check the silhouettes against the near models before integration. Regenerate collision and distant arrays after each export.

- For a local preview, replace `export` with `publish` to also write the arrays using Blender's NumPy.
- To reproduce the original Windows array hashes, run the following after `export` with Python 3.12.10. Blender 5.2.1's bundled NumPy 2.3.4 gives slightly different rounding on 20 arrays, under 0.000000000001 m in this baseline.

```powershell
python -m venv Saved/r3a-env
& Saved/r3a-env/Scripts/python.exe -m pip install numpy==2.5.5
& Saved/r3a-env/Scripts/python.exe tools/regional/buildings/publish.py
```

## Origin and reuse

R3a used the project's regional02 shells and residential kit. [Input receipts](evidence.json) identify historical files used to select the houses. The exporter needs none of those local caches. VGIN 2026 Q4 footprints and Q3 road identities are CC0. USGS 2022 3DEP is public domain. Geography was retrieved 13 December 2026. Use, height, openings and finishes are estimates. The artwork and procedural maps retain the project's existing rights. No reference imagery is included.

Blender 5.2.1 saved copies with relative links to the byte-identical [ElmPilot](../ElmPilot/) maps. Each registry entry retains the historical `original_sha256` and relinked `sha256`. Only the map paths change in the baseline transfer. The original local rollout and its input hashes remain separate.
