# N18 • Accessible parking

Use [Accessible.blend](../../Art/Library/Streetscape/Accessible.blend)
with the existing SignPost and SignPostBracket assets. Each assembly
faces the curb, local −Y. Measurements in metres are estimates. Use
one ground proxy on the post only, radius 0.031 and height 2.56.

| Mesh after SM_Fred_ | Local Y | Height from post base | Z scale |
| --- | ---: | ---: | ---: |
| SignPostBracket | 0 | 2.320 | 1 |
| AccessibleParking | −0.052 | 2.320 | 1 |
| SignPostBracket | 0 | 1.9045 | 0.80 |
| AccessibleNotices | −0.052 | 1.9045 | 1 |

The 305 × 457 mm main face uses a local copy of the N02 blank. The lower
two panels are 152 and 202 mm high. The gap under the main face is 6 mm.
The gap between notices is 8 mm. The lowest plate edge sits 1.7235 m
above the post foot. Keep the plates in the curb furniture strip.

Edit the saved meshes in Blender. To change colors or the two main
heading lines, edit [accessible.json](accessible.json), repaint and
reload the external PNG. Use Python 3.12, Pillow 13.0.0 and the
[pinned Oswald font](signs.md#sources). Follow the [publish guide](README.md)
after reviewing the updated transfer.

```powershell
python tools/phase4a/accessible.py
python tools/phase4a/accessible.py --check
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- Accessible.blend
```

The one-time seed refuses to overwrite the Blender file. The PNG and
recipe digests are recorded in accessible.hashes.json.

P21 uses St. George’s Episcopal Church’s August 2026 brochure, p. 3,
exposure unknown. A 20 November 2021 photograph by Farragutful,
Wikimedia Commons file St. George Episcopal Church - Fredericksburg,
Virginia 02, CC BY-SA 4.0, corroborates the stacks. The photos are
private visual references. The two smaller notices are intentionally
unlettered because their text is unclear. Exact positions after the
restoration remain unverified. The symbol is drawn procedurally.
Only composed lettering is distributed. Oswald © 2016 The Oswald
Project Authors, SIL Open Font License 1.1.
