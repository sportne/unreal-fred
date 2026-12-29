# R12B · First neighborhood

This page records the original R12B decision. [Ring](../Ring/README.md) preserved these 47 upgrades and recovered nine original exceptions. [Arc](../Arc/README.md#continue-the-neighborhood) selected four more, bringing Core to 60 of 100. See the [recovery queue](recovery.md) for the remaining 40.

**Keep 47 upgrades in the local playtest. Continue under review on ordinary gabled and hipped houses.** The 100 addresses were selected before looking at the imagery. Fifty-three retained their earlier models in R12B. Market Square and R8i are unchanged. This was a local Windows Development build of `L_RegionalStream` with the [developer menu](../../../../../Plugins/FredDevMenu/README.md).

## What changed

| Stage | Sites | Result |
| --- | ---: | --- |
| Locked sample | 100 | Nearest unfamiliar playable addresses on 17 streets, roughly 232–509 m from Market Square |
| Eligible after automatic checks | 73 | 9 porch conflicts, 8 footprint conflicts, 5 survey failures and 5 path issues |
| Compared in the game | 59 | Withdrew 4 wrong entrance orientations, 4 distinctive forms, 3 failed approaches, 2 uncertain uses and 1 screened front |
| Kept after street review | 47 | Withdrew another 12 after comparing the game with the reference notes |

These are ordinary house **candidates**. Their use was inferred from the inventory. Sixty-two carried an older workshop flag. Sixty-six had linked structures around them, 110 parts altogether. The 100 addresses count once each, including the exceptions.

The unguided run exported 77 drafts. With aerial guidance, 73 exported. The two runs accepted different sites. After one shared correction pass and review, the 47 kept houses differ from their unguided proposals in 10 floor counts, 20 roof choices and 26 porch treatments. These changes overlap. The reviewed meshes cover 13 streets with 123,064 triangles. They alter nine shared near meshes.

## What the review means

One independent reviewer saw each pair in randomized order. Opus 5.6 high reviewed 20 pairs and two Astra 6.3 high reviewers split the other 39. They compared walking-height game captures with **written aerial observations**. They did not see the generators or the original photos. This measures preference and agreement with those observations. It does not establish independent recognition by residents.

- The reviewers preferred the new model in **57 of 59** pairs. Of the 59 drafts, 28 were close fits, 30 partial and one poor. We kept the 28 close fits and 19 partial improvements. We did not count the partials as clear likeness passes.
- Nine drafts were flagged for potentially serious issues. A clearer street angle and a roof view resolved the foreground obstruction at 1101 Douglas. It has the hip roof and right stair. Its porch remains short. The other eight were withdrawn. We also withdrew the two less favored fronts, the poor color match at 1303 Caroline and the mostly blank upper wall at 606 George.
- At 307 Fauquier and 610 Prince Edward the previous terrain cut through lower openings. The replacements clear the slope. At 322 Wolfe the changed house clears grade, but the neighbor at 324 retains the earlier defect. See [recovery](recovery.md).
- Of the 47 kept, 46 floor counts followed an explicit reading. At 406 Fauquier the count is estimated. Eight sites had an observed entrance position. The entrances face the observed front, with approximate lateral placement. The other 39 depend on steps, porch location or a procedural fallback. A small set of input matches cannot certify 90% orientation accuracy across town.

| Roof identified in the reference | Attempted | Kept | Close likeness |
| --- | ---: | ---: | ---: |
| Hip | 22 | 15 | 9 |
| Side gable | 32 | 16 | 10 |
| Front gable | 25 | 12 | 8 |
| Flat | 16 | 3 | 1 |
| Gambrel | 1 | 0 | 0 |
| No reliable roof reading | 4 | 1 | 0 |

**Implication for R12C.** The 80% target was missed. An individual roof label is a poor predictor when a retained porch screens the front or an attached row needs to be treated as one composition. Favor simple detached houses with a clear street edge. Retry common blockers alongside new streets. Count recoveries separately. Leave complex rows and distinctive roofs in the queue until their defining features can be represented. No GTX benchmark or map promotion was part of R12B.

## Verification

The packaged player reached 46 doors from the sidewalk and one from the yard. At 321 Wolfe the character also crossed from the road over two adjacent terrain meshes. All 48 round trips passed at both 1.5 and 4.5 m/s, **96 round trips** in all. The exterior check ends at each closed door. All 47 doors and 508 ground-floor windows cleared the sampled surfaces across each opening. Minimum clearances were 8 cm from terrain to door, 1.2 cm above the landing and 40 cm from ground to window.

A fresh level load verified 1,245 tree trunks and 1,465 neighboring roofs. All 5,339 spatial actors retained their original cells. The 47 surviving meshes matched the reviewed versions byte for byte. Across six matched Market Square controls, the largest mean absolute channel difference was 0.0262 out of 255. No visible change to the original block was found.

The [ledger](outcomes.json) includes both the packaged transfer and the final handoff. The 26 explicit withdrawals are marked `revert`. After review the 27 automatic failures were also recorded as `hold` to keep them out of future runs until someone revisits the address. This changes the transfer metadata. A clean export from the saved controls reproduced all 47 house binaries, all nine other affected mesh binaries and their ownership plans exactly.

## Evidence and effort

[Fredericksburg Parcel Viewer · example pin at 1107 Caroline](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30506532&x=-77.46025496). The team viewed EagleView aerial imagery in the city viewer, recorded original descriptions for all 100 pins and took a second look at 14 uncertain sites. Ninety-nine readings date from January–March 2026. The 601 Sophia view is from 26 February 2025. The observations have 76 high and 24 medium identity ratings. Dates and directions are per address. Imagery is visual reference only. No viewer images, tiles or derived photographic textures enter the asset files.

The first inspection took about 14 minutes of wall time with three agents working in parallel. Rechecks took about five minutes. Through 17:34 UTC on 28 December 2026, Codex recorded 1,660,447 tokens excluding cache reads, about 35,329 per accepted address. This includes the other 53 attempts, research, reviews, tooling, tests and coordination. Opus used 65,661 additional tokens excluding cache reads. The shared weekly Codex meter moved from 26% to 34% used, or about 0.17 percentage points per accepted address. This exceeds the 0.10 goal. The meter is rounded and includes concurrent account activity, so this is an interval estimate.


## Repeat or extend the selection

Use desktop Python, the [local geographic inputs](../../../../../data/README.md) and the [house staging inputs](../README.md#recheck-locally) from the repository root. The original imagery is unnecessary for replay. Each stable owner has a [ticket](batch.json), [observation and editable controls](readings.json) and [outcome](outcomes.json). The [decisions](decisions.json) hold all 53 exceptions. The earlier trial is excluded by its ordered IDs. Its 15 experimental houses are not part of this selection.

The commands below start from an empty R12B working directory. They copy the small text inputs once, then build the accepted set. If you already have a working selection, use the [incremental process](../pipeline.md) with that selection. Keep reading edits with the relevant house and preserve deliberate withdrawals.

```powershell
$env:FRED_NEIGHBORHOOD = 'R12B'
$tools = 'tools/regional/buildings/production'
$run = 'Saved/regional-rollout/R12B'
$inputs = "$run/inventory/Core"
if (Test-Path -LiteralPath $inputs) { throw 'Existing selection. Check active work first.' }
New-Item -ItemType Directory -Path $inputs | Out-Null
foreach ($file in @('batch.json', 'readings.json', 'decisions.json')) {
    Copy-Item -LiteralPath "$tools/Core/$file" -Destination "$inputs/$file"
}
python -B "$tools/inventory.py" --name Core --fresh --zone playable --limit 100
python -B "$tools/run.py" Core
python -B "$tools/clearance.py" "$run/live"
```

For a new disposable project, use the [staging commands](../README.md#recheck-locally) from `stage.py seed` through `stage.py audit`. Then run `python -B tools/regional/buildings/rehearsal/walk.py` and repeat with `--full`. Keep `FRED_NEIGHBORHOOD` set to `R12B` throughout. A successful cook replaces the single local playtest. Verify the packaged results before retiring the scratch project. Clear the environment variable when switching back to the older trial.

Establish this unchanged baseline before changing a decision. The exporter can only check a release against a previous receipt. Verify the accepted IDs and mesh hashes against [outcomes.json](outcomes.json). To retry one address in the working selection, change its decision to `draft`, record the reason and include `--replace VGIN:…` in the cumulative export.

For a new selection, [exclude every active batch](../inventory.md), including holds. Include all those batches in the cumulative export. Count recoveries separately.
