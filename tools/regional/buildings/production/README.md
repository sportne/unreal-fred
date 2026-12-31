# R12 · Neighborhood production

28 December 2026 · [Roadmap](../../../../ROADMAP.md#building-production) · [Selection and sources](inventory.md) · [Drafts and corrections](pipeline.md) · [Developer controls](../../../../Plugins/FredDevMenu/README.md)

The [combined city](../../baseline/README.md) includes 134 residential upgrades. Launch the shared playtest with `python -B tools/regional/playtest.py play --city`. Press **F10** for travel, flight and lighting controls. Plain `play` opens Market Square.

1. Start with the [current Arc export](Arc/README.md#continue-the-neighborhood). Keep Core, Ring, Wolfe and Arc active. The [Core](Core/README.md) and [Ring](Ring/README.md) pages describe earlier selections.
2. Use [the inventory](inventory.md) to exclude previous addresses and owners. The [recovery queue](Core/recovery.md) lists 67 earlier models. Retry them under the original IDs.
3. Follow the [production pipeline](pipeline.md) for evidence, drafts, corrections and staging. The commands below reproduce the smaller workflow trial.

The [inventory](inventory_summary.json) reconciles 8,145 primary records with the existing near meshes. Of 2,349 possible ordinary homes, 2,244 are individually selectable. One nearest-first selection yields 1,972 playable and 243 outer-band addresses after excluding conflicts. These are planning estimates. Use and family boundaries still need checking. Do not count parts, accessory structures or multiple IDs at one address as additional homes.

## R12A · Workflow trial

R12A tested shared meshes without fresh imagery. Sunken Road, Franklin Street and Shaw Court remain menu destinations. The [trial decisions](trial.json) record the changes. Three approaches failed, and at 1411 Sunken a 14.3 m linked strip hid the entire house. Restoring that family touched one shared mesh and preserved the other 15 drafts. These experimental houses were outside R12B.

The old doors at 1405, 1409 and 1415 Sunken sat more than 1 m below grade. The [grade fit](../automatic/survey.py) samples the frontage at 45 points and extends foundations separately. All 15 doors and 145 ground-floor windows in the trial cleared terrain. Check the projection at 1421 Sunken, uncertain floor count at 1428 Franklin and possible row at Shaw before reusing any fit.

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
