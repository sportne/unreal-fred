# Four residential forms

27 December 2026 · [Development catalog](../catalog/houses.json) · [Shared placement format](../storefronts/README.md)

**Start with Light for ordinary street views.** Both Blender versions shared openings, stairs, porch footprint and main roof. They nearly tied at street distance. Detailed led at every entrance, especially on hardware, rails and shutters. Light saved 39% of the triangles, but Hanover alone still used 10,070.

## What transfers

| House | Adjustable features | Limits of the evidence |
| --- | --- | --- |
| 513 Caroline · H01 | Move the entrance and its steps between bays. Adjust the transom, sash pattern, projecting heads, street pitch and rear slope. Leave party walls closed. | The neighboring listing shows the painted front. Party lines, chimney ownership and rear openings are estimates. |
| 400 Hanover · H11 | Carry an eight-corner porch around a projecting room. Vary the stair gap independently of the door, group three sashes under the pediment and seat dormers on a crossing hip. | VGIN:2317153 supplies the porch plan. The balcony and columns are visible. The door, lower windows and rear roof are partly hidden. The earlier entrance was on a recessed wing about 8 m behind the main front. |
| 918 Marye · H19 | Set part of the front back under the eave, arch the entrance cover, vary the clipped ends and carry a brick chimney past the eave. | The street survey resolves the opening under the gable. The arch curve, setback, steps and junction with the rear gable are estimates. |
| 1513 Prince Edward · H20 | Vary the gambrel slopes and flare, cut in a shed dormer with paired windows, bracket the door hood and fit a second cover to the cross street. | The side cover uses VGIN:2321588. Its door, the rear dormer, window spacing and diagonal front walk are estimates. |

[sites.json](sites.json) supplies a VGIN ID, the mapped outline, neighboring masses, grade and sidewalks. Local X runs right along the selected street, Y points inside and Z is height above the estimated threshold in metres. [buildings.json](buildings.json) separates observations from inferred dimensions and materials. Each row runs left to right as fractions of frontage. H01 and H11 have interpreted rows. H19 and H20 reuse [saved aerial and street readings](../vision/README.md) V03 and V04, with a street observation for the partly obscured ground floor and adjusted horizontal stations.

[build.py](build.py) resolves roof, porch and side-wall controls once. [fronts.py](fronts.py) cuts around each group, [joinery.py](joinery.py) fills the returns and sets the leaves and sashes back, [house_porch.py](house_porch.py) follows the local grade, and [house_roofs.py](house_roofs.py) intersects the roof planes. A separate porch keeps its own ID. The site and feature choices still require interpretation. No feature selection has been tested on unfamiliar houses in this study.

## Checks and sources

All four approaches meet the original sidewalk mesh across their width in the sampled ground model. At 918 Marye the end needs a short overlap to account for skew. At 1513 Prince Edward a straight walk would miss the sidewalk entirely. The front path angles toward the available pavement and the side steps meet the cross street. These checks establish geometry only. Unreal collision, frame rate and regional transfer remain untested.

At Hanover the high roof and low porch produce mixed returns. The same points guided the roof design. Recheck this case separately.

- Site geometry uses VGIN 2026 Q4 footprints (CC0), USGS 3DEP flight 2 on 27 December 2022 (public domain) and the local regional grade and sidewalk exports. [Site audit](site_evidence.py) checks the original inputs. Street and neighboring volumes in the renders are simplified.
- [Catalog sources](../catalog/houses.json) list the adjacent 511 Caroline listing dated 7 November 2025, the Hanover review of 10 November 2025 and figures 162 and 148 of the [William and Mary survey](../vision/sources.json) published in 2010. The undated photographs show historical conditions.
- [Fredericksburg Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30078308&x=-77.46036120) obliques by EagleView. Caroline from the west on 26 February 2025. Hanover from north and west on 26 March 2026. Marye from north on 26 March and east on 20 March 2026. Prince Edward from west on 26 March and north on 21 March 2026. Dates and viewing sides are recorded with each description. All pictures served only as reference. No source imagery is distributed or used as a texture.

## Run locally

From the project root in PowerShell, the two new variants generate from the records with no new model calls. Rendering uses the existing project kit and Blender 5.2.1 in a fresh unsaved session.

```powershell
$houses = 'tools/regional/buildings/residential'
python -B -m unittest discover -s $houses
python -B -m unittest discover -s tools/regional/buildings/storefronts
python -B "$houses/build.py"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup -t 14 --python-exit-code 1 -P "$houses/render_houses.py" -- --models economy detailed
```

To reproduce the three-way comparison with the local prior placements and regional inputs, run `build.py --compare` and include `previous` in the models. Run `site_evidence.py --models Saved/regional-rollout/Residential/models` for the optional source checks. Keep all versions in the model file for matched framing. Temporary files go under `Saved/regional-rollout/Residential`.
