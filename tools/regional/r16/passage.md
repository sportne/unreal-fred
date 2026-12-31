# William passage paving

The wall beside the Visitor Center sign angles away from the brick approach.
The [2B footprint](../../../Art/MarketSquare-2B.json) runs from u=75.434 at
v=22.665, through u=75.047 at v=24 to u=74.360 at v=26.374. The
[3L.1 brick apron](../../phase3l/site_detail.py) ends along u=75.500.
In the PanelWalk view this exposes pale green ground at the foot of
[William West](../../phase3l/william.py) and its rear wing.

[The repair](passage.py) changes the finish of 36 existing triangles on
`SM_3M_Ground`. One column spans u=74.529–75.500 and v=9.722–26.250.
One more cell reaches under the rear corner to u=73.558 at v=25.278–26.250.
The cells cover 17.00 m². Only 2.64 m² lies outside the 2B walls before
accounting for projecting trim and sills. The 2.4 m brick projection uses
the existing Detail/M_MS_Brick slot, matching all 17 shared brick vertices
on M_Sidewalk. Beyond the brick apron the last 97 cm of the strip returns
beside the plain sidewalk to the court. This short return and the paving
limit are estimates. The [original survey and project references](../../../data/README.md)
inform the underlying geometry. No new external image or material enters
the project.

## Sill at 218 William

The ground-floor sash beside the passage had brick, stone and ivory faces
overlapping at the same height. The white ledge showed a streak of brick
that changed with the view. In [the William gable](../../phase3l/william.py),
the [through sill](../../phase3l/kit.py) now fills the 216 mm return under
the recessed sash. The stone plinth ends 65 mm lower and overlaps the
underside by 6 mm. Only the ivory top remains visible. These are modeling
decisions based on the rendered views.

The change belongs to [William West](../../../Art/MarketSquare/3L/William_West.blend)
and its shared mesh `SM_3L_William_West`. Removing the double surface
at the ground-floor sill took the mesh from 5,121 to 5,109 triangles.
Five of six blind comparisons favored the revised sill and one wider
view tied. The close view also exposed brick inside the service threshold.

The stone step already fills the opening at the service door. End the brick
returns at its sides. Carry the sills through the two upper gable openings
and all three windows over the shop, keeping the sash colors. This removes
six more overlaps and leaves 5,037 triangles. All nine openings and 19
material slots keep their positions. The related shop at 216 William
uses the same generator and stays unchanged. Recheck both maps from the
front and from either side of the sill, the step and the upper windows.

```text
BugItGo -5882 5367 720 -37.5 -26.78 0
BugItGo -5943 5265 734 -31 14.74 0
BugItGo -5806 5464 727 -35 -76.74 0
BugItGo -6026 5091 682 -36 -26.78 0
BugItGo -6026 5091 1276 -36 -26.78 0
BugItGo -5940 3813 975 -36 63.18 0
```

## Reproduce the paving checks

Run from the project root with the [3M4 dependencies](../../phase3m/README.md).
The offline test uses a fresh copy of the original transfer and leaves the
street recipe unchanged.

```powershell
python -B tools/phase3m/run.py --recipe tools/phase3m/corrections.json --out Saved/R16/passage/source
python -B tools/regional/r16/passage_check.py Saved/R16/passage/source/site.json
```

Run [passage_run.py](passage_run.py) with the editor closed. Use a separate
process for each mode. Installed copies only need verify.

```powershell
$editor = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path Fredericksburg.uproject).Path
$script = (Resolve-Path tools/regional/r16/passage_run.py).Path
foreach ($mode in 'apply', 'verify') {
    $env:FRED_R16_PASSAGE_MODE = $mode
    & $editor $project -run=PythonScript "-script=$script" -AllowCommandletRendering -RenderOffscreen -d3d11 -unattended -nop4 -nosplash -nosound -nosaveconfig -NoAutoSave
    if ($LASTEXITCODE) { throw "Passage $mode failed" }
}
```

The only expected Content write is
`MarketSquare/Streets/3M4/SM_3M_Ground.uasset`. Both games and older levels
using the shared mesh inherit this finish. Apply requires the original 3M4
package and copies it to `Saved/R16/passage/before` before editing. The
commandlet checks position, winding, UV0 and material ID for all 15,531
source and render triangles. Both levels must still resolve the brick
on the original components and hit the expected ground and walk grades.
Use the [square verifier](square.md) for the full Crown and street checks.
Material lists, map actors and the original 3M4 source tag stay intact.
A separate R16_Passage tag records the finish. After any 3M4 reimport,
verify again. If a different source or package fails the pins, inspect
the changes before adapting the repair. For recovery with the editor
closed, restore only the backed-up ground package after checking for
intervening edits.

## Walking views

Compare the same sky and time in both packaged levels. From MS04 and MS05
look down the passage and check the wall, door threshold and corner from
both directions. The following BugItGo coordinates use the capsule centre
in Unreal centimetres.

```text
BugItGo -5845 6125 861 1 -97 0
BugItGo -5735.514 5769.055 744.824 -33.922 -55.897 0
BugItGo -5947.941 5321.842 738.848 -20.361 36.165 0
BugItGo -6238.630 4796.366 723.671 -14.468 46.299 0
```
