# Germania block exterior sources

These are the editable sources for the block bounded by Germania, Charles, Progress and Princess Anne streets in [L_RegionalStream](../../../tools/phase4b/streaming/README.md#germania). Use [the site index](index.json) for stable IDs, local pivots, source dates, confidence and inferred features. [Shared panels and custom shells](../../../BLOCK_WORKFLOW.md#choose-the-residential-assembly) are both used here.

| Address or feature | Blender file | Assembly |
| --- | --- | --- |
| 317 Germania | [2321965](2321965.blend) | D |
| 311 Germania | [2321969](2321969.blend) | D |
| 307 Germania | [2321974](2321974.blend) | D |
| 2400 Princess Anne, diner | [2321976](2321976.blend) | B |
| 2404 and 2410 Princess Anne, garage and office | [2321985](2321985.blend) | B |
| 308 Progress | [2321983](2321983.blend) | D |
| 312 Progress | [2321978](2321978.blend) | D |
| 2405 Charles | [2321970](2321970.blend) | B |
| Octagonal tower | [2321972](2321972.blend) | B |
| Shed | [2321980](2321980.blend) | D |
| Open deck attached to 308 Progress | [2321981](2321981.blend) | B |

## Change one exterior

Keep the swatches alongside the scenes. Open the individual file, retain its building and placement IDs and use the [Blender editing and texture refresh instructions](../../../tools/phase4b/residential/README.md#edit-and-review). Each file is local to its own pivot. Recheck the shared threshold when editing either 308 Progress or its deck. Give an intentionally unique part a distinct mesh name to avoid confusing it with a shared part.

Export the saved scene from the project root, for example with Blender 5.2 in PowerShell.

~~~powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
New-Item -ItemType Directory -Force -Path Saved/GermaniaEdit | Out-Null
& $blender -b Art/World/GermaniaPilot/2321969.blend --python-exit-code 1 --python tools/phase4b/residential/blender.py -- export Saved/GermaniaEdit/2321969.json
~~~

This command produces a local transfer only. For world placement, rotate each placement around local +Z by the indexed yaw, then add the east, north and elevation pivot. Add the same yaw to the local rotation. Preserve the local texture mapping. Use the [project coordinates](../../../README.md#coordinates-and-sources) to convert to Unreal.

The streamed level replaces these IDs in batch 0149. This actor now also holds six [Elm exteriors](../ElmPilot/README.md) and 124 procedural neighbors. Preserve their components and the combined distant silhouette. A change to a solid part's dimensions, placement or opening requires updating the shared collision mesh together with the visible instances. A paint change alone does not. Recheck the [near actor and distant proxy](../../../tools/phase4b/streaming/README.md#germania), test approach clearance and compare matching cameras before promoting an edit. The single-house review launcher uses a test pad. The [Sophia update](../../../tools/phase4b/streaming/README.md#refresh-the-edited-batch) is scoped to a different batch.
