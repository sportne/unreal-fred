# R12C · Lee Avenue and the second expansion

The [selection](batch.json) adds 50 new addresses across 19 streets. **40 new houses and five recovered houses** bring the total to 134. All 89 earlier meshes are unchanged. The [city baseline](../../../baseline/README.md) includes these homes. Launch it with `python -B tools/regional/playtest.py play --city` and use **F10** in `L_RegionalStream`. The [Lee Avenue planting and lamps](../../../streetscene/street.md) appear in a separate visual trial. Market Square remains the startup map.

| Group | Candidates | In-game comparisons | Kept | Close | Partial |
| --- | ---: | ---: | ---: | ---: | ---: |
| New | 50 | 41 | 40 | 23 | 17 |
| [Earlier attempts](../Core/recovery.md) | 10 | 5 | 5 | 3 | 2 |
| This pass | 60 | 46 | 45 | 26 | 19 |

Close and partial refer to the kept houses. Each comparison used two unlabelled images from the same camera and written aerial observations. Three independent reviewers preferred the drafts in all 46 first comparisons. They rated 22 close, 23 partial and one poor. A fresh reviewer rechecked the seven revised houses. A final reviewer preferred the updated house at 1204 Washington and rated its resemblance partial. The [ledger](outcomes.json) preserves the first totals, recheck totals and final assessment of each address. These are estimates of street resemblance. Oblique views rarely establish the full ground floor. Of the 45 additions, 38 use an estimated entrance.

**Progress across batches.** Of 200 new addresses, 133 now have a replacement. Count 324 Wolfe separately. Ten new exceptions and five recoveries increased the open list from 62 to 67. The 80% acceptance rate for this group is higher than 32 of 50 in [the previous group](../Ring/README.md). It does not establish that most buildings in the region can be completed automatically.

## What changed

- **Ownership.** At 1400 Prince Edward the house and a low porch strip carry the same address. The [fitter](../fit.py) can combine them with a full porch where the evidence and geometry agree. It also recovered 1108 and 1110 Winchester and 1405 Prince Edward. At 1306 Winchester the adjacent structure remains separate.
- **Wall and stair fit.** [Small edge adjustments](../../automatic/generate_plan.py) cleared the neighboring walls at 704 Cornell and 204 Fauquier. The [approach rules](../../rehearsal/contacts.py) recovered 601 Charlotte, 317 Princess Anne and 1105 Douglas. The proposed route at 1504 Caroline still ran through a retained building and was withdrawn.
- **After visual review.** At 710 Kenmore an [open upper gallery](../../combinations/porches.py) now spans three wide bays. The upper door is estimated directly over the lower entrance. The 707 Lee frontage lost a narrow room with no high roof evidence. At 728 Lee a [different inferred door bay](../../automatic/generate_entry.py) kept the full porch and railings. The independent reviewer flagged the missing two-story angled bay and intersecting roof ridges. A second assessment favored keeping the partial improvement over blank brick in the local playtest. A front projection would encroach on this porch and misplace the side bay. Steps moved toward the visible walks at 711 and 717 Lee and toward the short porch at 615 Charlotte. At 1204 Washington a one-story strip hid the upper wall in plan. [Four new sashes](../upper_windows.py) now follow the lower bays and clear the roof. The window positions are inferred. The projecting room, cross gables and porch return remain simplified.
- **Limits.** The draft at 804 Marye hid the steep main roof behind the front eaves. Increasing its pitch worsened the fit to the scan and losing a floor misrepresented the house. Keep it in the queue. At 401 Sophia two views show grass where the footprint sits. The prior asset stays pending a source check. The [two use checks](use.json) at 601 Sophia and 1313 Princess Anne did not resolve occupancy and do not count as retries.

## What the evidence bought

With the earlier generator, both the unguided and aerial-guided runs produced 41 drafts. Five addresses changed in each direction. Guidance opened 402 Pitt, 608 Hawke and the three neighboring fronts at 711, 713 and 715 Lee. Four of the guided failures passed with the new shared rules. Three more candidates were withheld on evidence before the access and street checks. Of the 39 kept new houses with comparable initial parameters, 23 changed porch type, 22 changed bay count and ten each changed floor count, roof type or entry side.

The [city viewer at 713 Lee](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.29814479&x=-77.46436085) supplied visual reference only. The [observations](readings.json) include 49 March 2026 views and one January 2026 view with 41 high, eight medium and one low identity confidence ratings. Keep written observations, dates, inference notes and source terms. No viewer photos or tiles enter the game.

## Verification and cost

The 134 house meshes contain 319,766 triangles. The transfer includes 17 surrounding building meshes and 121 sidewalk approaches. The other 13 approaches start in the yard. The [height checks](../clearance.py) found no terrain intersections among 134 doors and 1,330 ground-floor windows. The lowest clearances above terrain were 3.7 cm and 21.7 cm respectively. A deck or stair can sit closer to a door. Of 219 distinct tests of the building tools, 209 passed. Ten require the old Lafayette and Wolfe experiment files and were skipped.

The packaged build passed 146 exterior round trips at each of 1.5 and 4.5 m/s. Each set checked 134 entrances, ten extensions to the road and two offset approaches at curbs. The character turned around at the closed doors. The separate vegetation and lamp preview was excluded. All 77 comparison views used matching camera settings, including the six Market Square controls.

Through 21:06 UTC, the residential work and Lee Avenue trial used 2,921,318 uncached Codex tokens (2,575,391 input, 345,927 output). The three initial survey workers used 255,140. Dedicated street and foliage workers accounted for 880,847. These activities overlapped, and coordination covered both. No Claude time was charged to this pass.

The weekly account meter moved from 40% to 46% used. Charging the whole interval to the 45 additions gives about 0.13 weekly points and 64,918 uncached tokens per addition. This includes unsuccessful attempts and the street trial. Other account activity and whole-point rounding affect the estimate.

## Continue the neighborhood

Use desktop Python and the [existing local inputs](../../../rollout/R10.md). A fresh export combines Core, Ring, the Wolfe study and Arc. [Ring's overrides](../Ring/retries.json) apply first, followed by [the ten new decisions](retries.json). The [new address decisions](decisions.json) include the ten exceptions in this batch. Automatic holds are recorded explicitly. A fresh export had ten differences in how holds were labelled, with identical reasons, owners, entry data, approaches, residual plans and all 151 mesh files. These labels and the expansion history account for different transfer hashes.

To reconstruct the input folder from the repository root, run the following once. If the folder exists, use [the incremental workflow](../pipeline.md#keep-withhold-or-restore).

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
latest = json.loads((src/'Arc/retries.json').read_bytes())
for name in ('Core', 'Ring', 'Wolfe', 'Arc'):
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
            if name in latest and file != 'batch':
                edits = latest[name][file]
                if not edits.keys() <= data.keys():
                    raise ValueError('Unknown retry address')
                data.update(edits)
        (target/(file+'.json')).write_bytes(
            (json.dumps(data, indent=2, ensure_ascii=False)+'\n').encode('utf-8'))
'@ | python -B
if ($LASTEXITCODE -ne 0) { throw 'Check the inventory before exporting' }
python -B "$tools/run.py" Core Ring Wolfe Arc
```

For the next [selection](../inventory.md), exclude all four active groups with `--after Core --after Ring --after Wolfe --after Arc`. Include the next group in the export. For a comparison to the installed city, use `python -B "$tools/views.py" before` before cooking the trial. Then use `python -B "$tools/views.py" after` with the same sites. The `prior --prior-batch Arc` option is for a previous trial with its own build receipt. A fresh staging project needs `seed` and `menu` once. Use [the stage and movement checks](../Ring/README.md#continue-the-neighborhood) for the current selection. Cooking replaces the one local playtest.
