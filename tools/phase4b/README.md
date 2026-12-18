# Market Square context

Edit the surrounding greyboxes in [WilliamPilot.blend](../../Art/World/WilliamPilot/WilliamPilot.blend). Keep the finished block, streets and original Unreal maps fixed. Follow the [block workflow](../../BLOCK_WORKFLOW.md) and [shared roof instructions](../phase4handoff/README.md#reviewed-divisions-in-an-existing-scene). Never run a seed over the artist scene.

For a row of existing seed buildings, [screen the street first](../../practices/street.md). The [checked batch preview](street/README.md#build-a-checked-preview) accepts a reviewed fit description or a pinned manual scene and captures disposable Unreal comparisons. Installation remains a separate decision.

## Start an edit

Use the repository root, Blender 5.2 and the current saved C1 export. If that export is missing, use the [normal pilot export](../phase4handoff/README.md). Investigate a mismatch with an existing export before changing either file.

One coordinator freezes a copy of the entire WilliamPilot folder, including `source.json` and `registry/`. Archive any previous working set separately before starting a new baseline. For example, to prepare a first Caroline edit in PowerShell

```powershell
$base = 'Saved/phase4b/artist/baseline'
$work = 'Saved/phase4b/Caroline'
if ((Test-Path $base) -or (Test-Path $work)) { throw 'Working folders already exist' }
New-Item -ItemType Directory -Force -Path 'Saved/phase4b/artist' | Out-Null
Copy-Item -Recurse -LiteralPath 'Art/World/WilliamPilot' -Destination $base
Copy-Item -Recurse -LiteralPath $base -Destination $work
```

Give each additional artist a separate copy of the **same baseline**. Assign complete `project_id` groups to one writer each. A divided parent has one welded shell across its children. Move coincident vertices together. Edit single-user mesh data in place and preserve object names, transforms, IDs, properties, material definitions and registry files. Do not add or retire placements through this workflow.

Check adjoining footprints even when they have no address. Compare the street view and lidar before treating a small shape as a canopy, porch or independent building. Record exceptions with the source date, affected IDs, measured gap or contact and any estimated alignment. Examples include a sanctuary and its separately mapped porch, or a pharmacy sharing a roof division with its neighbor. Keep provisional bodies in their original batch with their original ownership and confidence metadata.

Use Edit Mode or [art_wall.py](art_wall.py) on a working copy. The optional helper takes a complete rectangular vertical wall, current face indices, a palette of linear RGB values and explicitly chosen openings. Measure left and right in metres from the left as viewed from outside. Use absolute NAVD 88 elevations for sill and head. Positive depth recesses, negative depth projects and zero changes the finish. Leave space between cuts. Recheck face indices after each edit. Give new local finishes distinct names under `M_WP_`.

## Stage a preview

Close the working copies after saving. Pass a fresh label and each working folder relative to `Saved/phase4b`, followed by the exact changed parent numbers. For example

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/phase4b/art_stage.py -- Preview01 'Caroline=2317350'
```

To include another artist append an argument such as `'William=2317360,2317343'`. For a revision, edit the artist's latest copy and repeat **all** pending assignments with a new label. Each preview merges changed mesh datablocks by placement ID into a fresh copy of the frozen scene. Earlier preview folders are independent.

Inspect `Saved/phase4b/artist/Preview01/`. The `merged/` folder contains the staged scene and unchanged metadata. `report.json` records hashes, changed groups, reindexed ranges and within-parent triangle checks. Review nonzero counts, adjoining buildings, grade, clearance, oblique views and both directions along the street. Store private evidence and source terms under ignored `docs/`, with working renders in `Saved/`.

Give the Unreal writer the staged `current.json`, its SHA-256 from `report.json`, the parent IDs, comparison views and unresolved estimates. Use [ue_context.py](ue_context.py) for the separate context level. Staging leaves production Blender and Unreal files untouched.

After integrated review, the designated Blender writer verifies the source still matches `before` and the candidate matches `merged` in the report. Preserve the backup, install only the accepted scene, then run the normal pilot export and check its hash against `export`. Start subsequent work from this accepted scene and a new frozen baseline. Do not reuse older working copies against a newer source.

## Check the transfer before Unreal review

On a fresh checkout, run the [normal pilot export](../phase4handoff/README.md) first to create `Saved/phase4c/c1/blender/publish/current.json`. If Context has just been installed, finish the corresponding Blender installation and export before checking again. Investigate any disagreement with the Context registry.

Run [preflight.py](preflight.py) from the repository root with the Blender path above. The first command checks the installed WilliamPilot scene and published transfer. The second checks a new preview against that installation. The tool opens the preview from a temporary copy and prints its findings to the console. It leaves scenes, publications, reports and Unreal packages unchanged.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/phase4b/preflight.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/phase4b/preflight.py -- --stage Preview01
```

The default check uses C1 terrain and roads. To include the fixed streets, use the reviewed local seven-layer snapshot. It lives outside Git and the pilot export does not recreate it.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/phase4b/preflight.py -- --grade Saved/phase4b/ue/grade.json
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/phase4b/preflight.py -- --stage Preview01 --grade Saved/phase4b/ue/grade.json
```

With `--grade`, the tool requires the 16 December 2026 Crown snapshot SHA-256 `92d2eaedcd89cfa609eda0bbede39dac2997df769adf22c31b23d3ee37496c5d`. For a separately reviewed replacement, verify its street version and local metre coordinates, then pass `--expect-grade` followed by the digest from that independent review. Recheck thresholds and collision in the integrated level.

Stop on a nonzero exit. Checks cover export and hash agreement, unused building batch slots, winding and edge incidence, intersections between triangles sharing no vertex within a parent, street contacts and open-edge burial. Each edge gets at least five samples spaced at most 0.5 m apart. Review the following even on success.

- `staged_parents` records changes from the current installation. `audited_parents` includes them and every installed Context parent. Compare this full list with Unreal's `plan.changed` before approval. Unreal compares with the original C1 greybox. If a change restores a parent to that greybox, it can drop out of the Unreal list. Stop for a separate retirement migration.
- `source_warnings` reports missing or changed working scenes listed by the preview and changes to the staging script. Check the assignments against the intended roster independently. Restage if a later edit should be included.
- `source_flags` lists placement-local Blender triangles facing against their polygon or smaller than 10⁻⁷ m². Inspect both halves of a twisted roof in plan and oblique views.
- `topology` uses parent-local transfer triangle indices. Check near-opposing neighbors (normal dot product below −0.99999), collinear triangles after export rounding and open edges. A positive sampled burial depth alone cannot establish a continuous foundation.
- `contacts` counts triangle pairs touching another building, including unchanged neighbors. Use the **same preview run** to compare `baseline_contacts` and `contacts`. The `--stage` command checks `audited_parents` on both sides, so a newly edited building's existing joints appear in both lists. Inspect `added_contacts`, `lost_contacts` and `changed_contacts`. Retriangulation alone can change counts at a retained joint.

The 16 December Stage11 baseline had eight source flags, eight near-opposing pairs, two collinear triangles (2317349 #246 and 2317424 #2339), six buried foundation loops and 25 contacting building pairs. These include three upward-facing roof transitions, the narrow chimney return at 2317303 and an awning attached to its host at 2317274–2317298. Review each new finding individually. Matching totals do not establish a match in geometry.

## Review in Unreal

Open `/Game/World/MarketStreets/L_MarketStreets` in UE 5.9, stop Play, deselect actors and resolve unsaved work. Use exclusive editor access. For agent work start Unreal MCP on the absolute project path as described in [AGENTS.md](../../AGENTS.md). The following snippets use editor Python with top-level await.

The source is the 4A.5 Crown map with SHA-256 `69f6214b7ae5e04cd2f5bd6ac57131720e1afcef6cc421d84db006c804b47985`. Its 408 original actors, 291 managed actors and 71 collision cylinders are specific to that release. A later street release needs an explicit migration with a new comparison baseline and refreshed bindings. Do not bypass a hash mismatch. The separate map lives under `/Game/World/MarketStreets/Context/L_MarketContext`. Keep the existing C1, C2, C3, Main and MarketStreets packages and their installation records unchanged. Do not run the C1 Unreal reimporter on a 4B transfer.

```python
from pathlib import Path
import runpy, unreal
root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
ue = runpy.run_path(str(root/'tools/phase4b/ue_context.py'))
stage = root/'Saved/phase4b/artist/Preview01'
path = stage/'current.json'
plan = ue['plan'](path)
print(plan.source, plan.changed)
```

Compare the hash and complete list of parents against the review. The list includes every parent different from the installed C1 greybox, including earlier accepted 4B edits. Keep all existing placement IDs. The importer handles both ordinary and provisional C1 building batches with flat finishes. New placements require a separate migration. Each selected actor retains the source VGIN ID as a tag. Provisional actors also carry the Provisional tag. The registry records the original batch, labels and any interpretation tags.

Capture the base once, then use a fresh preview label for each stage. These calls can be run individually. The base records 54 street, corner, skyline and MS views, 28 details, 40 approaches, 32 landmarks, 32 extensions, 40 district views, 26 southern approaches and 9 views on Sophia and Charles. During iteration, select only the relevant sets. Each capture uses an unsaved template copy. The preview imports temporary assets and discards that copy.

```python
await ue['views']['capture']('before')
await ue['views']['capture']('before', detail=True)
await ue['views']['capture']('before', detail='approaches')
await ue['views']['capture']('before', detail='landmarks')
await ue['views']['capture']('before', detail='extensions')
await ue['views']['capture']('before', detail='district')
await ue['views']['capture']('before', detail='south')
await ue['views']['capture']('before', detail='edges')
await ue['preview'](path,'Preview01')
await ue['preview'](path,'Preview01', detail=True)
await ue['preview'](path,'Preview01', detail='approaches')
await ue['preview'](path,'Preview01', detail='landmarks')
await ue['preview'](path,'Preview01', detail='extensions')
await ue['preview'](path,'Preview01', detail='district')
await ue['preview'](path,'Preview01', detail='south')
await ue['preview'](path,'Preview01', detail='edges')
```

Under `Saved/phase4b/ue`, pair `before` with `Preview01`, `detailBase` with `Preview01Detail`, `approachBase` with `Preview01Approaches`, `landmarkBase` with `Preview01Landmarks`, `extensionBase` with `Preview01Extensions`, `districtBase` with `Preview01District`, `southBase` with `Preview01South` and `edgeBase` with `Preview01Edges`. Each folder has a level report. Keep the eight camera files with the comparisons. Check both alleys, oblique jambs, thresholds, adjoining roofs and the stairs. For street grade use the [fixed surface reader](../phase4c/c2_routes.py) together with C1 terrain and roads. The original 2B `SM_RoadExtension` supplies the street continuations beyond the junctions. Sample both sides of triangle boundaries to distinguish an exact-edge miss from a gap.

For supplemental checks at 823 Caroline, the Amelia steps, the rear gallery on Sophia and the Lodge, use `detail='extra'` in the same calls. These seven views use `extra_cameras.json` with `extraBase`, `Preview01Extra` and `afterExtra` outside the 261 gallery pairs.

## Install the reviewed transfer

Use the reviewed transfer hash and complete approved parent list as independent inputs. Replace both placeholders with the reviewed values before running these editor commands.

```python
approved_sha = 'REPLACE_WITH_REVIEWED_TRANSFER_SHA256'
approved_ids = ['REPLACE_WITH_ALL_REVIEWED_PARENT_IDS']
result = ue['install'](path, approved_sha, approved_ids)
assert ue['L'].load_level(ue['SOURCE'])
assert ue['install'](path, approved_sha, approved_ids)['repeat']
await ue['views']['capture']('after')
await ue['views']['capture']('after', detail=True)
await ue['views']['capture']('after', detail='approaches')
await ue['views']['capture']('after', detail='landmarks')
await ue['views']['capture']('after', detail='extensions')
await ue['views']['capture']('after', detail='district')
await ue['views']['capture']('after', detail='south')
await ue['views']['capture']('after', detail='edges')
```

Only the Context copy switches each affected building actor to its own remaining geometry. All selected parents are removed from their original batches before any replacement is added. Each selected parent gets one mesh and actor, preserving the shared roof shell within that parent. `ue_registry.json` tracks editable LOD 0 face ranges by placement, package hashes and sky bindings. Keep it with the saved Context folder. The installer checks positions, triangle slots, complex double-sided collision, retained actors and local day and weather bindings. Compare the saved views and walk the approaches after reloading. The repeated install checks package stability. Content-addressed assets from earlier installs may remain for recovery. Investigate dependencies before any later cleanup.

On interruption, stop without saving further changes and close Unreal. Preserve the entire failed Context folder, `ue_registry.json` and any `ue_registry.pending` separately. For a first installation return to an absent Context folder and absent registry. For an update restore the matching Context folder and registry together from the same verified `Saved/phase4b/ue/backups/<id>/` directory. Compare the restored package hashes to that registry before reopening MarketStreets. Keep any subsequent manual edits separately for reconciliation. Never restore over the parent MarketStreets directory.
