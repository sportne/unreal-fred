# Market streets

Work in **/Game/World/MarketStreets/L_MarketStreets**. Its terrain, buildings,
existing vegetation, sky materials and other C3 meshes remain shared and read-only.
The additional meshes and finishes live under **/Game/Streetscape**.

## Optional Windows playtest

From the project root in PowerShell, run one command. Close the game
window before switching modes.

```powershell
.\tools\phase4a\Play-MarketStreets.ps1
.\tools\phase4a\Play-MarketStreets.ps1 -Balanced
.\tools\phase4a\Play-MarketStreets.ps1 -Stock
```

All three start MarketStreets as a standalone UE 5.9 game in a 1920 × 1080
window at native resolution, DX11 and Epic quality, uncapped with VSync
and dynamic resolution off. The default uses 100% TSR history. `-Balanced`
uses 150% and `-Stock` keeps Epic's 200%. Choose one mode per launch.
Lower history resolutions store fewer pixels and can soften textures
or make wires and lettering shimmer during movement.

The settings apply to that process only. Add `-DryRun`
to print the command or `-EngineRoot 'D:\Epic Games\UE_5.9'` to select
an installation.

To try just this change in a running editor, enter
`r.TSR.History.ScreenPercentage` in the console and note the value and
`LastSetBy`. Enter `r.TSR.History.ScreenPercentage 100` or use `150`
for the intermediate setting. To return to
scalability control, enter `UnsetCVar r.TSR.History.ScreenPercentage`.
If the original value was set by Console, re-enter that value instead.
Query it again to verify.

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


## Publish a reviewed mesh for 4A.1

For an active junction stage, use the 4A.2 handoff below. The original
4A.1 procedure here describes the initial build.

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

## 4A.1 placement and recovery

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

## 4A.2 junction handoff

The 4A.1 comparison baseline is commit `866018a`, with 526 actors in
MarketStreets. Preserve `placements.json` as the original 80-row layer.
`junctions.json` contains the full desired set for each reviewed stage,
including all 80 original IDs. Only the six parking preview IDs may receive
approved replacements. Retain all existing anchors, collider IDs, arm
bearings and original mesh packages. Use explicit Blender scene names
for the next export and explicit stems in the publisher. Check the recipe
and PNG receipts for regulatory plates before publication.

Additional signal posts use upright collision proxies. Arm, face, wiring,
mount and marking meshes use `fred_collision='none'`. For paint patches
provide each local origin at grade plus the reviewed offset, `ground_z`
from the sidewalk or road beneath it and `slope` in global street axes.
Split non-planar segments when the rise changes. Verify both edges and
avoid covering or duplicating the existing crossing paint.

Before changing the map, record the reviewed 4A.1 stage in the UE editor
using the same scripts path as above. These are async editor Python calls.

```python
junction_views = runpy.run_path(str(scripts/'junction_views.py'))
await junction_views['capture']('before')
await junction_views['sky_samples']('before')
```

The reviewed set through M04 can be exported from the saved Blender
files with the following command. Add further scenes by name only after
review. On a fresh checkout, regenerate these transfers before running the
junction tools. They share the `Saved/phase4a1/transfer` directory.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- SignalPosts.blend SignalArms.blend OneWay.blend PedYield.blend Business3.blend Parking.blend Restrictions.blend SignalHeads.blend Walk.blend Countdown.blend Accessible.blend Approach.blend Marking.blend MarkingParking.blend MarkingBike.blend
```

The reviewed layout is checked in. Regeneration is optional and only
needed for layout changes. Rebuilding it with
`python tools/phase4a/junctions.py --through M04 --write` requires
`Saved/phase3m4/site/site.json` and `Saved/phase3m4/site/report.json` from
the same street transfer. Review the result before applying changed rows.
Keep edits in the saved scenes. See [the bicycle stencil notes](marking_bike.md)
for the manual drawing and grade fitting steps.

With a clean editor on MarketStreets and the approved `junctions.json`,
run the following using the same `scripts` path as above. For partial
updates select the reviewed stems. Place only when every mesh in the
layout is available. Rerun to check for unchanged packages and actors.

```python
stems = ['SignalPosts','SignalArms','OneWay','PedYield','Business3',
         'Parking','Restrictions','SignalHeads','Walk','Countdown',
         'Accessible','Approach','Marking','MarkingParking','MarkingBike']
publish = runpy.run_path(str(scripts/'publish.py'))
publish['run'](stems,junctions=True)
assert not publish['run'](stems,junctions=True)['changed']
place = runpy.run_path(str(scripts/'place.py'))
place['run']('junctions')
assert not place['run']('junctions')['changed']
```

`junction_base.json` pins the 4A.1 sources, initial layout, library
packages and sky sequences. Both export and publication check sign recipes
against the supplied atlas receipts. Placement checks the desired rows and
original actor fingerprints, traces ground at each pivot and allows only
invisible proxy cylinders to block the walker. Check
`Saved/phase4a2/ue` for mesh and material results. Each placement report
and its exact input are in a subfolder named for the first 12 hex digits
of the layout SHA-256. Follow the recovery guidance above for either stage.
The `junction_owners` section of `published.json` records which Blender
scene supplies each 4A.2 mesh, material and image package. To reuse a
finish supplied by another scene, set `fred_ue` to its existing package.
Renaming a package or moving it between scenes requires a separate migration.
An in-place mesh update can flag the open map as modified. If the clean-map
check interrupts publication, preserve any edits and use the recovery steps
above before running placement. Do not save the map from an interrupted pass.

Once the updated placement stage is saved, reopen the same map and repeat
with `'after'`. The before pass refuses a different map digest. Both passes
use unsaved template copies. Retain `Saved/phase4a2/final/cameras.json`
with the two sets. Compare all four junctions from the recorded approach
directions. Lift, Collar and arrow shots check the upper fittings. Plan
shots check paint alignment. The sky subfolders are fixed samples from
the existing day and clear-weather recipes, separate from live gameplay.

The two bicycle close-ups use `await junction_views['extra']('before')`
and `await junction_views['extra']('after')` on the installed 4A.2 map.
These supplementary views require the original 4A.1 installation ledger in
`Saved/phase4a2/ue/base_installed.json` and the 408 original C3 actor records
in `Saved/phase4a1/c3_actors.json`. In the before pass, the script removes
only the additional actors from an unsaved temporary copy, restores the P02
blank and verifies all 526 actors against those records. `extra.json` records
this reconstruction separately from the original 85 matched views.

## 4A.3 utility handoff

The accepted M04 map has 609 actors. Keep its 158 rows at the start of
`utilities.json`. Its 43 collision cylinders and 158 visuals retain their
original labels, transforms, meshes and settings. `utility_base.json`
extends the 4A.1 pins to the M04 materials, textures, meshes, saved Blender
library, layout and inherited ledger entries. Every utility update checks
the current map against `installed.json`. The first also checks the accepted
M04 map hash. Keep the original street, curb and building assets read-only.

The AG07 layout contains 192 visuals and 48 blockers. The shallow arm
reuses the accepted Roadway mesh. Export the reviewed new scenes by name.
The notice artwork is inferred. Its recipe and image must agree during
both export and publication. Run `python tools/phase4a/lane_notice.py --check`
to review the receipt. Keep the edited artwork and saved Blender scenes.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- Timber.blend Lids.blend Guy.blend Inlet.blend Wires.blend Plates.blend Meters.blend CrownBox.blend Grating.blend Hatch.blend ServiceBank.blend LaneWires.blend LaneNotice.blend
```

Use the same clean UE editor setup as above. Run the placement step only
when all meshes in the selected layout are available. The saved
`utilities.json` is sufficient. To rebuild it after location changes,
use `python tools/phase4a/utilities.py --through AG07 --write` with the
same street transfers as the M04 layout and review the diff.

```python
stems = ['Timber','Lids','Guy','Inlet','Wires','Plates','Meters',
         'CrownBox','Grating','Hatch','ServiceBank','LaneWires','LaneNotice']
publish = runpy.run_path(str(scripts/'publish.py'))
publish['run'](stems,utilities=True)
assert not publish['run'](stems,utilities=True)['changed']
place = runpy.run_path(str(scripts/'place.py'))
place['run']('utilities')
assert not place['run']('utilities')['changed']
```

The same commands accept later scene stems and the corresponding reviewed
utility stage. Publication records `utility_owners` in `published.json`.
Reports are in `Saved/phase4a3/ue`. Recovery uses the same verified backup
folders described above. To capture the baseline before any placement,
load `utility_views.py` via `runpy.run_path`, then await its `capture('before')`
and `sky_samples('before')` functions. Additional approved angles may use
`capture('before',append=True)` while the M04 map is still installed.
Use the same two functions with `'after'` for the final comparison. Keep
`Saved/phase4a3/final/cameras.json` with both sets of frames.

In a utility row with `proxy`, optional `proxy_position` sets the cylinder's
bottom centre in absolute street metres [u,v,z]. Omit it to use the
visual pivot. A side-mounted enclosure can have its own narrow cylinder
while retaining the original pole and its existing collision settings.
Check the blocking face and a walk past both sides with the player capsule.

## 4A.4 character handoff

AG07 starts with 192 visuals and 48 blockers. `character_base.json` pins
the inherited utility library, layout, ledgers, three StreetLife packages
and the reviewed WP09 prefix. Only five signed plaza lamp visuals and the
lamp blocker move among inherited actors. Their previous and updated
fingerprints are verified as a group. The new shoe references the original
roadway finish. The five F02 baskets use the existing StreetLife static
mesh directly with its original liner and cast slots. Their components
are visual only, with separate cylinders. Keep the 3I sources and existing
square actors unchanged.

For the complete N15 release, export only the seven reviewed character
scenes. The exporter verifies each edited atlas against its recipe and
receipt. The baskets need no new export.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- PlazaShoe.blend Panels.blend HistoryMarker.blend ChurchDisplay.blend Visitor.blend Shops.blend BannerStandard.blend
```

Start with the saved MarketStreets level, Play stopped, nothing selected
and no unsaved changes. In editor Python, use the existing layout and
matching installation ledger. Run this twice as shown to check for drift.

```python
import runpy
from pathlib import Path
import unreal
scripts = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))/'tools/phase4a'
publish = runpy.run_path(str(scripts/'publish.py'))
stems = ['PlazaShoe','Panels','HistoryMarker','ChurchDisplay','Visitor','Shops','BannerStandard']
publish['run'](stems,character=True)
assert not publish['run'](stems,character=True)['changed']
place = runpy.run_path(str(scripts/'place.py'))
place['run']('character')
assert not place['run']('character')['changed']
```

These calls use the checked-in `character.json`. During review, a frozen
input in `Saved/phase4a4/layout/F01.json` can instead be selected with
`place['run']('character',snapshot='F01')`. Keep the same snapshot on
repeat. Later stages must retain all installed IDs. Paired supports use
`proxy` and `proxy2`, with `proxy_position` and `proxy2_position` specifying
their bottom centers in street metres. Both are upright and use final
dimensions. Actor suffixes are `_Block` and `_Block2`.

The N09 post has a single centered cylinder. Check the marker's downhill
corner with the capsule head during close approaches. The N10 case uses
one offset cylinder, 0.33 m radius, because the churchyard gate allows
access from behind. Keep the front clear of the original rail. The N22
board has no collision. Sample grade under its anchors using the local
ground estimate so traces start below the gable roof.

N08 reuses the William bearing and bands below the existing blade.
Check both sides at Crown. The six N15 standards are separate bare
frames with single 0.115 m radius cylinders. Walk the Caroline alley
beside the brick wall at v=38.40 m. Check the drain near post 003 and
the service door at u=40.06 m. Expect 220 managed visuals, 71 cylinders
and 408 retained actors. The original WP09 lamp position must be clear
and the moved lamp must block at (94.12, 14.25) m.

Keep `installed.json` and `published.json` with the packages. Use the
backup and recovery process above. See `Saved/phase4a4/ue` for the input
snapshot and reports. Preserve the original 4A.3 installation ledger as
`base_installed.json` there for late camera checks.

In `character_views.py`, await `capture('before')` and `sky_samples('before')`
on the approved AG07 map. Use the same calls with `'after'` on the updated
map. To append daylight angles to the baseline, add new camera names and
await `extend()`. After the first placement this reconstructs AG07 in an
unsaved template, restoring the six moved actors and removing only new
managed actors in that copy. It verifies all 648 original actors against
the approved ledger and C3 records before recording the extension. Keep
the provenance in `before/level.json` with the matched captures.

## 4A.5 Crown correction

The saved map includes a placement correction over the exact N15 layout.
Keep `character.json` unchanged. `crown.py` turns only the William blade,
district rider, More Shops blade and their four mounting parts by 180°
around the existing mast. From the Crown arcade the pair now reads on
the right. The independent hanging shop graphic and the Caroline blade
and grip stay fixed. See `crown.json` for the approved map, layout and
actor fingerprints.

To apply to the approved N15 installation or verify the saved correction,
open MarketStreets and use a clean editor as above. No mesh export,
transfer cache, atlas rebuild or package publication is needed.

```python
import runpy
from pathlib import Path
import unreal
scripts = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))/'tools/phase4a'
crown = runpy.run_path(str(scripts/'crown.py'))
crown['run']()
assert not crown['run']()['changed']
```

First application requires the exact approved N15 map and its matching
ledger. The script verifies 291 managed actor records before editing,
backs up the map and ledger, applies the seven transforms and reloads.
It rechecks all 71 cylinders and 408 retained actors. A repeat checks
the installed correction without saving. Once installed, the character
placement command also verifies this revision. For a later layout,
start from `crown['turn'](items)` with validated N15 input rows, keep
the corrected fingerprints and add a distinct stage guard. Do not pass
an older snapshot over this installation.

If interrupted, close the editor without further saves. Restore
`Content/World/MarketStreets/L_MarketStreets.umap` and `installed.json`
together from the same verified pre-change backup in
`Saved/phase4a1/backups/*_crown`. Reopen and repeat. Check both street
faces from the Crown arcade, the perpendicular Caroline clamp and the
walk past the cabinet.
