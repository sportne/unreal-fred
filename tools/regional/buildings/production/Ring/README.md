# R12C · First 50 additional addresses

**Ring reached 89 reviewed house replacements in the local Windows playtest.** It preserved all 47 R12B meshes, added 32 unfamiliar addresses, recovered nine of the earlier 53 exceptions and applied the older study at 324 Wolfe. The [site ledger](outcomes.json) covers those 62 attempts. See [Arc](../Arc/README.md#continue-the-neighborhood) for the next 50 addresses, current playtest and cumulative export.

| Group | Considered | Compared in game | Installed | Close to notes | Partial |
| --- | ---: | ---: | ---: | ---: | ---: |
| New addresses | 50 | 36 | 32 | 16 | 16 |
| [R12B retries](../Core/recovery.md) | 11 | 10 | 9 | 5 | 4 |
| Earlier Wolfe study | 1 | 1 | 1 | 1 | 0 |
| Additional replacements | 62 | 47 | 42 | 22 | 20 |

The last two columns cover installed houses only. Across the first 150 new addresses, 88 have upgrades and 62 retain the regional model. The separate study at 324 Wolfe is outside that count. R8i and the Market Square startup map are unchanged.

## What moved the count

- **Winchester.** A collapsed triangle had blocked three connected houses at survey. The [survey](../../automatic/survey.py) preserves the obstruction as a narrow exclusion. The [court fronts](../../combinations/court_front.py) at 1005, 1009 and 1013 face the courtyard. Their approaches begin in the court. Only the middle house gets the arched balcony.
- **Lewis.** The open porches at 510 and 512 wrap around a room. The [return fit](../../combinations/returns.py) replaces each low linked outline and the main house together. At 703 Amelia, the porch and deeper enclosed wing remain inseparable. Keep its earlier model.
- **Shared edges and paths.** Small corrections to [squared plans](../../automatic/generate_plan.py) recovered 211 Fauquier and 510 and 512 Amelia. At 1099 Winchester the walls fit but the walk still misses a continuous sidewalk. At 616 Prince Edward shorter [path panels](../../rehearsal/contacts.py) keep the path above a ridge. The nine recoveries all came from the 41 sites that missed street review in R12B.
- **Wolfe.** The [earlier study](../../wolfe/README.md) at 324 addresses the door and lower windows that were buried beside 322. The mesh at 322 is unchanged.

## Street review

The 50 new addresses came from 16 streets in the playable area, selected before the imagery review. Both the unguided and guided runs exported 36 houses. Four addresses entered and four left. Comparing the 32 kept proposals with their first estimates, 21 porch treatments, seven roof choices and three floor counts changed. Thirty-one of the 32 had explicit floor counts. The count at 612 Lewis is estimated. Only five had a specific visible doorway position. The fallback placed an entrance in the others. The reference at 524 Charlotte shows the door farther left, and the steps at 1106 Douglas belong on the right.

Three independent GPT-6.3 Astra reviewers saw randomized R12B and draft street views with written aerial observations. They preferred all 47 drafts yet flagged 11. Five drafts were withdrawn. **604 Lewis, 505 Wolfe and 703 Amelia** need a better fit between porch and wall. **506 and 508 Sophia** need a shared canopy and recessed rooftop terrace with the rest of that row. A fresh reviewer judged the seven revisions against R12B in new random order. All seven revisions won their comparisons. The open porch at 605 Kenmore and the three dormers across 505 and 507 Caroline raised those three houses to close matches. Two preferred revisions still carry significant flags. At **611 Kenmore**, a two-storey house with a usable entrance replaces a buried door but omits the garage and overlapping gables. At **601 Fauquier**, the corner porch needs diagonal steps and a second roof peak. Both remain partial fits.

**Continue under supervision.** We kept 64% of the next 50 addresses, compared with 47% of the first 100. The unresolved count went from 53 to 62 as 18 new cases entered and nine old ones cleared. The 18 include 13 residential fits for R12C, four mixed or shared fronts for R13 and one distinctive building for R17. The proportion of kept new houses judged close fell from 28/47 to 16/32. The mix of streets changed and these samples do not establish a trend. Reuse the successful courtyard and porch fits when the evidence supports them. Review whole attached rows together before replacing individual units. Use the images to assess the whole street. The ratings estimate likeness to the notes. They cannot establish recognition by residents or verify hidden elevations.

## In-game checks

The [grade check](../clearance.py) found no buried opening among 89 doors and 874 ground-floor windows. The lowest door cleared terrain by 6.2 cm and the lowest window by 24 cm. A fresh load verified 1,602 tree trunks and 1,869 neighboring roofs. The installed houses use 212,007 triangles across 12 affected regional meshes. All 5,339 spatial actors stayed in their original cells.

The packaged character passed all 194 exterior round trips. At each of 1.5 and 4.5 m/s, 80 started on sidewalks and nine in yards or courts. Six additional approaches began at the road. Two more at 605 Kenmore, offset 8 cm to each side, crossed a 4.1 cm curb bevel. The three Winchester approaches start inside the courtyard. Walks end at the closed door. The six Market Square comparisons used identical poses. The largest mean absolute RGB difference per view was 0.0262 out of 255. No GTX performance claim or change to the startup map is part of this batch.

Five test suites passed 186 checks. Eleven checks for other profiles or optional earlier exports were skipped. The clean export check below covers the installed geometry.

## Sources and cost

[Fredericksburg Parcel Viewer · 510 Lewis](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30393751&x=-77.46487537) provided oblique EagleView references. The [50 notes](readings.json) record dates, viewing direction, confidence and estimated features. Forty-six views date from January through March 2026. Four Caroline views date from 26 February 2025. Identity confidence was high at 44 pins, medium at five and low at one. The low reading did not supply geometry. Only written observations enter the project. Viewer photographs, tiles and derivative textures are excluded.

Four workers surveyed the 50 pins in 11 minutes of elapsed time. This used 276,185 noncached Codex tokens (13% of the total). Coordination accounted for 41%. Consolidate reporting and reuse existing fits before reducing the imagery pass.

Through 19:10 UTC on 28 December 2026, research, shared fixes, review, discarded work, testing and coordination used **2,094,858 Codex tokens excluding cache reads**, about 49,878 per addition over 90 minutes. R12B averaged 35,329. The rounded weekly meter moved from 34% to 40% used across the account. That is about 0.14 percentage points per addition, above the 0.10 goal. R12B measured 0.17 points. Background activity and shared development work limit the comparison.

Two Opus attempts used another 137,946 noncached tokens. The generic alias selected 5.5 (90,392). We discarded its scores. The explicit 5.6 review reached the five-hour limit (47,554). A fresh GPT-6.3 Astra reviewer covered those addresses. Only Astra scores enter the ledger.

## Continue the neighborhood

Continue with [Arc](../Arc/README.md#continue-the-neighborhood). Its review selected 1405 Prince Edward, bringing Ring to 33 of 50. See the [recovery queue](../Core/recovery.md) for the remaining 17. The instructions below reproduce the **89-house Ring baseline**. Cooking this version replaces the current playtest.

Use the [existing regional sources](../../../rollout/R10.md), [project requirements](../README.md#recheck-locally) and desktop Python from the repository root. The [locked list](batch.json) extends Core with 50 more addresses. The [new decisions](decisions.json) keep the earlier models at 18 of those 50 addresses. The [retry file](retries.json) contains the eleven Core decisions, four revised readings and the separate Wolfe study. Keep Core's historical results unchanged.

For a **fresh** selection, set the profile in PowerShell and apply these small text overlays once. If the working selection exists, continue with the [incremental procedure](../pipeline.md#keep-withhold-or-restore).

```powershell
$env:FRED_NEIGHBORHOOD = 'R12C'
$tools = 'tools/regional/buildings/production'
@'
from pathlib import Path
import json
src = Path('tools/regional/buildings/production')
work = Path('Saved/regional-rollout/R12C/inventory')
if work.exists():
    raise SystemExit('Selection exists. Keep working changes and use the incremental export.')
retry = json.loads((src/'Ring/retries.json').read_bytes())
for name in ('Core', 'Ring', 'Wolfe'):
    target = work/name
    target.mkdir(parents=True, exist_ok=False)
    for file in ('batch', 'readings', 'decisions'):
        if name == 'Wolfe':
            data = retry['Wolfe'].get(file)
            if data is None:
                continue
        else:
            data = json.loads((src/name/(file+'.json')).read_bytes())
            if name == 'Core' and file != 'batch':
                edits = retry['Core'][file]
                if not edits.keys() <= data.keys():
                    raise ValueError('Unknown earlier address')
                data.update(edits)
        (target/(file+'.json')).write_bytes(
            (json.dumps(data, indent=2, ensure_ascii=False)+'\n').encode('utf-8'))
'@ | python -B
```

Then run `python -B "$tools/run.py" Core Ring Wolfe` and `python -B "$tools/clearance.py" Saved/regional-rollout/R12C/live`. The clean export reproduced all 89 house meshes and 12 shared regional meshes byte for byte, with identical ownership plans. The ledger includes separate transfer hashes because the saved list makes ten automatic failures explicit holds.

For another build, keep the profile set. Run `python -B "$tools/stage.py" <step>` with each of `seed`, `menu`, `sync`, `verify`, `probe`, `cook` and `audit` in order. The first two prepare a fresh staging project. Rerun `python -B tools/regional/buildings/rehearsal/walk.py` and repeat with `--full`. For future selections [check owners and addresses across all active batches](../inventory.md).
