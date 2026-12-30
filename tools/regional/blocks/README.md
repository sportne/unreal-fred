# Three blocks around Market Square

**Visual trial · 28 December 2026.** The trial compared [R12C Arc](../buildings/production/Arc/README.md) with the same 134 upgrades plus three surrounding blocks. The original Market Square occupies the fourth block. The [city baseline](../baseline/README.md) now includes the three blocks with saved actors and collision. This page describes the original visual study.

[District coverage](district.py) follows the street centerlines. Multiple addresses share one mesh. Some footprint IDs represent wings or canopies.

| Block | Between | Address records | Modeled footprints | Revised exteriors |
| --- | --- | ---: | ---: | ---: |
| A | Princess Anne and Caroline, William to Amelia | 21 | 11 | 7 |
| B | Caroline and Sophia, William to Amelia | 16 | 7 | 3 |
| C | Caroline and Sophia, George to William | 20 | 4 | 2 |
| Total | 12 block faces | 57 | 22 | 12 |

This group used earlier William Pilot work. Twelve groups changed geometry or materials. One was the separately modeled canopy 2317384, leaving 11 buildings for the effort comparison. One gallery kept its shape and finish with new UVs. The [other nine](infill.md) keep their regional models. Two additional uncertain outlines over the Caroline walk remain unmodeled. Seven neighbors in the same render batches retain their original geometry and materials. The group contributes no new residential acceptances to the earlier 200-address count.

## What to look for

- [Buildings](buildings.md) · Compare William’s bank arches and shop displays, the Baptist church, the Caroline dormers and the stepped terrace. The trial develops the existing openings and roof breaks. Merchandising, lettering and much of the detailing are illustrative.
- [Street](street.md) and [yards](yards.md) · 46 fixtures, 13 walk sections, four road finishes, five marked crossings and five visual driveway transitions. The striped lot behind Caroline and both Sophia garage approaches follow the modeled grade. The 70-space arrangement is an estimate.
- [Planting](plants.md) · 35 trees, six with spring flowers, and 87 lower plants including clipped hedges, flowering shrubs and grasses. The Amelia fence and brick path have an open gate. The slope at the gate reaches about 17%.

The source notes above cover the project’s existing material library, [geographic inputs](../../../data/README.md) and private observations from the Fredericksburg Parcel Viewer, EagleView imagery dated 17 and 26 March 2026. No imagery enters the game or gallery. Tree positions and fixtures reflect observed groupings and local fit. They are estimates, especially behind the shops.

## Review and limits

An independent Astra 6.3 reviewer preferred the first combined trial on nine of nine shuffled pairs. The review identified pavement seams, missing stripes and garage connections. A closer view and a clearance check resolved the apparent tree in the gate. Revisions also varied nine crowns, joined the fire escape to the roof and corrected material breaks. A second reviewer checked the geometry, retained neighbors, sources and comparisons. Neither review establishes recognition by residents.

The final comparison uses 34 local views and six Market Square checks at 1280 × 720 with a 78° field of view. The street views are matched by camera readback and simulation frame. The dynamic sky changes along the route. This is an in-memory Unreal preview. Existing collision remains under the visual changes. The new props, driveway bevels and fire escape have no new collision. Some service walls and roofs remain plain. Verify grade, collision, streaming and frame cost on an installation candidate before extending these choices.

The reviewer confirmed the revised gate sightline, garage approaches, road finishes and lot markings. At walking height, the painted stripes still break up at a distance. A fine surface seam remains at Amelia. MS01 and MS06 look into the changed blocks. MS02–MS05 show the retained square.

## Usage

From 21:29:58 to 22:14:49 UTC on 28 December, the rounded shared weekly Codex meter went from 46% to 50% used. The meter resets at 00:02 UTC on 4 January. Parallel workers account for 2.41 hours including coordination over about 45 minutes elapsed. Costs include research, trials, setup, corrections, tests and review through cleanup. The final write-up is outside this reading.

| Codex work | Uncached input | Output | Combined |
| --- | ---: | ---: | ---: |
| Buildings and secondary footprints | 360,374 | 53,899 | 414,273 |
| Streets and yards | 399,711 | 64,417 | 464,128 |
| Planting | 214,761 | 36,768 | 251,529 |
| Independent reviews | 68,661 | 3,606 | 72,267 |
| Comparison page | 49,343 | 12,772 | 62,115 |
| Coordination, imagery, integration and cleanup | 392,595 | 48,562 | 441,157 |
| Total | 1,485,445 | 220,024 | 1,705,469 |

The sessions also reported 121,547,250 cached input tokens. The combined column excludes cache reads. The shared meter can include unrelated use. Four points over three blocks is a pilot observation with existing shells, and the cost for a new block or a permanent installation remains unknown. Separately, the Claude Opus alias selected 5.5 and stopped before inspecting images (18,532 reported tokens). Astra 6.3 performed both independent reviews.

## Replay with local inputs

Rebuild the [Arc selection](../buildings/production/Arc/README.md#continue-the-neighborhood) from the four saved recipes if needed. With that transfer, use the [staging steps](../buildings/production/Ring/README.md#continue-the-neighborhood) through `probe` only. Leave the installed playtest in place. The scripts use the local William Pilot publication, the regional R2, R3a, R4a, R8i, R9 and Phase 4A inputs and the original Market Square sources.

```powershell
$env:FRED_NEIGHBORHOOD = 'R12C'
$blocks = 'tools/regional/blocks'
python -B "$blocks/building_check.py"
python -B "$blocks/street_check.py"
python -B "$blocks/plant_check.py"
python -B "$blocks/yards_check.py"
python -B "$blocks/compare.py" Downtown
python -B "$blocks/district.py" Saved/regional-rollout/Blocks01/Downtown
python -B "$blocks/review.py" Downtown
```

Choose a fresh trial name and an empty gallery destination. The default is `docs/regional-rollout/Blocks01`. The captures and temporary project can be retired once the review page has its own links to the PNGs. Keep the recipes and compact counts.
