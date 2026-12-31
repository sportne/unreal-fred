# R11 façade research and fitting tools

The December 2026 trials used the R9 kit and the R8i region. These drafts stayed separate from installation. See the [screening results and Unreal comparison](../../rollout/R11.md), [original exception queue](rollout_queue.json) and [current production guide](../production/README.md).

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

The 2,648 priority records use primary zones only. Twenty-three original centers missed their source outlines. A pin can miss the source even when the modeled outline contains it. Check both, including after rounding. Keep multiple address hints and uncertain identities separate from observed doors.

## Two-house kit trial

[fit.py](fit.py) used existing D and R9 parts for both houses. Keep these hand fits as controls. At Amelia two opposed shed panels meet the full-height cross wing. The hood and tread position are estimates. At Caroline a shallow hip covers a wraparound porch. Check the short main ridge, stretched shingles, west shed, arched glazing, entrances, chimney and north balcony before placement.

[Verification](trial.py) checks transforms, stock meshes, finishes, UVs and three rays per reveal. Those rays missed a post partly covering a window. Moving the post 48 cm cleared the full opening in projection. A projecting cornice crossed a neighbor. Check the whole opening and surrounding solids as well as the center.

For the local study, run `python -B tools/regional/buildings/r11/fit.py` against the pinned plan and local R9 kit transfer. Use `seed` only when the scene is absent. Edit the saved scene thereafter. Verification flags artist edits.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/regional/buildings/r11/trial.py -- verify
```

Keep `Amelia.blend` and its swatches together in `Saved/regional-rollout/R11/fit/`. For each scratch scene below, use `seed` only when absent and `verify` thereafter. Run scripts from the project root with the `tools/regional/buildings/r11/` prefix. Run `python -B -m unittest discover -s tools/regional/buildings/r11` for offline checks.

## Automatic fit trial

1. Align to the inherited front edge and [cover the outline](massing.py) with rectangles. Estimate a shared eave, floor count and flat, gable or hip profiles from 3DEP. Retain explicit flags on unsupported secondary roofs. A side extension can have a different height in reality.
2. [Assemble stock parts](assembly.py) with recessed openings, a terrain-tested entry and an inset porch only where a projection and low returns support it. Check neighboring outlines from regional02 and the 4C inventory. The latter adds nearby exclusions at six new sites.
3. [Inspect the transformed meshes](inspect_fit.py), then reopen and check the saved scene. Report roof height from the uppermost projected roof triangles including porch roofs, on common samples at least 35 cm inside the outline and over 2.2 m above ground. These returns can include trees and walls. The full fit uses the same points it scores.
4. [Refit five times](stability.py), omitting a different fifth of returns each time. Compare omitted heights with the existing fixed flat baseline. Report incomplete runs separately. Consistency measures the primary roof type, axis, ridge fraction and floor count. These refits test sensitivity within a site. They do not independently verify the architecture.

[experiment.py](experiment.py) assembled both controls and nine of 24 eligible irregular sites. Five beat the flat roof on common samples. Only 2317128 and 2317412 also kept the same main form in all five refits. An offset ridge at Amelia cut median error from 0.62 to 0.26 m compared with a centered ridge. At 2317507 it increased error from 1.19 to 1.41 m. The automatic Caroline porch missed its return.

After the inventory and hand study, run `experiment.py` once, then `stability.py`. Use the Blender command above with `-- seed --auto` or `-- verify --auto` for `Saved/regional-rollout/R11/auto/Automatic.blend`.

## Shared edges, lower wings and corner porches

On 54 sites [small inward adjustments](shared_edges.py) enabled four additional drafts. Reviewers favored one of the four visually. Check source overlaps before assuming a party wall. Inspect the neighboring eaves at 2321759 and 2321763 together.

[Lowering a wing](wings.py) helped 2317418. [Checking both sides](porches.py) recovered the wraparound porch at Caroline. Both features survived three of five refits withholding contiguous strips. The high corner would have buried the older deck by 10 cm. Check grade along both legs and the actual tread width. For C320 use its local origin offset of −1,000 m east and +1,000 m north.

Run `followup.py` with the first study inputs and C320 terrain. Use Blender flag `--next`. In `Saved/regional-rollout/R11/next` inspect `mass` for initial inference and `entry` for revised roof sections, porch and wing decisions.

## Reference-assisted facades

The [four frontage checks](frontage_sources.md) supersede the earlier guesses about building use. Neither storefront was identifiable from geometry alone. The [adapter](facade_parts.py) reads [six hand-coded records](facade_evidence.json). Run `facade_study.py` after the shared-edge trial and use Blender flag `--facade`. A failed retarget or inspection keeps the previous draft.

| Site | Result and limitations |
|---|---|
| 1216 Caroline | The reviewer favored the recessed entrance between two displays. The plan supports moving the door 0.77 m back to edge 1 while keeping edge 3 as the coordinate frame. Stock door color and glazing differ. The passage lacks upper windows. |
| 415 William | The reviewer favored brick, wider displays and a cornice. The stock door looks domestic and should sit deeper. The rear mass remains too high. |
| 1100 Caroline | Grouped windows balance the projecting gable. Two straight-headed triples reproduce the hand model's rhythm. The historic evidence supports only one arched group. |
| 1100 Charles | The reviewer preferred siding visually and brick for fidelity. Brick color is estimated across all walls. Revisit the broad gable and stepped rear separately. |

## Eight unseen buildings

Of 15 candidates [eight qualified](holdout.py). On 26 December 2026 [records and 27 pinned views](holdout_evidence.json) changed five fronts. Only 415 Canal passed provisional review, unchanged. At 410 William the bank read better but still had an extra floor. At 1106 Princess Anne and 1610 Charles a floor was missing. Check massing before spending time on finishes.

Run `holdout.py`, then `holdout_facades.py` with Blender flags `--eight-base` and `--eight-assisted`. To compare the corrected floors, roofs and porches use [hand-coded cues](shape_cues.json), `shape_study.py pass3` and `--shape-pass3`. Confirm separate porch IDs 2317113 and 2321679 before use. The angled bay at 702 Princess Anne and blank side at 1606 Charles need further review.

## Second holdout

The [next eight](fresh.py) used [separate observations](fresh_evidence.json) and [hand-coded cues](fresh_cues.json). All had entrances, yet five showed blank street walls. Only the post office changed shape, losing 1.06 m of eave height. Run `fresh.py select` and `fresh.py replay` after the first holdout, then use `--fresh-base`, `--fresh-assisted` and `--fresh-fitted`.

## Independent fits

[split_study.py](split_study.py) keeps the last valid entrance, tests floors and roof separately and together, then tries optional openings and porches. Use a fresh output directory after the second holdout and Blender flag `--split-revised`. [Frontage cues](split_fronts.json) recovered five entrances but only one full porch. The post office kept its tall hall. At 616 Stuart an approximate 2.4 m lower bound admitted a porch that passed stair and grade checks. Keep both IDs for every presumed porch until the approach and enclosed area are verified.

## Porch silhouettes

[Porch study](porch_study.py) reuses the second eight and the same written evidence. The four new deck estimates follow the street wall and a separately mapped strip corroborated by oblique views. The existing LiDAR checks still flag uncertain heights. Here the kit estimates the height. Each proposed deck rectangle must overlap its strip by at least 90% of deck area. Keep the separate IDs and check the actual building and street together before installation.

The right-offset porch at 1305 Princess Anne, pale porch at 1403 Caroline and railed porches at 1615 Charles and 625 Maury use the shared method. [Three individual trials](porch_special.py) cover the post office, 611 Caroline and 1513 Prince Edward. They use the existing kit with building-specific dimensions. The Prince Edward gable follows the off-center door. Stuart stays unchanged as a control.

Run `porch_study.py` after the independent fits and use `--porches-revised`. A reviewer preferred six new street views and judged all seven changes closer to the notes. The old hood at 611 Caroline better suited the modeled bay. Its actual left projection was missing.

## Porch holdout

The [next eight](porch_evidence.json) produced no shared porch fits. Five street-wall decisions failed, one center approach missed an offset projection and only two reached post layout. Twenty oblique views from March 2026 supported approximate shapes only. The `light_porch` field describes the roof. A null railing observation means obscured.

| Addresses | Why the original method stopped |
|---|---|
| 1110 Sophia, 1204 Prince Edward | Both fixed left posts conflicted with window clearance. At Sophia the four-post pattern cleared all other spans. At Prince Edward both patterns also conflicted with the entry. |
| 1108 Prince Edward, 513 Amelia, 309 Fauquier | Low returns numbered 8/31, 8/25 and 2/64. The first two had returns in all three width bands. Fauquier lacked the middle band. |
| 1114 Prince Edward | Two plausible street walls, at the bay and behind it. |
| 1106 Winchester | A right-biased outline did not match the apparent full-width roof. |
| 1310 Charles | The center approach missed the offset projection. Turning the entrance did not identify the right-hand cover. |

Run `porch_select.py`, then `porch_holdout.py`. Use `--porchtest-base`, `--porchtest-before` and `--porchtest-revised` for original, entrance control and porch attempt respectively.

## Street front and porch retest

[The driver](porch_retry.py) reuses the same eight houses and 20 pinned views. [Street edges and approach sides](porch_approaches.json) are manually coded estimates from those notes. The fitter checks the named road, locates a continuous projection along the street wall and tests the actual door and stair approach against other mapped neighbors. It provisionally omits the matched projection solid from both new drafts while retaining its ID. Confirm what occupies it and check the route in context before any replacement.

All eight yielded conditional fits. Check the main roof over the actual beam at 1106 Winchester, where a lower eave elsewhere gave a misleading limit. Grade shortened the deck at 309 Fauquier from 1.73 to 1.15 m. Four passed art review. Winchester was provisional pending siding and rails. Hold 1114 Prince Edward for its blank bay and gables, 1110 Sophia for conflicting porch area, roof and upper floor, and 1204 Prince Edward for its missing upper floor, brick and separate left entrance.

Run `porch_retry.py` with both previous local drafts present and use `--porchretry-before` and `--porchretry-revised`. Compare with `--porchtest-revised`.

## R11A · Locked validation

Run `validation_select.py`, `validation.py` and `validation_wide.py` in sequence from the project root with the preceding local inputs available. The first command replays the lock before copying [observations](validation_observations.json). Compare the Blender stages `A-base`, `A-revised` and `Aplus-revised`. The only fit correction extended the radius of the neighbor inventory from 12 to 20 m and checked the actual buffered path within that coverage. Merely relaxing the distance test would have missed obstacles. The road center must still be within 25 m.

Only four of eight screened sites proved to be detached houses. The larger search recovered a 12.91 m approach at 1309 Prince Edward. The route at 1510 Winchester was obstructed, and 710 Bunker Hill failed grade. Confirm that the projections at 523 Hanover and 1309 Prince Edward are open.

## R11B single reading

Two independent readings of 32 pinned angles agreed on roof form and front porch presence in all eight cases, floors in seven of seven, finish in five of six and street wall in five of seven. No pair identified the entrance wall directly. Keep [one-shot observations](one_shot.json) separate from address checks.

For local replay, copy the selection, tickets and three base JSON files from Aplus to B. Use the one-shot file as `B/one.json`. Extract only id, name, street, type and verified for each site from the address review into `B/identity.json`. Run `observation.py`. The parser freezes cues before reading the scoring key. For new cases use `observation.request(ticket)`. Use `select_entrance` for a changed door. An address cannot locate a corner entrance. The named road and chosen edge must agree geometrically. Preserve a procedural door on uncertain evidence. Separate changes that leave the opening intact can still proceed.

## R11C · Offline batch

From the project root, run `python -B tools/regional/buildings/r11/batch.py --ids <ordered-IDs.json> --one <observations.json> --identity <address-checks.json> --out Saved/regional-rollout/R11/C/example`. Only IDs and a fresh output folder are required. Pass `--replay <previous-directory> --out <fresh-directory>` to compare all outputs except elapsed times. Use an existing R3a inventory, R11 observer queue, regional source plans, local 3DEP data and the R9 transfer. These trial inputs live outside Git. Replay leaves edited scenes alone.

Read `review.json` for all dispositions. A technical hold keeps the previous building. A missing cue can still yield a kit estimate. The pipeline checks roof support, opening clearance, grade, applied materials, overlapping drafts and ID ownership. Run Blender in background with `--python-exit-code 1 --python tools/regional/buildings/r11/trial.py -- seed --batch <output>/revised` on a new scratch folder, then substitute `verify` to check the saved scene. The [comparison renderer](review_views.py) takes the saved scene, an output directory and a JSON list of reviewed IDs. It reads the original near triangles from the owner mask. An entrance on a different face can leave no visible door in the street view.

On 12 inputs the batch held four sites and drafted eight. Six finishes and one hip roof changed. At 522 Mia and 1071 Winchester a single flat cap would have erased secondary pitches. All entrances stayed in place.

## R11D · Hawke to Pitt

The [block inventory](block_inventory.py) covers Charles, Princess Anne, Hawke and Pitt. Check the [ledger](block_observations.json) for the 14 December snapshot, use evidence, all 47 IDs, 84 oblique views and independent votes. The [coverage analysis](../../rollout/R11.md#what-the-block-demonstrated) distinguishes confirmed homes from queue entries. At 1412–1414 the roof retained a 1.94 m median error despite passing the relative check. Compare absolute heights as well.

## Sources and use

Accessed 26 December 2026. The [R3a receipts](../../../../Art/World/R3a/evidence.json) bind the local inputs. The project uses VGIN 2026 Q4 footprints and Q3 streets (CC0), USGS 3DEP Northern Virginia survey 2 from 27 December 2022 (public domain) and US National Address Database hints via Overture (30 September 2026 vintage). Keep any Overture place associations local and unverified. City viewer imagery, municipal documents and listing photography are visual references only. No redistribution rights assumed. The historical marker record credits Devry Becker Jones under CC0. No external images enter the build or repository.
