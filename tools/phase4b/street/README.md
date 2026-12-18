# Offline WilliamPilot street fit

## Build a checked preview

Use [handoff.py](handoff.py) to fit, stage and preflight one reviewed assignment in background Blender. Keep manifests and source evidence in Saved. Run from the repository root.

Create `manifest.json` first from the fields below. On the original workstation, `Saved/phase4b/efficiency/batch02/Batch02H.json` is a completed example. Use a fresh label and verify the input paths and hashes for each new assignment. The capture example later in this guide points to the completed run. Substitute your own run label and camera group.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P tools/phase4b/street/handoff.py -- Saved/phase4b/efficiency/batch02/manifest.json
```

The version 1 manifest uses these fields. Paths are relative to the repository. Supply each SHA-256 from the input review.

| Field | Value |
| --- | --- |
| `schema`, `label` | `1` and a fresh alphanumeric run label |
| `inputs.scene` | `{path,files}` for the approved baseline folder. The `files` map pins `WilliamPilot.blend`, `source.json`, `registry/C1.json`, `registry/placements.json` and `registry/divisions.json`. |
| `inputs.baseline_transfer` | `{path,sha256}` for the published C1 `current.json` matching the approved baseline and Context registry |
| `inputs.grade` | `{path,sha256}` for the reviewed seven-layer Context grade snapshot |
| `inputs.context_registry` | `{path,sha256}` for the installed `tools/phase4b/ue_registry.json` |
| `inputs.description` | `{path,sha256}` for the reviewed placement assignment in the fitter format below |
| `changed_placements` | Exact list of fit placements, excluding assignments marked `hold` |
| `captures` | Optional list of `{name,cameras:{path,sha256}}` for matched Unreal review cameras under Saved |
| `held_foundation` | Optional exact list of `[parent,[x,y,z]]` missing grade probes independently reviewed against the baseline. Omit for a clean preflight. |
| `inputs.working_copy` | Optional pinned `{path,files}` for a manually authored full scene. The assignment and all candidate checks still apply. |

The run writes under `Saved/phase4b/efficiency/batch02/runs/<label>`. Pass `--workspace <name>` for a later batch. Inspect `preflight.json` for grade, contacts, source flags and topology comparisons. A run with a pinned, unchanged missing grade probe gets a `foundation-hold` receipt. Stop on errors and preserve the failed run for diagnosis. Revisions use fresh labels.

`handoff.json` identifies the staged transfer and its hash, the altered parents relative to the installed scene, the complete Context parent roster and the pinned review cameras. Capture each camera group from the clean installed Context level using [Unreal MCP](../../../AGENTS.md) editor Python. Supply the reviewed SHA-256 of the handoff receipt.

```python
from pathlib import Path
import runpy, unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
capture = runpy.run_path(str(root/'tools/phase4b/street/ue_capture.py'))
receipt = root/'Saved/phase4b/efficiency/batch02/runs/Batch02H/handoff.json'
await capture['run'](receipt, approved_receipt_sha256, 'main')
```

Each group writes under `captures/<name>` beside the receipt. The capture checks the installed Context registry and geometry plan, renders paired views from unsaved copies and restores the installed Context. Use `probe_only=True` to rerun only the traces and write under `probes/<name>`. `sightlines.json` records the nearest hit on each center ray. `openings.json` samples recess centers, jambs, heads and center door ground in front of fitted walls. Dormers require separate view checks. Check the hit actor and location before using a trace as evidence. Retain both ends of the sidewalk approach, the fitted jamb elevations and any uncertainty for each decision. Follow the [Context workflow](../README.md) for integrated review and acceptance.

## Run the fitter directly

Run [fit.py](fit.py) from the repository root with the private 16 December 2026 evidence files. Use one new alphanumeric label per run. The labels below repeat the finalReplay and finalWilliam transfers on clean copies. All lasting output goes to Saved/phase4b/efficiency/auto/<label>. Only the normal C1 exporter uses a temporary directory under its own Saved sandbox. No editor, network, model calls, reseeding, stage installation or publication.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$batch = @('-b','--factory-startup','--disable-autoexec','-t','4','--python-exit-code','1','-P','tools/phase4b/street/fit.py','--')
& $blender @batch Saved/phase4b/efficiency/auto/replay.json ReplayCheck01 --baseline artist --expect cb1c782ff07f29ef392ce78d91e81fa0dfcd08b4d6f913a10fb9d0ba8243a650 --assignment 958D214E4E9261C769BA3775403C3FFA8CC07177BB466F97AE96AD7B8276DF97
& $blender @batch Saved/phase4b/efficiency/evidence/fronts.json WilliamCheck01 --expect 32139659641D25E8BD0C9650FB7B2F569BD8912FBD471EBA3A10CD72D6F3E236 --assignment 7B7DF7D36970E8F26053015E13D2926501210B50543982082ED65CD58DD29BF0
```

Append `--reuse` with the same label for a read-only cache check against scene, registries, assignment, reviewed seven-layer grade, scripts, Blender version and output files. A changed file needs review and a fresh label. Pin the reviewed input hashes independently. Never update a hash solely to proceed. Preserve hand changes on separate copies. The batch admits only assigned single-user seed bodies with the original building slot. Check that the input scene contains no manual shape edits on these targets before authorizing it, particularly a canopy footprint whose prism will be replaced.

## Description

A JSON object contains a `buildings` list. Every item identifies one existing placement with `id`, such as `VGIN:2317299/C0002`. Supply a `hold` reason for unresolved placements. Keep evidence links, dates and estimates with the batch. See [geographic terms](../../../data/README.md). Replay uses estimates from the Charles and Northwest handoffs. William uses the private evidence register in Saved. No source pictures enter Blender.

- Each `walls` entry has `front`, `finish` and `openings`. William, Charles, Anne, George and Corner denote fixed **outward** axes +v, +u, −u, −v and normalize(v−u). For two parallel setbacks, specify `at` as [u,v] on the intended run. The cutter resolves current faces and rejects ambiguous or nonrectangular runs.
- Each opening has `kind`, `x` and `width`. Use an x fraction from viewer left or a list for a repeated row. All sizes are metres. The defaults table supplies estimated sill above local grade, height, recess and paint. Override with `sill`, `height`, `depth`, `paint` and `trim` or absolute NAVD 88 `z` and `top`. Door sills use sampled centre grade plus 33 mm. Use `align_high_jamb: true` to place a sill 25 mm above the highest of the three door samples. Check whether the low end needs a supported landing or step. Negative band depth projects and optional `drop` lowers the outer edge.
- A wall-level `mansard` needs absolute eave `base`, `setback`, `finish` and dormer openings. It slopes only the front strip to the existing flat roof and fits vertical recessed glazing into peaked returns. Confirm eaves, cheeks, side planes and rear profile against evidence. Optional `split` paints a separate shop. A building-level `plinth` assigns a lower finish by polygon centre on fitted walls. Uncut jogs retain one full-height wall color to avoid diagonal paint seams.
- A separately approved `canopy` consumes its own prism ID. In the replay example, the ordered [u,v] anchors snap to the host roof perimeter. The measured leading edge, trims and four section heights are explicit estimates. Review host contacts and clearance. Never add a second band over the same footprint.
- For a simple flat prismatic cap, set building-level `gable` with `front` and `at` at the eave, `rise` in metres and roof `finish`. The existing maximum roof elevation becomes the ridge. Review end walls in preflight and at an oblique angle. If an opening lies high in the gable end, check for folded wall triangles and use a manually fitted roof when a photograph calls for that arrangement. Use building-level `shell_finish` to color other vertical seed faces with the same wall finish where the evidence supports a continuous return.

## Interpret a run

Inspect report.json before viewing work/WilliamPilot.blend. The export digest compares geometry across runs. Scene bytes can differ. Check changed placement and parent identity, all baseline materials, repeated transfer, source flags, topology, neighbor contacts and thresholds. A successful script exit means a disposable comparison can be viewed. An identical pre-existing missing grade ray remains an explicit **hold** under audit.errors and audit.hold. For 415 William the C1 tile ends before that foundation corner. Adjacent C2 grade is diagnostic only. Other preflight errors abort. Preserve the normal [staging and review gates](../README.md).

This is a fitter for a reviewed description. It does not identify façades or infer colors, ridge breaks, assignments or opening sequences from photographs. Manual evidence encoding, exceptional profiles and independent review count toward preparation costs. Cache invalidation covers the full batch.

## Optional detail pass

After running the two frozen checks above, run the independent revision with the same PowerShell variables.

```powershell
& $blender @batch Saved/phase4b/efficiency/auto/revised.json DetailCheck01 --expect 32139659641D25E8BD0C9650FB7B2F569BD8912FBD471EBA3A10CD72D6F3E236 --assignment D631E15907E65D7D16A4792B73AF8A238ECCE543BBCFC263DE869DA774D9824E
```

- Set `"grid":[4,2,"Iron"]` on a shop, sash, dormer or dark entry to divide its recessed back into four columns and two rows. Flat coplanar patches replace the old back surface. Estimated 40 mm bars remain between panes. Building-level `shop_frame` controls the rim on display and dark entry faces.
- Set `"dress":{"shutter":"Pine","width":0.36,"sill":"White","cap":"White"}` on an ordinary window row with absolute z and top. Omit any unsupported parts. Shutters are flat color panels. Sills and caps project 75 mm. The ordinary fit and spacing checks apply.
- The trial revision leaves shutter slats, lettering and the small transom at the 415 entrance deferred. The 2014 sale image shows only the left edge of 415. Repeating green shutters across that front is an estimate. Pane counts, trim profiles and current colors are uncertain. See the private notes and credits alongside the evidence.
- All these fields are optional. A code change invalidates the old cache. Rebuild with a new label and the original reviewed hashes to verify the same transfer digests. Do not overwrite frozen scenes, descriptions or comparison renders.
