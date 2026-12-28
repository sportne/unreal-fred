# Planting near Market Square · Blocks01

The 28 December 2026 comparison adds 35 proposed stems, including six flowering crowns, and keeps both regional trees in the Amelia garden. [The tree list](plants.json) gives the ID, position toward Sophia and Amelia in metres from William at Caroline, clockwise turn from William toward George in degrees, and local XYZ scale. Edit [the ground and low planting](plants.py) by named garden or border. The 32 radial grates, three narrow parking-edge wells, five lawn areas and 87 low plants exist only in the temporary game comparison. All retain existing ground collision.

## Evidence and interpretation

The coordinator checked Fredericksburg Parcel Viewer / EagleView views dated 17 and 26 March 2026. [The street observations](street.json) record locations. The views were for private visual reference only. No imagery forms part of a texture, mesh or transfer.

| Group | Observed cues | Design decisions and limits |
| --- | --- | --- |
| A · Amelia, Princess Anne | Hedge, dark fence, small garden gate, angular brick paths and planting near the cottage. Boxed shrubs flank red church doors. | Keep the western third of the garden mostly open. Use a diamond planting island and a 1.66 m path between taller gateposts. Continue brick between the sidewalk slabs to the lowered edge of the road. Two taller clipped shrubs represent the evergreens. Fence details, path junction and lawn limits need field confirmation. |
| A · William and Caroline | Smaller street trees, larger specimen by the cottage. | Fit individual wells to the opposite William sidewalk. Leave the narrow Caroline frontage open where the modeled building projection restricts passage. |
| B · Caroline and William | Row of trees in brick paving. White blooms near William and in a pair in front of the shop nearer Sophia. | Use the project's broader crown there and add clusters to the existing leaf sprays. Season, density and the size of each tree are estimates. |
| B · Sophia | Interrupted parking-edge slots, open grass behind the shops and scattered growth in the corners. | Seat three trees inland of the R2 slab and leave the likely driveway near 90 m open. Test a few tufts in the slots and small groups at opposite corners of the yard. |
| C · Caroline, William, George and Sophia | Slim street trees by shops, larger white blooms on George, small grassy corner by Sophia. | Reserve five narrow grates on each shop row. Interpret the eastern cluster on George as two trees. Approximate the corner of grass by a 5 × 4 m patch. |

The [project geographic sources](../../../data/README.md) include VGIN 2026 Q3 streets and Q4 footprints (CC0) and the public-domain USGS 3DEP flight of 27 December 2022. The [2021 Chesapeake Bay cover](../../phase4roads/ground-cover.md) is the USGS 2024 edition, CC0, retrieved 20 December 2026. It supports turf in parts of the two large yards. Of 87 low plant centers, 57 fall on historical turf, 17 on other impervious surfaces and 13 on road or structure labels. Their local overrides are visual estimates informed by the newer views and modeled clearances. No R4 or R4a holds change. Do not promote these exceptions to automated scatter rules.

The 3DEP check pools class 1 returns from d8_7, d9_0_play flight 2 and d0_9_play flight 3, then deduplicates XYZ. It uses the uppermost R2, R3 or protected 3M4 surface for relative heights. A terrain-only lookup would miss the elevated returns over the Sophia sidewalk. At 60, 90 and 96 m north along Sophia the 8 × 3 m sampling windows centered at local x = 93 m contain 20, 12 and 10 returns above 3.5 m with peaks of 5.58, 5.54 and 5.56 m. Across the three blocks, 33 proposed stems have a tall return within 3.5 m. Roof edges, wires and signs can contribute. These heights cannot establish trunk locations or species.

## Repeat the checks

Run these with the local rollout inputs and the Phase 4A tree and C1 building transfers.

```powershell
python -B tools/regional/blocks/plants.py
python -B tools/regional/blocks/plant_check.py
```

The preview uses the original StreetTree and BroadTree, [Lee planting recipes](../streetscene/lowplants.md), project soil, sod, brick, leaf and palette materials. Surface triangles follow the original ground faces. The soil UVs stay inside the loam patch. The clearances below use the proposed silhouettes and modeled approaches.

| Closest pair | Plan gap |
| --- | ---: |
| CC02 bed and modeled door approach | 0.306 m |
| CG01 crown and new exterior including projections | 0.110 m |
| AA03 low branches or trunk and reserved 1.2 m walking strip | 0.203 m |
| AA03 well and prior trunk or fixture | 7.727 m |

The two negative controls reject a well across a door and a bed on the Sophia slab. After the first comparison we replaced nine narrow crowns on William and Caroline with lower, spreading forms and increased the density of white flowers toward the spray tips of the six flowering trees. The bases, grates and planting IDs stayed fixed. The `spreading` and `flowering` lists in [plants.json](plants.json) distinguish the two uses of BroadTree.

In the second game comparison, the oblique Garden view lined up a tree with the opening between the posts. GardenGate and GardenHigh show that both existing trees sit beside the path. A continuous 1.66 m strip of brick runs through the gate to the diamond. The strip's edge clears the nearest trunk proxy by 1.277 m, the tilted hedge envelope by 0.280 m and the fence cap by 0.046 m. The original grade reaches about 17% near the gate. Keep that slope in mind when testing pedestrian access.

Recheck the garden, broad crowns and door sightlines after any pavement or building change. The current checks cover local geometry. Collision for new trunks and fencing, a continuous pedestrian route, independent recognition, distant models and rendering cost need separate evaluation.
