# Lafayette house combinations

28 December 2026 · [M9 site decisions](../rehearsal/assessment.json) · [M10 votes and measurements](assessment.json) · [Current production](../production/README.md)

**Use the combinations with review.** On the same panel, agreement on likeness rose from 9 to 20 of 26 ordinary homes. Nineteen M10 drafts also beat the regional model visually. The panel compared against the original aerial notes. The study measured neither resident recognition nor performance on an unfamiliar block. No production assets changed.

## Lafayette rehearsal

The M9 [selector](../rehearsal/selection.py) fixed [34 sites](../rehearsal/block.json) around Willis, Lafayette and Cobblestone. The 26 ordinary homes had one address, 55–230 m² and no recorded place. This proxy can miss businesses or multiple units. Four sites had prior R9 history.

The [M8 rules](../automatic/README.md) yielded 27 packaged exteriors. Four unaddressed sites, the warehouse at 401 Willis, unsupported stairs at 812 Lafayette and a neighbor conflict at 808 kept their regional models. Both original reviewers preferred 22 of 26 ordinary homes visually. Eleven also passed for likeness. Just three entrance sides could be verified.

**Resolve linked façades before fitting.** At 910 the retained brick piece `VGIN:2309229` clips the cover and lip by up to 5.3 cm above the walk. At 670 the retained blue piece `VGIN:2315836` blocks the right bay without intersecting the shell. Neither qualified as a simple porch strip. Both needed the linked pieces resolved before use. The adjoining roof edges at 654–656 read as a valley despite touching.

## What changed

M10 used the same [readings](../rehearsal/observations.json) with [additional cues](cues.json) interpreted from nine records. Of 27 meshes, seven changed with the old fields alone, three needed extra cues for some features, five changed only with the extra cues and twelve stayed identical.

| Combination | Lafayette Boulevard | Evidence and limits |
| --- | --- | --- |
| [Cross gable](peaks.py) on a side gable | 820, 818, 816, 814 | All four gain a peak. Three gain a pair of inset lights. The host pitch controls the join. |
| Hip dormers and stacks | 910, 906, 824, 702, 658, 654 | Two single dormers and five chimneys. Widths, setbacks and stack positions are estimates. Some are hidden from the street. |
| [Glazed and stacked porches](porches.py) | 826, 822, 810, 702 | Includes a shed over a front room, a partial sunroom, a steep metal roof over an upper gallery and an open two-story porch. The enclosure at 810 is inferred. The low street wall at 912 could not support an upper gallery, so the earlier fit remains. |
| [Porch returns and projecting rooms](wings.py) | 910, 700, 670 | The low L at 910 became a porch return. The tall linked piece at 670 became a two-story bay with a hood and paired sash. Its lower left extension is still simplified. The offset and stepped hip at 700 are estimates. |

Both reviewers favored nine changed fronts, including all four peaks. At 810 and 822 they preferred the earlier open design despite finding the new one closer to the notes. Check the ridge at 824, extension at 804, shutters and windows at 714, stepped cornice at 700 and upper windows at 656.

## Integrated checks

The 27 fitted meshes went from 55,438 to 58,465 triangles and 65 to 71 material sections. M10 also removed the two obstructing pieces at 910 and 670. Distant geometry stayed unchanged. At uneven walk joins M9 needed a grade sample 12 cm from the join at B03, B28 and B30 and a 5 mm edge inset at B12.

Both builds passed 60 packaged exterior round trips each. At 1.5 and 4.5 m/s the player started from 24 sidewalks, three yards and three extra road locations at 662, 658 and 656. Check the upper door at 702 separately against its deck.

### GTX 1650 SUPER

Packaged Windows Development, Unreal 5.9, DirectX 11, Epic, R8i shadows and 100% TSR at 1920 × 1080. Each route used 240 camera positions at 30 simulated poses per second with uncapped rendering. Results are medians of three runs measuring the middle 220 positions. Counts over budget sum all 660 measured frames. We measured a fresh M9 first, then the initial M10, then the corrected M10 in the same playtest directory.

| Camera | M9 FPS | M10 FPS | M9 p95 ms | M10 p95 ms | Frames over 16.67 ms, M9 → M10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sidewalk at 1.5 m/s | 82.21 | 82.00 | 13.03 | 12.93 | 2 → 0 |
| West at 15 m/s | 84.78 | 84.61 | 12.57 | 12.60 | 0 → 0 |
| East at 15 m/s | 79.20 | 78.64 | 13.45 | 13.47 | 0 → 1 |
| Overhead at 39 m | 78.35 | 78.08 | 13.61 | 13.70 | 0 → 2 |
| Inbound at 90 m/s | 53.86 | 53.83 | 22.96 | 22.07 | 633 → 632 |

Peak reported GPU usage varied between launches. Four local routes held over 60 FPS on average. The fast approach missed that target in both builds.

## Running the trial again

**Start M9 in a fresh PowerShell session at the repository root.** Clear both profile variables in this shell before running the commands below. [Staging](../rehearsal/stage.py) gives `FRED_NEIGHBORHOOD` priority. Leaving Arc’s `R12C` setting active could direct a restore to the neighborhood project. With both variables absent, staging selects M9.

```powershell
Remove-Item Env:FRED_NEIGHBORHOOD, Env:FRED_LAFAYETTE -ErrorAction SilentlyContinue
if ((Test-Path Env:FRED_NEIGHBORHOOD) -or (Test-Path Env:FRED_LAFAYETTE)) { throw 'Check the staging profile' }
```

The [locked sites](../rehearsal/block.json), [readings](../rehearsal/observations.json), [initial review hold](../rehearsal/holds.json) and [final assessment](../rehearsal/assessment.json) are separate. Replaying the trial rebuilds the 27 measured exteriors, including those rejected at the final review. It uses the [combined city and original house inputs](../production/README.md#recheck-locally), terrain, survey and regional inventory. The standalone R8i benchmark is historical.

1. From the project root, run `python -B` on `describe.py`, `geometry.py`, `residual.py` and `routes.py` under `tools/regional/buildings/rehearsal`, in order. Optional `selection.py` checks the original sample.
2. Run `stage.py seed` in fresh M9 scratch space, then `stage.py menu`, `stage.py install`, `stage.py verify` and `stage.py probe`. Cook with `python -B tools/regional/playtest.py cook --city --project Saved/regional-rollout/M9/region/Fredericksburg.uproject`. Run `stage.py snapshot`, `walk.py`, `walk.py --full` and `stage.py audit`.
3. For a repeat measurement use [bench.ps1](../wolfe/bench.ps1) in the same GTX playtest location with each matching package and manifest. Use `views.json` for all flights and individual sites. Use views mode with the street, pavement, context, detail and control files for stills. [The runtime scorer](../runtime/results.py) reads the local `base_gtx` and `trial_gtx` directories via `analyze(root, ["base", "trial"])`. Its odd, even, pad, sweep and stream slots follow the table above.

## Recheck M10

Begin with the [fresh M9 shell](#running-the-trial-again). Keep both variables unset through the M9 restore in step 3. Set only `FRED_LAFAYETTE` for M10.

1. Follow [the M9 instructions](#running-the-trial-again) through the snapshot. Record baseline flights and stills on the GTX. Keep the temporary descriptions and views available.
2. Run `python -B tools/regional/buildings/combinations/run.py`. It checks the original signatures, replays the extra readings, verifies unchanged ground approaches, checks replacement ownership and exports to `Saved/regional-rollout/M10`.
3. In the original M9 profile run `python -B tools/regional/buildings/rehearsal/stage.py restore`. Set `$env:FRED_LAFAYETTE='M10'` in that shell. Repeat the M9 install, verify, probe, cook, snapshot, walk and audit commands using the same M9 scratch project and the new M10 manifests. For a further M10 revision restore in the M10 profile before reinstalling. Clear the variable after the trial.
4. The standard flights and cameras still work with [bench.ps1](../wolfe/bench.ps1) and [results.py](../runtime/results.py). The extra diagnostic angles were for this review. Run `python -B -m unittest discover -s tools/regional/buildings/combinations` for the new tests. The integrated replay checks use generated local inputs when present.

## Sources

VGIN 2026 Q4 outlines and Q3 streets are CC0. USGS 3DEP from 27 December 2022 and NAD from 30 September 2026 are public domain. Overture Places from 18 November 2026 was used for local screening. The [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx) supplied EagleView obliques dated 26 March 2026 for visual reference only. Address pins and street order guided identification. No reference images were distributed or used as textures.
