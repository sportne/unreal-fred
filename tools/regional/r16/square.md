# Market Square street details

Both game maps use the reviewed [MarketStreets Crown revision](../../phase4a/README.md#4a5-crown-correction).
Its [220 placements](../../phase4a/character.json) include the earlier junctions,
utilities and furniture. Apply the [seven corrected transforms](../../phase4a/crown.py)
once. Stacking the older layouts would duplicate posts, hardware and paint.

The existing M_Junction actor holds one static child component per placement,
71 invisible walking cylinders and six new museum banners. Each child carries
a `Square16_` tag followed by its stable placement ID. The original road
mesh, collision and crossing bars remain on the root. The 41 earlier StreetLife
placements, Old Town Hall, 922 Caroline and the block exteriors retain their
own actors. The regional copy reuses the existing persistent external actor.
In that copy, paint renders to 550 m, trees and tall posts to 400 m, and
smaller items to 200 m. Attachments follow their support. Main uses the
original unlimited draw distances. In play, the [signal controller](traffic/signals.md)
animates the existing vehicle heads, pedestrian faces and countdown. The
regional map alone also has [supplementary signals, signs and paint](traffic/square_traffic.md)
on the four corners. This pass leaves the original square assets intact.

The 220 placements include 25 trees and their wells, seven curb lanterns,
five wastebaskets, five interpretation stands and 15 paint meshes. The rest
include utility hardware, signs and individual signal parts. These counts
describe components. One traffic light can account for several of them.

At full detail the 220 placements total 982,181 triangles and the six new
banners add 33,648. Trees and wells account for 628,370 of the combined
1,015,829 triangles (62%). These numbers count each placement once. They
do not measure visibility, repeated shadow passes or [GPU time](../r15/gtx/README.md).

## Evidence and artistic choices

- [Street layout and dates](../../../data/README.md) and the [street recipe](../../phase3m/README.md)
  establish the four graded roadways. The 15 additional paint meshes include
  crossing outlines, stop bars, lane dividers, stall ends and the two
  [William shared-lane markings](../../phase4a/marking_bike.md). Geometry
  follows the existing asphalt with a nominal 2 mm lift. The partial George
  markings and parking limits reflect the available views. The spacing and
  dimensions are estimates.
- The original [interpretation stands](../../phase4a/panels.md),
  [parking plates](../../phase4a/parking.md) and [street signs](../../phase4a/signs.md)
  retain their source notes and project artwork. The 4A layout records
  observation IDs, uncertainty and host relationships. All 220 placements
  are estimates, 144 medium and 76 low confidence. The block has changed
  over time, especially around 922 Caroline.
- Lakelyn R. Wiley's 2018 views and Brown's press photo published 9 June 2026
  informed the [six fixed frames](../../phase4a/standard_seed.py) on the
  922 side of the Caroline alley. Survey observations AC08 and AC09 distinguish
  the black frames from the changing museum textiles. The photos are private
  visual references only, with redistribution rights unverified. No reference
  photos or museum graphics are included.
- [The banner designs](square_banners.py) are proposed rotating artwork.
  The arch echoes Old Town Hall, with a sun over low hills and river ripples.
  The Tide, Brick and Indigo colorways each appear twice. Each 58 cm wide
  double-faced panel bows between the two rails, with open sleeves at 2.90
  and 5.08 m. The opaque [R12 palette](../buildings/runtime/ue_palette.py)
  supplies the colors. The textile has no collision.

## Apply and verify

Only the initial migration needs an apply. Run the desktop checks from the
project root with `python -B tools/regional/r16/square_test.py`. With the editor
closed, run [square_run.py](square_run.py) in a UE 5.9 Python commandlet
against this checkout. Use a fresh process for each mode. Verification
requires the installed packages and the project sources. It does not rely
on a prior report, the survey cache or Blender transfers.

After the [R16 lighting pass](light.md#install-or-verify), run the lighting
verification and `light_pins.py --refresh` before verifying the square again.
The R16 installer accepts the exact recorded replacements for LanternGlass,
LanternOpal and RoadwayLens in both the publication and inherited placement
checks. Three further exact pairs cover [both shared trees and the curb lantern](prop_lod.md).
The banner palette has its own lighting pin. The historical 4A tools
still require their original package signatures. Keep their ledgers unchanged.

```powershell
$editor = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path Fredericksburg.uproject).Path
$script = (Resolve-Path tools/regional/r16/square_run.py).Path
foreach ($mode in 'apply', 'verify') {
    $env:FRED_R16_SQUARE_MODE = $mode
    & $editor $project -run=PythonScript "-script=$script" -nullrhi -unattended -nop4 -nosplash -nosound -nosaveconfig -NoAutoSave
    if ($LASTEXITCODE) { throw "Square $mode failed" }
}
```

The only expected writes under Content are the Main map, the existing
regional M_Junction package ending in `9/T4/S3JRNUJDCOJVTMW7NL8DPV.uasset`
and three `World/Regional/StreetFinish/SM_AlleyBanner_*.uasset` files.
[The placement policy](square.py) pins the two pre-install files.
The installer copies them to `Saved/R16/square/before` before saving.
Reapplying checks installed components without adding more. On a partial
save, stop and preserve any later work. Compare the failed package with its
matching backup before restoring only the affected package. Do not replace
a Main map with later lighting changes from an older backup. Preserve the
other StreetFinish assets and all 4A sources.

The commandlet warms the meshes before tracing, verifies all Crown
fingerprints, checks the original street and building components and
tests all cylinder radii by component tag. It samples grade before
installation and checks the unchanged ground components on reload.
Verification also reads the banner geometry back from both the source
and rendered mesh. Review reports are local under `Saved/R16/square`.

## Walking checks

Compare the packaged MS01–MS06 poses against the pre-install views, including
MS01 down Caroline and MS06 along William. From MS02 check the alley from
both directions, the drain beside standard 003 and the service door between
004 and 005. At MS03 preserve the view across the brick grid. Check the
reading panel at the William stair from MS04 and MS05 and walk past the
handrail. MS06 is only 34.76 cm from the signal cylinder edge, so take
a second approach farther from the mast. Inspect each junction from both
streets and above the crossing, the Crown cabinet, the two bicycle markings,
both alleys and the south passage. Check sky playback and departure and return
in the regional game.
