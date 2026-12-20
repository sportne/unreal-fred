# Regional streaming level

The project includes the playable level and its distant building meshes in Git LFS. **No generation step is needed to play or edit the level.**

1. Run `git lfs install` once and `git lfs pull` from the project root after checkout.
2. Open [Fredericksburg.uproject](../../../Fredericksburg.uproject) in Unreal Engine 5.9. In the Content Browser, open **Content → World → Regional → L_RegionalStream**.
3. Press **Play** to start at Market Square. Use **WASD** and the mouse. The game streams buildings around the player.

## Edit in Unreal

The editor can start with only the always-loaded actors visible. In **Window → World Partition → World Partition Editor**, select downtown around the origin, right-click and choose **Load Region from Selection**. Select Player Start in the Outliner and press **F** to focus the viewport. The regions you load in the editor are local to your workstation.

Save and review changed packages together. World Partition stores actors and folders separately from the map. Keep these four tracked trees alongside the shared Market Square and World assets.

- [Content/World/Regional](../../../Content/World/Regional) contains the streamed map, its sky sequences, the HLOD layer, distant meshes and [full-detail source assets](source/README.md).
- [Content/__ExternalActors__/World/Regional](../../../Content/__ExternalActors__/World/Regional) contains level actors and generated HLOD actors.
- [Content/__ExternalObjects__/World/Regional](../../../Content/__ExternalObjects__/World/Regional) contains external objects including actor folders.
- [Content/Germania](../../../Content/Germania) contains the replacement meshes and materials for batch 0149.

Use the streamed map for level work. Editing a mesh shared with the unpartitioned template affects both levels. Preserve stable IDs and editable sources for building revisions. Avoid the stock HLOD rebuild on this map. It can replace the hand-selected distant meshes with full-detail references.

The level streams 323 procedural batches covering 23,066 buildings. The detail grid has 600 m cells and a 1 km loading range. Distances apply to cells. The other 372 source actors, including the core and 14 retained mesh batches, keep their original roles. Distant geometry uses a dedicated instanced HLOD layer with 1.2 km cells and a 6 km range. Its single-material meshes preserve estimated roof and wall envelopes. They omit openings and store approximate finish colours per vertex. Expect visual changes at transitions and missing silhouettes beyond the far range.

## Germania

Load the area near X −96000, Y −124100 in World Partition. The [11 editable exteriors](../../../Art/World/GermaniaPilot/README.md) replace their original procedural versions only in the streamed level. The original source batch remains in the unpartitioned template.

- The near actor `SM_Regional02_0149` uses `/Game/Germania/SM_Neighbors_0149` for 135 neighbors and 43 instanced groups for the new visuals. Leave collision off on those groups.
- Its hidden `SM_Collision_0149` blocks for 522 solid placements at the actor pivot. Bake the transformed solid triangles relative to that pivot. Keep moldings, bargeboards and shutters decorative. Preserve exposed trim on solid parts. Check [door approaches and sideways motion](../../../practices/transfer.md) after any geometry change. This mesh returns one component and one default physical surface.
- The distant actor uses `/Game/Germania/SM_Far_0149` with collision disabled. Check the full path because the original proxy has the same name. Preserve the other buildings and actor bounds when revising the silhouettes. Verify the near view, travel out of range and return.

## Local maintenance inputs

Ordinary Unreal use requires no review maps, exports, receipts or reports. The frozen inputs under `Saved/` are local and absent from Git. Keep them with the matching revision if you plan to repeat a transfer or run the full checks.

| Task | Additional local files |
| --- | --- |
| Render the game cameras with `build.py render` | None |
| Run `build.py verify` | Matching `offline.json`, `prepared.json` and `swap.json` under `Saved/stream03/map`, plus `exits/final/ue.json`, `exits/final/probes.json` and `ue/Final2/targets.json` under `Saved/phase4c/c3` |
| Update the Sophia batch | Verification inputs, [source update inputs](source/README.md#update-the-sophia-correction), `regional02/plan.json`, `regional02/preview/stats.json` and the complete `ue02/export` under `Saved/phase4b/procedural` |
| Rebuild the partition | Frozen plan, statistics, full export and C3 probes as above, plus a verified Source tree and the matching Sophia transfer. The build generates new map receipts. |

For the commands below, use Python 3.12 and UE 5.9 on Windows. Set `UE_ROOT` if the engine is outside its standard Epic Games installation. Install NumPy and Pillow for the far-mesh generator. Close the editor. Run from the project root with assertions enabled. The tools use UnrealEditor-Cmd and write reports to `Saved/stream03/map`.

## Refresh the edited batch

The supported incremental case is `VGIN:2317466` in `SM_Regional02_0201` at its existing pivot with the same ID set, wall and roof envelope, bounds and material slots. Preserve the editable scene. Back up the three package trees, batch index and receipts together. Follow the [Sophia export procedure](source/README.md#update-the-sophia-correction) to create a fresh transfer with the finish and roof_finish override by ID. Use the same folder for both update commands. The first update command below is also shown in the source guide. Run it once per revision.

~~~powershell
python tools/phase4b/streaming/source/run.py update --folder Saved/stream03/buildings/revision01/export
python tools/phase4b/streaming/build.py update --folder Saved/stream03/buildings/revision01/export
python tools/phase4b/streaming/build.py render
~~~

The first command updates the shared near mesh in place. The second regenerates the offline comparison, rejects unrelated batch differences, and updates only SM_Far_0201 if the distant finish changed. It then rechecks the partition. No level conversion or HLOD actor regeneration is needed for this case.

## Recreate once in an isolated project copy

This procedure recreates the historical procedural level without Germania. To recover the current level, restore all four tracked trees together from the same revision. A fresh conversion changes actor identities and requires a fresh integration of the block.

1. In the isolated copy only, set aside `Content/Germania`, the existing partition and external trees. Keep `Content/World/Regional/Source` intact as the only child of `Content/World/Regional`. Both Regional external trees must be absent. Run [source verification](source/README.md#verify-the-source-packages) to create matching local source receipts. The historical adoption procedure is unnecessary with the checked-in Source tree.
2. Supply the frozen [regional estimate](../procedural/README.md) inputs listed above and the matching Sophia transfer under `Saved/stream03/buildings/export`. Use `--folder` with the build command for a different transfer directory.
3. Run the full build once. Keep the resulting packages and receipts together.

~~~powershell
python tools/phase4b/streaming/build.py build
python tools/phase4b/streaming/build.py render
~~~

The build generates distant meshes, prepares the template and its own sky bindings, temporarily places the conversion INI next to that template, then converts the level in place. The native HLOD builder first instances the near meshes. The swap stage replaces those references with independent far meshes and disables their collision. If a stage fails, restore the three package trees and matching receipts together.

## Verification

Normal verification expects the installed Germania actors, collision and ten texture sources in [Art/World/GermaniaPilot](../../../Art/World/GermaniaPilot). When an intentional edit changes batch counts or mesh fingerprints, check the replacement against the Blender sources and the surrounding buildings before updating the checks in `ue_stream.py`.

Run `python tools/phase4b/streaming/build.py verify` against the saved build and its matching receipts. The reload checks every original actor, the two autoplay sequences and their six bindings, and all 323 proxy assignments across 178 cells. The package audit checks direct hard references for 503 HLOD-related packages and traverses project dependencies including soft package references. Unreal embeds its generation command line in the HLOD actor history. The raw text scan exempts the generation log argument ending in `Saved/stream03/map/hlod.log`. The registry checks have no such exception. These checks do not measure memory residency.

Collision checks compare loaded source and streamed exit rays, direct surface probes and player capsule sweeps. The C3 high ray X-RAMP-VGIN-737154/2/2 already misses in the source. At the edited entrance, three graded approaches check a 35 cm radius, 88 cm half-height capsule from 4 m to 50 cm out, then verify a stop at the building and sample the recessed door.

A separate standalone game moves 1.4 km west and returns. The report compares the expected near grid with active cells and same-frame far visibility. At the west stop three batches are beyond the far range. Rendered game captures cover downtown, the edited frontage, the MS01–MS06 viewpoints and an elevated western view. These checks do not establish packaged performance.

## Attribution

The [regional source notes](../../phase4c/PIPELINE.md) and [pilot credits](../../../data/README.md) apply. VGIN 2026 Q4 footprints and 2026 Q3 roads are CC0. Northern Virginia 2022 USGS 3DEP returns are public domain. Regional inputs were retrieved on 13 December 2026 with some pilot inputs dated 12 December. The roof fits, ground, openings and finish choices are estimates. Geometry and proxies are project-generated. No private reference imagery is included.
