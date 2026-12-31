# R12 regional selection

For [R12C](Arc/README.md#continue-the-neighborhood), keep **Core, Ring, Wolfe and Arc** active. Core selected 100 addresses, Ring and Arc added 50 each, and 324 Wolfe came from a separate study. The 201 unique inputs include withdrawn and held addresses. [Retries](Core/recovery.md) stay in the original batch.

For another selection, set `$env:FRED_NEIGHBORHOOD = 'R12C'`, choose a new name and use `--fresh --zone playable --limit 50 --after Core --after Ring --after Wolfe --after Arc`. Include each subsequent active name too. Ring originally used `--after Core`, and Arc used `--after Core --after Ring --after Wolfe`.

For the [first neighborhood](Core/README.md) set `$env:FRED_NEIGHBORHOOD = 'R12B'` and select `--name Core --fresh --zone playable --limit 100`. The ordered IDs in [trial.json](trial.json) exclude the 24 earlier trial sites and related addresses even after removing the temporary R12A folders. Existing local locks are checked against the original hashes. The default profile is R12A.

## R12A engineering sample

Run [inventory.py](inventory.py) from the project root with desktop Python 3.12 and the existing [M9](../combinations/README.md#running-the-trial-again) and [R11](../r11/README.md) local sources. These commands reproduce three small engineering samples without consulting imagery or fitting a model. Sunken and Franklin exercise different families in the same regional mesh. Shaw samples the outer ring.

```powershell
$i = "tools/regional/buildings/production/inventory.py"
python -B $i
python -B $i --name Sunken --fresh --regional-batch SM_Regional02_0118 --street "Sunken Road" --limit 8
python -B $i --name Franklin --fresh --regional-batch SM_Regional02_0118 --street "Franklin Street" --limit 8 --after Sunken
python -B $i --name Shaw --fresh --regional-batch SM_Regional02_0221 --street "Shaw Court" --limit 8 --after Sunken --after Franklin
python -B tools/regional/buildings/production/test_inventory.py
```

With no name, the command writes `records.json` and `summary.json` under `Saved/regional-rollout/R12A/inventory`. The records follow footprint centroid distance from the projected [Market Square boundary](../../../../data/market-square.geojson) centroid, breaking millimetre ties by stable ID. A name locks `<name>/batch.json`. Repeating the draw checks identical bytes. Use a new name for a different selection. Readings and decisions remain separate.

- Combine `--zone playable` or `--zone scenery200` with `--within` metres, `--bounds west south east north` in local metres, street, regional mesh and limit. The default takes ordinary proxies. Use `--all-principals` for other eligible addressed shells. `--fresh` excludes M9's earlier studies, screens and trials plus M9/M10 families and matching addresses. It does not establish visual independence from nearby sites.
- Repeat `--id VGIN:…` or `--address "1407 Sunken Rd"` for exact targets. Check addresses across the entire regional inventory, including owners outside both target zones. Unavailable or ambiguous requests fail. Empty street and mesh filters, nonfinite distances and inverted bounds fail too.
- Repeat `--after` for all active batches. Geographic selection skips already claimed families and shared street numbers including unit hints, nearest first. Each batch contains only its new sites. Supply **all active names** to the pipeline. It checks the cumulative set against the geographic sources, owners, address aliases and pins.

## What the counts mean

[Frozen counts](inventory_summary.json) use primary R3a ownership. Of 8,145 records, 20 absorbed parts and two retirements remain for traceability. One playable record overlaps the outer ring. Another 37 assigned to remaining scenery touch the ring and stay out. Separate 2,351 parts and 1,690 possible accessories (minor, unaddressed, no place hint) from the 4,104 principals.

| Screening step | Playable | Outer 200 m | Total |
| --- | ---: | ---: | ---: |
| Fallback principals | 3,383 | 493 | 3,876 |
| M9 ordinary proxy among these | 2,083 | 266 | 2,349 |
| Among those, workshop flag | 676 | 82 | 758 |
| Ordinary owners individually selectable | 1,999 | 245 | 2,244 |
| One outward selection with disjoint addresses | 1,972 | 243 | 2,215 |

The older 2,544 R3a fallback candidates include 15 possible accessories. Only 1,559 overlap the ordinary proxy. The other 790 ordinary proxies consist of 758 workshop flags and 32 protected mixed-batch records. Eight of [M10's 19 accepted ordinary homes](../combinations/assessment.json) carried the workshop flag. Keep it for review. A single address, 55–230 m² outline and no place tag do not confirm residential use.

Among ordinary proxies, 98 have direct protections, five share a protected family or address, and two lack a nearby named road for the M9 view. Selection also preserves R3a installations, authored work, previous holds and retirements. Missing addresses and unknown owners stay in the inventory. The final row skips 29 conflicts with nearer families. For instance, two IDs share 1314 Depot Lane. Review these cases before deciding which ID represents the residence.

The camera hint does not verify the entrance. A linked part may have a separate owner. Survey, conflicts, grade, shape, visibility and actual use still need review.

Sources as of 28 December 2026 include VGIN Q4 2026 outlines and Q3 roads (CC0), US NAD 30 September 2026 via Overture (public domain) and Overture Places 18 November 2026 for local screening only. The Market Square polygon was retrieved 12 December 2026. Batch pins bind the regional inventory, geographic units, roads, ownership index and earlier R11 tickets. Keep geographic caches local.
