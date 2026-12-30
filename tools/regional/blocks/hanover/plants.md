# George–Hanover planting · Blocks02

The temporary comparison places 25 trees in radial grates, seven in soil circles on turf and retains the existing two R8i stems near Sophia. Five groups of lawn cover about 849 m² before mulching. The borders have 120 flowering shrubs and clumps. The six flowering crowns follow the sprays of the project BroadTree, with pink clusters in the church garden and cream elsewhere.

## Evidence and limits

The coordinator checked Fredericksburg Parcel Viewer / EagleView obliques dated 17 and 26 March 2026. These private visual references informed the model. No imagery enters the build. The [geographic inputs](../../../../data/README.md) include VGIN CC0 streets and outlines and public-domain USGS 3DEP returns dated 27 December 2022. Of 32 proposed stems, 31 have a return above 3.5 m within 3.5 m of the base in the street group's filtered sample. Roofs, wires and poles also give high returns. Individual trunk locations, crown dimensions, flowers, species, paving details and the season mix are estimates.

| Location | Interpretation |
| --- | --- |
| Princess Anne and George | Place shade and two pink trees around the cross paths to 817. Leave the center open from both streets. Carry the street row past the church and set smaller plants between the forecourts. |
| Caroline and Hanover | Fit interrupted rows to the two brick shop walks and two spreading crowns near the D corner along Hanover. Preserve the lanterns and modeled entrances. |
| Sophia and the yards | Retain the two regional trees at the north lawn. Fit a small flowering tree beside the house, shade at the gravel exit and low drifts around the alley utility pads. |

## Edit and check

Each [tree record](plants.json) contains ID, metres toward Sophia and Amelia from William at Caroline, clockwise angle from the Sophia axis, local XYZ scale and habit. [Planting](plants.py) shares the [earlier planting kit](../plants.md), project tree meshes, Lee plant recipes and Market Square soil and turf. It clips surface triangles to C1 and C2. The placement and geometry functions produce 195 rows and 77,515 surface and blossom triangles before instancing and shared assets.

Run `python -B tools/regional/blocks/hanover/plants_check.py` from the project root with local transfers. The 28 December 2026 check found a minimum 0.247 m from well to modeled door approach and 0.739 m from crown to exterior including projections. Each street well leaves a locally supported 1.20 m strip behind it, clear to 2.40 m above the high side. The smallest horizontal branch margin to that strip is 0.073 m. Street branches below 4.90 m above the base grade clear the nearest road or curb by at least 0.110 m in plan. Low plants and turf clear the public paths.

After the first integrated art review, seven street tree positions changed to open views of the grid windows on Caroline, the church tower and gables on Princess Anne, and the portico facing the garden. The largest move was 6.14 m along Princess Anne for DP03. The church lawn and its three trees retained their original positions. All local clearance checks passed again.

These checks cover the current geometry. Street-level visibility, continuous walking routes, collision, retained crown overlap, streaming and render cost need separate game review. This comparison leaves existing collision in place.
