# N01 • Changing a street name

For one instance, switch the blade in the placement source to another existing
mesh. For a shared wording change, edit the corresponding slot in
[signs.json](signs.json). Keep the slot identifier. For example, changing
`William.name` and `William.suffix` affects every William blade, including the
overhead version. The street name and suffix each take uppercase letters,
digits, spaces, apostrophes, periods and hyphens. Leave the suffix empty to
omit it. Each `face` refers to a color in the same file. Use sRGB hex values.

Run from the repository root with Python 3.12, Pillow 13.0.0 and the font
described below. The first command repaints the shared PNG and records
the recipe and image digests in `signs.hashes.json`. Reopen
[StreetNames.blend](../../Art/Library/Streetscape/StreetNames.blend) or reload
the image in Blender, then [export and publish](README.md#publish-a-reviewed-mesh)
the StreetNames scene. The texture hash is part of the material transfer.

```powershell
python tools/phase4a/signs.py
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- StreetNames.blend
```

To try a different recipe privately, pass `--config Saved/recipe.json --out
Saved/test.png` to signs.py. For permanent shape changes edit the Blender
mesh. The two end vertex groups aid width edits. Keep existing UV slots and
the external image path. The one-time seed refuses to overwrite the scene.

## Adding a street while keeping all existing names

Start a companion scene with a new permanent ID. The commands below create a
private example under `Saved/phase4a1/signs/trial/`. For a production street,
use the desired ID and wording and omit `--trial` in all three commands.

```powershell
python tools/phase4a/signs.py --add Hanover --name HANOVER --suffix ST --trial
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/signs_add.py -- Hanover --trial
python tools/phase4a/signs.py --parts Hanover --tab --trial
```

The ID starts with a capital letter, has at most 24 ASCII letters or digits
and cannot end in `Overhead`. The first command creates a one-name recipe,
its own 1024 px sheet and a hash record. The Blender command copies the
current William and WilliamOverhead meshes and UVs into a separate file,
giving each an independent name and both a new shared material. Both steps
reject existing targets. If only the Blender step fails, retry that step.
The optional blue strip still comes from StreetNames. Check the two sides,
edge clearance and native width before placing the new meshes.

For a production ID of Hanover, keep the following files together.

- `tools/phase4a/signs_Hanover.json` and `signs_Hanover.hashes.json`
- `Art/Library/Streetscape/T_Fred_StreetNames_Hanover.png` and `StreetNames_Hanover.blend`

For later changes edit the companion in Blender or edit its JSON and run
`python tools/phase4a/signs.py --sheet Hanover`. This leaves both Blender
files untouched. Export `StreetNames_Hanover.blend` and publish the stem
`StreetNames_Hanover`. The placement mesh IDs are `SM_Fred_StreetHanover` and
`SM_Fred_StreetHanoverOverhead`. Keep those IDs stable even if the lettering
changes. Each companion costs a separate texture and material.

The base recipe requires all five original slots. An extra legend, unknown
field in a legend or missing slot stops painting. The `check_atlas(path)`
helper verifies both the JSON values and PNG bytes against the recorded
digests without Pillow. Repaint the relevant sheet if the check fails.

## Choosing a width and a blue sub-plate

The following command prints only the mesh and scale for each part. It works
without Pillow or fonts. Give each part its own stable placement ID, the same
position and yaw, and check ground height beneath the attachment.

```powershell
python tools/phase4a/signs.py --parts William --width 0.915 --tab
```

Use `components("William", width=.915, tab=True)` from signs.py for the same
fields in a layout script. Omit width for the native dimensions. Width scales
both the sign and lettering along X. Check long names and abbreviate if needed.
The blue sub-plate uses the main blade's origin, centered 136 mm below it.
Use only where supported. The sub-plate requires its own fastening to the post
or shared end bracket. The local blades can also stand alone.

| Mesh after SM_Fred_Street | Width × height in metres |
| --- | --- |
| William, George, PrincessAnne | 0.915 × 0.180 |
| Caroline | 1.015 × 0.180 |
| District | 0.915 × 0.090 |
| WilliamOverhead, PrincessAnneOverhead | 1.525 × 0.457 |

Dimensions are estimates. All blades are 6 mm thick with the origin at the
main plate center. The lettering reads independently on each side. Both faces
are part of the same closed mesh. Leave collision on the support.

## Sources

Oswald, copyright 2016 The Oswald Project Authors, SIL Open Font License 1.1.
Use [the pinned Google Fonts directory](https://github.com/google/fonts/tree/97b86ff6f36da243cc5de16185f9e82eebec2970/ofl/oswald)
from the 3L signs recipe. Place `Oswald[wght].ttf` and `OFL.txt` under
`Saved/phase3l/type/oswald/`. The script checks the font digest. Only composed
lettering ships in the texture. No font software is distributed.

The original artwork follows the local survey. WC10 (Crown Jewelers, undated)
and GP16 (Calder Loth, Virginia DHR, 2022) suggest the small low suffix and
blue strip. “HISTORIC DISTRICT” is a reading of the William photos pending
confirmation. The Caroline wording is inferred. WP03–04 (Famartin, July 2016,
CC BY-SA 4.0, and Lakelyn R. Wiley, 2018) show the raised suffix, white rim
and abbreviation “PR. ANNE”. CG15 supplies context only. All photographs
remain private visual references. No source pixels enter the artwork.
