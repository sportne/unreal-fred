# Shared façades and roof forms

Three offline Blender studies based on the [Manhattan method](../../rollout/city-recreations-2026-12.md#what-to-borrow-from-manhattan) from 27 December 2026 used the R9 kit. Treat the twelve test sites as development examples. The initial [selection](sample.py) took six eligible residential and six commercial leads from the R11 inventory. Six earlier candidates failed terrain, roof, access or overlap checks, and 407 William also appeared in a Phase 4B study.

## What transferred

- [House examples](house_examples.py) include the hand fits at 207 Amelia and 1100 Caroline, plus the directed studies at 1106 and 704 Princess Anne and 1702 Charles. [houses.py](houses.py) groups windows, sizes shutters, chooses hood and porch spans and adjusts posts, piers, eaves and gable trim.
- [Shop examples](shop_examples.py) use our 3L Jewel Box, Raven Hi Fi, William Street deli, Oldies But Goodies and Court of Shoppes. Their inexpensive counterparts use level walls matched by width. [shops.py](shops.py) cuts a wall for display bays, cases, transoms, fascia and an entrance. Returns can be square, stepped, angled, nearly flush or arranged around a central display. One doorway is functional in the design. Lettering and merchandise stayed specific to the originals.

Refresh texture scale on every resized wall strip and reveal. At Court of Shoppes a strip inherited the original wall mapping. Keep intentionally fitted sign panels separate.

[pilot.py](pilot.py) used hand-coded cues from 32 city views. Both reviewers favored the shared designs on eight fronts and each preferred four for resemblance to the notes. The four changed shops all used a 1.16 m angled recess. At 301 Lafayette an awning conflicted with display openings. Evidence at 2105 Princess Anne did not justify a shopfront. Both versions missed the dormers at 1718 College and the upper floor at [400 Princess Anne](https://www.fredericksburgva.gov/DocumentCenter/View/25922/08222023?bidId=#page=106).

## Design range

Pilot 2 varied [storeys](../manhattan2/storeys.py), [roof profiles](../manhattan2/roof_forms.py) and [shop entrances](../manhattan2/storefronts.py). See the [floor](../manhattan2/floor_examples.json) and [roof](../manhattan2/roof_examples.json) examples. All [14 shop designs](../manhattan2/storefront_examples.json) fit a 12 m wall with flush, square, splayed, stepped or island entries. Paired displays still share one checked approach. The long wall at 422 William lacks documented side entrances.

[House studies](../manhattan2/house_study.py) use a common 9 × 12 m plot, flat ground and synthetic roof samples. A separate width test put the door in each of three bays on 6.5, 8 and 11.5 m fronts. All 45 drafts could be assembled. Of those, 33 kept every requested feature.

| House source | 6.5 m | 8 m | 11.5 m | Limiting detail |
| --- | ---: | ---: | ---: | --- |
| Foursquare | 0/3 | 3/3 | 3/3 | Porch, shutters and dormer |
| Front gable | 0/3 | 0/3 | 3/3 | Attic pair, then porch |
| Side gable bungalow | 3/3 | 3/3 | 3/3 | None in this test |
| Brick bungalow | 0/3 | 3/3 | 3/3 | Grouped dormer |
| Cape Cod Revival | 3/3 | 3/3 | 3/3 | None in this test |

## Narrow houses

Pilot 3 used [14 local examples](../manhattan3/local_examples.json), including seven fronts under 7 m. Both reviewers preferred all six directly comparable fits. The houses helped shape the rules. All 45 width and door combinations above retained their features, but a 5.2 m hip still failed dormer clearance. Keep the aligned bays at 315 Princess Anne, the hip porch at 2101 Fall Hill and the earlier shed canopy at 1718 College. At 521 Willis the smaller hip partly obscures the door from an angle.

[The generator](../manhattan3/pilot3.py) uses [opening rules](../manhattan3/narrow_examples.json) and [porch forms](../manhattan3/porch_shapes.json). It lays out openings per floor, fits the roof, checks supports and applies small details. On a confirmed porch it may borrow a compatible roof, support style, rail or bracket from a similar local example. It never borrows a door position. Ambiguous entrances stay put. Site conflicts keep the previous draft.

Two documented doors moved on the source houses. At 513 Caroline the projected approach reached the R2 brick sidewalk on the adjoining tile. At 1513 Prince Edward it reached asphalt with an 8 cm step and a steep shoulder. [The terrain screen](../manhattan3/apron.py) measured a 23% maximum grade on the sampled approach. Check it in context before installing anything. The observed gambrel at 1513 and hip at 1615 Charles remain unresolved. Repeated doors, flat siding and blank side walls still limit variety.

## Local verification

**Pilot 1**

From the repository root with the R11 caches, grade reads, stock exports and current pilot inputs available, run `python -B -m unittest discover -s tools/regional/buildings/manhattan` and `python -B tools/regional/buildings/manhattan/pilot.py test`. The second command checks the original lock and compares the replay to the first result. Run Blender in background as in [render.py](render.py). For a new study use a new selection and fresh observations before freezing it. The current study's local evidence, scene drafts and gallery are temporary.

**Pilot 2**

Run from the project root with the local R9, R11 and Pilot 1 screening data available. Review drafts and renders under `Saved/regional-rollout/Manhattan2` and the local gallery under `docs/regional-rollout/Manhattan2` are temporary.

```powershell
$p = "tools/regional/buildings/manhattan2"
python -B "$p/compare.py" pin
python -B "$p/compare.py" run
python -B "$p/compare.py" verify
python -B "$p/range_study.py" displays sources sampler
python -B "$p/house_study.py" --widths
python -B -m unittest discover -s "$p"
```

[views.py](../manhattan2/views.py) renders the same camera and light for each comparison. Run it from an empty background Blender session. The shop study uses the shared wall to determine framing even with projecting awnings.

**Pilot 3** uses the R2 surface readbacks, R3 grades, R9 kit, R11 fits and earlier pilot data.

```powershell
$p = 'tools/regional/buildings/manhattan3'
python -B -m unittest discover -s $p
python -B "$p/replay.py" verify
python -B "$p/study.py"
```

For a fresh run with those inputs, use `pin`, `prepare` and `run` in that order before `verify`. [render3.py](../manhattan3/render3.py) draws matched Blender views, for example `blender --background --factory-startup --python "$p/render3.py" -- extra front angle entry roof`. This comparison needs no additional Unreal project.

## Sources

**Provenance.** VGIN Q4 2026 footprints and Q3 road centerlines (CC0), public-domain USGS 3DEP Northern Virginia survey 2 (27 December 2022), US NAD address hints (30 September 2026) and local screening hints from Overture Places (18 November 2026 release). City obliques from February 2025 and January–March 2026 were viewed privately on 27 December 2026. No viewer imagery or business listings entered the build. Earlier 3L models use the project's [source notes](../../../../data/README.md).

The five illustrative housing forms draw on the city’s [Historic District Survey](https://www.fredericksburgva.gov/DocumentCenter/View/1282/Historic-District-Survey?bidId=), figures 154, 155, 160, 161 and 163 on printed pages 125–130. Historic appearance is a design cue. No outside images or textures are distributed with the study.

[Local example records](../manhattan3/local_examples.json) document individual dates, uncertainty and reuse. Retain descriptions and original geometry only.
