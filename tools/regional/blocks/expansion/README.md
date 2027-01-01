# Fredericksburg, block by block

**R13 and R16 · December 28–29, 2026.** The [installed city](../../baseline/README.md#how-the-block-previews-fit-together) now includes these 271 areas with their final furniture and foliage. The studies below describe the earlier previews, when each group of blocks replaced selected actors in memory. The individually accepted residential count is unchanged.

For the three blocks at the square and the four adjoining ones, see [Caroline and Sophia](../README.md), [Hanover](../hanover/README.md) and [Charles](../charles/README.md). The [baseline](../../baseline/README.md) combines both sides of the streets. The earlier atlas showed one group at a time and could leave the opposite side unchanged.

The atlas can show additions per area and link to the current street inventory. Supply `--inventory docs/regional-rollout/Blocks/street-additions.csv` when publishing with the optional CSV. Count unique placements once, even if two cameras or two runs show them. A flowering crown belongs to its tree. A low plant may be a hedge section or grass clump. The count excludes retained trees and fixtures. A zero beside a wooded site can mean its existing canopy was adequate.

## Coverage

The first H–JS review covered **271 areas and 1,277 matched views**. We checked 7,967 preview exteriors including wings, shelters and outbuildings. Of these, 3,398 have 4,614 address records. The count includes 549 exteriors on the far side of the 200 m margin where a street loop crosses it and 14 local additions. None of these figures represents a count of installed houses.

The first street pass added 1,119 trees, 10,679 lower plants and 2,443 lamps. Only nine areas gained a bench, bin or sign. The city already contained canopy and street objects. Inspect the setting before deciding whether a low count indicates a missing feature. Recheck the station approach, narrow parking islands, summer shade, sidewalk clearance and cuts between lawn and terrain when changing those placements.

The seven earlier street loops A–G and 271 additional review areas H–JS together contain the centers of **8,138 of 8,145** source footprints in the playable area and its 200 m visual margin. All **2,648** R3a priority candidates fall in exactly one area. Count by the `center` in the R3a inventory against the signed street loops using [district.py](../district.py). Filter to `playable` and `scenery200` before counting. Some loops extend beyond the margin. Some close across a bank, field or rail corridor where there is no road.

These are geographic counts. Existing upgrades can stay where they are. A roof outline may describe a porch, a pool or an overlapping survey of the same shelter. At Willis, a row of houses was missing from the survey entirely. See the [exterior notes](exteriors.md) for the handling of those cases.

Seven records fall outside the loops. Keep the existing C320 asset 2319951 and the small ancillary records 2308151, 2308854, 2315704, 2315986, 2315987 and 2322272. The six small outlines cover 7–32 m² each. The January 20 and March 17–21, 2026 views leave several obscured or ambiguous, including the one beside the trail. Revisit those when better evidence is available.

## Find a block

| Blocks | Location and observations |
|---|---|
| H–K | [George and Amelia](george.md) |
| L–N | [Across Prince Edward](west.md) |
| O–Q | [Charlotte](charlotte.md) |
| R, U, V | [Lewis](lewis.md) |
| S, T | [Fauquier](fauquier.md) |
| W–Y | [Wolfe](wolfe.md) |
| AA–AC | [Prince Edward to Winchester](prince-edward.md) |
| AD–AG | [Winchester to Douglas](winchester.md) |
| AH, AI | [Memorial and Liberty](liberty.md) |
| AJ–AL | [Washington Avenue](washington.md) |
| AM–AQ | [Fauquier to Hawke](hawke.md) |
| AR–AU | [Washington, the athletic field and Kenmore](kenmore.md) |
| AV–AY | [Jackson Street](jackson.md) |
| AZ–BD | [Lafayette](lafayette.md) |
| BE–BJ | [Hawke to Pitt](pitt.md) |
| BK–BP | [Railway to Spottswood](station.md) |
| BQ–BT | [Cemetery, medians and park](washington-park.md) |
| BU–BW | [Pitt to Canal](canal.md) |
| BX–CA | [Frederick to Princess Elizabeth](frederick.md) |
| CB–CE | [Lee Avenue to Littlepage](marye.md) |
| CF–CJ | [North on Littlepage](littlepage.md) |
| CK–CO | [Weedon and Spottswood](weedon.md) |
| CP–CV | [The canal and the mill](north-canal.md) |
| CW–CY | [Princess Elizabeth to Dixon](dixon.md) |
| CZ–DI | [The Sunken Road houses](sunken.md) |
| DJ–DP | [Willis and the visitor center](willis.md) |
| DQ–DS | [Cobblestone and Lafayette](cobblestone.md) |
| DT–DZ | [Canal, Pelham and Virginia](pelham.md) |
| EA–ED | [Homes from Monument to Grove](grove.md) |
| EE–EN | [Bunker Hill to Germania](bunker.md) |
| EO–EX | [Shops, townhouses and the tower along Caroline](germania.md) |
| EY–FH | [William to College Avenue](college.md) |
| FI–FR | [Gunnery, Beatson and Summit](beatson.md) |
| FS–GB | [William, Augustine and Stafford](stafford.md) |
| GC–GM | [Sunken, Powhatan and Rappahannock](powhatan.md) |
| GN–GX | [Bridgewater, Forbes and Amaret](forbes.md) |
| GY–HI | [Wellford, hospital approach and Cowan](wellford.md) |
| HJ–HR | [Lafayette, Tyler and the western and northern approaches](highland.md) |
| HS–HY | [College Avenue, Hanover and the high ground](campus.md) |
| HZ–IG | [South end, lower Caroline and the railway](southend.md) |
| IH–IN | [Sophia Street and upper Caroline](riverside.md) |
| IO–IR | [The outside of Shaw Court and West Cambridge](cambridge.md) |
| IS–IX | [Lafayette and the southern edge](kinross.md) |
| IY–JD | [Keeneland, the service road and Greenbrier](keeneland.md) |
| JE–JG | [Utility grounds, the far bank and the field by Caroline](farbank.md) |
| JH–JM | [Sophia, Gunnery and the interchange lots](infill.md) |
| JN–JS | [North end street corners and river shelters](river-shelters.md) |

The observations come from winter and spring 2026 obliques in the [Fredericksburg Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30301290896521&x=-77.46033165134789), with older context labeled where used. They inform scale, roof type, frontage, paving and garden structure. No imagery or imagery tiles enter the build. See [geographic sources and permissions](../../../../data/README.md). Openings hidden by trees, individual paint shades, species, fixtures and service uses include estimates.

## How the comparison works

- Follow [the exterior notes](exteriors.md) for facade, roof and opening checks. A block uses its own signed street links. Keep assets already owned by an accepted batch and avoid counting a shed, wing or extra address as another house.
- [Street surfaces](streets.md) and planting share walk, path, drive and entrance masks. Always inspect parking, door approaches, corners and roof joins together from the sidewalk. Check the full group again where one original batch or street spans several blocks.
- The art reviewer sees mixed left and right positions and a written brief. Preference measures improvement over the other view. It cannot establish the accuracy of individual details. Surface flags, skewed roofs, garden shapes, foundation gaps and balcony access need a second look in context.

The original preview workflow required the earlier city and its local source transfers. With those inputs, use a new temporary run name from the project root. The Washington group used the following commands.

    python -B tools/regional/blocks/expansion/pair.py wash --blocks AH,AI,AJ,AK,AL
    python -B tools/regional/blocks/expansion/gallery.py AH,AI,AJ,AK,AL:wash:wash --edition 90
    python -B tools/regional/blocks/expansion/atlas.py 90

Choose an unused edition when a review is in progress. Combine groups by passing more triplets to the gallery command. The atlas takes all active edition numbers. It checks the JPEG digests and rejects duplicate blocks. Render transfers, comparison pages and screenshots are temporary. Keep the recipes and source notes.

### Furniture and foliage

The second comparison isolated the street changes against the first block previews. The pass changed 250 areas and left 21 as they were. The categories below overlap.

| Work | Areas | Change from the first layout |
|---|---:|---|
| Low planting and canopy | 184 | 8,356 shrubs, hedge sections and grass clumps plus 98 trees, eight with flowering crowns |
| Furniture and amenities | 42 | 20 benches, 35 bins, 24 cycle stands, five hydrants, eight picnic tables and one pool enclosure |
| Lighting | 142 | Removed 584 closely spaced lamps, changed 200 to steel posts and 156 to timber, and fitted arms to 12 existing poles |
| Surfaces | 21 | Revised 19 lawn finishes and softened the station parking stripes in two areas |

The overlay now has 1,217 street trees, 19,035 lower plants and 1,860 freestanding lamps. The earlier atlas counted 2,443 lamps. Before the spacing pass, we moved one Charles Street pole about 3 m and gave it a lantern, bringing the starting count to 2,444. These counts exclude the city's existing vegetation and street assets.

The 447 matched pairs include 418 cameras from the first tour and 29 close-ups. All 250 changed areas appear in the gallery, plus one view on Beatson Street that retains its layout. The six Market Square control images also matched. In a blind art review of 268 final pairs, the reviewer preferred the second pass in 155 views and the first in 44, with 69 ties. The sample emphasizes visible changes and includes all close-ups. The votes measure visual preference. Individual fixture locations remain estimates. Seating, shade and shrubs under windows worked well. Tall poles beside cottages, repeated shrub pairs and sharp lawn edges drew mixed reactions.

Open lawns, sports fields, memorials, working yards and woods can already have the right character. Of the 271 areas, 70 kept their landscaping by design and another 17 had no suitable space for the proposed planting.

At Marye Street the taller timber poles competed with the small porch fronts, so we kept the original lanterns on both sides. Two lamps on Amelia close gaps of 36 m and 42 m. Moving the visitor center seat and bin onto grass leaves the full widths of the two walks open, 3.73 m at the seat and 2.82 m at the bin. On GZ and HB we kept the original grass texture after the art review favored it in all four views. On JA, older ground data marks some current lawn as paving. Only the two patches with grass across their full extent use the regional material.

**Integration check.** In the [packaged game](../../baseline/README.md#block-integration-checks) the character crossed the visitor parking aisle and the apartment lot at IGBend. Both approaches at 2316723 reached the closed façade. The short porch approach at CQPorch still crosses lawn and the bank at BMBridge is still steep. Watch paving seams at the station and along George Street. The earlier furniture survey estimated clearances from object sizes. The sampled walks do not cover every approach or a moving bicycle.

Run the same cameras twice to isolate the street changes. The first command shows the block preview. The second adds the [fixtures](furnish.json), [planting](enrich.json), [lawn finishes](lawn_edge.py) and [park furniture and pool enclosure](amenities.py). Add `--check` to prepare a scene without launching the game.

    python -B tools/regional/blocks/expansion/pair.py court --blocks JB,JC,JD --only JCPool JCGate JDWing --side after
    python -B tools/regional/blocks/expansion/pair.py garden --blocks JB,JC,JD --only JCPool JCGate JDWing --side after --street-life

[The additional pass](life.py) fits the fixtures to the paved surfaces before testing proposed planting against doors, walks, traffic, existing planting and new furniture. Its `changes.json` records additions, removals and surface revisions by area. Lamp conversions replace a support and add an arm. Count the result as one lamp. The gate position, seating, lamp types, species and individual fixture locations are estimates. The dated area notes above describe what the aerial views support.

### Chatham and Carter

The `HVChatham` camera covers a house on Chatham Heights. Neither HV footprint is [Chatham Manor](../../r17/chatham/README.md). Use the [R17 viewpoints](../../r17/README.md#visit-the-landmarks) for the manor and gardens at 120 Chatham Lane.

The two groups in HV lie about 2 km apart. Load the original batches for the cameras in each group so a distant streamed batch cannot leave a second building in the frame. The two local renders share street and planting IDs. The gallery counts those IDs once and checks the source group for each camera.

    python -B tools/regional/blocks/expansion/pair.py estate --blocks HV --only HVChatham HVHedge HVEstate
    python -B tools/regional/blocks/expansion/pair.py junction --blocks HV --only HVCarter HVGordon HVAir
    python -B tools/regional/blocks/expansion/gallery.py HV:estate:estate --edition 91 --retake junction:junction

Use `pair.py inventory --blocks HV --check` to prepare the whole group offline. Use the two local passes above for a live comparison.
