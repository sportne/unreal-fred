# R12 · Neighborhood production

28 December 2026 · [Roadmap](../../../../REGIONAL_BACKLOG.md) · [Selection and sources](inventory.md) · [Drafts and corrections](pipeline.md) · [Developer controls](../../../../Plugins/FredDevMenu/README.md)

The [combined city](../../baseline/README.md) includes all 134 houses through [R12C](Arc/README.md) and three downtown blocks. Launch the shared playtest with `python -B tools/regional/playtest.py play --city` and use **F10** for travel, flight and lighting controls. Plain `play` opens Market Square.

## R12A · Workflow trial

The earlier playtest used Sunken Road, Franklin Street and Shaw Court to test changes to a shared mesh. The menu keeps those destinations. The experimental R12A houses are absent from R12B.

The R12A trial and developer menu together used 1,327,108 noncached Codex tokens. The shared weekly reading moved from 23% to 26% used. The Opus 5.6 review used another 56,782 noncached tokens. This includes building the tools and menu, so dividing it by 15 would overstate routine house production costs.

## What the trial covers

The [inventory](inventory_summary.json) reconciles 8,145 primary records with the existing near meshes. Of 2,349 possible ordinary homes, 2,244 are individually selectable. One nearest-first selection yields 1,972 playable and 243 outer-band addresses after excluding conflicts. These are planning estimates. Use and family boundaries still need checking. Do not count parts, accessory structures or multiple IDs at one address as additional homes.

We selected eight unfamiliar sites on each of three streets. These deliberately exercise two adjacent batches in the same shared mesh and one in a different mesh. The generator used footprints, elevations and estimates from the [existing sources](inventory.md). **No new imagery was read.** There is no claim of photographic likeness or production acceptance.

| Street | Drafts | Earlier model kept |
| --- | ---: | --- |
| Sunken Road | 5 | 1407 route through trunk, 1411 obscured front, 1417 path grade |
| Franklin Street | 4 | 1422 and 1426 routes cross neighboring buildings, 1600 and 1605 path grade |
| Shaw Court | 6 | 705 complex shape, 707 would encroach on neighbor |

19 of 24 drafts initially reached Unreal. Three access failures were withdrawn. The independent visual review found one more failure at 1411 Sunken. A linked, 14.3 m tall strip screened the entire proposed house. Keeping that part while replacing only the rear would misrepresent the building. We restored the earlier family and now withhold this case automatically. The [trial decisions](trial.json) record all four reversals. The final 15 drafts total 29,080 triangles.

The Opus 5.6 reviewer preferred 12 of the 16 initial comparisons, rated three similar and could not see the house behind the strip. This is a street-view preference on estimated models. Before accepting any address check the flat projection on 1421 Sunken, uncertain floor count on 1428 Franklin and whether the Shaw fronts form a row. Repeated vents, gables and stark paths remain visible.

## Integration checks

The first Sunken batch installed seven drafts. Adding Franklin and Shaw retained the earlier meshes. Restoring the obscured house changed one shared near mesh and left the other actor untouched. All 15 surviving compiled house meshes were reused byte for byte. These 44 material sections are attached to existing actors. A clean commandlet reload checked the transfer, 207 retained roofs, 2,647 tree trunks and 15 exterior entrances. Eight entrances meet sidewalks and seven open to yards.

The early regional generator placed the occupied floor at the lowest ground sampled under the whole building. The newer [grade fit](../automatic/survey.py) uses 45 frontage samples and extends the foundation separately. The old door bottoms at 1405, 1409 and 1415 Sunken were 1.12, 1.12 and 1.25 m below the terrain. Across the 15 drafts the bottoms of 15 doors and 145 ground-floor windows cleared the modeled terrain in a separate width and depth check. This measures clearance before adding landings. It says nothing about the likeness of the buildings or the condition of the remaining region.

The Windows Development playtest kept all 5,339 spatial actors in the same cells as R8i. The packaged character completed all 15 entrance routes plus seven street extensions in both directions at 1.5 and 4.5 m/s, 44 round trips in total. The six Market Square controls averaged less than 0.01 channel difference out of 255 per view. No GTX benchmark or citywide replacements were part of this trial.

## Recheck locally

Use desktop Python, UE 5.9 and its C++ toolchain. The trial starts from the [installed city](../../baseline/README.md). In the disposable project only, staging leaves out `Content/R12` and resets 17 shared actors before installing the selected houses. This prevents duplicate homes and keeps the downtown blocks. For an expansion, include all active groups in the [cumulative export](Arc/README.md#continue-the-neighborhood).

The original 17 actor files under `Saved/regional-rollout/R8i/house-seed/` are local inputs for rebuilding these groups. Staging checks them against `R8i/packaged.json`. The region also uses `trunks.bin` and the camera poses in `bench/ViewsI.json`. The retired R8i game and project are unnecessary.

Keep one writer for the trial. Run the selection commands in [inventory.md](inventory.md) once. For this trial only, restore the recorded decisions to a fresh draw as follows. The snippet will refuse to replace local work.

```powershell
$tools = 'tools/regional/buildings/production'
@'
import hashlib, json, pathlib
root = pathlib.Path('Saved/regional-rollout/R12A/inventory')
for name, row in json.loads(pathlib.Path('tools/regional/buildings/production/trial.json').read_bytes()).items():
    folder = root / name
    assert hashlib.sha256((folder / 'batch.json').read_bytes()).hexdigest() == row['batch_sha256']
    if name == 'Shaw':
        # The newer wall fit also clears 707 Shaw. Keep the historical selection.
        row['decisions']['VGIN:2317722'] = dict(
            action='hold', reason='707 Shaw Court was outside the reviewed R12A set.')
    target = folder / 'decisions.json'
    if target.exists():
        assert json.loads(target.read_bytes()) == row['decisions']
    elif row['decisions']:
        with target.open('x') as stream:
            json.dump(row['decisions'], stream, indent=2)
'@ | python -B
```

A successful cook replaces the **one** local playtest. For a comparison, run `views.py before` with the main city still installed, after `run.py` and before `stage.py cook`. Run `views.py after` once the trial has replaced it. Use fresh output paths and the same ordered list of site references for both. Close any running game first.

```powershell
python -B "$tools/run.py" Sunken Franklin Shaw
python -B "$tools/stage.py" seed
python -B "$tools/stage.py" menu
python -B "$tools/stage.py" sync
python -B "$tools/stage.py" verify
python -B "$tools/stage.py" probe
python -B "$tools/stage.py" cook
python -B "$tools/stage.py" audit
$env:FRED_NEIGHBORHOOD = 'R12A'
python -B tools/regional/buildings/rehearsal/walk.py
python -B tools/regional/buildings/rehearsal/walk.py --full
Remove-Item Env:FRED_NEIGHBORHOOD
```

Repeat the cumulative export and `sync` through `audit` after an edit. Repeat `menu` if its source changes. The `after` command checks the package, menu sources, transfer and camera poses. Review alongside the six Market Square controls.

The disposable project lives at `Saved/regional-rollout/R12A/region`. If an interruption leaves a partially changed actor, preserve the selection, readings, decisions and verified `live/` transfer. Retire the disposable project together with its staging records, including `seed.json` and `active.json`, before reseeding. Never restore an actor over an unknown local change. An incomplete cook needs a separate check of the local playtest marker and files. See [local playtests](../../../../practices/transfer.md#local-playtests).

Run `python -B -m unittest discover -s tools/regional/buildings/production` with `R12A_LOCAL=1` for the source-backed tests and `python -B tools/regional/buildings/rehearsal/test_install.py` for the installation checks.
