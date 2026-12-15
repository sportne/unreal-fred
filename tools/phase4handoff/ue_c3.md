# Updating the Fredericksburg regional map

Open `/Game/World/C3/L_Fredericksburg` to explore. The level shares the saved Downtown and WilliamPilot meshes. Keep those packages, their registries, the C3 source registry and `ue_c3_registry.json` with the map. Never reseed an installed scene.

## Preview, apply and verify

1. Follow the [Blender export guide](c3.md). Save the intended scene, close it and export the affected groups. Export every group on a clean checkout to regenerate the local transfer and dependency indexes. Keep the artist files unchanged during the update.
2. Use a single writer in the project's UE 5.9 editor. For MCP, start with `list_toolsets` and the absolute project path. Stop play, resolve unsaved work, open Main, WilliamPilot or Downtown and deselect actors. Execute the following in editor Python.

```python
import runpy
from pathlib import Path
import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
update = runpy.run_path(str(root / 'tools/phase4handoff/ue_c3_install.py'))
report = update['run']()
print(report['manifest'], report['changes'])
```

3. Review the **live** manifest digest, exact parent IDs and proposed geometry. Changed groups are tested together in a disposable copy. The walking checks reconstruct 3,466 stations from 205 VGIN 2026 Q3 road waypoints (CC0), plus 97 lower William stations. They check road contact, steps over 15 cm, walking clearance, selected stops and batch collision. See [source terms](../phase4c/PIPELINE.md). Recheck the edited site at eye height. These samples do not cover every street.
4. With approval for those changes, repeat the setup above and run the following with the reviewed values.

```python
update['run'](commit_sha=reviewed_live_sha256, accept_ids=approved_parent_ids)
update['run'](audit=True)
```

The commit repeats the preview, verifies a local backup, creates or reuses immutable mesh packages and runs collision checks again before saving. The audit reopens the level, checks sky bindings, material assignments, geometry and routes. Large synchronous editor calls can outlast an MCP request. Wait for the editor log and `Saved/phase4c/c3/ue/last_update.json` to confirm completion before retrying. Check the restored level and camera. To select a parent or child on the open regional map use `update['locate'](project_id, select=True)`.

## Scope

The regional map uses two component material overrides for tree crowns and water. The tint follows the existing solar elevation and shuts off below the horizon. The water has a solid underside. The shared mesh slots and earlier levels keep their original materials. The importer checks the registry's `daylight` assignments on every reload and reapplies them to replacement meshes. Keep both C3 material packages and the versioned tree mesh. Ordinary edits use the standard commands above.

The routine path supports shape changes to existing IDs while preserving the owner, batch, child hierarchy, finish and collision policy. Moving barriers, adding or removing owners or parts, changing material definitions, or changing a shared C1 or C2 asset requires a separate reviewed migration. Keep IDs and artist edits intact. The initial bootstrap function is only for a new empty namespace with an approved trial. It is never an update command.

## Interrupted Unreal updates

Close **all** Unreal editors first. Preserve the failed set and its backup ID. A pending registry or a package hash mismatch blocks updates. From the project root use

```powershell
python -B tools/phase4handoff/ue_c3_recovery.py inspect
python -B tools/phase4handoff/ue_c3_recovery.py restore <backup-id>
```

Substitute the verified ID from the log or inspection. The recovery tool quarantines interrupted C3 output. It cannot undo a completed registry switch or recover an initial bootstrap. For a completed edit, revert the artist geometry deliberately, export and review it as another update. If bootstrap failed, preserve its entire new namespace and bootstrap receipt for offline review. The other levels remain read-only. After recovery, compare the current artist export with the restored registry and preview it again.
