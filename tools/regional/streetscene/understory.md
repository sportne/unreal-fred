# Lee Avenue planting study

See the [installed layout](../r16/lee.md#evidence-and-fit) for final positions and counts.

The [R16 trial](street.md) retains the R12C houses and sidewalk. The [planting recipe](understory.py) tests how short hedges, flowering shrubs and tufts of grass change the view at walking height. All six new beds, the plants in them and the tufts around two existing trial trees are **design proposals**. The [tree evidence](foliage.md) does not establish these species, dimensions or positions.

## Adjust the planting

Edit an entry in `POCKETS`. All distances are metres. The generator finds the wider side of the modeled entrance path. It measures `inset` from that end of the frontage and `setback` from the houseward edge of the R2 slab. The bed follows the house front. The two tree wells follow the street. Length and spacing set the number of main plants. Depth separates them from the irregular groups of grass. The house and bed name seed the variations in height, rotation and spacing. Editing one pocket leaves the others unchanged. At 713, `cluster_gap=.90` splits the six grass tufts into two staggered groups. The gap sets the nominal distance along the bed between the nearest roots. Set it to zero to restore the earlier spacing.

| Lee Avenue | Proposed treatment | Intent |
| --- | --- | --- |
| 711 | Three low shrubs near the porch | Keep most of the yard and the full approach open. |
| 713 | Short clipped hedge to the right of the tree | Carry a low edge along part of the walk, clear of the left steps. |
| 715 | Taller cluster near the porch and a smaller group farther forward | Reinforce the leafy left side and vary the depth between the tree and the stairs. |
| 717 | Low hedge and a separate flowering group near the approach | Keep a gap between the two groups and leave the door visible. |

Each named pocket adds an original project [soil strip](../../phase4a/wells.py) on modeled gray ground. No plant is scattered directly onto paving. The generator reads the R4a finish as a check on the proposal and stops if any cell under a new bed's bounding box differs from the expected unresolved hardscape. It neither changes those cells nor opens them to regional scatter. Confirm paving, private yard use and the missing curbside verge before considering permanent planting.

## Check the fit

Run `python -B tools/regional/streetscene/test_understory.py -v`. The integrated checks use local R12C live site descriptions and exported geometry, R2 roads, R3 terrain, R4a finish and the Phase 4A StreetTree transfer. The [source notes](street.md#what-the-trial-estimates) cover the alignment and modeled grades. The frontages use the 2026 Q4 VGIN footprint interpretation (CC0) and estimated R12C entrances. The [new plant geometry](lowplants.py) is procedural. No photographs or city imagery enter the meshes.

The 28 December 2026 recipe adds six soil strips, four hedge sections, ten shrubs and forty grass clumps. Eight clumps use the two retained tree wells. The soil planes clear grade by 0.50–9.90 mm over clipped R3 faces. Their 14 mm skirts remain buried. Every stem base falls inside the loam. The full tilted plant bounds and soil clear the slab by at least 26 cm and the exported buildings, porches, steps and paths by at least 31 cm. Alternate controls reject a raised terrain break, missing terrain, an approach crossing and a root outside its host.

These are offline geometric checks. Inspect the paired LeeWalk, LeePorches and individual address views for obscured openings, visible bed corners and repeated silhouettes. The trial adds no collision, permanent landscape changes or lighting.
