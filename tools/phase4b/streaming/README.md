# Regional streaming level

Use the [city baseline](../../regional/baseline/README.md) for the current map, package checks and shared playtest. This guide covers World Partition, the original building batches and the Germania and Elm replacements. The historical conversion and verification commands expect a much earlier city. They do not validate later installations.

After `git lfs pull` open [Fredericksburg.uproject](../../../Fredericksburg.uproject) in UE 5.9. Load **Content → World → Regional → L_RegionalStream** and press **Play**.

## Edit in Unreal

The editor can start with only the always-loaded actors visible. In **Window → World Partition → World Partition Editor**, select downtown around the origin, right-click and choose **Load Region from Selection**. Select Player Start in the Outliner and press **F** to focus the viewport. The regions you load in the editor are local to your workstation.

Save and review changed packages together. World Partition stores actors and folders separately from the map. These five trees contain the original partition and replacements. Keep them with the rest of the current project's assets.

- [Content/World/Regional](../../../Content/World/Regional) contains the streamed map, its sky sequences, the HLOD layer, distant meshes and [full-detail source assets](source/README.md).
- [Content/__ExternalActors__/World/Regional](../../../Content/__ExternalActors__/World/Regional) contains level actors and generated HLOD actors.
- [Content/__ExternalObjects__/World/Regional](../../../Content/__ExternalObjects__/World/Regional) contains external objects including actor folders.
- [Content/Germania](../../../Content/Germania) contains the Germania kit, its collision and shared Elm parts.
- [Content/Elm](../../../Content/Elm) contains additional parts, collision, the current neighbor meshes and the three replacement proxies.

Use the streamed map for level work. Editing a mesh shared with the unpartitioned template affects both levels. Preserve stable IDs and editable sources for building revisions. Avoid the stock HLOD rebuild on this map. It can replace the hand-selected distant meshes with full-detail references.

The original partition streamed 323 batches from 23,066 procedural records, with 372 other source actors including 14 retained mesh batches. Germania and Elm replaced 37 exteriors, absorbed 20 parts and retired two records. [Later work](../../regional/rollout/README.md#regional-coverage) changed this inventory. Use these counts only to reproduce the original transfer.

The detail grid uses 600 m cells and a 1 km loading range. Distances apply to cells. The original instanced HLOD layer used 1.2 km cells and a 6 km range. Its single-material meshes preserve estimated roof and wall envelopes with approximate vertex colors and no openings. Check transitions and silhouettes at the far limit.

## Germania

Load the area near X −96000, Y −124100 in World Partition. The [11 Germania exteriors](../../../Art/World/GermaniaPilot/README.md) retain their 43 instanced groups (715 placements) on `SM_Regional02_0149`. The hidden `/Game/Germania/SM_Collision_0149` still blocks for 522 solid placements. This actor also owns six Elm exteriors and a **second** hidden body. The earlier Germania neighbor and proxy meshes remain in the project. For the original handoff both replacements came from `/Game/Elm`.

## Elm

Load both sides of X −120000 near Y −110000. The [26 editable Elm exteriors](../../../Art/World/ElmPilot/README.md) replace procedural geometry only in the streamed level. Use each batch suffix to locate `SM_Regional02_####` and its corresponding `/Game/Elm/SM_Neighbors_####`, `SM_Collision_####` and `SM_Far_####` meshes.

These counts describe the **original Elm handoff**. For edits in the expanded city check the [owner ranges](../../regional/blocks/expansion/regional.py) for Elm and Sophia against the loaded actors. Later [building cuts](../../regional/blocks/expansion/README.md) can replace neighbors in place. Keep those changes when revising any shared mesh.

| Batch | Original procedural neighbors | Elm exteriors | Elm groups | Elm placements | Elm collision triangles | HLOD cell |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 0122 | 151 | 1 | 6 | 65 | 9,524 | X−3 Y−3 |
| 0123 | 23 | 19 | 37 | 1,874 | 82,786 | X−2 Y−3 |
| 0149 | 124 | 6 | 35 | 238 | 21,656 | X−2 Y−3 |

- Keep both rear parts of 414 Germania in the parent assembly in 0123. Their old batch was 0149. Keep the retired records behind 407 and 411 Elm (`VGIN:2321928` and `VGIN:2321929`) out of both near and distant geometry. Preserve the [original ID index](source/batches.json) and unpartitioned template.
- Keep collision off on the visible groups and proxies. Bake static solids relative to each actor pivot into its own block’s hidden, two-sided BlockAll body. Preserve exposed trim and check [door approaches and sideways motion](../../../practices/transfer.md). Hits identify a shared component and default physical surface. Moving parts or distinct hit responses need separate handling.
- Revise near and distant meshes together. Verify every retained neighbor by ID, geometry and finish. The original comparison covered 298 procedural neighbors. Preserve the 11 Germania assemblies, their proxies and collision. Check full package paths because the historical meshes have matching short names. Keep the pivots fixed, verify changed bounds against the grid and review both cells separately, together, at distance and on return.

For an Elm or Germania revision, export from the owning Blender scene and integrate on a copy of the current partition. The Sophia updater below accepts only 0201. Reopen the staged level and compare each changed placement, finish and blocker against the approved transfer. For a revision to the original transfer, refresh the corresponding `CUSTOM` entries in [regional.py](regional.py). Use the new near and far input hashes, LOD0 triangle counts, measured bounds and the digest of sorted `group_record` results from [ue_stream.py](ue_stream.py). Verify the updated copy before installing the affected assets and actors together.

If a stock HLOD rebuild ran, set aside your edits first. Restore the tracked HLOD actors under [L_RegionalStream](../../../Content/__ExternalActors__/World/Regional/L_RegionalStream) and their matching mesh packages from the last verified revision. In particular, 0123 and 0149 share one actor and must agree on the revision. Recover dependencies from the same project revision, including any later city edits. Verify the staged copy before reapplying local work.

## Local maintenance inputs

For a historical rebuild, start from the matching revision in an isolated copy. The [pre-rollout restore point](../../regional/rollout/README.md#regional-coverage) is `3266d1d`. The commands below assume that original layout. Their actor and mesh checks are specific to those packages. A later actor can share a batch ID while holding different neighbors. Never restore just the historical trees into the active city.

Ordinary Unreal use requires no review maps, exports, receipts or reports. The frozen inputs under `Saved/` are local and absent from Git. Keep them with the matching revision if you plan to repeat a transfer or run the full checks.

| Task | Additional local files |
| --- | --- |
| Render the game cameras with `build.py render` | None |
| Run `build.py verify` | Matching `offline.json`, `prepared.json` and `swap.json` under `Saved/stream03/map`, plus `exits/final/ue.json`, `exits/final/probes.json` and `ue/Final2/targets.json` under `Saved/phase4c/c3` |
| Update the Sophia batch | Verification inputs, [source update inputs](source/README.md#update-the-sophia-correction), `regional02/plan.json`, `regional02/preview/stats.json` and the complete `ue02/export` under `Saved/phase4b/procedural` |
| Rebuild the partition | Frozen plan, statistics, full export and C3 probes as above, plus a verified Source tree and the matching Sophia transfer. The build generates new map receipts. |

For the commands below, use Python 3.12 and UE 5.9 on Windows. Set `UE_ROOT` if the engine is outside its standard Epic Games installation. Install NumPy and Pillow for the far-mesh generator. Close the editor. Run from the project root with assertions enabled. The tools use UnrealEditor-Cmd and write reports to `Saved/stream03/map`.

## Refresh the edited batch

Follow the [Sophia export and source update](source/README.md#update-the-sophia-correction) once for `VGIN:2317466` in `SM_Regional02_0201`. Use the same transfer folder to refresh the distant mesh.

~~~powershell
python tools/phase4b/streaming/build.py update --folder Saved/stream03/buildings/revision01/export
python tools/phase4b/streaming/build.py render
~~~

The update compares all batches offline, rejects unrelated differences, refreshes `SM_Far_0201` if the distant finish changed and rechecks the partition. No conversion or HLOD rebuild is needed.

## Recreate once in an isolated project copy

This procedure recreates the historical procedural level without Germania or Elm. For recovery, use the complete matching revision. A fresh conversion changes actor identities and requires a fresh integration of both blocks.

1. In the isolated copy only, set aside `Content/Germania`, `Content/Elm`, the existing partition and external trees. Keep `Content/World/Regional/Source` intact as the only child of `Content/World/Regional`. Both Regional external trees must be absent. Run [source verification](source/README.md#verify-the-source-packages) to create matching local source receipts. The historical adoption procedure is unnecessary with the checked-in Source tree.
2. Supply the frozen [regional estimate](../procedural/README.md) inputs listed above and the matching Sophia transfer under `Saved/stream03/buildings/export`. Use `--folder` with the build command for a different transfer directory.
3. Run the full build once. Keep the resulting packages and receipts together.

~~~powershell
python tools/phase4b/streaming/build.py build
python tools/phase4b/streaming/build.py render
~~~

The build generates distant meshes, prepares the template and its own sky bindings, temporarily places the conversion INI next to that template, then converts the level in place. The native HLOD builder first instances the near meshes. The swap stage replaces those references with independent far meshes and disables their collision. If a stage fails, restore the three package trees and matching receipts together.

## Verification

Run `python tools/phase4b/streaming/build.py verify` against the pre-rollout revision and its receipts. Check the edited Blender assemblies, retained neighbors and retired sites at both distances before revising expectations in [regional.py](regional.py) or [ue_stream.py](ue_stream.py).

- The reload expects Germania and Elm, four collision bodies, ten [Germania texture sources](../../../Art/World/GermaniaPilot) and [Elm’s sage swatch](../../../Art/World/ElmPilot/sage.png). Check bounds, mesh hashes, group tags, paths, material slots, ordered transforms and instance mapping.
- Check the original actors, two autoplay sequences and six bindings, 323 proxy assignments across 178 cells and project dependencies including soft references. The raw text scan exempts the embedded generation log argument ending in `Saved/stream03/map/hlod.log`. The registry checks make no such exception. Neither measures memory residency.
- Compare source and streamed exit rays, surface probes and capsule sweeps. The C3 high ray X-RAMP-VGIN-737154/2/2 already misses in the source. At the edited entrance check three graded paths with a 35 cm radius, 88 cm half-height capsule from 4 m to 50 cm out, then verify the wall stop and recessed door.
- The standalone game moves 1.4 km west and back. Compare near cells and far visibility in the same frame. Three original batches exceeded the far range at the west stop. Inspect downtown, the edited frontage, MS01–MS06 and the elevated western view. Measure packaged performance separately.

## Attribution

The [regional source notes](../../phase4c/PIPELINE.md) and [pilot credits](../../../data/README.md) apply. VGIN 2026 Q4 footprints and 2026 Q3 roads are CC0. Northern Virginia 2022 USGS 3DEP returns are public domain. Regional inputs were retrieved on 13 December 2026 with some pilot inputs dated 12 December. The roof fits, ground, openings and finish choices are estimates. Geometry and proxies are project-generated. No private reference imagery is included.
