# N06 • Parking plates

Edit the marked meshes in [Parking.blend](../../Art/Library/Streetscape/Parking.blend).
The local front faces −Y. Keep the aluminum reverse unlettered. Collision
belongs to the host. The frame positions and mounting dimensions below are
estimates in metres.

| Asset after SM_Fred_ | Mount |
| --- | --- |
| ParkingRight | WP04 arm at 1.060 from mast, yaw 90°, 0.198 toward viewer. Use SignalSignStud at stations 0.820 and 1.300. |
| ParkingPoleBracket | WP05 RoadwayPost axis at 2.404 above the pole foot, yaw 0°. The same upright holds the upper N07 notice. |
| ParkingLeft | Center the two blue plates at the bracket pivot plus (0, −0.121, 0). Place NoBikeSidewalk 0.695 above this, same yaw. |
| ParkingTwoHour | P02 **interpreted preview only**. Keep the N02_P_001_Blank ID, transform and existing SignPostBracket. Replace only the mesh. |

The two WP04 rails are 0.480 apart. Their backs meet the lugs at Y −0.170
relative to the arm centerline. At WP05 the rail front at Y −0.118 meets
the 6 mm sheets with 6 mm gaps between successive plates. The independent
P02 preview preserves the N02 blank's geometry, bolt positions and 4 mm
thickness. Its pivot is 0.052 toward the viewer from the post center.

## Repaint a face

Edit [parking.json](parking.json). Keep the fixed keys. The green right
arrow and the large P on the mast are drawn as shapes. The word ending
`ARKING` follows that P. The lower plaza arrow points left. Change colors
with sRGB hex codes. Run from the repository root with Python 3.12, Pillow
13.0.0 and the [pinned Oswald font](signs.md#sources).

```powershell
python tools/phase4a/parking.py
python tools/phase4a/parking.py --check
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/phase4a/export.py -- Parking.blend
```

The first command updates the shared PNG and both recorded hashes. The
second verifies the recipe and texture without loading Pillow. Reload the
image in Blender before visual review. Follow the [publish guide](README.md)
after export. The seed refuses to overwrite an existing scene.

## Evidence and limits

Lakelyn R. Wiley's 2018 view shows the green right arrow beside the
pedestrian warning and the blue left arrow below a circular parking symbol
on the separate plaza lamp. Famartin's 24 July 2016 photo (CC BY-SA 4.0)
corroborates the latter stack. The owner-supplied P02 and W09 views
received December 2026 have unknown capture dates. A green numeral block
and adjacent small print suggest a two-hour parking heading. The short
preview expands that interpretation. Exact text, operating times, days
and holiday exceptions remain unverified. Leave the edge-on C13 blank.
Other restrictions require separate evidence.

All photographs are private comparison material. The graphics are original.
Oswald, copyright 2016 The Oswald Project Authors, SIL Open Font License 1.1.
Only composed lettering is in the image.
