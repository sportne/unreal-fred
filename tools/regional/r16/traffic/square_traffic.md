# Four Market Square junctions in the city

[square_traffic.py](square_traffic.py) adds hardware and white paint to the **regional** level. The existing [R16 square](../square.md), including the seven corrected Crown placements, remains in place. Its vehicle heads, five walk heads and countdown feed the [live display system](signals.md). The following table counts only additions. A pair of walk indications serves each crossing once the existing and new work are combined.

| Junction | Retained equipment | New vehicle arms / walk heads | New signs | New road paint |
| --- | --- | --- | --- | --- |
| William and Princess Anne, J353033e | Two masts, two arms, three vehicle heads, two walk heads, one timer, both names, one-ways and turn warnings | 0 / 6 | None | Princess Anne stop bar north of William |
| William and Caroline, J353165s | Crown light, William and Caroline blades, district tab, Shops sign and two walk heads | 2 / 6 | Two one-ways | Crossings east and north |
| George and Caroline, J353047s | One walk post and head at 900 Caroline | 3 / 7 | Both names and two one-ways | Bars east on George and south on Caroline |
| George and Princess Anne, J353033s | Gray roadway lamp with Do Not Enter and sidewalk notice | 3 / 8 | Both names and two one-ways | George stop bar west of Princess Anne |

## What the references support

- [VGIN road sources, dates and reuse](../roads.md) supply the stable endpoint IDs and directions. The [screening record](observations.json) uses the 2025 VGIN VBMP orthophotos reviewed 30 December 2026 for general visual reference only. Individual flight dates are unknown. All four junctions show markings across all four legs and bars on the entering approaches. A bar alone cannot identify the control type. No imagery enters the game.
- The [4A placement recipe](../../../phase4a/junctions.py) preserves the William and Princess Anne assemblies, the Crown's two indications and the observed walk head at George and Caroline. The [survey credits](../square.md#evidence-and-artistic-choices) and [head sources](signals.md#hardware-and-evidence) apply. The existing walk equipment and visible stop bars informed the control choices. The [city FY 2021 capital plan, printed p. 298](https://www.fredericksburgva.gov/DocumentCenter/View/18665/7---Capital-Improvements-Plan#page=92) identifies signals at George and Princess Anne and describes a pedestrian upgrade proposal. It does not confirm completion. The new walk equipment there is a reconstruction decision. The city plan was consulted as a reference on 30 December 2026. No source illustration was used.
- The retained arm over William at Princess Anne shows one head. The cropped reference does not establish a second one. At George and Caroline the near-side arms are estimates. The stop line bends slightly because it follows the dip in the road. Straightening the line in elevation would leave paint floating above the asphalt.
- The parked cars, shadows and wires obscure details. Head counts, mast type, brackets, one-way panels, street blade placement, phase timings and supplemental paint dimensions are estimates. Plate and font credits are in [the signage recipe](signs.md).

## Existing paint and the gaps

The [3M4 recipe](../../../phase3m/corrections.json) supplies eight inward ladders and their ramps. [4A markings](../../../phase4a/marking.py) frame the original bars and add five arrival lines. The [Charles group](../../blocks/charles/street.py) also supplies a William bar at Princess Anne in lane_marks. Its crossing plan and the [Hanover group](../../blocks/hanover/street.json) cover six further approaches. Both recipes include the western George leg at Princess Anne, with centers 6 cm apart. The new pass protects both envelopes and leaves that earlier overlap unresolved.

Two new ladders on the outward sides of William and Caroline follow the 3M4 asphalt at a 6 mm lift. Each has twelve 40 cm by 2.20 m stripes at an 85 cm pitch. Their outer curb transitions remain as modeled. A marking does not certify a flush landing. The four missing bars follow the 2B road extension at 14 mm, including clearance above later 8 mm resurfacing. A query restricted to the individual VGIN link's regional road triangles missed three of those sites. Using the pinned extension gave complete support for all four. Keep the existing white stripe finish and road collision.

## Geometry checks

Run from the project root with the [road dependencies](../roads.md) and the [pinned Blocks01 street transfer](../../blocks/street_ground.py).

```powershell
python -B tools/regional/r16/traffic/square_traffic.py
```

The check matches all ten arriving approaches, two opposing indications per crossing, existing fixtures and the projected areas of 638 paint triangles. It checks the new spans against each other in plan. The 16 new vehicle cases have 4.935–5.451 m below their rear spines at the arm stations. The eleven new post bases use the center of a 17 × 17 grade sample on the 3M4 walk and leave room for the surrounding 8 mm finishes. Preserve the original 4A support collision radii of 22 cm on masts and 16.5 cm on pedestrian posts.

For the gray George lamp, the two additional displays sit above the posted notices at 3.94 and 4.66 m. The bracket straps and lateral head offsets follow the [lamp taper](../../../phase4a/roadway.py). No light component changes. Other cases use the 4A sockets directly. In plan(), the pedestrian arm ID names the road being **crossed**. Its vehicle movement should be stopped when the walk indication is active. Check the high cases, both new landings, pole passage, name readability and crossing phases in the integrated level from the sidewalk.
