# Shared façades on unseen buildings · 27 December 2026

**Offline pilot.** The shared designs improved the look of eight fronts. The evidence for closer resemblance was weaker. Keep the recipes available for further trials. The level, existing assets and adoption decisions are unchanged.

## What transferred

We adapted the [Manhattan study](../../rollout/city-recreations-2026-12.md#what-to-borrow-from-manhattan) to the existing R9 kit. Two agents compared detailed work with inexpensive versions, wrote adjustable assemblies, and replayed them on the examples. This is one round of explicitly written rules. No model training, new stock meshes or external art was involved.

- [House examples](house_examples.py) include the hand fits at 207 Amelia and 1100 Caroline, plus the directed studies at 1106 and 704 Princess Anne and 1702 Charles. [houses.py](houses.py) groups windows, sizes shutters, chooses hood and porch spans and adjusts posts, piers, eaves and gable trim.
- [Shop examples](shop_examples.py) use our 3L Jewel Box, Raven Hi Fi, William Street deli, Oldies But Goodies and Court of Shoppes. Their inexpensive counterparts use level walls matched by width. [shops.py](shops.py) cuts a wall for display bays, cases, transoms, fascia and an entrance. Returns can be square, stepped, angled, nearly flush or arranged around a central display. One doorway is functional in the design. Lettering and merchandise stayed specific to the originals.

[Selection](sample.py) started from 2,648 priority IDs. It excluded known previous trial IDs, parent and address overlap, catalogued imagery links and protected buildings. We set the order for 30 residential and 30 commercial candidates in advance. Commercial leads included offices and corridor proxies. The first six eligible in each group spanned four tiles, with estimated widths of 6–34 m. This tests ordinary fronts with usable addresses and street approaches. It cannot predict citywide coverage.

The first 18 leads included six that R11 could not fit. Three lacked usable terrain samples, one had weak roof support, one lacked a clear graded entrance and one overlapped a neighbor. We replaced them in order before the comparison. Both arms had the same access to neighboring terrain tiles in [sites.py](sites.py). No ineligible site was promoted.

A Luna Low observer identified the 12 from map pins, recorded 32 distinct city obliques and left unseen features uncertain. Seven fronts were partly obscured. The lead translated those notes into a few categorical cues before the test. [pilot.py](pilot.py) froze the evidence, sample, common R11 drafts, code and kit. Both arms share the outline, storeys, roof, existing approach and observations. R11 had its display, broad porch and canopy rules. For small covers with no measured span, the pilot estimates dimensions from the door and wall, using the existing porch machinery where suitable. This compares automatic defaults. An artist could supply those dimensions to R11.

## Results on the 12 unseen sites

Two independent reviewers judged appearance first, then resemblance to the same written observations, using separately shuffled A/B pairs. The reference check cannot establish an exact photographic match.

| Review | Shared preferred for appearance | Shared preferred for resemblance | R11 preferred on either question |
| --- | ---: | ---: | ---: |
| Claude Opus 5.6 High, front | 8 | 4 | 0 |
| Astra Low, front and oblique | 8 | 4 | 0 |

Every remaining vote was a tie. Both chose the same eight for appearance and agreed on resemblance gains at 521 Willis, 1718 College and 407 William. Only the front reviewer favored the resemblance at 400 Princess Anne, only the two-view reviewer at 710 Littlepage.

- Six houses changed. A short porch at 521 Willis and the hood at 1718 College helped. A hood at 517 Willis is plausible but unconfirmed. Two small trim changes made little visible difference.
- Four shops changed. **All four used the same angled entrance** with a 1.16 m setback. The other layouts worked on studied examples. None was independently demonstrated on these unseen sites. The shared design at 407 William makes the business easier to spot, but leaves a shadowed doorway and uncertain tenant width.
- Two sites kept R11 and counted as ties. At 301 Lafayette an awning conflicted with display openings. At 2105 Princess Anne the evidence did not justify a shopfront.
- The inherited box still limits recognition. Both versions miss the dormers and steep gables at 1718 College and the second floor of [400 Princess Anne](https://www.fredericksburgva.gov/DocumentCenter/View/25922/08222023?bidId=#page=106). Prioritize well-supported storeys, main roof shape and entrance type before adding further trim.

| Group | R11 triangles | Shared triangles | R11 part placements | Shared part placements |
| --- | ---: | ---: | ---: | ---: |
| Six houses | 15,876 | 16,584 | 513 | 534 |
| Six commercial leads | 19,542 | 20,784 | 482 | 733 |
| Total | 35,418 | 37,368 (+5.5%) | 995 | 1,267 (+27.3%) |

The shops account for 251 of the 272 additional placements. Unreal can group repeated parts, so placement counts alone cannot predict draw calls or frame rate.

The paired run repeated identically apart from elapsed time. All 25 development tests and 187 R11 tests passed. [Blender renders](render.py) used matched cameras, shared surfaces and light. Additional eye-height pairs included existing regional neighbors on Willis and William. A five-second pass at 521 Willis showed the post crossing the center of the door for about half a second from the side and clearing on approach. Blank neighboring masses and omitted vegetation limit that check. No Unreal installation, collision or frame rate measurement was part of the test.

## Time and tokens

The two rule writers used about 346,000 fresh input plus output tokens combined. This excludes the original artwork. Aerial observation used 207,123 more for the twelve sites, about 17,260 each. Direct application to the prepared drafts took 0.85 s total with no model calls, excluding research, translation, base fitting, rendering and review. The pilot did not time a manual alternative. The cost per finished building and break-even point remain unknown.

At the final gallery check (16:56 UTC), Codex session counters for the lead and seven workers recorded 1,100,418 fresh input and 181,345 output tokens, including the work above. They separately reported 85,037,524 cached input tokens across repeated calls. The rounded weekly meter went from 12% to 14% used. Claude review added 24,847 input, cache-write and output tokens plus 29,641 cache reads. These are session measurements, including setup, design and review. They should not be multiplied by the number of buildings in the city.

## Local verification

From the repository root with the R11 caches, grade reads, stock exports and current pilot inputs available, run `python -B -m unittest discover -s tools/regional/buildings/manhattan` and `python -B tools/regional/buildings/manhattan/pilot.py test`. The second command checks the original lock and compares the replay to the first result. Run Blender in background as in [render.py](render.py). For a new study use a new selection and fresh observations before freezing it. The current study's local evidence, scene drafts and gallery are temporary.

**Provenance.** VGIN Q4 2026 footprints and Q3 road centerlines (CC0), public-domain USGS 3DEP Northern Virginia survey 2 (27 December 2022), US NAD address hints (30 September 2026) and local screening hints from Overture Places (18 November 2026 release). City obliques from February 2025 and January–March 2026 were viewed privately on 27 December 2026. No viewer imagery or business listings entered the build. Earlier 3L models use the project's [source notes](../../../../data/README.md).
