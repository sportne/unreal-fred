# Charles to Princess Anne planting · Blocks03

The [tree list](plants.json) sets out 46 trees, 21 in iron grates and 25 on turf. Each row stores a unique ID, metres toward Sophia and Amelia from William at Caroline, clockwise angle from the Sophia axis, local XYZ scale and crown type. The [planting recipe](plants.py) includes nine lawn groups totaling 872.43 m² before mulching. The borders include 91 flowering shrubs, 116 clumps and 41 hedge sections.

## Sources and interpretation

The coordinator's observations of Fredericksburg Parcel Viewer / EagleView imagery dated 17, 20 and 26 March 2026 informed placement. These are private visual references. The build contains no imagery. [VGIN streets and outlines](../../../../data/README.md) from Q3 and Q4 2026 are CC0. The [2021 Chesapeake Bay ground cover](../../../phase4roads/ground-cover.md) from USGS's 2024 edition (CC0) suggested older garden extents and canopy. Public-domain USGS 3DEP unclassified returns from 27 December 2022 helped locate possible crowns. In the local sample, 45 proposed stems have a return within 3.5 m exceeding the base elevation by 3.5 m. FMedian01 is inferred. Returns can also mark buildings, wires and poles.

| Location | Interpretation |
| --- | --- |
| William | Space five trees along the north shops and leave the Princess Anne corner clear. Two narrow evergreens and a shade tree flank the south parking entrance. The projecting western frontage leaves too little sidewalk for the additional trees suggested by the reference. |
| North lot and Amelia | Carry a broken row beside Princess Anne and two smaller trees on the median. Allow for the crosswalk and two drives. Larger crowns and clipped hedges shelter the houses near Charles. |
| South block | One white crown marks the south end of the Charles row. Keep two small trees between George entrances and just two on the Princess Anne walk. Five tapered greens and a low hedge screen the side of 904, interrupted at the drive. |

The [Blocks01 kit](../plants.py) provides the street and broad tree transfers, grates, blossom sprays and Market Square soil and turf. The new tapered evergreen uses the original [Lee plant](../../streetscene/lowplants.py) stems and folded leaf atlas. Trees are shown in leaf even where March branches were bare. Species, crown dimensions, inferred trunk locations, planting edges and flowering are estimates.

## Verification

Run `python -B tools/regional/blocks/charles/plants_check.py` with local rollout inputs. On 28 December 2026 the 350 planting rows and 49,618 new triangles passed checks against the current building and street transfers. This count excludes shared library meshes and repeated instances. No R8i trunks lie inside the two blocks. Planting leaves neighboring trees in place.

The minimum crown clearance to an exterior was 0.475 m. Wells clear the modeled door approaches by 0.293 m or more. Each street well has a locally supported 1.20 m walking strip behind it, checked up to 2.40 m above the high side. FC01 has only 0.013 m extra clearance to the building. Branches below 4.90 m clear the nearest road or curb by at least 0.155 m in plan. These checks cover local geometry. Continuous routes, visibility, streaming and in-game collision require separate review. The visual study retains existing collision.

In Aisle, the four foreground shrubs appeared to float despite all stem bases reaching 3 mm below the rendered turf. A slope-fitted mulch bed now gives them a visible base from across Princess Anne. The test checks the roots of all four shrubs and five adjacent clumps against the emitted mulch triangles.
