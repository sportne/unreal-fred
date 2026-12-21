# R5a mature trees

Edit [MatureShade](assets/MatureShade.blend) (24 m tall, 18 m across) or [TallWood](assets/TallWood.blend) (30 m tall, 13 m across) in Blender 5.2. Select a scaffold by vertex group. Keep the grade pivot at the origin, the bark and leaf slots in order, and the leaf triangles grouped by scaffold in equal numbers. The distant mesh fits one hull per scaffold. Placement supplies trunk collision.

These original project scenes were copied unchanged from the 20 December 2026 R5a assets (`R5a-542b193fdc8c338f`). Their folder depth preserves the relative links to [Planting.blend](../../MarketSquare/3I/Planting.blend), which uses the project's procedural bark and leaf maps. The [size estimates](../../../tools/phase4roads/natural-features.md#size-mature-trees) reflect 2021 canopy cover and 2022 USGS 3DEP heights. Species, individual widths and summer silhouettes are inferred. No third-party meshes or photographs are included.

## Export both trees

Run in PowerShell at the repository root after `git lfs pull`. Blender 5.2.1 and Python 3.12 with these packages reproduced the R5a transfers byte for byte on Windows.

```powershell
python -m venv Saved/regional/tree-env
$python = 'Saved/regional/tree-env/Scripts/python.exe'
& $python -m pip install numpy==2.5.5 scipy==1.18.1
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python-exit-code 1 -P tools/regional/trees/build.py
if ($LASTEXITCODE) { throw 'Blender tree export failed' }
& $python tools/regional/trees/buffers.py
```

[build.py](../../../tools/regional/trees/build.py) reads the scenes using the [Phase 4A exporter](../../../tools/phase4a/export.py) and writes two JSON meshes in local east, north and up metres. [buffers.py](../../../tools/regional/trees/buffers.py) checks the source hashes and writes the Unreal-centimetre `.near` and `.far` buffers plus `meshes.json`. All seven outputs go to `Saved/regional/trees/`. These commands leave the historical transfers, placement records and Unreal packages unchanged.
