# Street, ground and planting tools

For current **L_RegionalStream** work, start with the [city baseline](../regional/baseline/README.md). The [regional foundation](../../ROADMAP.md#regional-foundation) incorporated Roads 06, continuous ground finishes and instanced trees. The [R16 updates](../regional/r16/README.md) changed streets, crossings, ground, water and planting. The tools here describe the underlying methods and their limits.

| Task | Guide |
| --- | --- |
| Review the original alignments, widths and treated links | [Catalog](catalog.md) and [regional road generation](regional.md) |
| Check a specific sidewalk, threshold or street edit | [Local trials](#choose-what-changes) and [Blender handoff](blender.md) |
| Estimate turf, lots, medians and access under tree cover | [Ground finishes and exclusions](ground-cover.md) |
| Fit trunks, crowns, low growth and river features | [Trees and banks](natural-features.md) |

The local trials below used [regional greybox](../phase4c/PIPELINE.md) ground and the [Market Square](../phase3m/README.md) material library. Fit new sections into a **copy** of the ground. Preserve the adopted block, bridge decks and original terrain assets.

## Choose what changes

The [catalog](catalog.md) describes the regional network. [profiles.json](profiles.json) selects the limited set that gets built. The pilot follows the edges and height of the installed asphalt, including its estimated widths. Use metres along the original VGIN line for a link and metres outward from the common endpoint for a junction arm. Set dimensions once per profile and override only exceptions.

| Trial | Scope | Evidence and limits |
|---|---|---|
| Germania 353920 | Stations 34–179, sidewalks on both sides, paths to 16 front steps | Front edges of adopted stairs constrain the connections. The paths themselves are inferred. |
| Progress at Fall Hill | Three arms with rounded corners and lowered curbs | Corner radii, slopes and drop locations are design estimates. Markings require an explicit choice. |
| William 353509 | Stations 12–38.4, commercial street with a separate sidewalk transition | Keep the roadway short of the protected continuation at 38.83 m. Fit the storefront paving against the adopted façades. Keep open lots clear. |
| US 1 over William | Unchanged control | Check play above and below. Projected crossings need independent elevations and connectivity. |

## Run offline

Use desktop Python with the Phase 4C dependencies including NumPy, pyproj and Shapely 2.1+. Keep the pinned Q3 2026 VGIN pages, `geo_b4` boundary and diagnostics, published C1 and C320 ground transfers and adopted Elm Blender scenes available. Run from the project root. Keep any artist changes separate from generated exports.

```powershell
python -B tools/phase4roads/catalog.py --work roads2
python -B tools/phase4roads/geometry.py --recipe Saved/roads2/catalog/current/recipe.json --out Saved/roads2/geo
python -B tools/phase4roads/catalog_check.py --work roads2
python -B tools/phase4roads/geometry_check.py
```

For another design use a fresh output directory. Select just one area with `--area Germania` or `--area William`. A change can invalidate one link and its endpoint junctions while the transfer still assembles a whole area. The other patches must keep their original geometry. The offline fixture exercises a driveway and a striped crossing without installing either on Germania.

The 16 [stair controls](entries.json) carry source fingerprints. After a building revision, confirm the adopted transfer corresponds to the current source scenes, then run `python -B tools/phase4roads/geometry.py --refresh-entries --out Saved/roads/candidate`. Compare the staged controls with the steps in the assembled world before updating the checked-in inputs.

## Bring a commercial walk to the storefronts

Use the base of the wall, excluding display trim, eaves and projecting sills. William's [frontage controls](frontage_controls.json) locate the eight modeled thresholds and the adjoining road extension. Recheck the controls against the published C1 buildings and fixed road before using another revision. The [frontage code](geometry_front.py) expects straight, contiguous walls along a near-parallel street. Split a block at a break in the wall line. The open lot beside the bike shop shows why paving to an extrapolated wall would cover too much ground.

Set the end of the sidewalk independently of the end of the road. On William the pavement cut stops at 38.4 m, while the sidewalk continues on existing terrain to 42.6 m. Leave the protected extension fixed. The two narrow remnants at its edge inherit the existing surface height and take a concrete finish. Compare the actual overlap area before and after, as inspecting the protected asset's checksum alone misses encroachment.

Inspect both clipped pieces and intact neighboring triangles at the end of a cut. Checking only split faces left one visible green triangle against the bike shop curb. The two ends together required a finish change on about 1.03 m². Keep the selection local to that join. A planted strip or open setback should retain its original finish.

Check the clear path, the strip next to the curb and the apron at the shop separately. The second William pilot reduces the peak sideways slope on the path to 5.48% including the end, while the interior peak rises to 2.00%. Slopes on the edges still exceed 10%. Probe threshold centers and jambs against the reloaded collision. A vertical trace beside a shop may hit a projecting sill before reaching the paving. Inspect which surface it hit and verify the approach from the sidewalk.

## Preserve edits and check the finished grade

Compare the original and revised geometry, UVs, finishes and IDs for the **entire edited patch** before carrying a manual correction forward. A changed Progress intersection left the Germania curb edit intact. A second change to the same patch failed the check. Matching patch data still cannot detect a moved stair or a change to neighboring terrain. Repeat ground and door checks in the assembled level.

Sample the old triangles along the full width of a transition. A continuous perimeter alone can hide a steep triangle connecting opposite sides. Inspect the slope along the route and across it, separating end tapers from the main walk. In the first William pilot the maximum sideways slope was 1.65% within the walk and 10.13% including the existing tie. Preserve source precision through normal calculation to avoid changing shading outside the cut.

1. Read each area report. Check paired cut edges, first risers, walk slopes, grade transitions and surfaces under the entrances. Fix the source of any conflict before relaxing a check. A steep existing edge can survive a perfect join.
2. [Seed Blender once](blender.md). Preserve stable part IDs. Resolve competing changes on the same patch explicitly.
3. Keep exactly one ground surface at each replaced elevation. Combine the matching retained road and terrain with the exported new sections. Check original UVs, normals, collision and material slots after reloading. Compare both sides of each join at walking height and recheck the Market Square controls.
4. The Unreal trial uses shared mesh packages in a disposable project copy. Do not copy those packages into the main project. Resolve map ownership, reimport, collision and streaming before adoption.

The source alignment is VGIN Q3 2026 (CC0). Elevations inherit Phase 4C estimates based on public-domain USGS 3DEP. No municipal pavement outline is required. The trial estimates ground finishes and dimensions. Parking, planting, lane counts and curbside space inform planning. They do not place props or create a traffic simulation.
