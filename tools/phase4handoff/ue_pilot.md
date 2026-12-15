# William Street initial greybox

Open `/Game/World/WilliamPilot/L_WilliamPilot` and press Play. Main remains the startup level. The sample is 500 m square with a temporary invisible perimeter at 248 m east, west, north and south. The east edge cuts through Chatham Bridge. The checked route goes from the Caroline corner onto William Street, reaches the first part of the deck and returns. The test used the placed player and movement input. It did not exercise physical key bindings or the full map boundary.

## Publish a Blender edit

Keep the artist scene, its registry and source file in `Art/World/WilliamPilot`. Never seed an existing scene. Edit the existing objects in Blender 5.2, retain IDs, and save the scene. Local Blender numbered backups do not affect the importer. Publish the current geometry from the repository root in PowerShell.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/phase4handoff/pilot.py -- export
```

The exporter reads the saved scene and writes the transfer beneath `Saved/phase4c/c1/blender/publish`. Keep the map and its generated packages together with `tools/phase4handoff/ue_pilot_registry.json`. This checked-in record carries the actor bindings, 376 object identities, geometry signatures, material values and package digests. The regular importer does not need initial test logs, geography intermediates or `Saved/.../installed.json`.

Start on clean Main in UE 5.9 with exclusive editor access and Play stopped. For agent operation use global Unreal MCP `list_toolsets` on the absolute project path before Python discovery and calls. Run this preview in Unreal Python.

```python
from pathlib import Path
import runpy, unreal
root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
run = runpy.run_path(str(root/'tools/phase4handoff/ue_reimport.py'))['run']
preview = run()
print(preview)
```

Review the SHA-256, changed parent and child IDs, affected batches and finish names. Child changes come from the triangle positions in each stable range. Moving a range within its batch does not count as a geometry edit. To accept precisely this reviewed transfer, run the following in the same session.

```python
result = run(commit_sha=preview['source'], accept_ids=preview['changed'])
print(result)
```

Run the preview again. Expect no changed batches. Open the level to check the result. Keep the registry, map, Blender edits and packages together when sharing the project. Imports cover changes to existing objects within existing batches and finishes. New IDs, retagging, regrouping, package changes outside this importer or unmatched file sets require a reviewed migration. An unchanged run only verifies. The first-build harness in `ue_pilot.py` uses private staging reports and must not be used to reimport artist edits.

## Find an approved roof piece

Open the saved pilot. The following editor command selects the owning static mesh actor and frames the setback above the Caroline frontage. For a query that leaves the viewport and selection unchanged, omit `select=True`.

```python
from pathlib import Path
import runpy, unreal
root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
locate = runpy.run_path(str(root/'tools/phase4handoff/ue_reimport.py'))['locate']
actor, piece = locate('VGIN:2317350/C0011', select=True)
print(piece)
```

The returned record identifies the parent, estimated unit, role, bounds in project metres and a contiguous range of editable LOD0 triangles starting at zero-based `start` with length `count`. Use the Blender object ID to edit the piece. The actor contains the full batch. Runtime collision triangle numbers may differ from the editable mesh order. Looking up the original parent ID returns its complete current range. A retired `/body` ID resolves to that same parent, with the historical ID marked in the returned record. Keep `Art/World/WilliamPilot/registry/divisions.json` beside the other artist source records.

## Recover safely

A changed import verifies the prior map, all pilot package digests and the matching registry. Before writing any changed package it copies that set into `Saved/phase4c/c1/ue/recovery/<run-id>/` and verifies it byte for byte. The log names the backup. A completed backup contains `verified.json`, `ue_pilot_registry.json` and the whole `WilliamPilot` package directory. Keep a separate copy of important Blender edits. The Unreal backup covers only the Unreal packages and their registry.

* A failed synchronous import returns to Main without saving its pending level edits. The importer begins on a clean Main and only discards its own work on the pilot map it opened. Already saved packages can remain. If any dirty work survives, preserve it separately before closing. Do not save all packages.
* For an interrupted commit, stop editing and close Unreal. Preserve the current `Content/World/WilliamPilot`, `tools/phase4handoff/ue_pilot_registry.json` and any sibling `ue_pilot_registry.pending` outside the project. Keep the failed set intact for diagnosis. An outstanding pending registry blocks another import.
* Identify the latest verified backup made before the failed run. Check the registry SHA-256 against `verified.json` and every relative package digest against the registry's `packages` table. With Unreal closed, move the failed set aside and copy the entire backed-up directory and registry to their original locations as a pair. Copy into an empty destination to exclude partial or orphan packages. Leave `Art` unchanged. Open Main, rerun the preview and inspect the map before any further import.
* For a failed initial build without a prior pilot, the synchronous bootstrap returns to Main and leaves partial files for review. Preserve those files outside the project before an authorized retry. Never delete unrecognized packages. There is no automatic file rollback.

The release rehearsal saved a 1 m roof change in a separate Blender copy, including a numbered backup. The reopened pilot replaced only its building batch in memory, read the geometry back, then intentionally failed before the map save. After recovery a fresh unchanged import found the original package set. This tests rollback before save. An interrupted on-disk commit still requires the matched backup procedure above.
