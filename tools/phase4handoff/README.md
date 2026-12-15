# William Street pilot

Open `Art/World/WilliamPilot/WilliamPilot.blend` in Blender 5.2. A building collection holds its editable mesh under an empty root. Move the root to move the assembly. Preserve `project_id`, `placement_id` and `source_json`. Roads, ground, water, riverbed, canopy, bridge structure and invisible barriers have their own collections. The retained Market Square actors live separately in Unreal. Keep the portable `source.json` and `registry/` files with the scene.

Save Blender edits before exporting from the repository root. This command opens the artist scene read-only. It needs no geography cache, old transfers or setup step.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4handoff/pilot.py -- export
```

The Unreal entry point is `Saved/phase4c/c1/blender/publish/current.json`. Export reads the entire assembly, writes only missing content-addressed mesh records in `batches/`, then updates the dependency index and combined snapshot when content changes. Leave generated files untouched. A conflicting edit to a generated transfer stops export. Keep `M_WP_` for local flat finishes. Use applied scale, Z rotation and no unapplied modifiers or shape keys.

For future library parts, follow [the relative-link guide](../../Art/Library/README.md). Parent a local object to the correct root, set its unique `placement_id`, its `library_part` string such as `window`, and its `collision` boolean. Add its ID under `C1` in `registry/placements.json` with value `["parent project ID",true]`. Both linked and single-user `SM_WP_` variants retain the linked finishes. This transfer supports flat Principled inputs only, omitting the known Stone and Brick0 bump maps. New buildings or retirements require a deliberate ID migration. The current pilot introduces no architectural detail.

For the initial seed only, `pilot.py -- final --label Candidate1` tests a fresh copy under `Saved/phase4c/c1/blender/checks/Candidate1/`. Review the report and source hash first. `pilot.py -- install --label Candidate1 --approved-sha HASH` installs exactly those verified bytes once, refusing an existing scene directory or registered tile. Later geography goes into a separate comparison. Never replace an authored scene by running a new seed. The test command `dry` uses the disposable geography only. Both staging commands require the local pinned inputs and protected inventory.

## Reviewed divisions in an existing scene

Keep the original empty and `project_id`. Under a reviewed parent, select a child such as `VGIN:2317350/C0011` to edit its mesh. The C number identifies a roof section. The U number groups sections into an estimated building. Neither implies surveyed ownership. Preserve `division_id`, `placement_id`, `unit`, `role` and the portable `registry/divisions.json`. Its elevations record the initial decision. The saved mesh governs later heights.

Adjacent children share a single exterior shell. Move the top vertices of an isolated higher roof with its vertical returns. To change a shared edge, select all affected objects in multi-object Edit Mode and move every coincident seam vertex together. In the 2317350 trial, raising C0008 from 19.20 to 19.45 m moved its five roof vertices and two coincident vertices on each of C0009 and C0013. A higher roof crossing below its neighbor requires rebuilding the wall between them. Use the normal export above. It welds coincident vertices only within the divided parent and refuses a torn shell. Inspect the shape and street view too. Edge pairing alone cannot detect every self-intersection. Later batch ranges may be reindexed without changing the geometry of those buildings.

Additional nonlibrary meshes such as porches or awnings need a reviewed change to the division roster and shell workflow before adding them to a divided parent. The placements list alone cannot authorize those meshes. Preserve artist work on target bodies before retirement. The migration rejects custom normals, extra attributes, modifiers and other changes that can be absent from a published transfer.

For a new decision, publish saved edits first and close the artist scene. Record an explicitly reviewed `Saved/phase4c/c1/revision/geography/<number>.json` for each chosen parent. Include `id`, the existing current.json hash in `source_sha256`, permitted source notes and rationale in `evidence`, and `children`. Each child has an immutable parent-prefixed `id` ending in `/C0001` or similar, an estimated `unit` ending in `/U0001` or similar, `role`, `roof_m`, absolute project-meter `vertices` with NAVD 88 elevations and zero-based outward `triangles`. Allocate new numbers once. Preserve mappings across edits. No automated screen authorizes a division.

Use a fresh label and explicitly list the chosen numbers. Stage on a copy of the current assembly. This migration supports plain seed bodies with flat, stepped roof sections. It needs the original C1 tile to check target vertices and topology. Any previously divided or artist-modified target needs individual reconciliation. Export after installation remains independent of that tile.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4handoff/divisions.py -- stage Example1 2317350
python -B tools/phase4handoff/division_check.py Example1
```

Review `Saved/phase4c/c1/revision/blender/checks/Example1/`. The `backup` folder preserves prior source files, `ready` holds the staged scene, `publish` its transfer, and `edit_publish` the disposable single-child test. Check the decisions, report, footprint checks and Unreal preview. Only after approval, use `divisions.py -- install Example1 --approved-sha HASH` with the checked.json SHA-256. Installation verifies the original and reviewed file hashes, updates the scene and division roster, publishes and records installed.json. Preserve the backup and receipt together.

# C0 editable sample

This Blender 5.2 engineering trial reads the frozen `iso_a` build. Its outputs live under `Saved/phase4c/c0/v2`. They are private review data. See [geography dates and terms](../phase4c/PIPELINE.md) and the [architecture library guide](../../Art/Library/README.md). The sample includes provisional heights and Overture / OpenStreetMap height references with unresolved ODbL reuse. Do not publish the sample. It gives no geographic approval to the proposed roof or test windows.

## Inspect and edit

Open `edit/T_-04_+00.blend` in the sample folder and find `VGIN:2310788` in the Outliner. The collection keeps its source label, while the deliberately renamed root retains its `project_id`. Select the Body mesh to edit the mass in Edit Mode. Select the empty root to move the whole assembly. `C0_W1` is now a local variant. `C0_W2` on `VGIN:2310846` in `edit/T_-03_+00.blend` still links its geometry to the private `edit/Library/Architecture.blend`. Both retain the five linked finishes. Frame a selection with Numpad Period. Site groups contain separate ground, water, roads, canopy, bridge and bed objects where present.

* Only edit the authored copy. Keep `seed/` as the original record. Empty source ranges have a separate unresolved collection and no mesh. Their XY positions are tile-center placeholders. These hidden markers stay unresolved for this trial.
* Keep root IDs and child `placement_id` values through renames and moves. V2 freezes root and child membership, parent IDs and source metadata. It refuses duplicate, dropped, detached and newly added items. Additions or retirements require a separate reviewed migration outside this fixture. The registry is exclusive per tile within a trial, so renaming an edited file does not permit reseeding. A different run is a separate disposable sandbox.
* Use a unit scale and Z rotations. Apply modifiers, tilt, scale and shape keys before export. Local bodies use flat Principled values and the reserved material prefix `M_C0_`. Linked finishes use the sandbox library. Driven shader inputs are rejected except the two known Stone and Brick0 procedural bump connections, which are explicitly omitted. The window test recognizes the `window` property on placements. Copied windows require single-user mesh data with a unique `SM_C0_` name and linked materials.
* Save and close the assembly before comparison. Run from the repository root, choosing a fresh comparison name.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4handoff/export.py -- Edit01
```

This reads the three edited assemblies and writes `compare/Edit01.json` once. It never regenerates geometry. A new label plus `--regroup` demonstrates a different static building partition. The comparison export is independent of Unreal import. A fresh export from the saved V2 assemblies should match `export/finish.json`. The schema remains `c0-v1`. Do not mix V1 and V2 stage data.

## Reproduce the controlled trial

On a fresh workspace with the pinned `iso_a` and protected assets present, run the commands below. For an additional trial alongside an existing sample, append `-- --run Example2` to the first command. It writes only to a fresh `runs/Example2/` below the sample. The audit, guard and render commands always inspect the default V2 trial. Guard tests create their own directory once.

```powershell
& $blender -b --factory-startup -t 4 --python-exit-code 1 -P tools/phase4handoff/trial.py
python tools/phase4handoff/audit.py
& $blender -b --factory-startup -t 4 --python-exit-code 1 -P tools/phase4handoff/guards.py
& $blender -b --factory-startup -t 4 --python-exit-code 1 -P tools/phase4handoff/views.py
```

The trial seeds each file once and exercises a specific pair of walls on copies. The hard-coded opening dimensions, source vertex indices and roof delta belong to the fixture only. `assembly.py` is the reusable seed and extraction code. The scripted test edits save and reopen real Blender data. New source comparisons must stay separate from the artist's file.

## Read a transfer

`export/seed.json` contains the unedited faces regrouped by policy. `base` adds the two openings and linked placements. `base_repeat`, `roof`, `shared`, `variant`, `shared2`, `finish` and `regroup` are independent snapshots. `blender.json` records timing, dependency changes and hashes. `audit.json` and `seed_crosswalk.json` cover the original face ranges. `guards/tests.json` covers duplicate rejection and movement.

* Mesh coordinates are local meters. Instances carry a world pivot in east, north and NAVD 88 meters and a counterclockwise Z yaw in degrees. Apply the transform before converting world points to Unreal centimeters with `(100x, -100y, 100(z-10))`. Never apply the vertical offset to mesh-local data.
* Static batch pivots sit at the tile center at elevation zero. Individual root pivots are the source bounding-box center in XY and the lowest Z because the original tiles store world-space triangles without an explicit object pivot. Preserve root IDs independently of actor names. A building crossing a tile boundary stays with its original owner.
* Faces are ordered Blender triangle indices. `slots` index each mesh's material list, with linear RGB, roughness and metallic values in `materials`. The fascia's explicitly reversed faces occupy a separate sheet so Blender retains both windings.
* Static mesh `objects` carry source and output triangle offsets and counts. Child ranges in `parts` index that same batch. Closed windows block in this fixture. The sill and head span the recess and the wall supplies only side jambs. The two window placements use instance IDs and parent building IDs. Empty records stay in `missing` and produce no actors. Scenery buildings do not block. Other site policies follow their frozen records.
* This proof writes whole comparison files and records the changed IDs and batches. It does not implement a citywide dependency database, asset deletion, streaming or protected-package publication.


## Corrected US 1 and William Street trial

The crossing uses the verified `geo_b4` stamp and a new `crossing_b4` folder. Omit `--b4` for the original `geo_b3` sandbox, which uses `crossing`. Existing trials refuse reseeding. Use the same Blender executable as above, desktop Python and the cached Phase 4C dependencies.

```powershell
python -B tools/phase4handoff/crossing.py prepare --b4
& $blender -b --factory-startup -t 4 --python-exit-code 1 -P tools/phase4handoff/crossing_blend.py -- --b4
python -B tools/phase4handoff/crossing.py audit --b4
```

`Saved/phase4c/c0/crossing_b4/plan.json` records the owner selection and hashes. Selection uses complete source objects whose bounds intersect the approach area in local meters, X −2260 to −1950 and Y −1020 to −765. The script searches every road owner, includes nearby global barriers and preserves both upper decks' pier IDs. Full owning geometry can extend outside the sampled approaches. A barrier scene stores invisible collision separately. It has world origin as its batch pivot. No architecture assets are used.

`reconciliation.json` compares all three earlier V2 source tiles with their corrected equivalents. `audit.json` and `probes.json` verify the separate crossing transfer. The lower and two upper profiles use XY from the cached source lines at 2 m spacing and heights from exported Blender triangles. Deck separation measures between surface sheets. The visual beam clearance check intersects the lower edge of each fascia with every lower road triangle it crosses and measures vertical clearance at both ends of each interval. Estimated support offsets measure the footprint's horizontal distance to the actual lower ribbon. These are model checks, unsuitable for vehicle routing or survey use.
