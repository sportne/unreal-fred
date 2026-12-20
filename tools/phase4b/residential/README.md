# Residential exteriors

Use D for ordinary houses. Use B for a house that needs a custom shell. See the [assembly decision](../../../BLOCK_WORKFLOW.md#choose-the-residential-assembly) and [reference checks](../../../practices/references.md) before choosing. This pilot creates a separate Unreal review map on level ground. It does not replace a house in the streamed world.

For production follow the [residential block process](../../../BLOCK_WORKFLOW.md#residential-block-process). Use the [Elm example](../../../Art/World/ElmPilot/README.md) to adapt an existing rowhouse. Its base record describes a family of saved scenes. The seed command below expects a single-house recipe such as `311.json`.

## Seed once

Use `311.json` only to seed the example. For changes to 311 Germania, open `2321969.blend` in the [editable Germania pilot](../../../Art/World/GermaniaPilot/README.md). Each exterior has its own authored scene. Never reseed these files.

Run from the project root in PowerShell with Blender 5.2, Python 3.12 and Unreal 5.9. The Unreal launcher uses the default Epic installation path and the project's existing ground textures.

~~~powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$tool = "tools/phase4b/residential/blender.py"
& $blender -b --factory-startup --python-exit-code 1 --python $tool -- seed tools/phase4b/residential/311.json Saved/residential/geo
~~~

The destination must be new. If it already contains an authored scene, open `house.blend` there. Save an authored scene and its textures separately before clearing `Saved/`. Preserve any accepted hand edits as a small, independently owned building source before publication.

The [example](311.json) uses VGIN ID 2321969. Coordinates are local meters. The street is on the negative Y side. Each rectangular volume has an origin (`x`, `y`, `z`), width, depth, wall height and gable rise. The roof name gives the ridge axis. Use `material` for the default finish and `"sides": {"back": "brick"}` for a wall override. Opening centers use `u` from the minimum X on front and back or minimum Y on either flank. Opening `z` is the bottom elevation relative to the building origin. Give each volume and opening its own persistent ID.

For B, set `"method": "B"` in a separate recipe copy, seed into `Saved/residential/geo_B` and customize the joined shell in Blender. Its openings still use shared inserts. This starting geometry assumes rectangular, gabled masses. Fit roof intersections, floor setbacks, party walls and transitions by hand where needed. Check for enclosed windows, buried doors or projecting trim on the assembled house.

## Edit and review

Edit the saved Blender scene. Keep its root, placement IDs, upright orientation and positive scale. Edits to a shared mesh affect every instance. Use an independent mesh for a unique variation. Use the existing palette and keep the shader graphs intact. Change panel finishes with an object material slot such as `d_brick`. Keep rectangular panel UVs normalized. Move the opening and its wall cuts together. Check both jambs, the head and the threshold from an oblique view. Check relief and texture continuity separately.

After moving, resizing or repainting panels, switch to Object Mode and run this in the Blender Python console to refresh the texture scale and offset. Adjust the project path if needed. Inspect the result and save. Background export recalculates the coordinates without saving over the Blender file.

~~~python
import runpy
runpy.run_path(r"C:\Projects\unreal-fred\tools\phase4b\residential\blender.py")["refresh"]()
~~~

Then return to PowerShell.

~~~powershell
& $blender -b Saved/residential/geo/house.blend --python-exit-code 1 --python $tool -- export Saved/residential/geo/transfer.json
python tools/phase4b/residential/ue_review.py --render
~~~

Use the corresponding `geo_B` paths and add `--geo geo_B` to review B. A changed transfer creates a separate revision under `/Game/Review/ResidentialPilot/`. Repeating identical inputs rechecks the existing packages. The launcher compares a fresh reload against the build. It stops on conflicting or incomplete revisions. Keep the reports, placement IDs and captures together in `Saved/residential/ue/` until review.

This is a static exterior check. Production integration still requires real grade, collision, neighbor clearance, near and distant meshes, streaming and [the block review](../../../BLOCK_WORKFLOW.md#integrate-and-review). Keep generated transfers, review maps, renders and third-party imagery out of Git.
