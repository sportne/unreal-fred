# R11 · Façade evidence

**27 December 2026 UTC.** [R11 decision, measured costs and packaged results](../../rollout/R11.md) · [Priority actions and exceptions](rollout_queue.json). The six studies are complete. The trial produced drafts only. R8i remains the regional reference.

The first pass covers three neighboring sites at Amelia and Caroline, roughly 140–160 m from the project origin. We chose them to compare a complex outline, a corner building and a small rear structure in the same imagery. These three cases cannot predict regional acceptance rates. R8i, R3a, the authored buildings and all placement masks remain unchanged.

## First pass · 26 December 2026

The [first observations](amelia_observations.json) retain the original judgments, including errors. We withheld model choices from the observer. These three tickets supplied coordinates, nearby street names and numbered edges. The updated queue hides both addresses and inferred frontage. The [decisions](decisions.json) keep corrections, dated sources and confidence separate from the original observations. All three missing style judgments remain unknown. The city viewer dates were 17 March 2026 from the south and 26 March from north, east and west. The observer checked the pin and adjacent roofs in all three cases. Identity confidence was moderate. No wall had a reliable aerial count. Leave existing opening estimates in place pending better views.

### 207 Amelia Street · VGIN:2317416

**Likely house.** The gray siding, pale trim and intersecting pitches seen from above fit the scale of a two-story dwelling. The [property listing](https://www.redfin.com/VA/Fredericksburg/207-Amelia-St-22401/home/40332026) supports two stories and wood siding. [Photo 2 of the historical marker record](https://www.hmdb.org/m.asp?m=149246) is a street-view lead from 2 May 2020. The marker is near the address and does not establish current use.

The procedural shell has a plum finish and flat roof. Keep the entrance estimate on Amelia, edge 4. The low-confidence estimate of two ground-floor windows, one door and three upper windows agrees with the model but cannot fix their spacing. R3a held the footprint for its irregular outline. At least 5.69 m behind the front, 19 of 27 returns exceed 20 m NAVD 88, with a median of 20.65 m. Test a two-story rear wing under a perpendicular ridge. The lower and upper returns at the inside corner overlap in plan.

### 1100 Caroline Street · VGIN:2317425

**House documented, present occupancy unverified.** A commercial place name and the aerial impression of red brick are both misleading guides to the architecture. The [city inspection record, including March 2022 photographs](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/16219?fileID=13609#page=9) documents wood construction. The [FY2023–24 city report](https://www.fredericksburgva.gov/DocumentCenter/View/28751/FY23-24-PCv-Annual-Report---w-Cover-Letter#page=35) shows the renovated corner. Favor red-painted siding, pale trim, a front porch and a main gable with lower roof sections. Rear finishes and materials remain uncertain.

The shell has a flat roof and three opening levels. Recheck the upper level against the gable. The observer interpreted edge 6 as the principal façade and edge 9 as a pale end wall. Edge 6 faces Amelia at 155°, while edge 9 faces Caroline at 65°. Both face streets. No view established which doorway is primary. Retain the model’s existing door on edge 9 as a fallback only. R3a held this irregular outline too. A single rectangular block would lose the corner silhouette.

### Outbuilding behind 207 Amelia · possible 1104 Caroline match · VGIN:2317430

**Probable accessory building.** The [February city review](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Agenda/_02092026-2122?packet=true#page=89) describes a detached one-story garage, with a gable, wood siding and asphalt shingles. The [December staff report](https://va-fredericksburg.civicplus.com/AgendaCenter/ViewFile/Agenda/_12142026-2229?packet=true#page=115) distinguishes the existing garage from the residential approvals and proposed commercial revision. Neither proposal establishes completion.

The south roll-up door would correspond to edge 1 and the east door and window to edge 2 **if this is the documented garage**. Another mapped structure, `VGIN:2317421`, crosses the centerline about 3.9 m out from edge 1. The 2006 survey describes a flat carport in front of the garage. The [March 2026 packet, p. 80](https://va-fredericksburg.civicplus.com/AgendaCenter/ViewFile/Agenda/_03092026-2134?packet=true#page=80) links the lot to 1100’s former side yard. On the intervening outline, relaxing the height cutoff to 1 m reveals 16 returns at 15.63–15.72 m. A carport could allow passage. Neither identity nor driveable clearance is established. Keep the original low-sill hold. Do not count this site as a confirmed home or infer a driveway.

## Height check

The [2022 USGS 3DEP survey](../../../../data/README.md#sources-and-reuse) predates the viewer imagery. We used survey 2 in `ept_d9_0_play.npy`, at least 0.35 m inside each plan and more than 2.2 m above the model ground. All qualifying returns were unclassified. Heights below are absolute meters NAVD 88.

| Site | Returns | 10th / 50th / 90th percentiles | Current flat roof |
|---|---:|---:|---:|
| 207 Amelia | 83 | 18.01 / 20.90 / 21.65 | 21.03 |
| 1100 Caroline | 259 | 17.33 / 21.47 / 23.27 | 21.82 |
| 1104 rear | 96 | 16.64 / 21.24 / 28.73 | 23.33 |

At the rear structure, 40 returns between 16 and 17.8 m follow two slopes. The working ridge is 17.63 m, about **4.4 m above estimated ground**, parallel to edges 0 and 2. The flat seed is about 10.1 m above ground. A second fit to the same height band over the full outline found 50 points with 0.035 m RMS error versus 0.453 m on the perpendicular axis. The band was selected after inspection, and the fits share points. The residual describes only that subset. The pattern is consistent with a gable. Higher points may be canopy.

Run `python -B tools/regional/buildings/r11/roof_check.py` in the queue environment with NumPy. It checks the pinned cloud and plan, prints 1 m depth sections from the street edge and repeats the selected-band fits. The perpendicular solution has an inverted pitch. The [method and limits](decisions.json) apply to these sites only.

## Queue and scope

Run `python -B tools/regional/buildings/r11/inventory.py` from the root with the pinned local inputs, Shapely 2.1 or later and pyproj. A checkout alone lacks the original inventory, geography and procedural plans in `Saved/`. The script writes the two ID-indexed files under `Saved/regional-rollout/R11/queue`. Supply only the relevant `tickets.json` entry during the [one-shot review](../../../../practices/references.md#stage-3-image-trial). Keep `private.json` separate until comparison. Edge numbering starts at zero in plan order, with bearings clockwise from grid north. For 699 minimum shells use the source outline. Those edge indices need mapping before editing geometry.

| Zone | Held | Installed in R3a | Total |
|---|---:|---:|---:|
| Playable | 2,229 | 87 | 2,316 |
| First 200 m beyond play | 315 | 17 | 332 |

Each observer receives the viewer link, pin instructions, outline dimensions, numbered edges and up to three distinct street names within 300 m of the pin. Names are alphabetized after distance selection. Six tickets have two names and the others have three. The private file retains 2,157 address hints and 2,581 frontage hints by record, including 190 records with multiple addresses. No use is implied.

Counts follow the primary R3a zone. Another 21 candidates overlap the scenery band but have a primary zone beyond it. They remain outside R11, including one installation. The queue preserves the original 9,824 regional candidate IDs and 240 installations in the source inventory. All three first-pass records were held playable sites. Evidence alone released zero. Keep the original holds when testing the two houses with stepped footprints and joined roofs. Verify the accessory building separately. No building was installed in this pass.

## Two-house kit trial

Both houses fit the existing D and R9 parts with individual changes to the plans. The [fit recipes](fit.py) are specific to these two IDs. They test feasibility. They do not automate interpretation of a new outline. Building a second kit or new mesh for every irregular plan looks unnecessary. These two cases cannot establish how often a shared recipe will work.

| Address | Plan overlap | Original triangles | Trial triangles | Placements | Windows + entry |
|---|---:|---:|---:|---:|---:|
| 207 Amelia | 99.91% | 806 | 3,439 | 107 | 19 + 1 |
| 1100 Caroline | 98.73% | 1,218 | 4,953 | 175 | 23 + 1 |

Overlap measures intersection divided by union against the mapped outline, counting the Caroline porch and excluding the Amelia stoop and both sets of steps. At Caroline the east shoulder differs by up to 0.50 m. The two houses use 12 existing shapes and 8,392 triangles in total, up from 2,024. Triangle counts include every instance. The trial uses the D palette's mist and burgundy siding swatches, which would need to be published for Unreal. The seven matched Blender views use regional02 neighbors, C1 streets and ground with simplified colors, and no vegetation.

- **207 Amelia.** Two opposed shed panels give unequal slopes and join a perpendicular gable over the full-height wing. The mist swatch reads blue-gray and the hood is a provisional iron canopy. The street elevation looks much like a rectangle from directly below, so inspect the side profile too. Across the 1.10 m centered tread the rise from grade ranges from 11 to 20 cm, with 15.5 cm at center. The next rise is 18 cm. The grade along the sides of the wider landing still needs a walking check.
- **1100 Caroline.** Overlapping hip and gable meshes reproduce the major roof changes and a shallow hip covers the wraparound porch. Brick facing follows both streets. The fixed hip proportions give about 52° end slopes and 39° side slopes on the main roof. This stretches shingles and leaves a short ridge. Check the actual ridge before considering a pyramidal part. The west extension, stepped shed and grouped front windows fit. The trial uses one inferred door, square window heads and attic vents. The arched bay, diamond attic glazing, additional doors, chimney and north balcony remain unresolved. Check the west shed against its neighbor before any placement change.

The saved scene reopens with all 282 placements and stock mesh geometry intact. [Verification](trial.py) checks transforms, finishes, per-panel UVs and three rays through each reveal plus 2.5 m outward in the two-house scene. Additional projection checks found a first-floor window partly covered by a post in the first draft. Moving the post 48 cm cleared it. A projecting shed cornice crossed a neighbor and was removed. The adjusted openings cleared the 2 m projection test. Roof pieces extend under adjacent slopes and retain hidden faces. These checks do not certify collision, complete junctions, distant silhouettes or performance in Unreal.

For the local study, run `python -B tools/regional/buildings/r11/fit.py` against the pinned plan and local R9 kit transfer. Run the following in PowerShell. Use `seed` in place of `verify` only on the first run when the study scene is absent. Edit the saved scene thereafter. Verification compares the original fit and will flag artist edits.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/regional/buildings/r11/trial.py -- verify
```

The local study lives in `Saved/regional-rollout/R11/fit/Amelia.blend` with adjacent generated swatches. Both houses remain held. No Unreal installs, exclusion changes, or updates to the R9 example of 207 Amelia were made.

## Automatic fit trial

**Decision.** Use the current kit to propose drafts. Keep the hand fits for both controls. Nothing was installed. The nearby sample includes unverified building uses and cannot establish a regional success rate.

[The experiment](experiment.py) takes the two controls and the nearest 24 eligible sites to the project origin. The pool contains 697 R3a non-rectangular holds of 45–250 m² after removing the R9 set and controls. The controls informed development. They receive the researched siding colors, with no manual footprint, opening or roof instructions. Hand placements enter scoring only. The other finishes and all opening positions are estimates.

1. Align to the inherited front edge and [cover the outline](massing.py) with rectangles. Estimate a shared eave, floor count and flat, gable or hip profiles from 3DEP. Retain explicit flags on unsupported secondary roofs. A side extension can have a different height in reality.
2. [Assemble stock parts](assembly.py) with recessed openings, a terrain-tested entry and an inset porch only where a projection and low returns support it. Check neighboring outlines from regional02 and the 4C inventory. The latter adds nearby exclusions at six new sites.
3. [Inspect the transformed meshes](inspect_fit.py), then reopen and check the saved scene. Report roof height from the uppermost projected roof triangles including porch roofs, on common samples at least 35 cm inside the outline and over 2.2 m above ground. These returns can include trees and walls. The full fit uses the same points it scores.
4. [Refit five times](stability.py), omitting a different fifth of returns each time. Compare omitted heights with the existing fixed flat baseline. Report incomplete runs separately. Consistency measures the primary roof type, axis, ridge fraction and floor count. These refits test sensitivity within a site. They do not independently verify the architecture.

| Control | Median absolute height difference, flat / automatic / hand | Automatic / hand triangles | Visual review |
| --- | --- | --- | --- |
| 207 Amelia | 0.52 / 0.26 / 0.21 m | 3,438 / 3,439 | The offset ridge and cross wing read well. The eave crowds the upper windows and the door loses its hood. Three refits failed the entrance check. |
| 1100 Caroline | 1.16 / 0.76 / 0.44 m | 3,840 / 4,953 | The inset porch stops at the front. The return, grouped windows, brick base, corner gable and stepped west roof need the hand fit. |

Of 24 new sites, 19 passed outline and roof inference. Eight stopped for neighbor overlap, one lacked grade samples and one lacked a clear graded entry. Seven of those eight source footprints already overlap by over 0.001 m². Do not assume a genuine party wall from that alone. The nine assembled drafts passed mesh checks. Five beat the flat baseline on the full sample. Of those, only **2317128** and **2317412** also held the main form in all five refits. Their withheld median errors were 0.09 and 0.33 m respectively. Check the shallow roof junction on the first and the change from two stories to one on the second. Neither has a verified façade.

One local run spent 3.09 s gathering inputs and 0.86 s fitting and screening all 26 sites, about 0.08 s per generated draft including holds. The Blender trial reopened with 1,075 placements of 12 existing meshes and 38,860 triangles. Timings exclude Blender, refits, evidence gathering by people, review and installation. There is no measured cost per accepted building yet.

After the inventory and hand study, run `python -B tools/regional/buildings/r11/experiment.py` once, then `python -B tools/regional/buildings/r11/stability.py`. Use the Blender command above with `-- seed --auto` for the first automatic scene or `-- verify --auto` to check it again. The separate local scene is `Saved/regional-rollout/R11/auto/Automatic.blend`. Run `python -B -m unittest discover -s tools/regional/buildings/r11` for the offline checks. No Unreal collision, walk route, distant representation or performance was evaluated.

## Shared edges, lower wings and corner porches

The [second offline study](followup.py) replays both fitters on 54 sites. It keeps the original 26 and adds the nearest 24 remaining playable irregular holds and four selected quadrilaterals outside R9 to a northwest anchor at local east −650 m, north 600 m. All 28 are in C320. The four simple controls compare the two algorithms on seed data. Their approved R3a buildings remain untouched.

| Group | Previous drafts | Revised drafts | Revised roofs closer than flat on full scan |
| --- | ---: | ---: | ---: |
| Hand controls | 2 / 2 | 2 / 2 | 2 |
| Central irregular | 9 / 24 | 13 / 24 | 7 |
| Northwest irregular | 16 / 24 | 16 / 24 | 16 |
| Simple controls | 4 / 4 | 4 / 4 | 4 |

All four gains came from the [shared-edge retry](shared_edges.py). Six central overlaps had support for small inward adjustments. Two of those still lacked a clear graded entrance. Two other central and all four northwest conflicts stayed held. No previous drafts were lost. The northwest and simple control placements were unchanged. A separate art review preferred the projecting bays and stoop at 2317560, but retained the earlier designs at 2317357 (oversized gable), 2317293 (masonry frontage) and 2317149 (the upper volume looks unrelated to the shop). Their actual uses remain unverified.

Only two existing drafts changed. Each new feature has one positive example. The two cases informed the design, so neither establishes a detection rate.

- **2317418.** [Lowering one rectangular side wing](wings.py) removed an extra story. Median height error over the whole building fell from 0.924 to 0.678 m. Only 17 of 41 wing returns agreed within 45 cm. The art reviewer preferred the stepped silhouette.
- **1100 Caroline.** [Testing low returns along both sides](porches.py) recovered a wraparound porch. Refitting the enclosed mass and scoring the uppermost intersecting planes reduced median error from 0.755 to 0.581 m. The hand fit remains closer at 0.442 m and retains the grouped windows, brick base and stronger side gable. The entrance is inferred. Keep the hand study.

**Sensitivity.** In addition to random point refits, withhold one contiguous strip at a time along the widest map axis, using five quantile bands. The lowered wing and the porch each survived three of five strip refits. Only 1 of 24 central and 11 of 24 northwest sites assembled in all five, kept the same main form across refits and beat the flat reference on withheld returns. This is a check on stability, not an acceptance threshold. At 2321759 and 2321763 the projected eaves of two generated neighbors overlap slightly. The reviewer found no triangle crossing. Check both together before installation.

**Verification.** The Blender study reopened with 2,771 placements and 90,914 triangles across 35 drafts. The two fitters took about 1.6 and 1.7 seconds respectively on the same local inputs, excluding evidence preparation, refits, rendering and review. The first pass warms local caches. The review renderer needed the C320 local origin offset (−1,000 m east, +1,000 m north). Check the grade in world coordinates. In the corrected views, 911 foundation and step samples at 2321024 and 1,289 at 2320669 reached at least 0.249 m below grade. Flat caps now use disjoint strips where identical roof planes overlapped at 2317293.

Run `python -B tools/regional/buildings/r11/followup.py` with the first study inputs and C320 terrain, then use the Blender command above with `-- seed --next` once or `-- verify --next` thereafter. Local outputs go to `Saved/regional-rollout/R11/next`. The initial inference is in `mass`. Consult `entry` for the revised roof sections, enclosed porch outline and wing decision. No new kit meshes, Unreal edits or installation permissions follow from this study.

## Reference-assisted facades

The [four street-front checks](frontage_sources.md) supersede the earlier guesses about these building types. Two additional controls reuse [the Amelia research](decisions.json). A person supplied [six records](facade_evidence.json) from the references. The kit handles placement, cutting openings and applying materials. This experiment does not identify features from photos automatically.

Of 54 sites, 19 remained held. [Geometry alone](facade_rules.py) suggested 17 house fronts, one attached row and 17 unknowns among the 35 drafts. These are low-confidence estimates. Neither storefront was identifiable as a shop from geometry alone. [The adapter](facade_parts.py) changed four drafts. Thirty-one stayed identical, including 207 Amelia and 400 Hanover. In the latter case, study the separate porch footprint before revising the street wall.

An art reviewer compared shuffled, unlabeled versions from front and oblique angles, then checked reference notes. These were selected examples. Preference does not measure independent recognition, regional accuracy or cost per building.

| Site | Result and limitations |
|---|---|
| 1216 Caroline | The reviewer favored the recessed entrance between two displays. The plan supports moving the door 0.77 m back to edge 1 while keeping edge 3 as the coordinate frame. Stock door color and glazing differ. The passage lacks upper windows. |
| 415 William | The reviewer favored brick, wider displays and a cornice. The stock door looks domestic and should sit deeper. The rear mass remains too high. |
| 1100 Caroline | Grouped windows balance the projecting gable. Two straight-headed triples reproduce the hand model's rhythm. The historic evidence supports only one arched group. |
| 1100 Charles | The reviewer preferred siding visually and brick for fidelity. Brick color is estimated across all walls. Revisit the broad gable and stepped rear separately. |

Run `python -B tools/regional/buildings/r11/facade_study.py` after the shared-edge trial, then use the Blender command above with `-- seed --facade` once or `-- verify --facade` afterwards. The saved scene reopened with 2,782 placements and 91,974 triangles, up from 2,771 and 90,914. Roof transforms were unchanged. All 35 drafts retained one entrance and passed sampled opening and grade checks. The 1216 exception releases only the reviewed edge and retains the street destination. Failed retargeting or inspection restores the previous draft. No Unreal installation, collision test or integrated walking review took place.

## Eight unseen buildings

On 26 December 2026 the team locked the [first four usable drafts in each of two areas](holdout.py) before researching façades. We excluded the earlier 54, R9, R3a installations and identified prior checks. Eligible sites had one address hint on the listed streets within 500 m of the downtown or northwest anchor. Four of nine downtown and four of six northwest sites qualified. Two lacked a usable front or outline, two overlapped neighbors and one each failed roof support, orthogonal fit or graded entry. This favors buildable sites and cannot establish a regional success rate.

We kept the kit, floor count, footprint and roofs fixed in Blender. [The replay](holdout_facades.py) compared no references, records alone and records plus a separate observer's [27 pinned views](holdout_evidence.json). Records include architectural surveys, public documents, listings and indexed photo descriptions. They supported two substitutions. City views supplied six additional finish choices, three already matching the baseline. At 1610 Charles the record said brick but left the paint unknown. The pinned view supported a red-brown exterior. This measures the additional information from the aerial check in this sequence. It does not test imagery alone.

The art reviewer judged shuffled, unlabeled front and oblique pairs first, then compared them with the written reference notes. No neighborhood context or author labels were shown. Only 415 Canal passed provisionally in either version. It was unchanged.

| Building | Records + aerial seconds | Appearance | Fidelity | Remaining issue |
|---|---:|---|---|---|
| 1106 Princess Anne | 39 + 18 | Tie | Tie | Missing second floor and lower rear wing |
| 410 William | 35 + 22 | Assisted | Assisted | Three floors instead of two |
| 704 Princess Anne | 34 + 18 | Baseline | Assisted | Missing broad porch and dormers |
| 702 Princess Anne | 41 + 19 | Tie | Tie | Missing porch and angled bay |
| 415 Canal | 56 + 24 | Tie | Tie | Verify intersecting roofs under tree cover |
| 1702 Charles | 40 + 16 | Assisted | Assisted | Missing hip, dormer and full porch |
| 1610 Charles | 32 + 15 | Assisted | Assisted | Missing upper floor |
| 1606 Charles | 39 + 79 | Tie | Tie | Shallow hip, missing rear gable and porch |

The 50 record searches and page calls took 316 agent-seconds including two unsuccessful supplemental calls. The aerial checks took 211 seconds including setup at 1606 Charles. Combined research effort was 8 min 47 s, about 66 s per site. Researchers worked in parallel. Individual check intervals exclude general reporting, assembly, rendering and review. Codex research-session counters reported 131,523 uncached input and 15,621 output tokens plus 6,527,690 cached input. Cached context recurs across calls. This is a research cost observation, not a conversion to subscription points.

Both scenes reopened with 721 placements, eight doors and 147 windows. Three displays and a cornice at 410 William raised the total from 26,276 to 26,468 triangles. Four other edits were finish changes only. No installed assets changed. For local replay, run `holdout.py` then `holdout_facades.py` from this directory's path at the project root. Use `trial.py` with `-- seed --eight-base` or `-- seed --eight-assisted` once and replace `seed` with `verify` thereafter. Both outputs live under `Saved/regional-rollout/R11/eight`.

## Eight-building shape trial

On 26 December 2026 we reused the eight assisted drafts and earlier observation notes. We hand-coded [the cues](shape_cues.json) for storeys, roof form, porches and distinctive features. The [fitter](shape_study.py) places the existing kit automatically. This tests fitting known cues on familiar sites. It provides no estimate of how often a new observation will be correct.

1. Correct floors within plausible spacing and fit roof families and porches. At 702 Princess Anne and 1606 Charles the probable porch outlines are separate buildings in the source. Test them only in the isolated drafts.
2. Use review feedback to add the bank canopy, porch bases, dormer, lower rear wing, shutters, chimneys and window rhythms. Five roof fits were worse than the assisted drafts on the original 3DEP points.
3. Recut paired windows and attic lights, adjust the bank roof finish and compare bounded eave and pitch variants on common points. Keep the documented form. Penalize large adjustments and reject failed fits. The median absolute height difference increased at 702 Princess Anne by 0.178 m, 415 Canal by 0.141 m and 1702 Charles by 0.098 m. Five improved. Points used to tune the roof do not provide independent validation.

The blind reviewer preferred the revised street appearance and match to the written notes at all eight sites. Four were convincing immediately, with 1106 Princess Anne confirmed separately from the rear. Both versions of 415 Canal were plausible. 702 Princess Anne lacks its angled bay and 1606 Charles needs context for its blank side. Remaining simplifications include single rather than paired doors, roof finishes and side dormers.

Blender 5.2.1 reopened 862 placements, 164 windows, eight doors and 31,060 triangles, up from 26,468 triangles. From the project root after the assisted trial, run `python -B tools/regional/buildings/r11/shape_study.py pass3` and use the Blender command above with `-- seed --shape-pass3` once, then `-- verify --shape-pass3`. The earlier passes are development comparisons. The final scene is a separate draft. Before installation check the two porch IDs (2317113 and 2321679) for duplicate geometry and test in Unreal at local grade. No new reference collection or installed changes.

## Second holdout

On 26 December 2026 EST (27 December UTC), [the next eight](fresh.py) were locked before research. All 30 screened IDs were outside 545 prior exclusions, including the earlier rejected candidates. Seventeen lacked an indexed front or footprint, three overlapped neighbors, one had unsupported walls and one had a terrain gap. This is a test of eligible drafts on the same streets, not a regional success rate.

The team spent 330 agent-seconds on 51 web calls and 333 on 32 dated oblique views including setup and retries. Research overlapped. The research agents used 180,174 uncached input and output tokens combined, plus 7,760,706 cached input tokens. [Written observations and sources](fresh_evidence.json) distinguish the records from later pin checks. We encoded [shape cues](fresh_cues.json) by hand before running the existing rules once. Fitting took 4.54 seconds after the 1.31-second façade pass, excluding Blender.

The independent art reviewer compared randomized façade-only and shape pairs from the street and an oblique angle, first for appearance and then against the notes. Seven tied. At the post office the single level and flat light roof improved fidelity, while the original upper openings gave a stronger rhythm. In a separate comparison with the procedural originals, the combined treatment won both votes at 611 Caroline, 600 Princess Anne and 1513 Prince Edward. Two other finish changes tied and three sites were identical.

| Site | What blocked or changed the geometry |
|---|---|
| 1305 Princess Anne | Offset partial porch failed the full-width outline test |
| 611 Caroline | Three bays would not fit the 3.68 m door segment of a stepped frontage |
| 600 Princess Anne | The one-story cap lowered the eave 1.06 m. Median LiDAR error rose from 0.137 to 1.021 m. Canopy too wide |
| 1403 Caroline, 1615 Charles, 625 Maury | Porch 80th percentile heights of 8.75, 6.77 and 6.97 m exceeded 5 m. Check mixed heights before changing the cutoff |
| 1513 Prince Edward | No gambrel in this kit. Existing roof retained |
| 616 Stuart | Median porch height 2.592 m missed the minimum by 8 mm, blocking the second floor too |

All three Blender drafts reopened with eight entrances. Five street faces remained blank. The post office accounts for the entire drop from 29,214 to 23,648 triangles after the façade pass. Keep these drafts out of Unreal. Separate orientation and mass from optional details, and preserve measured eaves where a tall hall explains the height.

For local replay after the first holdout, run `python -B tools/regional/buildings/r11/fresh.py select` then the same command with `replay`. Use the Blender procedure above with `--fresh-base`, `--fresh-assisted` and `--fresh-fitted` respectively. Keep existing scenes intact.

## Independent fits

Replayed the same second eight using the earlier façade drafts. Compare against the previous shape pass. [Additional cues](split_fronts.json) were hand-coded from the existing observations. The [trial](split_study.py) keeps the last valid entrance, tests floor count and roof both separately and together, then tries opening patterns and porches. An unsupported opening pattern at 611 Caroline no longer cancels the side gable. The post office retains the measured height of its single hall even without the canopy.

Judge recognition from the street. Treat LiDAR as an approximate guide. The trial limits increases in median absolute roof difference to 20 cm against the façade draft on the same interior points used in fitting. That catches large mistakes such as adding a full floor at Stuart. It does not measure visual quality or independently validate a roof. At 616 Stuart, a projection near 2.6 m had narrowly missed a cutoff. Allowing approximate heights down to 2.4 m admitted a full porch that passed the stair, opening and grade checks. A partial upper level remains unresolved.

Five formerly blank fronts gained entrances, one gained a full porch and the gambrel stayed unchanged. The isolated scenes reopened with eight doors and 149 windows. Triangles went from 23,648 to 26,388. Blind street appeal favored six revisions, the prior post office and one tie. Review against written observations favored seven revisions, one slightly. A second blind reviewer judged the final Stuart pair. Missing porch silhouettes and repeated door and sash designs still limit recognition.

The five newly oriented drafts assume each separately mapped projection is a porch. Both IDs remain in the audit. Reconcile them and check each approach against the installed neighbors before use. No Unreal changes. To replay after the second holdout, run `python -B tools/regional/buildings/r11/split_study.py` in a fresh output directory, then use the Blender seed and verify commands above with `--split-revised`.

## Porch silhouettes

[Porch study](porch_study.py) reuses the second eight and the same written evidence. The four new deck estimates follow the street wall and a separately mapped strip corroborated by oblique views. The existing LiDAR checks still flag uncertain heights. Here the kit estimates the height. Each proposed deck rectangle must overlap its strip by at least 90% of deck area. Keep the separate IDs and check the actual building and street together before installation.

The right-offset porch at 1305 Princess Anne, pale porch at 1403 Caroline and railed porches at 1615 Charles and 625 Maury use the shared method. [Three individual trials](porch_special.py) cover the post office, 611 Caroline and 1513 Prince Edward. They use the existing kit with building-specific dimensions. The Prince Edward gable follows the off-center door. Stuart stays unchanged as a control.

The blind reviewer preferred six new street views and judged all seven changes closer to the written evidence. The old hood suited the modeled bay better at 611 Caroline, where the actual left projection is missing. Both railings read low. Blender reopened all eight with the same doors, windows and main roofs. Triangles rose from 26,388 to 27,733. These visual results establish neither transfer to unseen houses nor walkable access in Unreal.

After the independent fits, run `python -B tools/regional/buildings/r11/porch_study.py` and use the Blender seed and verify procedure with `--porches-revised`. The previous scenes remain intact.

## Porch holdout

[Selection](porch_select.py) locked eight new target houses before reference research. We excluded earlier screened addresses by building ID and ranked by distance from the local origin. The sample targets playable lots with a single address hint, a yard-facing entry and a smaller adjacent polygon toward the named street. A projection might be an enclosed room. These results cannot estimate regional porch prevalence. One house at 1110 Sophia appeared as an adjacent estimate in an earlier lot check.

Of 45 candidates, the first 12 yielded eight usable controls. Four failed basic draft checks for roof evidence, window space, neighbor overlap or entrance grade. After that point every target counts. Both versions use the same entrance decision and retain the same walls, main roof and openings. Only the second version attempts the shared porch fit. Rejected fits preserve the control unchanged. The three building-specific covers from the previous study are excluded.

[Observations](porch_evidence.json) include records and 20 pinned EagleView angles from March 2026, reviewed 26 December 2026. Five fronts appeared broadly covered and three had right-hand covers. The images establish approximate shapes. At 1110 Sophia the small recorded area conflicts with the apparent full-width roof. At 1204 Prince Edward the right-hand cover may be separate from the entrance. The `light_porch` field describes the roof only. A null railing observation means obscured.

**Result.** Zero shared porches fitted. The entrance pass changed three buildings and took the original drafts from 15,186 to 16,654 triangles and 66 to 76 windows. The porch pass left all placements identical to the entrance pass. The blind artist preferred the three changed street views, with only 1110 Sophia judged slightly closer to the notes. Five street walls remained blank. No inference about the cost or appeal of successful porches is possible from this trial.

| Addresses | Why the original method stopped |
|---|---|
| 1110 Sophia, 1204 Prince Edward | Both fixed left posts conflicted with window clearance. At Sophia the four-post pattern cleared all other spans. At Prince Edward both patterns also conflicted with the entry. |
| 1108 Prince Edward, 513 Amelia, 309 Fauquier | Low returns numbered 8/31, 8/25 and 2/64. The first two had returns in all three width bands. Fauquier lacked the middle band. |
| 1114 Prince Edward | Two plausible street walls, at the bay and behind it. |
| 1106 Winchester | A right-biased outline did not match the apparent full-width roof. |
| 1310 Charles | The center approach missed the offset projection. Turning the entrance did not identify the right-hand cover. |

As in the prior silhouette study, an observed strip may supply approximate width even if `porch_allowed` rejected the older full-deck height or width inference. It never authorizes removing an installed solid. Treat these eight as development cases from here.

With the previous local inputs, run `python -B tools/regional/buildings/r11/porch_select.py`, then `python -B tools/regional/buildings/r11/porch_holdout.py`. Use the earlier Blender seed and verify procedure with `--porchtest-base`, `--porchtest-before` and `--porchtest-revised` for original, entrance control and porch attempt respectively. Keep existing scenes intact.

## Street front and porch retest

[The driver](porch_retry.py) reuses the same eight houses and 20 pinned views. [Street edges and approach sides](porch_approaches.json) are manually coded estimates from those notes. The fitter checks the named road, locates a continuous projection along the street wall and tests the actual door and stair approach against other mapped neighbors. It provisionally omits the matched projection solid from both new drafts while retaining its ID. Confirm what occupies it and check the route in context before any replacement.

| Blender comparison | Street entries | Porch drafts | Windows | Triangles |
|---|---:|---:|---:|---:|
| Previous result | 3 | 0 | 76 | 16,654 |
| Revised frontage | 8 | 0 | 98 | 19,822 |
| Same frontage with porches | 8 | 8 | 98 | 22,354 |

Five widths follow the map. At 1110 Sophia, 309 Fauquier and 1106 Winchester a full-width visual observation permitted a second estimate along the wall. Four houses had weak LiDAR height evidence. All cover heights are estimates. Lowering the stock roof section helped Winchester and Fauquier. Grade reduced Fauquier's deck depth from 1.73 to 1.15 m. The 1.2 m stair fitted 1310 Charles. The porch pass preserves openings and the main roof and retains the frontage on a failed fit.

The independent reviewer preferred every revision to the previous result for appearance, then for agreement with written observations. Four passed at walking scale. Winchester was provisional pending siding and rail treatment. Holds were 1114 Prince Edward (blank bay and gables), 1110 Sophia (upper floor, roof and conflicting porch area) and 1204 Prince Edward (missing upper floor, brick and separate left entrance). These are development examples. There was no blind assessment of the porch-only effect or Unreal installation.

With both previous local drafts present, run `python -B tools/regional/buildings/r11/porch_retry.py` and use the Blender seed and verify procedure with `--porchretry-before` and `--porchretry-revised`. The previous result is `--porchtest-revised`. Use scratch scenes only.

## R11A · Locked validation

Run `validation_select.py`, `validation.py` and `validation_wide.py` in sequence from the project root with the preceding local inputs available. The first command replays the lock before copying [observations](validation_observations.json). Compare the Blender stages `A-base`, `A-revised` and `Aplus-revised`. The only fit correction extended the radius of the neighbor inventory from 12 to 20 m and checked the actual buffered path within that coverage. Merely relaxing the distance test would have missed obstacles. The road center must still be within 25 m.

We locked eight candidates after 16 failed basic screening. Four pinned views per address and separate property research found four detached houses, two townhouses, one multifamily building and a commercial hall. The first fit added a porch at 523 Hanover. The wider search recovered 1309 Prince Edward on a 12.91 m approach. Both won the shuffled appearance and written evidence comparisons. Both assume a mapped projection is open. The route at 1510 Winchester was obstructed. At 710 Bunker Hill the approach failed grade and the existing roof covers a recessed porch. The other four remained unchanged by use.

Across the eight, final agreement with input cues was 4/7 street approaches, 1/2 directly observed entrance walls, 7/7 full floor counts, 5/8 roof forms and 1/6 coarse finish categories. No known negative reached the projection fitter. Do not count the three skipped front-porch negatives as recognition successes. Unknowns are excluded per field. The art reviewer saw low rails at 1309 Prince Edward and outstanding finish differences on both. Review images expire after owner review. No installations.

## R11B · Single reading

Luna Low received only eight anonymous map tickets. It viewed 32 pinned angles and returned [text observations](one_shot.json). The linked [first reading](validation_observations.json) is an independent interpretation of the same imagery. Agreement measures repeatability. The address and use check came from records and was joined afterwards. No street names were independently reported.

| Field | Agree / both answered | First reading known |
|---|---:|---:|
| Roof form | 8/8 | 8 |
| Front porch present | 8/8 | 8 |
| Floors | 7/7 | 7 |
| Coarse finish | 5/6 | 6 |
| Street wall | 5/7 | 7 |
| Ground approach on same wall | 1/2 | 5 |
| Entrance wall directly observed | No paired answers | 2 |

The observer estimated 363 seconds in the viewer and consumed 146,900 new input and 12,025 output tokens. The first visual reader reported 387 seconds and consumed 142,485 uncached tokens. The one-shot approach did not save tokens on this sample. No reliable opening count was available on 36 edges. A contradictory direction at Prince Edward and a partial cover reading at Hanover lost both previous fits. Five cases bypassed fitting, three were held and all eight retained their geometry. No confirmed negative reached the projection branch.

For local replay, copy the selection, tickets and three base JSON files from Aplus to B. Use the one-shot file as `B/one.json`. Extract only id, name, street, type and verified for each site from the address review into `B/identity.json`. Run `observation.py`. The parser freezes cues before reading the scoring key. For new cases use `observation.request(ticket)`. Use `select_entrance` for a changed door. An address cannot locate a corner entrance. The named road and chosen edge must agree geometrically. Preserve a procedural door on uncertain evidence. Separate changes that leave the opening intact can still proceed.

## R11C · Offline batch

From the project root, run `python -B tools/regional/buildings/r11/batch.py --ids <ordered-IDs.json> --one <observations.json> --identity <address-checks.json> --out Saved/regional-rollout/R11/C/example`. Only IDs and a fresh output folder are required. Pass `--replay <previous-directory> --out <fresh-directory>` to compare all outputs except elapsed times. Use an existing R3a inventory, R11 observer queue, regional source plans, local 3DEP data and the R9 transfer. These trial inputs live outside Git. Replay leaves edited scenes alone.

Read `review.json` for all dispositions. A technical hold keeps the previous building. A missing cue can still yield a kit estimate. The pipeline checks roof support, opening clearance, grade, applied materials, overlapping drafts and ID ownership. Run Blender in background with `--python-exit-code 1 --python tools/regional/buildings/r11/trial.py -- seed --batch <output>/revised` on a new scratch folder, then substitute `verify` to check the saved scene. The [comparison renderer](review_views.py) takes the saved scene, an output directory and a JSON list of reviewed IDs. It reads the original near triangles from the owner mask. An entrance on a different face can leave no visible door in the street view.

On 27 December the repeated 12-ID test held one installed building, one protected mesh, an out-of-range site and an unknown ID. Loading inputs took 3.73 s and fitting and validation took 1.01 s on the measured run. Blender reopened 521 placements across eight sites. The kit increased visible geometry from 5,123 to 20,862 triangles. All 171 regression tests passed. Six sites took finish corrections and one took a hip roof. A single flat cap would have erased secondary pitches at 522 Mia and 1071 Winchester, so both retained the previous roof estimate. None of the eight changed door position.

The independent blind comparison preferred the drafts on appearance eight times, on resemblance five times, with three ties on resemblance. Missing porches, an unmodeled storefront, roof discrepancies and approach uncertainty remain. The comparison tested the entire replacement against the regional fallback. It cannot isolate the benefit of a color change. All eight remain under review. R11C cost approximately 532,582 new input plus output tokens excluding the overlapping D workers. The rounded account meter moved from 5% to 6% across this period.

## R11D · Hawke to Pitt

On 27 December UTC the [inventory tool](block_inventory.py) locked the nearest qualifying residential-scale street loop to William and Caroline before the fit. It lies between Charles, Princess Anne, Hawke and Pitt. The 14 December reference snapshot and direct street polygon check agreed on 47 source IDs. Five parts occur only in the reference inventory. Count 32 buildings and 15 attached parts. Six of the seven drafts appeared previously in R9 load tests. The block is a coverage test, not a random holdout.

We screened every source shape. Two existing R3a houses stayed protected. Twenty small or ancillary entries, nine workshop proxies and five reference-only parts stayed unchanged. Of 11 eligible buildings, two lacked indexed walls and two failed approach checks. The [source and exception ledger](block_observations.json) includes use evidence for all 21 unprotected addressed sites, observations from 84 city views, source dates and the seven independent votes. Thirteen records support detached houses, three commercial use and two multifamily use. Three paired-address sites have uncertain use. The thirteen address-reviewed houses differ from the thirteen queue records, which include the two protected houses.

| Cohort | Eligible | Drafts | Preferred appearance | Preferred resemblance | Production approvals |
|---|---:|---:|---:|---:|---:|
| All 32 buildings | 11 | 7 | 6 of 7 | 5 of 7 | 0 |
| 13 confirmed detached houses | 8 | 4 | 4 of 4 | 3 of 4 | 0 |

The detached drafts are 1403, 1407, 1411 and 1413 Charles. All four show two floors in the imagery and drafts. Two of four street-wall assignments agree with the drafts. The other two point southeast while the mapped Charles frontage faces southwest. Only one of three directional gables agrees using the reported front. Both figures rely on disputed bearings. The one directly observed door at 1407 may be a rear door. Main entrance accuracy cannot be scored. Neither covered porch visible at 1411 or 1413 appears. A stoop does not substitute for a porch. No individual model was hand-corrected.

The review compared the complete kit replacement with the regional mesh. Six drafts used image evidence for one or more changes. The estimate at 1422–1424 Princess Anne won a visual preference without an image correction. The roof at 1412–1414 retained a 1.94 m median discrepancy even though it passed the relative error check. Hold that fit. Any future production decision needs an absolute roof check as well as a per-section comparison.

The batch took 4.37 s to load and 1.50 s for fitting and checks. Rerunning it matched all non-timing outputs. Blender verified 417 placements, 66 windows and seven doors. Triangles rose from 4,052 to 13,324. Research estimates were 511 s for records and 894 s for imagery in parallel, with 106,642 and 405,559 uncached Codex tokens respectively. Total incremental D count was about 760,455 excluding E workers, including some overlapping coordination. Render, research and review time is additional to batch time.

## Sources and use

Accessed 26 December 2026. The [R3a receipts](../../../../Art/World/R3a/evidence.json) bind the local inputs. The project uses VGIN 2026 Q4 footprints and Q3 streets (CC0), USGS 3DEP Northern Virginia survey 2 from 27 December 2022 (public domain) and US National Address Database hints via Overture (30 September 2026 vintage). Keep any Overture place associations local and unverified. City viewer imagery, municipal documents and listing photography are visual references only. No redistribution rights assumed. The historical marker record credits Devry Becker Jones under CC0. No external images enter the build or repository.
