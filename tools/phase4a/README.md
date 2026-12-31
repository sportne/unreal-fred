# Market Square street furniture and signs

For **Market Square and L_RegionalStream**, use the [R16 installation and checks](../regional/r16/square.md). Both maps incorporate the 220 placements and 71 blockers from the [Crown revision](#crown-correction). The earlier layouts overlap. Stacking them duplicates actors. For the current game use the [shared playtest](../regional/baseline/README.md).

This guide covers the Blender sources and the historical `/Game/World/MarketStreets/L_MarketStreets` map. Its shared C3 assets stay read-only. The library lives under `/Game/Streetscape`. The original tools require their own package signatures. R16 changed shared lighting and prop packages. Reproduce a historical stage only in an isolated copy with its matching packages and ledgers. Preserve the pins if a check fails.

| Artwork | Source and maintenance notes |
| --- | --- |
| Lettering and signs | [Street names, font revision and license](signs.md), [regulatory plates](reg.md), [parking](parking.md), [accessible parking](accessible.md) |
| Public information | [Interpretation panels](panels.md), [visitor board](visitor.md) |
| Paint | [William bicycle stencils and grade fitting](marking_bike.md) |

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

A side-mounted enclosure can use `proxy_position` for its cylinder's absolute street coordinates [u,v,z] at bottom center. Paired supports use `proxy2` and `proxy2_position` for the second cylinder. Blockers carry `_Block` and `_Block2` suffixes. Keep the pole and its original collision when fitting a separate enclosure. Check both sides with the player capsule.

An opaque atlas can preview with one direct Image Texture Color connection to Base Color. Keep the other shader inputs constant and resolve the unpacked image to the exact `fred_texture` PNG.

## Publish a reviewed mesh

Use the release matching the source map. Each layout includes its predecessors. Keep the original IDs, anchors, collider IDs, bearings, materials and meshes unless the stage explicitly allows a change.

| Stage | Required inputs and changes | Result in MarketStreets |
| --- | --- | --- |
| 4A.1 | Initial `placements.json`. Keep this layer fixed at commit `866018a`. | 80 rows, 526 actors |
| 4A.2 junctions | `junction_base.json` pins 4A.1, the library and sky. `junctions.json` permits six parking preview replacements. | M04, 158 visuals and 43 cylinders |
| 4A.3 utilities | `utility_base.json` pins M04 including materials and ledgers. `utilities.json` retains all 158 rows first. The shallow arm reuses Roadway. | AG07, 192 visuals and 48 blockers |
| 4A.4 character | `character_base.json` pins AG07, three StreetLife packages and the WP09 prefix. `character.json` moves only five inherited plaza lamp visuals and their blocker. Five F02 baskets reuse StreetLife with separate cylinders. | N15, 220 visuals, 71 blockers and 408 original actors |

Use the checked-in layouts. To regenerate changed locations run `python tools/phase4a/junctions.py --through M04 --write` or `python tools/phase4a/utilities.py --through AG07 --write` with matching `Saved/phase3m4/site/site.json` and `report.json`. Review the diff. Export and publication check atlas recipes and receipts. Check the inferred notice with `python tools/phase4a/lane_notice.py --check`.

Run from the project root. Export only the reviewed scenes for that stage. All use `Saved/phase4a1/transfer`. For the original library only, omitting `--` and the file list exports all scenes.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$export = @('-b','--factory-startup','--python-exit-code','1','-P','tools/phase4a/export.py','--')
# 4A.1 example
& $blender @export Lantern.blend
# 4A.2
& $blender @export SignalPosts.blend SignalArms.blend OneWay.blend PedYield.blend Business3.blend Parking.blend Restrictions.blend SignalHeads.blend Walk.blend Countdown.blend Accessible.blend Approach.blend Marking.blend MarkingParking.blend MarkingBike.blend
# 4A.3
& $blender @export Timber.blend Lids.blend Guy.blend Inlet.blend Wires.blend Plates.blend Meters.blend CrownBox.blend Grating.blend Hatch.blend ServiceBank.blend LaneWires.blend LaneNotice.blend
# 4A.4
& $blender @export PlazaShoe.blend Panels.blend HistoryMarker.blend ChurchDisplay.blend Visitor.blend Shops.blend BannerStandard.blend
```

Use one clean UE 5.9 editor on the saved MarketStreets map. Stop Play, clear selections and resolve unsaved work. Check `installed.json` and `published.json` against the packages. The first guarded operation pins shared files in `Saved/phase4a1/protected.json`. Preserve that baseline before any intentional change. Record [comparison views](#compare-the-stages) before changing the map.

In editor Python, choose the matching `layer` and exported file stems. For 4A.1 set `layer = None` and use `['Lantern']` for the example. For 4A.2 and 4A.3 choose `'junctions'` or `'utilities'`. The following selects 4A.4.

```python
from pathlib import Path
import runpy, unreal
scripts = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))/'tools/phase4a'
publish = runpy.run_path(str(scripts/'publish.py'))
place = runpy.run_path(str(scripts/'place.py'))
layer = 'character'
stems = ['PlazaShoe','Panels','HistoryMarker','ChurchDisplay','Visitor','Shops','BannerStandard']
options = {layer: True} if layer else {}
publish['run'](stems, **options)
assert not publish['run'](stems, **options)['changed']
```

Check the report and every required mesh before placing. If an in-place mesh update dirties the open map and the check stops, follow [recovery](#recover-an-interrupted-stage). Keep `published.json` with the packages. Its stage owner lists identify the Blender scene supplying each package. Reference a shared finish via `fred_ue`. Renaming assets, moving owners or retiring IDs requires an explicit migration.

```python
place['run'](layer)
assert not place['run'](layer)['changed']
```

The repeat should leave the same map SHA-256. Keep `installed.json` with the map. Reports live in `Saved/phase4a1` and `Saved/phase4a{2,3,4}/ue`. Junction placement uses the first twelve hex digits of the layout digest. During a pre-Crown character review, `place['run']('character',snapshot='F01')` selects `Saved/phase4a4/layout/F01.json`. Repeat with the same snapshot and retain every installed ID.

## Compare the stages

Load `junction_views.py`, `utility_views.py` or `character_views.py` from `scripts` via `runpy.run_path`. On the preceding release, capture the baseline as shown. After installation reopen the map and repeat with `'after'`. Keep paired views and `final/cameras.json` together during review. Sky samples use fixed times and clear weather. Check playback separately.

```python
views = runpy.run_path(str(scripts/'junction_views.py'))
await views['capture']('before')
await views['sky_samples']('before')
```

- **Junctions.** Compare all four approaches, Lift, Collar, arrows and overhead paint. Only upright proxies should block. Set arms, faces, wiring, mounts and markings to `fred_collision='none'`. Record grade and slope, split paint where the slope changes and check both edges against existing crossings. For bicycle close-ups run `await views['extra']('before')` then `'after'` on installed M04. The temporary copy restores the P02 blank and compares all 526 actors using `Saved/phase4a2/ue/base_installed.json` and `Saved/phase4a1/c3_actors.json`. Keep `extra.json` with that comparison.
- **Utilities.** Append angles with `await views['capture']('before',append=True)` while M04 is still installed. Check walking clearance around enclosures.
- **Character.** Additional daylight angles use `await views['extend']()`. After placement this reconstructs AG07 in an unsaved template, checks all 648 actors against `Saved/phase4a4/ue/base_installed.json` and the C3 records, and records provenance in `before/level.json`. Check the moved WP09 lamp at (94.12, 14.25) m and its clear old site. Check N08 from both sides, the N09 downhill corner at head height and N10 from the gate and rail around its offset 0.33 m cylinder. N22 has no collision. Start grade traces beneath the gable. The six N15 bare frames use 0.115 m cylinders. Walk the Caroline alley at v=38.40 m past drain 003 and the service door at u=40.06 m.

## Recover an interrupted stage

Close Unreal without saving a partial operation. Preserve the failed set and local edits separately. In `Saved/phase4a1/backups/` use one verified timestamped backup. For a publish, set aside the affected `Content/Streetscape` folder, then restore the entire `_publish` asset set and matching `tools/phase4a/published.json`. For placement restore the `_place` map and its `installed.json` together. The initial map has no installation index. Keep the approved input separately. Compare hashes against the restored index before reopening. Leave Main, C3 and their registries untouched.

## Crown correction

This is the 4A.5 revision.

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

## Historical Windows comparison

`tools/phase4a/Play-MarketStreets.ps1` launches this map alone in a native 1920 × 1080 window on UE 5.9 DX11, Epic quality, uncapped with VSync and dynamic resolution off. The default TSR history is 100%, `-Balanced` uses 150% and `-Stock` keeps 200%. Close the window before switching. Use `-DryRun` to print the command or `-EngineRoot 'D:\Epic Games\UE_5.9'` for a different installation. Check wires and lettering in motion at lower history resolutions.

In the editor query `r.TSR.History.ScreenPercentage` and record its value and `LastSetBy` before trying `r.TSR.History.ScreenPercentage 100` or `150`. Restore a console override by re-entering its value. For scalability control use `UnsetCVar r.TSR.History.ScreenPercentage`. Query again to confirm.
