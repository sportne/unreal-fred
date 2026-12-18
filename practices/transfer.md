# Diagnose a merged Context transfer

Inspect triangle crossings and normals before handoff. Run the [Blender preflight](../tools/phase4b/README.md#check-the-transfer-before-unreal-review) on the merged preview. Its self-intersection test skips triangles sharing a vertex. Review building contacts manually even on success.

**A fix vanished after merge.** Compare the source path and hash in the accepted stage report with the artist handoff. After a correction, record the replacement folder, hash, affected IDs and superseded copy in the local review. Restage and recheck. Start new work from the installed scene.

**A receipt and export disagree.** If the mismatch is unexplained, preserve both, stop publication and report the paths and hashes to the coordinator.

**The exporter reports `Outside trial folders`.** Reviewed scenes can be archived under the batch workspace. To verify a reopened archived scene, stage a hash-checked copy inside the C1 exporter's trial directory and compare the result with the receipt. The approved installed scene has its own read path. Using a trial directory cannot repair a broken linked asset or sibling registry. See the [checked handoff](../tools/phase4b/street/README.md#build-a-checked-preview).

**Seams or intersections.** Inspect the welded parent at transfer precision. A child can be open at a shared seam. Move both sides together. For an existing open foundation, verify continuous burial along the exposed edges. Compare neighbor contacts with the baseline and distinguish seated canopies from walls crossing other buildings.

**A contact disappears after a roof edit.** Compare the shared corner coordinates at the foundation and eave and inspect the joint from both directions. At 415/417 William the sloped front pulled back above the eave while the lower corners stayed together. A changed triangle count alone cannot establish a gap. Investigate any movement at the foot separately.

**Folded faces.** Edge pairing can pass while a wall diagonal crosses a roof. Compare triangle normals with the source polygon normal. Check the exported triangles in plan. On a steep roof, two triangles with nearly opposite normals can still face upward and meet only along their diagonal. Retriangulate actual folds in Blender and repeat the check. Inspect slivers that collapse at export precision in Unreal.

**Unused batch slots.** Trace the unused finish to its source mesh. Remove only empty slots in the owned copy, preserving shared finishes. Re-export and compare per-face material names and geometry outside the intended change. Slot numbers can shift.

## Before extending to C2 or C3

**`Protected source changed C1`.** The [C3 publisher](../tools/phase4handoff/c3_publish.py) checks both inner scenes and their available transfers against [protected hashes](../tools/phase4handoff/c3_registry.json). Stage11 changed the C1 scene and transfer. C3 still expects their pre-4B versions. The [geography check](../tools/phase4handoff/c3.py) also pins the earlier transfer. The [Unreal package checks](../tools/phase4handoff/ue_c3_reader.py) can pass independently. Changing C2 can also invalidate C3.

Preserve the accepted C1 scene, Context and shared Unreal packages. Never bypass the checks or restore an older pilot to satisfy them. Rehearse a reviewed migration in isolation. Check the C1 scene and transfer against the approved replacements and verify all other protected hashes stay unchanged. Test one shape edit with the existing finish. Verify the intended ID and batch, cross-boundary contacts, collision and walking views. Repeat for stability and test recovery. Multiple finishes per batch need separate importer work.
