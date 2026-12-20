# Germania Street to Elm Street

The block between Charles Street and Fall Hill Avenue has **26 editable exteriors** in [L_RegionalStream](../../../tools/phase4b/streaming/README.md). To find the row, load the region near Unreal X −101500, Y −115200. The [site index](index.json) identifies each building, its pivot, orientation, evidence and estimates. Look up small additions by `mapped_parts` and follow `art_parent`. Preserve the original association for comparison.

The city's four oblique views from 21 and 26 March 2026 show construction on Germania. The 2022 LiDAR flight predates these roofs. The model estimates a 9.02 m wall and a 3.03 m gable rise above it for the shared three-story body. The finished brick and siding colors, roof finishes and hidden openings remain estimates. The same March views show an open pad behind 407 Elm and parking behind 411 Elm. Keep both clear. Their original footprint records remain in the index under `retired`. The index records source dates and use rights. Use the city imagery privately for comparison only.

## Find a scene

The index associates 45 mapped parts with their owners. Only 20 of these had separate geometry in the preceding streamed level. Reconcile the records against the installed batches before removing or adding any geometry.

[D uses shared panels and B uses a custom shell with shared inserts](../../../BLOCK_WORKFLOW.md#choose-the-residential-assembly). The batch identifies the near actor and distant mesh. The 16 townhouses form two runs of eight with a passage between 426 and 430.

| Site | Blender scene | Assembly | Batch |
| --- | --- | --- | --- |
| 412 Germania Street | [2321961](2321961.blend) | D | 0149 |
| 414 Germania Street | [2321956](2321956.blend) | D | 0123 |
| 416 Germania Street | [2321953](2321953.blend) | D | 0123 |
| 418 Germania Street | [2321949](2321949.blend) | D | 0123 |
| 420 Germania Street | [2321946](2321946.blend) | D | 0123 |
| 422 Germania Street | [2321941](2321941.blend) | D | 0123 |
| 424 Germania Street | [2321934](2321934.blend) | D | 0123 |
| 426 Germania Street | [2321930](2321930.blend) | D | 0123 |
| 430 Germania Street | [2321920](2321920.blend) | D | 0123 |
| 432 Germania Street | [2320183](2320183.blend) | D | 0123 |
| 434 Germania Street | [2320179](2320179.blend) | D | 0123 |
| 436 Germania Street | [2320173](2320173.blend) | D | 0123 |
| 438 Germania Street | [2320171](2320171.blend) | D | 0123 |
| 440 Germania Street | [2320164](2320164.blend) | D | 0123 |
| 442 Germania Street | [2320160](2320160.blend) | D | 0123 |
| 444 Germania Street | [2320157](2320157.blend) | D | 0123 |
| 407 Elm Street | [2321925](2321925.blend) | B | 0149 |
| 411 Elm Street | [2321921](2321921.blend) | B | 0149 |
| 415 Elm Street | [2321918](2321918.blend) | B | 0149 |
| 425 Elm Street | [2321909](2321909.blend) | B | 0123 |
| 433 Elm Street | [2321897](2321897.blend) | B | 0123 |
| 437 Elm Street | [2320148](2320148.blend) | D | 0123 |
| Elm shed | [2320150](2320150.blend) | D | 0123 |
| 2300 Charles Street | [2321957](2321957.blend) | B | 0149 |
| 2301 Fall Hill Avenue | [2320149](2320149.blend) | B | 0122 |
| Charles shed | [2321943](2321943.blend) | D | 0149 |

## Edit or adapt a house

For a new site, follow the [residential block process](../../../BLOCK_WORKFLOW.md#residential-block-process). The [rowhouse base](Rowhouse-base.json) describes the 20 × 40 ft plan, seven frontage variants and how to copy a suitable example. It records the starting layout only. Check the stagger, party walls, deck ownership, grade and exposed ends individually. A change to the recipe leaves every saved scene intact.

For an existing house, open its own scene. Preserve the root and placement IDs, keep the swatches beside the file and [refresh panel mapping after edits](../../../tools/phase4b/residential/README.md#edit-and-review). The following example exports 414 Germania locally from the project root.

~~~powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force Saved/ElmEdit | Out-Null
& $blender -b Art/World/ElmPilot/2321956.blend --python-exit-code 1 --python tools/phase4b/residential/blender.py -- export Saved/ElmEdit/2321956.json
~~~

This produces a local transfer. Apply the indexed transform once. Compare exported meshes, placements and resolved texture bytes against the previous version. Saving a Blender file can change its binary hash even when its geometry is identical.

Publish through a copy of the [streamed world](../../../tools/phase4b/streaming/README.md). The two attached parts of 414 originally came from 0149 and now travel with their parent in 0123. Batches 0123 and 0149 share a distant actor. Batch 0149 also holds the [earlier block](../GermaniaPilot/README.md) with separate collision. Preserve both sets of visuals and blockers and the 298 procedural neighbors across all three batches.
