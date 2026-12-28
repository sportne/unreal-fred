# Narrow houses and porch variations

This third [house study](../manhattan2/README.md) tested a small expansion of the existing parts library on 27 December 2026. The models are offline drafts. Market Square, R8i, collision and the playable streets are unchanged.

## What improved

- We recorded [14 additional examples](local_examples.json) including seven fronts under 7 m. The six suitable for direct comparison all improved visually and against the notes according to both reviewers. Both sides used the same host, street orientation and palette. The examples helped design the rules, so this result measures what the generator can express. The other eight had multiple entrances, a passage, a protected or unsuitable host, missing wall data, a neighbor overlap or an incomplete approach.
- We reran the original 12 against their exact Pilot 2 drafts. Two reviewers preferred the aligned bays at 315 Princess Anne and the finished hip porch at 2101 Fall Hill. At 521 Willis the smaller hip keeps a second window but partly obscures the door from an angle. Keep it for review. Both preferred the old shed canopy at 1718 College. A general clearance check now rejects a cramped inferred gable there. The final set has **three changes and nine identical drafts**. All original door positions remain fixed. Five shops and one uncertain building were outside the house rules.
- Five templates at 6.5, 8 and 11.5 m, each with a left, center and right entrance, kept the requested features together in **45 of 45** combinations, up from 33. The narrowest width went from 6 to 15 and the middle width from 12 to 15. The door snaps to a bay in both versions. This tests fit. Predicting the features of an unfamiliar address is a separate question. A 5.2 m hip still fails the dormer clearance check.
- Approximate triangle totals rose from 20,582 to 23,206 across the six source houses and from 41,436 to 42,500 across the original set. No performance benchmark was run for these drafts.

Astra and Claude Opus 5.6 independently scored 20 shuffled comparisons before the College correction. Each saw elevations, obliques and an entry or roof detail before receiving written observations. On the original set, Astra favored two revisions, two earlier drafts and eight ties for art. Opus favored three revisions, one earlier draft and eight ties. For fidelity Astra called all twelve ties and Opus chose one revision and eleven ties. Both preferred the two illustrated 6.5 m templates. The larger gain is variety in plausible houses. Identifying the correct details for other addresses still requires evidence.

**Usage.** Across this pilot, independent reviews, disk cleanup and playtest changes, Codex used about 1.40 million uncached input and output tokens, plus about 103 million cached input tokens. The rounded weekly meter went from 16% to 20% used. Opus used 54,348 tokens including cache writes and output, plus 60,843 cache reads. These combined totals do not measure marginal cost per house.

## How it works

[The generator](pilot3.py) uses [opening rules](narrow_examples.json) and [porch forms](porch_shapes.json). It lays out openings per floor, fits the roof, checks supports and applies small details. On a confirmed porch it may borrow a compatible roof, support style, rail or bracket from a similar local example. It never borrows a door position. Ambiguous entrances stay put. Site conflicts keep the previous draft.

Two documented doors moved on the source houses. At 513 Caroline the projected approach reached the R2 brick sidewalk on the adjoining tile. At 1513 Prince Edward it reached asphalt with an 8 cm step and a steep shoulder. [The terrain screen](apron.py) measured a 23% maximum grade on the sampled approach. Check it in context before installing anything. The observed gambrel at 1513 and hip at 1615 Charles remain unresolved. Repeated doors, flat siding and blank side walls still limit variety.

## Local replay

The [source notes](local_examples.json) record provenance, dates, uncertainty and reuse for each example. Retain descriptions and original geometry only. The [existing source terms](../r11/README.md#sources-and-use) apply. The study uses the local R2 surface readbacks, R3 grades, R9 kit, R11 fits and earlier pilot data.

```powershell
$p = 'tools/regional/buildings/manhattan3'
python -B -m unittest discover -s $p
python -B "$p/replay.py" verify
python -B "$p/study.py"
```

For a fresh run with those inputs, use `pin`, `prepare` and `run` in that order before `verify`. [render3.py](render3.py) draws matched Blender views, for example `blender --background --factory-startup --python "$p/render3.py" -- extra front angle entry roof`. This comparison needs no additional Unreal project.
