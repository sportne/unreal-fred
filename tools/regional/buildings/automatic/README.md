# Milestone 8 · Residential descriptions from one oblique view

28 December 2026 UTC · [Roadmap](../../../../REGIONAL_BACKLOG.md) · [Runtime choice](../runtime/README.md)

**Use the revised Light generator in a frozen block rehearsal.** Of 20 sites, 15 passed both visual assessments. Sixteen would meet the 80% goal. One row stayed on hold. The reference rarely showed the actual entrance. No house entered Unreal, and no existing Blender master, Market Square asset or R8i file changed.

## What changed

The survey selects the street from the address and road alignment, keeps a link to each original wall, finds stretches clear of neighboring footprints and samples ground and roof heights. It uses the measured sidewalk when available. A missing walk produces a yard approach. The Light generator fits the main roof and wings, plans the door and stair first, then fits openings into the available wall. Paint, trim and hidden openings have stable procedural defaults. The description records observations, assumptions and rejected choices separately.

The [catalog](../catalog/README.md) and [transfer cases](../transfer/README.md) supplied development examples. Surveying all 58 produced 45 usable contexts, covering 25 of 26 houses, 10 of 22 larger buildings and all ten transfer cases. Seven lacked a regional plan, four lacked an identifiable near mesh and two had unresolved street geometry. These counts measure available site data. They do not predict automatic acceptance. Paired entries worked on 703 Prince Edward and 319 Wolfe. Hip ends, roof returns and porch limits were checked with development and synthetic cases.

[Twenty new sites](sample.json) were locked before viewing the models. Of 1,794 screened candidates, 1,187 met the single-address, house-scale and other selection rules. We took five per combination of size and outline complexity across 17 streets. The lock excludes earlier studies. This is a balanced sample of eligible proxies. It underrepresents shared addresses and large or difficult buildings.

| Stage | Result |
|---|---|
| Prior regional model | Indexed geometry including separately owned front pieces, with the trial's terrain and camera. Neighboring context is simplified. |
| No image cues | 19 drafts. Three passed the initial blind assessment and three passed the separate photo check. |
| First guided pass | 19 drafts. Seven passes, ten requests for review and two unknowns in the blind art assessment. The held site remains in the denominator. |
| First correction | Nine changed. Added dormers, attic pairs, restrained ridge adjustment, steps on the observed side and a recessed porch beside a projecting wing or garage. |
| Second correction | Ten changed, six overlapping the first nine. Added stacks, front peaks, a picture opening, an upper bay, door paint and upper or paired window controls. |
| Final result | 13 changed, six unchanged drafts and one hold. 15 passes, one review and three unknowns in the blind assessment. The aerial reader passed 17, failed one and could not judge one. |

One observer supplied [written observations](observations.json) from pinned views. The coordinator targeted and oriented the images in the city viewer. The observer had the acquisition notes. A lower-cost browser worker could not access the views. The [approach and roof cues](additional.json) and [opening and roof details](motifs.json) encode additional features from those same readings after seeing the results. These two correction rounds used shared rules. The **seven** first-pass approvals are the prospective result. The final scores measure a retest on known houses.

## What passed and what remains uncertain

Opus 5.6 high ranked shuffled street images before reading written notes. The final round added a matching oblique angle. The original aerial observer separately compared shuffled fronts with the photographs. That second comparison tests direct likeness and shares its observer with the inputs. It is not a second independent source of observations.

- The final art ranking favored the new model over the regional model in all 19 comparisons. At 705 Lee the change was only visible behind a separate front piece. Count **18 of 20** as clear street improvements. In the 13 changed cases, the corrections won all 13 likeness comparisons against the first pass. On appearance alone they won nine, tied one and lost three. The earlier versions had calmer shutters at 611 Spottswood and plainer but more natural rooflines at 1200 Colony and 109 Caroline.
- Both assessments passed 1014 Stafford, 514 Sophia, 1229 and 1233 Seacobeck, 505 Weedon, 1107 and 2006 Charles, 1200 Colony, 611 Spottswood, 913 Brompton, 1806 College, 1309 Rowe, 2009 Elmhurst, 109 Caroline and 1319 Hanover. Check the shared canopy and terrace at Sophia, driveway beyond the garage apron at Elmhurst, and repetition of porch posts and trim across a block. At 1233 Seacobeck the dormers look high from below but their tops sit 14 cm below the ridge.
- **Review** 912 Hanover for its sloping front edge and long upper window band. The aerial reader accepted the broader shape. **Unknown** at 902 Sunken, 705 Lee and 1212 Powhatan because of cover or occlusion. The aerial reader accepted Sunken on the visible ridge and brick end, rejected the roof at Lee and could not judge Powhatan. **Hold** 257 Willis. The named street faces through the next unit. Check the shared walk and row together. Do not force a door into a common wall.
- Of 17 observable counts of full stories, 15 agreed without imagery and all 17 agreed after applying observations. This includes the proposed height for the held unit. Of the 19 fitted sites, 16 had readable counts and all 16 agreed. The input and comparison use the same evidence. Three visible entrance positions agreed with the fitted drafts. Sixteen were inferred, including locations suggested by steps. That leaves the 90% entrance target unproven. The packaged access test covered Wolfe only.

## Effort and cost

- One observation per address, no second photograph hunt. From 04:30:20 to 04:41:20 UTC, targeting and reading cost approximately 53,120 Astra tokens excluding cache reads, including incidental coordination and the 2,350-token reader response. That is 2,656 per attempt before corrections and review. The failed browser-worker attempt cost another 27,746 and is included in the total below. The independent reviews took 53 and 50 seconds. The direct photo comparison took about 68 seconds. These tasks overlapped other work.
- First survey 6.93 s, guided description generation 0.70 s, complete first run with control and comparison 8.86 s. Eighteen drafts used the first attempted entrance. Lee tried three. A direct replay with the expanded fields took 6.29 s for the survey and 1.20 s to describe all 20 sites, including one hold. This excludes research, Blender renders and reviews. Every revised description reproduced its saved geometry. The 19 drafts totaled 254,357 bytes of editable JSON.
- The same 19 scenes had 8,667 triangles in the regional subjects, 30,138 without imagery, 32,238 on the first guided pass and 34,888 in the revised Light models. These subject totals include retained front pieces. Only the [Wolfe runtime experiment](../runtime/README.md) has a packaged GTX measurement. A full block needs its own run.
- Through 05:13 UTC, six Astra workers and coordination used 1,577,656 tokens excluding cache hits, including 219,917 output tokens, plus 108,630,808 cached input tokens. That is 78,883 per attempt or 105,177 per agreed pass including development. The rounded weekly meter went from 10% to 15% used. Opus consumed 64,252 tokens excluding cache reads and 76,947 cached tokens. The rounded weekly change is too coarse to infer the marginal cost of an address. The next rehearsal should count the actual team effort with rules fixed, including holds.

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
