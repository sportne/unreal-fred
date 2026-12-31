# Residential descriptions from one oblique view

28 December 2026 · [Runtime choice](../runtime/README.md) · [Lafayette rehearsal](../combinations/README.md)

**Seven of 20 passed the first blind assessment.** Two rounds of shared corrections raised agreement across art and photo checks to 15 of 20. This retest used the same houses, the same readings and additional interpretation. It cannot predict acceptance on another street. No Unreal builds changed.

## How it works

The survey selects the street from the address and road alignment, keeps a link to each original wall, finds stretches clear of neighboring footprints and samples ground and roof heights. It uses the measured sidewalk when available. A missing walk produces a yard approach. The Light generator fits the main roof and wings, plans the door and stair first, then fits openings into the available wall. Paint, trim and hidden openings have stable procedural defaults. The description records observations, assumptions and rejected choices separately.

The [catalog](../catalog/README.md) and [transfer cases](../transfer/README.md) supplied 58 development examples. Of these, 45 had usable site data. Seven lacked regional plans, four lacked identifiable near meshes and two had unresolved street geometry.

[Twenty new sites](sample.json) were locked before viewing the models. Of 1,794 screened candidates, 1,187 met the single-address, house-scale and other selection rules. We took five per combination of size and outline complexity across 17 streets. The lock excludes earlier studies. This is a balanced sample of eligible proxies. It underrepresents shared addresses and large or difficult buildings.

One pinned view per address supplied [written observations](observations.json). [Approach and roof cues](additional.json) and [opening and roof details](motifs.json) encode later interpretations of those same readings. The original observer also checked likeness. Only three of 19 fitted entrances were visible. Sixteen were inferred. All 16 readable floor counts on fitted sites agreed with the inputs.

## Sites to recheck

- Both assessments passed 1014 Stafford, 514 Sophia, 1229 and 1233 Seacobeck, 505 Weedon, 1107 and 2006 Charles, 1200 Colony, 611 Spottswood, 913 Brompton, 1806 College, 1309 Rowe, 2009 Elmhurst, 109 Caroline and 1319 Hanover. Check the shared canopy and terrace at Sophia, driveway beyond the garage apron at Elmhurst, and repetition of porch posts and trim across a block. At 1233 Seacobeck the dormers look high from below but their tops sit 14 cm below the ridge.
- **Review** 912 Hanover for its sloping front edge and long upper window band. The aerial reader accepted the broader shape. **Unknown** at 902 Sunken, 705 Lee and 1212 Powhatan because of cover or occlusion. The aerial reader accepted Sunken on the visible ridge and brick end, rejected the roof at Lee and could not judge Powhatan. **Hold** 257 Willis. The named street faces through the next unit. Check the shared walk and row together. Do not force a door into a common wall.

## Repeat the study

Use desktop Python with the regional geographic dependencies and existing local source caches. The readbacks, near-owner index, address inventory, terrain grid and LiDAR caches are inputs. The files in `Saved/regional-rollout/M8` are derived. No aerial images are required for replay.

```powershell
$a = 'tools/regional/buildings/automatic'
python -B "$a/selection.py"
python -B "$a/trial.py" --freeze
python -B "$a/trial.py"
python -B "$a/revisit.py"
python -B "$a/revisit.py" --final
python -B -m unittest discover -s $a -p 'test*.py'
```

Use `--freeze` once in a fresh scratch directory. Reuse the existing lock for repeats. The two correction outputs only write changed descriptions. An unchanged draft keeps its first record. For a fresh site call `survey.survey(rows)` then `revisit.describe(site, cues, features)` once. Supply the observed subset of the three input files' fields. Absent doors keep the procedural fallback. Preserve holds and original owner IDs. Recover the model with `generator.assemble(site, record)`.

For matched stills, run background Blender 5.2.1 with `-b --factory-startup --python-exit-code 1 -P "$a/render_trial.py" -- --width 1040 --samples 5`, then `-P "$a/render_revisit.py" -- --final` with the same background flags. Omit `--final` to see the intermediate correction. A review variant uses its own path to the door. The previous model receives no new walk. All 240 captures were checked against their cameras, mesh records and image hashes. The 45 local tests passed.

## Sources

VGIN Q4 2026 outlines and Q3 roads are CC0. USGS 3DEP from 27 December 2022 and the US National Address Database from 30 September 2026 are public domain. Overture Places from 18 November 2026 was used for local screening only. [City Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx) EagleView obliques were used for visual reference only. Each written reading includes a capture date between 1 March 2025 and 26 March 2026. No imagery was incorporated into models or distributed in the comparison.
