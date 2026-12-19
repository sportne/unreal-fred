# Regional Source

The unpartitioned template is `/Game/World/Regional/Source/RegionalSource`. The [streamed level](../README.md) shares its full-detail meshes. The [batch index](batches.json) maps 23,162 unique IDs to 323 procedural and 14 retained meshes in transfer order. Digests identify the input binaries. Preserve this order and the material slots. The 14 retained batches keep authored Context and World materials.

## Work with the checked-in assets

After `git lfs pull`, open **Content → World → Regional → L_RegionalStream** for ordinary play and Unreal level editing. The checkout includes the [three Regional trees](../README.md#edit-in-unreal), the unpartitioned template and its own sky sequences. The streamed level references full-detail assets under `Source/Meshes`, `Source/Materials` and `Source/Textures`. Keep those assets in place even when working exclusively in the streamed level.

The [Sophia Blender scene](../../../../Art/World/Regional/SophiaNorth.blend) and [original texture maps](../../../../Art/World/Regional/Textures) are included. You can open and edit the scene directly in Blender 5.2. Exporting the edited building into the existing shared batch also needs the frozen local inputs below.

## Verify the source packages

This optional command checks the included template without requiring the historical review maps or exports. On a fresh checkout, the command uses the batch index to create `Saved/stream03/source/adopted.json` and writes `verified.json` in the same folder. Preserve both with the matching local revision before updates. Keep unrelated receipts and recovery backups separate.

Use Python 3.12 and Unreal Engine 5.9 on Windows. Set UE_ROOT if the engine is outside its standard Epic Games installation. Close the editor, keep assertions enabled and run from the project root. The offline verification checks 695 actors, both autoplay sequences and all six bindings. It checks all batch pivots, mesh references, material slots, triangle counts, visibility and complex two-sided collision settings. It also checks hard and soft references in all 365 Source packages and confirms the required hard material and texture links. The separate streamed-level checks cover traversal, indirect dependencies and rendered appearance.

~~~powershell
python tools/phase4b/streaming/source/run.py verify
~~~

## Update the Sophia correction

The current exporter supports only `VGIN:2317466` in `SM_Regional02_0201`. First verify the source packages and confirm that the [local maintenance inputs](../README.md#local-maintenance-inputs) are available for the streamed update. Back up the three Regional directories, receipts and batch index together. Follow the [Sophia decision record](../../../../Art/World/Regional/decision.json). The [exporter](../../procedural/sophia.py) reads the edited Art scene, the frozen `regional02/preview/part-0007.blend` and `ue02/export` under `Saved/phase4b/procedural`. It reconstructs 23 neighbors from the frozen original. Stop and reconcile edits if any neighbor changed. Export into a fresh folder and retain the matching prior transfer.

~~~powershell
blender -b --factory-startup --python-exit-code 1 -P tools/phase4b/procedural/sophia.py -- export revision01
python tools/phase4b/streaming/source/run.py update --folder Saved/stream03/buildings/revision01/export
~~~

Keep `transfer.json` with the exported manifest and binary. The importer checks all three hashes in this receipt against the current scene, manifest and exact bytes used to build the mesh. Re-export older transfers that lack this receipt.

The guard requires the existing pivot, ID order and slots, and either the original 0201 digest or the installed single-site revision in the index. It checks package hashes against the last verification before saving. An unchanged transfer skips the mesh write. The command reopens and verifies the result before refreshing the batch index. `test_scope.py` exercises rejected revisions against the default transfer in `Saved/stream03/buildings/export`.

Use the **same** transfer in the [streaming update](../README.md#refresh-the-edited-batch). Supply the same `--folder` value to both commands. Changes to envelopes, bounds, grids or groupings require a separate integration pass. If a step fails, stop and restore the matching backup. The source command keeps a pre-write copy of the affected package, index and receipts under `Saved/stream03/source/recovery`. This copy alone cannot restore a changed partition.

## Recover the original template once

Use this historical migration only to reconstruct the original template from archived inputs. For the included source packages, use the verification command above. The migration requires an isolated project copy, an empty Source destination and no existing source receipts. This one-time migration additionally needs the original local `Content/Review/Regional02/Meshes`, the accepted C3 map and `Saved/phase4b/procedural/ue02` with `export`, `keep` and `map/verification.json`. Include both manifests, their binaries, texture PNGs and `keep/drop.json`. The first command recreates the historical base. The second applies the corrected Sophia transfer from the default export folder.

~~~powershell
python tools/phase4b/streaming/source/run.py adopt
python tools/phase4b/streaming/source/run.py update
~~~

The adoption duplicates the original meshes after checking transfer digests, rebuilds the material graphs from the palette and imports ten project-generated PNGs from [Art](../../../../Art/World/Regional/Textures). These are identical to the 18 December 2026 transfer's packed, linear-color surface maps. The template uses the existing C3 actor set minus the recorded replaced batches and has its own sky bindings. No review packages are required by the resulting map. See the [geographic credits](../../procedural/README.md#review-the-estimates) and [project source notes](../../../../data/README.md). Heights, finishes and openings are estimates. No reference photographs are included.
