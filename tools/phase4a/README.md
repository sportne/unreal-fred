# Market streets

Work in **/Game/World/MarketStreets/L_MarketStreets**. Its terrain, buildings,
existing vegetation, sky materials and other C3 meshes remain shared and read-only.
The additional meshes and finishes live under **/Game/Streetscape**.

## Blender library

Edit the saved files under `Art/Library/Streetscape/` in Blender 5.2. Save them
before export. Do not run a seed over a scene. Each asset is a marked mesh object
with the same object and mesh name `SM_Fred_Example`, unique across files. Use
metres, Z up, -Y toward the street, origin at the base or attachment, identity
rotation and scale. Object location only sets its position in the library. Use
editable geometry or modifiers. The exporter takes evaluated triangles, split
normals and active UVs (V flipped on transfer).

Use unique material names `M_Fred_Example` and constant Principled BSDF base
color, metallic and roughness, or the same surface properties on a non-node
material. Optional material custom properties are `fred_two_sided` (boolean),
`fred_emission` (linear multiplier), `fred_opacity` (unlit pane opacity) and
`fred_texture` (project-relative path to an sRGB T_Fred_*.png in the library
that supplies the base color). Set `fred_ue` to an existing Unreal material
package path to reuse it unchanged. Linked 3I MSG_Bark and MSG_Leaf resolve
to the StreetLife materials automatically. Set an object's `fred_collision` to
`none` for visual-only geometry. Default is `complex`.

## Layout contract

`tools/phase4a/placements.json` uses street coordinates in metres, u toward
Princess Anne and v toward George from William at Caroline, with absolute NAVD88
height. Yaw is counterclockwise degrees from +u. A yaw of zero faces -v.
Additional metadata may record provenance. Example only

```json
{"placements":[
  {"id":"L01_W_001","mesh":"SM_Fred_CurbLantern","position":[20,6.2,14.75],
   "yaw":0,"scale":[1,1,1],"proxy":[0.11,2.1],"folder":"William"}
]}
```

Use unique ASCII identifiers made of letters, digits and underscores. Preserve
IDs when moving or reorienting a prop. Optional scale defaults to unit scale.
An optional proxy is an invisible upright cylinder [radius,height] in metres at
the same origin. Its dimensions are final, regardless of scale. It replaces
visual collision. Optional `slope` is [dz/du,dz/dv] in **street** axes to
tilt a grate to grade. Ground attachments can include `ground_z` to check
the estimated pavement elevation separately from their attachment height.
The optional folder groups placements in the World Outliner.


## Publish a reviewed mesh

From the project root, use a scene filename after the final double dash for
a partial export. Omit the double dash and filename to process all scenes.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- Lantern.blend
```

In a clean UE 5.9 editor with MarketStreets open, Play stopped, no pending
changes and nothing selected, run the equivalent mesh update in editor Python.
Pass file stems, or omit the list to publish every scene.

```python
from pathlib import Path
import runpy
import unreal
scripts = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))/'tools/phase4a'
publish = runpy.run_path(str(scripts/'publish.py'))
publish['run'](['Lantern'])
```

Keep `published.json` with the packages. A mismatch signals either an
interrupted update or a local package edit. Preserve these changes and
compare them with the last checked-in version before proceeding. The transfer
and import reports are under `Saved/phase4a1`. The first guarded operation
records local hashes of the shared files in `protected.json`. Compare and
archive this baseline when intentionally changing the shared world.

## Placement and recovery

With the verified library published and the saved MarketStreets map open,
apply the approved placement set and inspect both reports. As above, use a
single editor with no pending work. Check every proposed move against the
reference images and honor the estimated status of the street survey.

```python
place = runpy.run_path(str(scripts/'place.py'))
place['run']()
place['run']()
```

The second run should report zero changes with the same map SHA-256. Keep
`installed.json` with the map. Actor labels and tags use the placement IDs.
A separate invisible cylinder named with a `_Block` suffix handles walking
collision. A conflicting label, removed managed ID or edited map stops placement.
Explicitly migrate a removed or renamed asset and its users as a separate change.

Before updating packages or saving changed placements, the tools copy the
previous versions into time-stamped `Saved/phase4a1/backups/` directories
and verify their hashes. If interrupted, close Unreal first without saving
the partial operation. Preserve the failed set and any local edits separately.
For an interrupted publish, set aside the affected `Content/Streetscape`
folder and restore the entire prior asset set from the corresponding
`_publish` directory with its `published.json` back under `tools/phase4a`.
For an interrupted placement, restore the saved map from the `_place`
directory and its matching `installed.json` if present. The initial map has
no installation index. Keep the approved placement source separately.
Check the restored package hashes against the matching index before reopening
the editor. Resume with the same reviewed inputs. No recovery step needs
changes to C3, Main or their registries.

An opaque atlas may preview in Blender with one direct Image Texture Color
connection to Base Color. The unpacked image must resolve to the exact
`fred_texture` PNG. Other shader inputs remain constant.
