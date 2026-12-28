# Building forms · Manhattan pilot 2 · 27 December 2026

**Keep the new rules available for further tests.** The strongest gains on the same 12 buildings came from combining a recognizable silhouette with a plausible street frontage. The next source gap is narrow housing with different porch depths, offset doors and small attic windows. At 315 Princess Anne both art reviewers preferred the former proportions. Hold that shed treatment for review.

This is an offline Blender 5.2 study using the existing R9 kit. No adopted IDs, editable Blender assets, Unreal maps, materials or collision changed. [Pilot 1](../manhattan/README.md) supplies the control. Its 12 placement lists, original ID order and observation notes are checked by [compare.py](compare.py). These 12 were already known during development. A later check also found 407 William in an earlier Phase 4B study. Treat these results as a retest.

## Transfer

The source library grew from 10 to 31 distinct local example IDs, including rough studies and parts of detailed buildings. No test ID is in that library. An example can inform several features. Counts below overlap.

- [Storeys](storeys.py) uses [13 examples](floor_examples.json) for floor heights, attic versus full storey, sash spacing and subordinate wings. Seven primary arrangements were used. The full floor counts changed at 1718 College and 400 Princess Anne. Two rear wings step down.
- [Roofs](roof_forms.py) uses [nine examples](roof_examples.json). Eight shapes changed. At 710 Littlepage only the roof finish changed. Roof directions and dimensions are estimates from the same points used for fitting. A low fit error cannot establish that an unseen detail is correct.
- [Storefronts](storefronts.py) used five different treatments and four entrance shapes. At 2105 Princess Anne, evidence did not support a display. The screened entrance remained. A paired shopfront has one functioning approach even where other recesses are suggested.

## Design range

[Shop studies](range_study.py) applied all [14 configurations](storefront_examples.json) to a common 12 m façade. Ignoring names, UVs and color, 14 distinct geometries remained. The five entry forms are flush, square, splayed, stepped and island. With no named style, 32 seeds per 8 m frontage gave six families with a centered entrance, seven offset and eight in total. Other designs need compatible evidence or dimensions. This does not estimate their regional frequency.

[House studies](house_study.py) use a common 9 × 12 m plot, flat ground and synthetic roof samples. A separate width test put the door in each of three bays on 6.5, 8 and 11.5 m fronts. All 45 drafts could be assembled. Of those, 33 kept every requested feature.

| House source | 6.5 m | 8 m | 11.5 m | Limiting detail |
| --- | ---: | ---: | ---: | --- |
| Foursquare | 0/3 | 3/3 | 3/3 | Porch, shutters and dormer |
| Front gable | 0/3 | 0/3 | 3/3 | Attic pair, then porch |
| Side gable bungalow | 3/3 | 3/3 | 3/3 | None in this test |
| Brick bungalow | 0/3 | 3/3 | 3/3 | Grouped dormer |
| Cape Cod Revival | 3/3 | 3/3 | 3/3 | None in this test |

The housing fixtures test what the kit can represent when explicitly directed. The seven additional roof studies use real mapped footprints. The 407 Herndon bungalow appears once in each exercise.

## Independent review

Astra and Opus 5.6 high each saw 12 pairs in independently shuffled order. They judged appearance before comparing against the same aerial notes. Reviewers repeated the blind procedure with fresh sessions after a correction pass. The second round compares the corrected models against Pilot 1. Counts are preferences for Pilot 2 / ties / Pilot 1.

| Review | Astra art | Opus art | Astra resemblance | Opus resemblance |
| --- | --- | --- | --- | --- |
| First | 5 / 1 / 6 | 3 / 3 / 6 | 10 / 2 / 0 | 9 / 3 / 0 |
| Corrected | 10 / 1 / 1 | 7 / 4 / 1 | 8 / 4 / 0 | 9 / 3 / 0 |

Changes included better gable joins, a lower dormer, divided lights, more room between upper windows and fascia, and deeper storefront returns. Both reviewers preferred the revised artwork on seven buildings and Pilot 1 on one. Both tied 2101 Fall Hill. Their remaining split votes each favored the new version or a tie. Repetition remains in porch posts, windows, doors, blue glass and large blank walls. The long side at 422 William still lacks documented side entrances. The likely end entrance at 301 Lafayette is unresolved.

The 12 buildings moved from 37,368 to 41,436 triangles and 1,267 to 1,371 placements. The stepped frontage at 400 Princess Anne accounts for 1,634 additional triangles on that building. These are offline counts. No runtime performance was measured.

The weekly Codex meter moved from 14% to 16% used. Through 18:29 UTC the coordinator and workers logged about 1.25 million fresh input plus output tokens and 96.9 million cached input tokens. The two Opus reviews used another 84,733 fresh input, cache-write and output tokens and 96,560 cache reads. This includes research, toolkit changes, review and corrections. The unattended generator itself does not call a model.

## Local inputs and checks

Original project models supply the parts. See the three example files, the [geographic source notes](../../../../data/README.md) and [Pilot 1 provenance](../manhattan/README.md). The mapped studies reuse VGIN Q4 2026 footprints and Q3 2026 streets (CC0), USGS 3DEP Northern Virginia survey 2 of 27 December 2022 (public domain) and notes from 32 city obliques from 2025–26 reviewed on 27 December 2026. The five illustrative housing forms draw on the city’s [Historic District Survey](https://www.fredericksburgva.gov/DocumentCenter/View/1282/Historic-District-Survey?bidId=), figures 154, 155, 160, 161 and 163 on printed pages 125–130. Historic appearance is a design cue. No outside images or textures are distributed with the study.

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

[views.py](views.py) renders the same camera and light for each comparison. Run it from an empty background Blender session. The shop study uses the shared wall to determine framing even with projecting awnings.
