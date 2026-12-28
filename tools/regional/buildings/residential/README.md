# Four residential forms

**Milestone 3 · 27 December 2026.** [Four development houses](../catalog/houses.json) use the wall panels, placement records, observation reader and camera setup from the [two shops](../storefronts/README.md). Light and Detailed share the site plan, window and door cuts, porch footprint, stairs and main roof. Both build from one interpreted description per site. This is an offline Blender study. R8i, Market Square and all editable building masters are unchanged.

## What transfers

| House | Adjustable features | Limits of the evidence |
| --- | --- | --- |
| 513 Caroline · H01 | Move the entrance and its steps between bays. Adjust the transom, sash pattern, projecting heads, street pitch and rear slope. Leave party walls closed. | The neighboring listing shows the painted front. Party lines, chimney ownership and rear openings are estimates. |
| 400 Hanover · H11 | Carry an eight-corner porch around a projecting room. Vary the stair gap independently of the door, group three sashes under the pediment and seat dormers on a crossing hip. | VGIN:2317153 supplies the porch plan. The balcony and columns are visible. The door, lower windows and rear roof are partly hidden. The earlier entrance was on a recessed wing about 8 m behind the main front. |
| 918 Marye · H19 | Set part of the front back under the eave, arch the entrance cover, vary the clipped ends and carry a brick chimney past the eave. | The street survey resolves the opening under the gable. The arch curve, setback, steps and junction with the rear gable are estimates. |
| 1513 Prince Edward · H20 | Vary the gambrel slopes and flare, cut in a shed dormer with paired windows, bracket the door hood and fit a second cover to the cross street. | The side cover uses VGIN:2321588. Its door, the rear dormer, window spacing and diagonal front walk are estimates. |

[sites.json](sites.json) supplies a VGIN ID, the mapped outline, neighboring masses, grade and sidewalks. Local X runs right along the selected street, Y points inside and Z is height above the estimated threshold in metres. [buildings.json](buildings.json) separates observations from inferred dimensions and materials. Each row runs left to right as fractions of frontage. H01 and H11 have interpreted rows. H19 and H20 reuse [saved aerial and street readings](../vision/README.md) V03 and V04, with a street observation for the partly obscured ground floor and adjusted horizontal stations.

[build.py](build.py) resolves roof, porch and side-wall controls once. [fronts.py](fronts.py) cuts around each group, [joinery.py](joinery.py) fills the returns and sets the leaves and sashes back, [house_porch.py](house_porch.py) follows the local grade, and [house_roofs.py](house_roofs.py) intersects the roof planes. A separate porch keeps its own ID. The site and feature choices still require interpretation. No feature selection has been tested on unfamiliar houses in this study.

## Comparison

| Triangles with repeated parts | Earlier | Light | Detailed | Light savings vs Detailed |
| --- | ---: | ---: | ---: | ---: |
| 513 Caroline | 1,406 | 1,309 | 1,839 | 29% |
| 400 Hanover | 3,494 | 10,070 | 16,558 | 39% |
| 918 Marye | 2,256 | 2,824 | 4,406 | 36% |
| 1513 Prince Edward | 2,296 | 4,393 | 7,643 | 43% |
| **Total** | **9,452** | **18,596** | **30,446** | **39%** |

Each count includes repeated pieces. The previous Caroline and Prince Edward models come from Manhattan 3, Hanover from the R11 façade trial and Marye from a verified replay of its automatic R11 fit. The original placements and heights stay fixed. Some of the improvement comes from better observations. Compare the two new variants to isolate trim and geometry cost.

An independent Astra reviewer saw shuffled, unlabeled fronts and entrances. In the first pass the Light steps blended together and its door panels looked painted on. We added a projecting lip to the shared Light tread, a shallow bevel around each recessed panel and a middle rail support. The revision added 432 triangles across the four Light houses. A separate technical review caught the missing soffit under the recessed porch. The final renders also close the trim corner and remove a stray dormer cheek on Hanover.

In the second review the two new versions were roughly tied at street distance on all four houses. Detailed led at every entrance. The differences were most visible in hardware, columns, stair rails, shutter louvers and hood trim. The Hanover entrance stays dark in the porch shade. The reviewer compared resemblance with the recorded features and survey text. They could not inspect the survey photos independently.

Use Light as the starting point for ordinary street views. Consider Detailed where a player approaches the door. Test transfer on fresh sites before choosing the citywide default. Light still uses 1,096 placements and almost twice the triangles of the earlier fits. Hanover alone contributes 10,070 triangles.

## Checks and sources

All four approaches meet the original sidewalk mesh across their width in the sampled ground model. At 918 Marye the end needs a short overlap to account for skew. At 1513 Prince Edward a straight walk would miss the sidewalk entirely. The front path angles toward the available pavement and the side steps meet the cross street. These checks establish geometry only. Unreal collision, frame rate and regional transfer remain untested.

| Roof height differences | Samples | Median, earlier → new | 90th percentile, earlier → new |
| --- | ---: | ---: | ---: |
| 513 Caroline | 110 | 0.10 → 0.07 m | 1.79 → 0.27 m |
| 400 Hanover | 468 | 0.47 → 0.16 m | 3.06 → 2.50 m |
| 918 Marye | 139 | 0.30 → 0.22 m | 1.87 → 1.59 m |
| 1513 Prince Edward | 108 | 0.23 → 0.11 m | 2.41 → 2.12 m |

These are absolute differences against the same 825 returns used to guide the designs. The comparison uses roof surfaces and omits stacks. Hanover has mixed returns from the lower porch and high roof. The large deviations there remain uncertain.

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

**Development cost.** About 1.2 million tokens excluding cache hits for the coordinator and five Astra workers. The weekly account meter moved from 27% to 29% used through the art review. This includes research, code, repeated rendering checks and review. The rounded meter readings do not establish a rate per house.
