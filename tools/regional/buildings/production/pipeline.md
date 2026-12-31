# Supervised neighborhood drafts

Run desktop Python from the project root with the [local regional inputs](../../rollout/R8i.md) and numeric dependencies used for [Lafayette](../combinations/README.md#running-the-trial-again). Use one writer per output folder.

For **R12C**, start with the [Arc instructions](Arc/README.md#continue-the-neighborhood). With the working inventory in place, set `$env:FRED_NEIGHBORHOOD = 'R12C'` and run `python -B tools/regional/buildings/production/run.py Core Ring Wolfe Arc`. Keep [recovery decisions](Core/recovery.md) with the original IDs and include the [required switches](#keep-withhold-or-restore) for changed sites.

The following [inventory](inventory.md) examples use the older R12A profile. Clear `FRED_NEIGHBORHOOD` before running them.

```powershell
$tools = 'tools/regional/buildings/production'
python -B "$tools/run.py" Sunken
python -B "$tools/run.py" Sunken Franklin
python -B "$tools/run.py" Franklin Sunken
```

Supply **every active batch** on each call. The third command verifies the same transfer. The default inputs are in `Saved/regional-rollout/R12A/inventory/<name>/`. Outputs go to `Saved/regional-rollout/R12A/live`. For an independent comparison choose `--inventory <folder>` and a separate `--out Saved/regional-rollout/R12A/<folder>`. The exporter leaves the editor, Blender sources, authored installations, R8i, M8, M9 and M10 untouched.

## Read once

Keep `batch.json` locked. To add a house, lock a new batch containing its ID and include that name. Each optional `readings.json` is a single object keyed by the stable VGIN ID in that batch. Enter both groups of controls in the **same** observation. The following example uses invented values for illustration.

```json
{
  "VGIN:1234567": {
    "source": "Example field notes",
    "terms": "Reference only",
    "date": "2026-03-26",
    "look": "S",
    "confidence": "medium",
    "note": "Front hip dormer with dark cheeks. Entrance obscured.",
    "cues": {"roof": "hip", "floors": 2, "entry": "unknown"},
    "features": {"dormers": "single", "dormer_color": "dark"}
  }
}
```

Use the capture date, viewing direction (`N`, `E`, `S`, `W`), identity confidence and permitted reuse for the actual reference. Keep photos out of the transfer. Medium and high confidence require source, terms and date. Low and unknown confidence preserve the note but suppress **all** visual controls. Omitted observations, empty objects, absent fields and individual `null` or `"unknown"` values defer to estimates. Omit unsupported details and record them in the note. Unknown keys, invalid categories and duplicate JSON keys fail validation.

* `cues` uses the [Light vocabulary](../automatic/trial.py) for floors, roof, roof_color, walls, bays, porch, entry and shutters. [Finishes](../automatic/generator.py) are categorical.
* `features` accepts the [original features](../rehearsal/describe.py) and the following [combination controls](fit.py).

| Feature | Values |
| --- | --- |
| court_front | left, right |
| court_middle | dark_group, arched_rail |
| court_lower | pair |
| front_wing | porch_return_right, cross_gable_right, upper_right |
| dormer_color | Light roof colors |
| front_room | enclosed, glazed |
| upper_gallery | enclosed, open |
| open_end, upper_entry, gallery_side | left, right |
| porch_pitch | steep |
| porch_roof | dark, metal |

On a three-storey masonry townhouse facing a courtyard, `court_front` names the exposed wall in the survey frame. At 1005 Winchester this is the right wall even though the door appears on the left when standing in the court. Check the [entrance wing](../combinations/court_front.py) and its approach before adding the two optional window groupings. A garage on the other side of the building is a separate observation.

If a low, linked front part wraps around the house, an observed full porch can trigger the [porch return fit](../combinations/returns.py). It needs one exclusive, unaddressed part with short returns. Leave a long enclosed side wing intact. At 703 Amelia the open part still needs separating from the rest of the wing.

A recorded feature can still be unsupported. A partial upper gallery, for instance, is retained as evidence but declined by the current fitter. Inspect `report.json` by ID for the original reading, filtered inputs, additional hints, actual decisions, fallbacks and final outcome. The source survey in `sites.json` retains measurements and estimates separately. Compare proposed houses to permitted reference notes, check nearby retained parts, and review entrances against actual grade before any later adoption. Unknown observations yield diagnostic drafts only.

## Keep, withhold or restore

Optional `decisions.json` uses the same stable keys. Every entry requires an action and a nonempty reason.

```json
{
  "VGIN:1234567": {"action": "hold", "reason": "Street view suggests loading bays"}
}
```

* Use `hold` to keep the earlier model during review. Use `revert` to withdraw an earlier draft and put its original near faces and any claimed parts back in the cumulative transfer. Both preserve the proposed description and cached draft. `draft` requests a supervised replacement subject to all automatic checks.
* Once recorded, keep each reading and decision present. To release a hold or revert, set `action` to `draft`, give the reason and repeat the run with `--replace VGIN:1234567`. Use the same explicit switch for a changed mesh or automatic loss of an earlier export. Repeat the switch for each affected ID. If approaches conflict the exporter holds both proposals. Withhold one deliberately to resolve the conflict.
* To withdraw a whole batch, omit its name and pass `--drop Franklin`. To retire the last batch use `run.py --drop Sunken` with no active names. Empty manifests and plans mean every owner should return to its earlier representation. Reapply the transfer through the separate staging workflow to change a staged project.

## Check the transfer

`receipt.json` records source hashes (including omitted optional files), output hashes, rules, each site's disposition and changes since the previous successful composition. Verify the effective set in `geometry/audit.json`. The generated `descriptions.json`, binary buffers, `geometry/manifest.json`, `geometry/entries.json`, `geometry/contacts.json` and `residual/plans.json` are derived files. Do not edit them in place. A mismatch stops the exporter. Preserve any manual work and compare in a fresh output folder before reconciling it. Keep locked batches, authored readings and decisions separately from disposable caches.

The exporter bulk-surveys new sites, caches serialized drafts and meshes per site and checks cross-batch contacts again after changes. A cue edit reuses the survey. An operator change reuses the draft. Changes to the rules or pinned inputs can invalidate the cache. The regional cut for any changed owner set starts from the original arrays and verifies the previous R3a removals, retained faces, UVs and material slots. Equal files keep their timestamps. The output receipt is written last. If a write is interrupted, a subsequent mismatch requires inspection before reuse.

Run `python -B -m unittest discover -s tools/regional/buildings/production -p test_run.py`. Set `$env:R12A_LOCAL='1'` for the source-backed Lafayette replay and the three-batch incremental test. The test reconstructs the earlier Sunken, Franklin and Shaw selections from [their ordered IDs](trial.json) in a temporary folder. The old R12A work directory can be retired.
