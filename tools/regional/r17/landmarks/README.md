# Chatham and civic building transfer

Use the [saved manor and its export](../chatham/README.md) and the [O and Q recipes](../civic/README.md). Keep both HV houses in place. No original building ID covers the manor. This transfer adds it to the existing spatial actor 0202 as scenery beyond the far bank. The project travel limits remain in force.

| Actor | Changes |
|---|---|
| `SM_Regional02_0199` | Replace 42,868 triangles of CityBlocks part 00 for 2317207 and 2317173. Preserve 67,132 triangles there, both other parts and the earlier housing and collision components. |
| `SM_Keep_C2_building_block_0` | Replace the 19,790 triangles of 2317139. Keep 81,947 other triangles and the existing survey solid. This church actor is always loaded. |
| `SM_Regional02_0202` | Keep the original buildings and add Chatham Manor and its garden at a local pivot of (34000, −54000, 2000) Unreal cm. |
| HLOD building cells X0 Y0 and X0 Y−2 | Replace only the 0199 and 0202 instances. Keep 0200, both HLOD actors and their instance transforms. |

[build.py](build.py) identifies the original civic spans by exact material paths and LOD0 triangle bytes, including winding and all UV and palette values. The per-building hashes came from the untouched block recipes at `0b950505`, rebased with the CityBlocks packer. Any shifted span or different donor fails the transfer. For a new donor, rematch the original recipe faces before recomputing the spans.

The four buildings and two trimmed meshes use [R15 D3](../../r15/README.md). Ground follows the terrain at full resolution. Each actor gets one hidden, two-sided solid for new collision. Civic solids supplement the existing closed envelopes. The manor has its own shell. The [garden paths](../chatham/grounds.md) have a continuous walking surface 22 mm above terrain.

Beyond the building cells, [skyline.py](skyline.py) uses the R3a surviving owner order. The range for City Hall is [374,432) and the courthouse uses [464,522). The rest of 0199 and all of 0202 keep their geometry and vertex colors. Check the simplified portico and lantern against the front recipes when revising them. The manor proxy reads the brick and slate faces from the exported collision shell. Keep those material assignments. Avoid a stock HLOD rebuild.

## Rebuild

Use the project root, Git LFS content, UE 5.9 with the editor closed, and the original [block expansion](../../blocks/expansion/README.md) survey and terrain caches. Desktop Python needs NumPy and Shapely as in the block pipeline. If needed set `UE_ROOT` to the engine installation directory. Start with the saved Blender scene.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background Art/World/R17/Chatham.blend --python-exit-code 1 --python tools/regional/r17/chatham/scene.py -- export
$transfer = 'tools/regional/r17/landmarks'
python -B "$transfer/run.py" probe
python -B "$transfer/run.py" grade
python -B "$transfer/run.py" site
python -B "$transfer/build.py" --check-cuts
python -B "$transfer/build.py"
python -B "$transfer/run.py" assets
python -B "$transfer/run.py" rehearse
python -B "$transfer/run.py" install
python -B "$transfer/run.py" verify
```

The first three commandlets only read the city. They export the original donors, actor inventory, local ground and tree placements to ignored `Saved/R17Landmarks/`. Check terrain and approach clearance before installation. For later revisions to the same inputs, repeat from `build.py`. The optional `--architecture` flag omits the garden for early trials. Use the full plan for installation.

`assets` saves only new, content-addressed meshes in `Content/World/Regional/Landmarks`. `rehearse` checks all bindings in memory. `install` saves changed external actors only if their original hashes or the previous installation receipt still match. Inspect an unfamiliar actor or mesh in the editor before revising any pin. Keep the installation receipt until verification finishes. A fresh `verify` checks source and rendered LOD0 data, generated levels, collision, proxy vertices and colors, placements and retained components. Keep both original donor sets for rebuilds.

Before packaging, compare the verified `Saved/R17Landmarks/release.json` with the previous release. Copy the reviewed receipt here for [package.py](../../baseline/package.py). Retire only superseded trial assets after confirming they have no active references. Check the same cameras on both sides of the distance changes, the garden, street approaches and MS01–MS06 in the packaged city.
