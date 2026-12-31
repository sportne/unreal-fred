# Ten interpreted building descriptions

28 December 2026 · Blender 5.2.1 · [Wolfe Street follow-up in Unreal](../wolfe/README.md)

**Use Light first.** In blind street comparisons a new version won at all ten sites. Light tied Detailed on eight. At 320 and 324 Wolfe, standing seams on a porch roof helped. The [multi-wing controls](../urban/README.md) could express all ten designs, with someone interpreting imagery, orientation, volumes, openings and heights for each. These are historical recommendations for the trial. [324 Wolfe](../production/Ring/README.md) later entered the city.

## Fits and limitations

| Description | Passes | Earlier | Light | Detailed | Recommendation and limitation |
|---|---:|---:|---:|---:|---|
| [1087 Winchester](fits/T01.json) | 2 | 990 | 1,957 | 4,063 | Hold. The opening above the ground-floor windows may be recessed behind a rail. The projecting bay and redder brick could change its identity. |
| [1083 Winchester](fits/T02.json) | 2 | 826 | 2,472 | 5,100 | Try Light. The right arch and left bay distinguish the pair. Check the missing dark rail. |
| [518 Sophia](fits/T03.json) | 2 | 984 | 2,558 | 4,886 | Hold. Confirm ownership of the canopy before replacing either front. Check terrace clearance beside 516. |
| [317 Wolfe](fits/T04.json) | 1 | 312 | 1,092 | 2,322 | Try Light. The pin falls on the lower wing. The approach and left entry are inferred. |
| [504 Sophia](fits/T05.json) | 2 | 386 | 1,174 | 2,374 | Try Light. Preserve the off-white door and check contrast at the frame. Some side windows are missing. |
| [324 Wolfe](fits/T06.json) | 2 | 1,138 | 1,362 | 2,588 | Compare the seamed porch with Light. Check the side steps, blank flank and dark middle window from the lot. |
| [319 Wolfe](fits/T07.json) | 1 | 234 | 1,362 | 2,576 | Try Light. Both paths meet the walk. The center recess may be too deep. |
| [320 Wolfe](fits/T08.json) | 2 | 42 | 1,422 | 3,930 | Compare the seamed red roof with Light. A plain shell becomes a paired gable bay and single right window. Door position inferred. |
| [520 Caroline](fits/T09.json) | 1 | 280 | 1,628 | 3,034 | Hold. The steep gable reads well. Check the side gallery and a roughly 1.2 m ridge offset before placing it. |
| [2010 Princess Anne](fits/T10.json) | 3 | 378 | 2,440 | 4,954 | Try Light. The right arch crowds a window. Keep the forecourt canopy separate. Check the sloped approach. |
| **Total** | **18** | **5,570** | **17,467** | **35,827** | Light uses 51% fewer triangles than Detailed and 3.14 times as many as the earlier models. |

## Sample and ownership

We used the [fixed list](sample.json) and [generator fingerprints](controls.sha256) before fitting. Selection considered the 1000 block of Winchester, 500 block of Sophia and 300 block of Wolfe. Of 48 primary outlines, 23 had prior links or other exclusions. Seven more overlapped earlier footprints, sometimes by tiny amounts. We chose eight distinct cases from the remaining 18 plus two other commercial leads. No case was replaced. The two Winchester fronts are related architectural examples, so do not treat these as ten independent samples of the city. Exclude these sites and their linked parts from future unseen tests.

Keep the canopy at 518 Sophia under review. Its projection, VGIN 2317003, belongs to 516 in the inventory. It appeared alongside 518 in all comparison versions. The Winchester fronts include separate mapped parts. Detached rear pieces at 1087 and 320 and the pump canopy at 2010 were excluded. At 520 Caroline the centered gable kept the side gap but raised median roof error from 0.76 to 1.30 m. Modeled sidewalk contact alone cannot verify traversal.

Sources follow the [project terms](../../../../data/README.md). VGIN 2026 Q4 outlines and Q3 roads are CC0. USGS 3DEP from 27 December 2022 and the US National Address Database from 30 September 2026 are public domain. Overture Places from 18 November 2026 informed local screening only. Each fit links to the City of Fredericksburg EagleView viewer with dates of the 2025–26 images used as visual reference. No photographs or photographic textures were copied into the assets.

## Replay with the local regional inputs

Run from the repository root with the existing R11 inventory, site data, R2 surfaces, R3 terrain and Phase 2 batches available. Selection verification also reads the earlier trial lists. The comparison outputs under `Saved/regional-rollout/Transfer5` are temporary. The controls check will report a mismatch if the source kit subsequently changes.

```powershell
$t = 'tools/regional/buildings/transfer'
python -B "$t/selection.py"
python -B "$t/context.py"
python -B "$t/build.py"
python -B -m unittest discover -s "$t"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python-exit-code 1 -P "$t/render.py" --
python -B "$t/check.py" --frames Saved/regional-rollout/Transfer5/render/frames
```
