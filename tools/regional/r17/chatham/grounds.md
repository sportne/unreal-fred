# The Chatham walks and walled garden

[grounds.py](grounds.py) owns the immediate grounds of [Chatham Manor](README.md). It shares the river-door origin and axes with the house. The [landmark build](../landmarks/build.py) transfers the visible garden separately and adds its solid to the manor collision. The five flights belong to the Blender house. Edits to the garden leave the regional trees, ground and roads intact.

## Evidence and interpretation

Checked 31 December 2026. The documents and imagery informed the design only. No source pictures, drawings, textures or survey files enter the build. All new shapes are original and use existing project materials.

- The [NPS Chatham Manor Cultural Landscapes Inventory](https://irma.nps.gov/DataStore/FileSource/Get/2244642?filename=FRSP_Chatham+Manor_CLI+Update+Park+Report_2025.pdf#page=81) dates from 2017, revised May 2025. The 2014 Olmsted Center for Landscape Preservation photographs on PDF pages 81–82, 93, 104 and 106 show the low geometric beds, boxwood terrace edge, stone walks, open pergola and iron gates with paired urns. The description on PDF pages 86 and 89 identifies the brick outer walks and the cut slate used for the current garden and upper terrace walks. The earlier rough stone belongs on the lower terraces. Pages 98 and 100 give the pergola spans and the walled garden’s approximate pier spacing, wall height and openings. Page 105 describes the sightlines toward both house and city.
- [VGIN VBMP aerial coverage](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS/MapServer) supports the alignment of the upper terrace hedge, the gate, the garden paths and the service drive beside the southeast wall. The [tile index](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS_Tile_Index/MapServer/4) lists 2025 tiles DO_N16_7789_20 and DO_N16_7789_24. Exact capture dates are unknown. [VGIN terms](https://www.arcgis.com/home/item.html?id=0507f50c7db34ac9a726a59c65edd8e1) limit use to general information.
- The grade comes from the existing C321 terrain via the [HV surfaces](../../blocks/expansion/hvpublic.py). See the [terrain source notes](../../../phase4c/PIPELINE.md#inputs-sources-and-recovery) for the public-domain USGS data.

The scene estimates the wall corners and shifts the main gate slightly toward the house to clear existing trunks. The 1.24 m slate and 1.83 m main brick walks follow the surveyed nominal widths. The parking approach represents the nearby service side, with an estimated apron and link through the wall. The larger visitor parking lot and its full approach, outbuildings, sculpture and lower terrace stairs remain outside this pass. The paving pattern, wall paint, gate ironwork, pergola columns, bed geometry and bloom colors are interpretations. The pergola keeps the U shape and 18 spans with simplified supports. Only the clipped hedges have planting collision. Individual flowering plants and shrubs bend the outline of the beds without blocking movement.

## Check the fit

Check the river hedge from both ends. The two halves run in opposite directions. Leaf sprays follow the outward face of the hedge on each side. In the garden, each soil bed uses the loam portion of the shared soil texture. The narrow vertical edges use distance along the rim and down its side so the texture has a width and height on those faces too.

After the [house export](README.md#edit-and-verify) and the landmark site and grade probes, run `python -B tools/regional/r17/chatham/grounds_check.py` from the project root. This needs the same regional source cache as the [landmark build](../landmarks/build.py). The paving is split at C321 triangle edges. A continuous collision surface sits 22 mm above terrain, with 8 mm recessed joints over a continuous backing. The checks compare the transferred geometry with the paving outline and test against installed tree cylinders.

The [integrated first-rise check](grounds_check.py) uses the same 35 positions per flight as the [house test](check.py), including the center and extending to 95% of each half-width. It follows the curved edges of the two main flights. At each position it samples the approach 50 mm ahead of the stair and the first tread 140 mm behind the edge. Separate rays test the visible and collision surfaces against the exported house. Where paving ends, the approach height comes directly from the installed C321 terrain probe.

Of 175 positions, 137 fell on paving and 38 on bare terrain. Only seven of the 35 river-side positions fell on paving. The sampled first rises ranged from 42.7 to 226.9 mm, within the test limits of 40 and 240 mm. These samples exclude the extreme ends of each tread.

| Route | Local coordinates in metres | What to inspect |
| --- | --- | --- |
| Garden gate | X 0 from Y 82 through 66.4 to 10.08 | Open iron leaves, framing tree, slate joints and centered doorway |
| Service side | (45, 21) through (35.7, 17.3) to (30, 11.3) | Brick join, view between piers and clear access past the wing |
| River lawn | X 0 from Y −31 to −3.2 | Open slot through the boxwood, entrance silhouette and city view in reverse |
| Around the house | X ±30 between Y −4.2 and 11.3 | Walk both cross paths and branch to the three short flights |
| Outer loop | X ±30 from Y 11.3 to 82 and across Y 82 | Side openings, tree spacing and brick return |

The offline check tests the walkable surface and a metre of clear route. Check the installed camera views, walking collision and distant visibility in the integrated city separately.
