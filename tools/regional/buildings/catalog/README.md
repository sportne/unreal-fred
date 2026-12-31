# Fredericksburg building development set

**27 December 2026 · 48 buildings on 20 streets in the playable area.** [Tool inventory and gaps](capabilities.md) · [26 houses](houses.json) · [22 shops, larger buildings and civic sites](urban.json)

The [first two shops](../storefronts/README.md) and [four houses](../residential/README.md) now share a site frame, opening observations, wall panels, placement format and comparison tools. Each family interprets its own roof and entrance settings. A person still needs to interpret the evidence and select a form. The regional roof tool cannot yet fit a mansard to 402 Hanover.

We selected recurring features in different settings, including quiet streets, altered buildings, small roadside businesses and a few difficult landmarks. This is a development set, deliberately weighted toward architectural differences. Its mix and success rates do not describe the whole city. No buildings were installed or changed.

## First two shops

**1216 Caroline (U04) and 415 William (U03)** both produced a basic draft with access toward the named street. They also have [earlier façade studies](../r11/README.md#reference-assisted-facades) and [evidence for different storefronts](../r11/frontage_sources.md). That makes them economical starting points.

- At 1216 the mapped recess already goes about 0.77 m behind the two display bays. Put the door there once. An earlier study moved it off the display wall. Preserve the two upper windows and the side passage.
- At 415 the three-story front hides a much lower rear. Use a deeper shop entry and a projecting cornice. The entrance offset remains uncertain.
- Study the square turns at [212 William](../../../phase3l/william.py#L376) for adjustable case depth, returns and base height. Its dimensions are estimates. Distinguish a transom above the door from one spanning the displays. Keep the jewelry, signage and exact proportions local.

Pilot 2 already used 1216's window spacing in [a canopy variation](../manhattan2/storefront_examples.json#L38) and [the central-entry design](../manhattan2/storefront_examples.json#L73). The shared shop generator now uses each actual site outline. It takes the existing recess once at 1216 and fits a deeper entry at 415.

**Comparison completed.** [Results and limitations](../storefronts/README.md) cover the previous reference-assisted R11 models, Light and Detailed. Both new versions share evidence, layout and grade. The no-photo fit below remains a separate diagnostic.

## Four residential examples

The [residential study](../residential/README.md) covers H01, H11, H19 and H20. It exercises offsets between party walls, a projecting room with grouped windows, a porch wrapped around a corner, a recessed porch with an arched entrance, clipped ends and a gambrel with a broad dormer. Keep these four and their separate porch outlines in the development set.

## Where the baseline tools stop

We matched the [R3a inventory](../../../../Art/World/R3a/README.md) and regional plans, then ran [the existing R11 fit check](../manhattan/sites.py#L95) in memory for all 23 eligible buildings. It used the mapped shape, neighbors, local ground and LiDAR without the catalog's architectural clues. Results refer to this baseline. A previous study may have fitted more using manual observations.

| Result in the records | Houses | Urban | Interpretation |
| --- | ---: | ---: | --- |
| `draft_road` | 7 | 6 | All 13 road targets also passed the [plan clearance check](../r11/batch_fit.py#L325). No sidewalk connection, traversability or likeness verified. |
| `draft_yard` | 5 | 0 | A basic shell with a yard approach. Street access remains uncertain. |
| `held_*` | 4 | 1 | Neighbor overlap at H02 and H17, entrance grade at H08, plan shape at H12, sill grade at U13. |
| `no_walls` | 3 | 1 | Footprints exist, but the simple shells lack ordered wall edges for placing openings. |
| `workshop` or `small` | 5 | 3 | Earlier screening bypassed seven workshop proxies and one small building. These labels describe model choices, not verified uses. |
| `reference` | 2 | 11 | Existing work, protected groups or a prior control. Study without replacing. |

**18 drafts, 5 holds and 25 outside the trial.** A passing draft at 1513 Prince Edward still lacks the documented gambrel. Four residential examples carried the workshop label, including 1307 Prince Edward and 911 Marye. A narrow, numbered house at 511 Caroline fell below the size screen. These are reasons to revisit individual classifications before widening production. They do not justify treating every workshop or shed as a dwelling.

## What to extract

Each building has one primary study below. The `compare` field links to another useful contrast, sometimes across studies. Numbers refer to the two linked source files.

| Study | Buildings | What should vary |
| --- | --- | --- |
| Recessed and corner shops | U01 212 William, U03 415 William, U04 1216 Caroline, U19 214 William, U21 900 Caroline, U22 1010 Charles | Let the door, base, display returns and transom move independently. Turn a second street face without inventing an entrance. |
| Small fronts and multiple doors | H01 513 Caroline, H02 210 Princess Anne, H03 513 Amelia, H23 703 Prince Edward, H24 511 Caroline, H25 1606 Charles | Count bays by floor. Separate a gated passage, two doors under one porch and a single double-leaf door. |
| Porches and outdoor rooms | H04 710 Bunker Hill, H11 400 Hanover, H16 409 Pitt, H17 1413 Prince Edward, H18 1307 Prince Edward, H26 309 Fauquier, U12 515 Princess Anne | Inset, return, depth, brick piers, post profile and visibility of the door from both sides. |
| Upper floors and slope | H05 1403 Caroline, H07 426 Germania, H08 133 Caroline, U06 100 Hanover, U18 2501 Fall Hill | Change footprints, siding, decks and projecting bays by floor. Step exposed foundations and fit each entrance to its own grade. |
| Roof breaks and usable attics | H06 207 Amelia, H10 712 Kenmore, H12 402 Hanover, H19 918 Marye, H20 1513 Prince Edward, H21 911 Marye | Lower wings, dormers, clipped gables, mansard and gambrel silhouettes. Distinguish an attic from a full row of windows. |
| Gable detail and projecting bays | H13 1100 Prince Edward, H14 1518 Caroline, H15 808 Weedon | Vary bay projection, facets, bracket spacing and gable infill. Treat the round tower as an exception until it recurs. |
| Low profiles and broad glazing | H22 900 Sunken, U05 410 William, U09 2200 Princess Anne, U14 600 Princess Anne, U20 1500 Emancipation | Change canopy width, eave depth, window grouping and finish around a corner. A counter is different from a door. |
| Long elevations and wings | U07 401 Princess Anne, U08 1901 Augustine, U10 1700 Caroline, U16 2300 Fall Hill, U17 2301 Fall Hill | Repeat a bay around a court or wing. Vary infill, unbroken wall length, window bands and corner endings. |
| Arches, porticos and deep openings | H09 307 Caroline, U02 907 Princess Anne, U11 200 Lafayette, U13 525 Princess Anne, U15 600 Sophia | Fit the opening to its local axis and wall depth. Distinguish fanlights, an arcade, a portico and open parking decks. |

## Evidence and later evaluation

- Each record holds its project ID, address, design lesson, evidence, uncertainty and a checked interior point in latitude, longitude order. The [viewer procedure](../../../../practices/references.md#mark-the-right-building-in-an-oblique-view) explains how to place a pin. Check neighbors and the view date before treating a historical feature as current. A pin locates the building, never the door.
- The `date` may be a capture, publication, listing, receipt or review date. Read `basis` with it. Local `#VGIN` suffixes identify records to look up inside JSON. Architectural descriptions are for reference. Use original geometry and retain no publisher photos. [Source terms](../r11/README.md#sources-and-use) apply.
- The sites are 44 primary mapped buildings and four authored Market Square buildings. We checked aliases, parent identities and footprints. The adjacent [212 and 214 William](../../../phase3l/william.py#L460) designs have separate authored identities in a combined source row. Their rounded outlines overlap slightly along the shared wall. At 214 the model shows two entries. The [city directory](https://www.fredericksburgva.gov/DocumentCenter/View/5167/2015-MS4-Report?bidId=#page=89) confirms the address only. The second door still needs visual confirmation.
- None of the [original twelve](../manhattan/README.md#narrow-houses) are included. They are regression examples after repeated tests. This set deliberately includes earlier sources. We reserved the 1000 block of Winchester, 500 block of Sophia and 300 block of Wolfe for transfer testing. Milestone 5 used eight buildings on these streets and two others. Exclude the [ten cases](../transfer/sample.json), their aliases, parent groups, linked parts and overlapping outlines from future unseen sets. Include the contested projection at 518 Sophia and its inventory parent at 516.

The [Manhattan research notes](../../rollout/city-recreations-2026-12.md#what-to-borrow-from-manhattan) explain the underlying method. The [urban study](../urban/README.md) covers U05, U06, U13 and U22. Keep the four associated outlines (VGIN 2317225, 2317232, 2317270 and 2317275) with their hosts when excluding development sites. The [transfer study](../transfer/README.md) records the frozen controls, fitting effort and independent judgments.
