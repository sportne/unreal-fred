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

Of the 47 drafts compared, reviewers preferred all 47 visually but flagged 11. Five were withdrawn. Connect the shared canopy and terrace across 506 and 508 Sophia. Check the porch and wall at 604 Lewis, 505 Wolfe and 703 Amelia. Two partial improvements still have significant gaps. At 611 Kenmore the garage and crossing gables are missing. At 601 Fauquier the porch needs diagonal steps and a second peak.

All 89 doors and 874 ground-floor windows cleared modeled grade. The package passed 194 exterior round trips including road approaches and two 8 cm offsets at 605 Kenmore. Winchester starts were inside the court. Market Square comparison poses matched. This was a local check of openings and access.

## Sources

[Fredericksburg Parcel Viewer · 510 Lewis](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30393751&x=-77.46487537) provided oblique EagleView references. The [50 notes](readings.json) record dates, viewing direction, confidence and estimated features. Forty-six views date from January through March 2026. Four Caroline views date from 26 February 2025. Identity confidence was high at 44 pins, medium at five and low at one. The low reading did not supply geometry. Only written observations enter the project. Viewer photographs, tiles and derivative textures are excluded.

## Continue the neighborhood

Continue with [Arc](../Arc/README.md#continue-the-neighborhood). Its review selected 1405 Prince Edward, bringing Ring to 33 of 50. See the [recovery queue](../Core/recovery.md) for the remaining 17. The instructions below reproduce the **89-house Ring baseline**. Cooking this version replaces the current playtest.

Use the [existing regional sources](../../../rollout/R8i.md), [project requirements](../README.md#recheck-locally) and desktop Python from the repository root. The [locked list](batch.json) extends Core with 50 more addresses. The [new decisions](decisions.json) keep the earlier models at 18 of those 50 addresses. The [retry file](retries.json) contains the eleven Core decisions, four revised readings and the separate Wolfe study. Keep Core's historical results unchanged.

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
