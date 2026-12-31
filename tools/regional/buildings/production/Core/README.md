# R12B · First neighborhood

This page records the original R12B decision. [Ring](../Ring/README.md) preserved these 47 upgrades and recovered nine original exceptions. [Arc](../Arc/README.md#continue-the-neighborhood) selected four more, bringing Core to 60 of 100. See the [recovery queue](recovery.md) for the remaining 40.

| Stage | Sites | Result |
| --- | ---: | --- |
| Locked sample | 100 | Nearest unfamiliar playable addresses on 17 streets, roughly 232–509 m from Market Square |
| Eligible after automatic checks | 73 | 9 porch conflicts, 8 footprint conflicts, 5 survey failures and 5 path issues |
| Compared in the game | 59 | Withdrew 4 wrong entrance orientations, 4 distinctive forms, 3 failed approaches, 2 uncertain uses and 1 screened front |
| Kept after street review | 47 | Withdrew another 12 after comparing the game with the reference notes |

These are ordinary house **candidates**. Their use was inferred from the inventory. Sixty-two carried an older workshop flag. Sixty-six had linked structures around them, 110 parts altogether. The 100 addresses count once each, including the exceptions.

The unguided run exported 77 drafts. With aerial guidance, 73 exported. The two runs accepted different sites. After one shared correction pass and review, the 47 kept houses differ from their unguided proposals in 10 floor counts, 20 roof choices and 26 porch treatments. These changes overlap. The reviewed meshes cover 13 streets with 123,064 triangles. They alter nine shared near meshes.

## Review and checks

Of the 59 walking-height comparisons against written aerial notes, 57 favored the new model. The 47 kept homes included 28 close and 19 partial matches. One clearer angle confirmed that 1101 Douglas had its hip roof and right stair, though its porch remained short. At 307 Fauquier and 610 Prince Edward the replacements cleared terrain that crossed earlier openings. The neighboring issue at 324 Wolfe was resolved in Ring.

Of the 47 kept, 46 floor counts followed an explicit reading. At 406 Fauquier the count is estimated. Eight sites had an observed entrance position. The entrances face the observed front, with approximate lateral placement. The other 39 depend on steps, porch location or a procedural fallback. A small set of input matches cannot certify 90% orientation accuracy across town.

The packaged trial passed 96 exterior round trips, including an extra road approach at 321 Wolfe. All 47 doors and 508 ground-floor windows cleared grade. No visible change appeared in six Market Square controls. The trial measured neither resident recognition nor GTX performance.

The [ledger](outcomes.json) includes both the packaged transfer and the final handoff. The 26 explicit withdrawals are marked `revert`. After review the 27 automatic failures were also recorded as `hold` to keep them out of future runs until someone revisits the address. This changes the transfer metadata. A clean export from the saved controls reproduced all 47 house binaries, all nine other affected mesh binaries and their ownership plans exactly.

## Sources

[Fredericksburg Parcel Viewer · example pin at 1107 Caroline](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30506532&x=-77.46025496). The team viewed EagleView aerial imagery in the city viewer, recorded original descriptions for all 100 pins and took a second look at 14 uncertain sites. Ninety-nine readings date from January–March 2026. The 601 Sophia view is from 26 February 2025. The observations have 76 high and 24 medium identity ratings. Dates and directions are per address. Imagery is visual reference only. No viewer images, tiles or derived photographic textures enter the asset files.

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
