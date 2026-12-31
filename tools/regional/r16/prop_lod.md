# Trees and curb lanterns at a distance

The two trees and curb lantern in `/Game/Streetscape` use the original
Phase 4A geometry up close, with two lighter models in each mesh.
All three keep their original materials, collision and placement IDs.

| Shared mesh | Near triangles | Middle | Far |
| --- | ---: | ---: | ---: |
| StreetTree | 14,736 | 6,778 | 2,653 |
| BroadTree | 31,422 | 14,455 | 5,656 |
| CurbLantern | 8,712 | 2,614 | 1,046 |

At the default player lens, the first change in the six packaged camera
checks was near 97 m on William, 117 m on Princess Anne and 26 m on
Caroline. The camera moved towards the first change and away across
the second. The trees retained their outlines and the lantern its glow.
These distances depend on scale, projection and how the mesh is placed.

For ordinary static mesh components, use the rebuilt sphere radius. The
5.9 GPU instance path uses the length of the scaled box extent about its
transformed center. Check both when reusing a mesh. The smallest R5a
placements were still beyond the 80 m handoff at the first change with
either the default or the 78° lens. Check again with a wider field of
view or a new small tree variant. The dedicated horizon cards are unchanged.

The [timings](../r15/gtx/README.md) include more draw calls in exchange for
lower GPU time on the tested routes. Counting triangles per asset overstates
the effect on a whole frame. Many nearby instances still use full geometry.

## Rebuilding from original sources

The installed meshes already contain these levels. This procedure needs
the original single-level 4A packages, a closed editor and Pillow in desktop
Python. The [generator](prop_lod.py) checks the 4A publication hashes.
The [shape checks](prop_shape.py) use the project’s original 3I spray
alpha to compare three leaf silhouettes, plus the stem, lantern glazing
and bulb. The masks omit mip filtering and illumination. Check the game
from both sides of each transition before adopting another reduction.

```powershell
$env:FRED_R16_PROP_SET = 'all'
$script = (Resolve-Path tools/regional/r16/prop_lod.py).Path
$project = (Resolve-Path Fredericksburg.uproject).Path
$editor = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
python -B $script prepare
if ($LASTEXITCODE) { throw 'Could not prepare the original meshes' }
foreach ($mode in 'apply','verify') {
    $env:FRED_R16_PROP_MODE = $mode
    & $editor $project -run=PythonScript "-script=$script" -AllowCommandletRendering -RenderOffscreen -d3d11 -unattended -nop4 -nosound -nosaveconfig -NoAutoSave
    if ($LASTEXITCODE) { throw "Prop $mode failed" }
}
```

Temporary backups and checks go in `Saved/R16/proplod/trial_all`. While
testing, `python -B $script restore` restores only known packages. An
interrupted save can require comparing the file with the original by hand.
After approval, review the three exact replacement hashes in
[square.py](square.py), verify the square and refresh the StreetFinish
pack before cooking. Leave the historical ledgers alone. Remove the trial
directory once review is over. The [offline tests](prop_lod_test.py) also
use the local 4A tree transfers and R5a placement records.
