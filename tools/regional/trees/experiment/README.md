# Distant tree comparison

This is a Development-only test of the consolidated regional game. See [GTX measurements and conclusions](../../r15/gtx/DISTANCE.md#canopy). The standard playtest and the Market Square startup map use their existing assets. The experiment adds no saved actors.

## What changes

The detailed tree ends at 70 m. The persistent copy uses 14 triangles, then 6 when its projected bounds drop below 40/1024 of the screen dimension. This last transition depends on the tree size and the view. It is separate from the 250 m diagnostic.

| `Fred.Canopy` mode | Treatment applied once during warm-up |
|---|---|
| `control` | Check the original rendering components. |
| `sham` | Unregister and register the same components to test the overhead of the swap. |
| `sprite` | Swap only the last LOD for one camera-facing, two-triangle plane. One side view per species, shortened from above. |
| `directional` | Same plane, blending adjacent angles from eight directions at three elevations and a fixed overhead view. |
| `groves` | Pair compatible trees inside dense stands. At 450 m a six-triangle crown takes over for two individuals, with 12 m of overlap. |
| `batched` | The same grouping with the far pairs submitted in larger tiles. |
| `cut` | Diagnostic per-instance end distance of 250 m on the persistent copies only. |
| `off` | Diagnostic removal of all persistent copies. The streamed close trees and separate collision remain. |

All modes require a fresh game and the same 1,597 original components with 337,813 stems. In the trial game the two grouping modes found 69,538 pairs and 198,737 singles. That yields 268,275 distant copies with all pair groups active, before accounting for the view or overlap. The game registers the replacements temporarily. The one-time setup cost and duplicate instance storage are separate from steady-state frame cost.

The two planes have the same resting box and sphere as the original models after reload. WPO moves their vertices in the shader. The resting box does not guarantee that every projected texel lies inside the box. Check edges of the screen during steep camera turns. A nominal screen threshold is also not a measurement of visible leaf pixels.

## How far the trials reach

**The smallest model starts at a median of 582 m.** Across 337,813 placements the middle 80% of switches fall between 473 and 774 m. Species medians in meters are StreetTree 339, BroadTree 567, TallWood 780 and MatureShade 828. These are estimates for this view and its unit static mesh LOD distance scale. Both tree size and the camera matter.

The stock camera preserves its vertical framing. At 16∶9, the `FOV 78` command describes a 4∶3 reference and gives an effective horizontal view of 94.39°. With a 78/90 camera distance factor, UE 5.9 selects a level using the scaled local box half-diagonal, the projection scale and the camera-to-center distance. See `CameraStackTypes.cpp`, `LocalPlayer.cpp`, `NaniteCullingCommon.ush` and `CalcStaticMeshLODScreenMultipleForRadius`. Confirm the projection if the camera or view settings change.

In an overhead capture all 1,516 sampled crown centers projected onto changed pixels when the simplified trees were hidden. A literal 78° horizontal field matched only 40%.

The [offline projection](footprint.py) sums the projected area of all last-level triangles before opacity, occlusion or depth rejection. At the Lafayette midpoint, roughly 162,600 of 162,900 in-frame trunk positions above the close range qualify. Of those, 94% span at most ten output pixels. The last level contributes 3.54 million projected pixel areas at 1080p, alongside 3.11 million from the larger intermediate trees. The single-view replacement contributes 4.47 million in place of 3.54 million, about 26% more. The multi-view plane has a different steep-angle projection and is excluded from this estimate.

At 1536 × 864 the single plane increased mean layers per touched sample from 14.4 to 15.1 on Lafayette and from 25.4 to 28.4 on Glide. On Lafayette 90% of hits fell in a tenth of the frame height. A triangle hit cannot establish actual shading cost.

## Geometry beyond trees

At the [Lafayette midpoint](capture.py) we also checked the 170 CityBlocks surface meshes. The source and render inventories each contained 1,606,038 triangles. We used the cooked partition log and the 1 km streaming range to estimate the loaded cells, then selected components whose bounding sphere edges were 250 to 1,200 m away. Twenty-five meshes had triangle centers in the frame. This sample excludes the independent road and terrain meshes.

At 1536 × 864, 95.5% of the 479,867 in-frame triangles in that sample projected to less than one pixel of area. Only 57.2% had every edge shorter than a pixel. Narrow road stripes can stay visible. In X97Y100 and X97Y101 the marble and patina sections accounted for 74,940 triangles and just 67.4 pixels of summed projected area. Grouping those triangles by material and shared vertices gave pieces about one pixel across or smaller. A limestone piece in the same tiles spanned 57 pixels.

This suggests testing a simpler distant representation of small repeated objects while retaining long edges, grade and larger silhouettes. The figures are geometric estimates before occlusion. The [GPU timing](../../r15/gtx/DISTANCE.md#canopy) for hiding roads and terrain together includes many other meshes. It cannot establish a saving for the pieces above.

## Independent visual review

Two independent reviewers saw shuffled stills and ordered motion samples without timing or treatment names. The 450 m pairs stretched into ovals from above and two crowns merged abruptly between frames 36 and 37 of the climb. The directional plane produced a repeating diagonal pattern. Reviewers disagreed on the single-view crown overhead. Walking-height differences were subtle.

Removing vegetation beyond 1 km exposed rooftops and a bare ridge. Removing ground left white gaps on the riverbank and diagonal road. Check oblique turns, climbs and streets to their vanishing points. The [later woodland option](../../horizon/README.md) is separate.

## Running the comparison

The input art is the project's summer tree transfers, bark and leaf sprays used in [intermediate.py](../intermediate.py). Use the existing BroadTree and StreetTree JSON exports under `Saved/phase4a1/transfer`, and the MatureShade and TallWood exports under `Saved/regional-rollout/R5a/assets`. The atlas records the input hashes. The comparison needs no external imagery. Use a compatible checkout with the four [reviewed distant tree packages](../distant.py).

From the project root with the editor closed, use Python 3.12 with NumPy and Pillow. Start with an unused `Content/CanopyTrial`, no files staged by an earlier trial, and space for temporary captures. The cook replaces the current local playtest, so finish any comparisons using its previous package first.

~~~powershell
$test = 'tools/regional/trees/experiment'
python -B "$test/sprites.py"
# Optional projected geometry check using the R5a placements. No editor or rendered frames required.
python -B "$test/footprint.py"
$editor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = (Resolve-Path 'Fredericksburg.uproject').Path
$script = (Resolve-Path "$test/ue_sprites.py").Path
foreach ($step in 'build','verify') {
    $env:FRED_SPRITES_MODE = $step
    & $editor $project -unattended -nop4 -nosplash -nosound -NoTraceServer -UDPMESSAGING_TRANSPORT_ENABLE=false -nosaveconfig -NoAutoSave -RenderOffscreen -AllowCommandletRendering -d3d11 -run=PythonScript "-script=$script"
    if ($LASTEXITCODE) { throw "Sprite $step failed" }
}
python -B "$test/trial.py" install
python -B "$test/trial.py" cook
python -B "$test/capture.py" smoke control sprite directional groves batched cut off sham
~~~

Check each command before continuing. The fresh verification binds all eleven temporary asset hashes to the eight rendered mesh checks. The geometry readbacks run only in the editor commandlet. UE warns that the packaged meshes lack CPU access. The game uses these as render assets and never reads back cooked vertices.

`trial.py install` stages two source files in the lighting module and adds an isolated `Fred.Distance ground` material probe. This inspects visible, eligible road and terrain components at a fixed viewpoint. Physics, existing overrides, two-sided and masked materials can exclude surfaces. Inspect actual changed counts and slots per category. A small effect on partial coverage cannot rule out ground shading costs.

Use [the matched GTX schedules](../../r15/gtx/DISTANCE.md#how-to-repeat-the-measurements) for timing. For untimed visuals replace `smoke` with `city` for 23 views including MS01–06, or `approach`, `handoff`, `bank`, `climb`, `zenith`, `glide` and `walk` for 80 consecutive frames each. The last two follow the middle of Glide and the William Street walk at their timed route speeds. These use the GTX profile at a fixed simulation step of 1/60 s. The benchmark uses its original 1/30 s simulation step and measures real elapsed time, including streaming delays. The optional `--no-velocity` diagnostic sets `r.Velocity.EnableVertexDeformation 0` only in that process. It affects the whole scene, so compare with the same setting on the control before attributing any change to trees.

At the end, run `python -B tools/regional/trees/experiment/trial.py restore` from the project root while the editor is closed. It checks the exact staged file hashes, restores the original distance probe and moves the trial sources and assets to `Saved/Canopy/Retired`. Return the ordinary playtest to its original location or recook the ordinary game before launching. Retire the temporary output after review.
