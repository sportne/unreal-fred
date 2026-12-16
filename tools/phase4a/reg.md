# N03 overhead one-way plates

Edit geometry in [OneWay.blend](../../Art/Library/Streetscape/OneWay.blend).
Keep the plate center at local zero and the front toward −Y. The two
meshes share an sRGB sheet and an unpainted aluminum finish. Use
`SM_Fred_OneWayLeft` under William at WP03 and `SM_Fred_OneWayRight`
beside the warning at WP04. Directions are from the approaching viewer.
The blank reverse carries two rails. Collision belongs to the host.

| Estimated fitting | Metres in plate axes |
| --- | --- |
| Plate width × height × thickness | 0.915 × 0.305 × 0.006 |
| Rail centers and rear contact | X ±0.240, Y +0.028 |
| WP03 plate pivot from centered William blade | Z −0.381 |
| WP04 plate pivot from arm axis at station | Y −0.198 |

Use the S02 standoffs ending at Y −0.170. The WP03 rails meet the
bottom of the nameplate assembly. Check this joint on the assembled arm.
Use the local orientation of each host. Do not mirror text or imply that
the reverse controls another approach.

## Repaint

Edit [reg_OneWay.json](reg_OneWay.json) to change the two words or sRGB
colors. Keep the permanent keys. Use Python 3.12 and Pillow 13.0.0 with
the [pinned Oswald font](signs.md#sources) in the local type cache.
Oswald is copyright 2016 The Oswald Project Authors, SIL OFL 1.1.
Only composed text ships. The recipe checks the font digest.

```powershell
python tools/phase4a/reg.py OneWay
python tools/phase4a/reg.py OneWay --check
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- OneWay.blend
```

The first command updates the PNG and its recipe and image digests.
The second verifies both without Pillow. Reload the external image in
Blender to preview changes. Follow the [publish guide](README.md) for
the reviewed transfer. The guarded seed is for initial creation only.

## Sources and scope

The original drawing uses WP03 (Famartin, July 2016, CC BY-SA 4.0)
and WP04 (Lakelyn R. Wiley, 2018) as private visual references. No
photo data ships. The left plate spans roughly 59 of the 99 pixels
of the William nameplate in the first image. The second view shows
a light rim, dark field and a white right arrow with dark wording.
Dimensions, fasteners, type and mounting details are estimates.
WC11 (Crown Jewelers, undated) shows a separate portrait sign across
William. That approach is outside this pair.

## N04 pedestrian notices

Use [PedYield.blend](../../Art/Library/Streetscape/PedYield.blend) and
[reg_PedYield.json](reg_PedYield.json) for the two yellow signs. For the
same paint, check and export commands substitute `PedYield` for `OneWay`.
Each legend has three text lines. The walking figure and crossing marks
are original drawings in reg.py. The Oswald credit and photo sources
above apply to both sheets.

Use `SM_Fred_PedYieldLeft` on the William name arm (WP03) and
`SM_Fred_PedYieldRight` between the parking and one-way plates on the
Princess Anne name arm (WP04). The 2018 photograph shows the figure
facing right on both plates. The WP04 heading is less distinct, read
as RIGHT TURN from the photo and supported by the one-way direction.
The older George corner view alone does not confirm a present installation.

Each estimated 610 × 813 × 6 mm sheet has two center fasteners, rear
rails and the same centered plate origin as N03. Place its pivot at
Y −0.198 m from the arm axis, with a pair of `SM_Fred_SignalSignStud`
at X ±0.240 m and the arm elevation. Rail backs mate at Y −0.170 m.

## N05 Business 3

Use [Business3.blend](../../Art/Library/Streetscape/Business3.blend) and
[reg_Business3.json](reg_Business3.json). Substitute `Business3` in the
paint, check and export commands. The BUSINESS label uses the same Oswald
source. The shield, open numeral 3 and arrow are original drawings in
reg.py. The 3 belongs to this route ID and the arrow has no text.

Place `SM_Fred_Business3` and `SM_Fred_Business3ArrowLeft` at the same
assembly pivot with matching yaw on the WP03 arm. Use one centered
`SM_Fred_SignalSignStud` on the arm at station 3.67 m. Offset both plates
by Y −0.198 m in plate axes. The shield owns the continuous center rail.
The arrow tab has separate fasteners for that rail. Estimated dimensions
are 510 × 664 mm above a 6 mm gap and 510 × 295 mm tab.

The July 2016 and 2018 WP03 images credited above both show a dark panel
with a white shield tapering to a point, dark 3 and left arrow below.
The first letter of BUSINESS appears missing or faded. This reconstruction
restores it. The seam, fastening locations and separate tab are estimates.

## N07 sidewalk and approach restrictions

Use [Restrictions.blend](../../Art/Library/Streetscape/Restrictions.blend)
and [reg_Restrictions.json](reg_Restrictions.json) with `Restrictions`
in the paint, check and export commands. Oswald credits above apply.
The red disc, bicycle and other graphics are original drawings. The
plate origins are centered. The bracket origin lies on the lamp axis.
Use collision on the existing lamp alone.

| Mesh after SM_Fred_ | Lamp | Yaw | Local Y from shaft | Z above base |
| --- | --- | --- | --- | --- |
| RestrictionBracket | L02_G_001 | 180° | 0 | 2.530 m |
| DoNotEnter | L02_G_001 | 180° | −0.178 m | 2.530 m |
| SidewalkNotice | L02_G_001 | 180° | −0.178 m | 3.207 m |
| NoBikeSidewalk | L02_P_001 | 0° | −0.121 m | 3.099 m |

The GP02 and GP14 stack has a 762 mm square main plate and a 560 × 432 mm
upper notice. The three bands match the taper on RoadwayPostPlain. The
upper text is an **estimated reading** of six lines about bicycling and
skateboarding. Compare Farragutful, 20 November 2021 (Wikimedia Commons,
CC BY-SA 4.0), and Calder Loth, Virginia DHR, 2022. The older orange
placard in Caitlin Sylvester’s 2017 Virginia DHR view is omitted.

At WP05 the 457 × 610 mm crossed-bicycle notice sits 695 mm above the
ParkingLeft pivot on the same N06 ParkingPoleBracket. Its upper fastener
is 245 mm above the sign center to clear the red ring. Keep 6 mm between
the panels. The WP03–04 photo credits above also apply to WP05. All
dimensions and mounts are estimates. Images are private visual references
only. No photographs are included in the library.
