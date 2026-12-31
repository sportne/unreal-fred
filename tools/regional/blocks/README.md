# Downtown blocks around Market Square

| Blocks | Where to find the source notes |
| --- | --- |
| A–C | [Around Caroline and Sophia](#what-to-look-for) |
| D–E | [George to Hanover](hanover/README.md) |
| F–G | [Charles to Princess Anne](charles/README.md) |
| H–JS | [The 271 surrounding areas](expansion/README.md#find-a-block) |

## First three blocks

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

At the Amelia gate, check from the walk before moving a tree that appears to block the approach from above. Check the garage aprons, striping at distance, fire escape and narrow seam at Amelia. MS01 and MS06 look into the changed blocks. MS02–MS05 showed the original square. The first preview changed only visuals. See the [installed collision and walking checks](../baseline/README.md#block-integration-checks).

## Effort across downtown

The December 28–29, 2026 previews used established shells. Compare similar scopes before projecting the effort for another neighborhood. A canopy at A–C and a separate porch at D–E explain why building counts differ from exterior totals.

| Blocks | Buildings compared for effort | Uncached building-worker tokens per building | Approximate weekly points for the whole pass |
| --- | ---: | ---: | ---: |
| A–C | 11 | 37,661 | 4 |
| D–E | 12 | 18,081 | 3, including a GTX benchmark |
| F–G | 16 | 10,774 | 2 |

The points include streets, planting, coordination and review. They come from a rounded shared meter and exclude later integration. The [accounting guide](../../../practices/budget.md) distinguishes a preview from an installed result.

## Replay with local inputs

The original preview requires the earlier city and local authoring files. Use a fresh shell so the profile stays separate from other staging work. Rebuild the [Arc selection](../buildings/production/Arc/README.md#continue-the-neighborhood) from the four saved recipes if needed. With that transfer, use the [staging steps](../buildings/production/Ring/README.md#continue-the-neighborhood) through `probe` only. Leave the installed playtest in place. The scripts use the local William Pilot publication, the regional R2, R3a, R4a, R8i, R9 and Phase 4A inputs and the original Market Square sources.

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
