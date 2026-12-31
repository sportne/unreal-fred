# Regional road generation

[Roads 06](#connect-existing-walks-and-add-divided-streets) supplied the regional pavement integrated at R2. For the coverage and access exceptions see [regional coverage](../regional/rollout/README.md#regional-coverage). Check [later street work](../regional/r16/README.md) before applying any revision. These commands reproduce the offline input stages. They do not update the [current city](../regional/baseline/README.md).

Start with the matching C1, C2 and C3 Blender publications and the pinned inputs described in the [street catalog](catalog.md). Work on an isolated copy of `L_RegionalStream`. The published road triangles supply the pavement edges and elevations. VGIN Q3 2026 centerlines (CC0) supply identity, direction and classification. The ground incorporates 2022 USGS 3DEP data (public domain). Sidewalks, drops and finishes are design estimates.

## Start with three adjoining blocks

Run from the project root with the [pilot dependencies](README.md#run-offline).

```powershell
python -B tools/phase4roads/regional_plan.py pilot
python -B tools/phase4roads/regional_geo.py pilot
python -B tools/phase4roads/regional_geo_check.py pilot
python -B tools/phase4roads/regional_plan_check.py pilot
python -B tools/phase4roads/regional_plan_coverage.py pilot
```

Check Charles, Prince Edward, Hawke and Fauquier at eye level. Check the transition to brick on Princess Anne. Follow both sides through the corners. A walk on every arm may still leave a gap around the corner. Check the rendered material scale, the reloaded collision and the join with the original ground.

After the sample passes, repeat the commands with `region` in place of `pilot`. The geometry command accepts `--workers 3` to build independent areas concurrently. The plan and mesh transfers go under `Saved/roads4`. Keep manual Blender work, earlier trial copies and the production project separate. Where the earlier `Saved/roads3` exports are available, run `python -B tools/phase4roads/regional_plan_runs.py region` after coverage to compare both versions. Use `pilot` for the three-block comparison.

The protection check uses the local `Saved/roads2/world/SM_RoadExtension.json` readback pinned in [frontage controls](frontage_controls.json). Compare it against the installed extension again if that mesh changes.

Check new surfaces against protected footprints across **all** published areas. At King Street, part of the Cambridge Street deck belongs to C320 while the ground belongs to C326. A check confined to C326 missed 23.75 m² of projected overlap. Keep the two approaches in `BRIDGE_EDGES` on the asphalt fallback until a separate review establishes clearance and the intended walking route. Overlap in plan alone cannot establish a physical collision.

## Read the results

- Keep the existing treatment on the Market Square perimeter and its fixed approaches, bridge spans and questionable or separated crossings.
- Apply the asphalt finish to eligible installed pavement. Divided roads, alleys, scenery-only links and most major roads stop here. A major-road code also occurs on ordinary downtown shopping streets. Check the street name, lane count and divided status before excluding a corridor. Avoid extending a rule to its highway ramps.
- On eligible streets, trace shared pavement and terrain edges through junctions. Fit a gutter, curb and walk only where the terrain can be replaced cleanly. Try a narrower strip where needed. If a cut fails, isolate the failed edge and retry the adjoining runs. Leave the asphalt in place when a walk fails.

Report the length of playable centerline with both sides, one side or asphalt alone. Report the length of constructed sidewalk separately. A street with a single successful stretch can count as a treated ID while much of its length still lacks a walk. The full source alignment can also run well past the edge of the model.

Compare gaps on the same edges in both runs. The candidate length already excludes edges too close to buildings and can change between versions. Track losses as well as additions. A shorter gap can still interrupt a walking route.

Record the final geometry hash and the eligible edges with the gap inventory. Recompute counts after the last paving change. The Roads 06 count covers only breaks between two paved ends. Check streets without paving separately.

Check blocked paths on added pavement even when the baseline hits the same obstacles. On Day Street (736947), an existing building cut across the new sidewalk. All 30 lateral probes hit it. Sweep across the usable width, identify the actor and inspect the approach in the level. Separate perimeter barriers from building conflicts and flag blocked stretches before counting them as walkable.

## Check which side has a sidewalk

Roads 05 uses the city's [EdgeOfPavement layer, 19](https://maps.fredericksburgva.gov/arcgis/rest/services/OpenData/OpenData/MapServer/19) for **sidewalk presence only**. The owner confirmed this use on 20 December 2026. The survey date is unknown. Keep city polygons, coordinates and feature IDs in memory only. Do not save the service response, trace the edges or infer permission for other uses. VGIN supplies our alignments. The installed street and terrain meshes still determine all construction.

Use `python -B tools/phase4roads/sidewalk_evidence.py` for an authorized refresh. For ordinary rebuilds reuse the local `Saved/roads5/evidence/sides.json` and `report.json`. Check the retrieval date, source pin and digest. Append `--city-sides` to each command in the three-block sequence above, then to the regional sequence and `regional_plan_runs.py` comparison. This writes the separate Roads 05 preview and compares it with Roads 04. Leave off the option for the earlier estimator.

Read left and right facing along increasing VGIN station. Check the direction after clipping. A sidewalk across the end of a street can create a false positive on both sides. Sample away from junctions and reject ambiguous assignments near adjoining roads.

Run `python -B tools/phase4roads/sidewalk_evidence.py --verify` during an authorized refresh to repeat the live query without writing and check the result in both directions. Reversing a street must swap its labels. When testing evidence in thirds, give both ends the same number of samples and put the remainder in the middle. Uneven rounding changed the result on Kenmore Avenue (353120). This check alone cannot tell which road owns a walk at a junction. Check the nearest competing alignment too.

| Side label | Interpretation | Preview decision |
|---|---|---|
| `yes` | Sustained evidence along the interior | Allow that side on eligible whole links, subject to geometry and clearance checks. |
| `partial` | Some support, uncertain extent | Keep the previous treatment. |
| `unobserved` | No nearby match on this side despite strong coverage opposite | Flag for review. A short walk at a corner may lie outside the sample. |
| `unknown` | Insufficient coverage or unreliable assignment | Keep the previous treatment. |

Count supported sides, eligible sides and built lengths separately. A divided avenue can have strong sidewalk evidence on its outer verges while its median still requires separate handling. A building conflict can prevent placement even on a supported street. Check the two sides independently against the exported curb edges, then inspect the changed corners and crossing approaches in Unreal.

For an incremental comparison in the same Unreal build, reuse a verified mesh readback only if both the installed package and packed transfer match their archived hashes, including the material slots. Always reload actors and repeat world collision probes. A moved actor or a collision override can change a route even with identical mesh data.

## Connect existing walks and add divided streets

With verified Roads 05 outputs in place, replace `--city-sides` with `--roads6` in the pilot, regional and comparison commands. Use the same local side classifications. The [incremental pass](regional_gap.py) cuts into the remaining earth and retains prior paving. Check unchanged faces, material assignments, texture coordinates and heights before judging the new work.

- **Divided streets.** Locate the other carriageway of the same road along the segment. Require consistent lateral separation at seven or more of nine stations, a strong sidewalk match on the outside and a completely playable segment. Test both ends and the midpoint of each proposed curb edge. Stay clear of protected approaches and decks across all mesh owners. At merges or ambiguous parallel roads defer the side. Check length per side, since a short isolated stretch can make a whole road appear covered.
- **Gaps up to 10 m.** Follow the two existing ends, including gutter, curb and changes of width. Round working coordinates on both sides of the cut to the same precision (eight decimal places in metres) before intersection. Recheck edge pairing, height, clearance, texture and grade after the cut. Preserve the Day Street obstruction hold. Never bridge a gap just because it is short.
- **Compare like with like.** Match the original missing edges and the paved edge at each end. Count new gaps exposed by extending the network separately from losses of previously laid sidewalk. Verify pedestrian width on the union of reloaded paving and both old approaches. Shrinking only the new strip by 36 cm missed a pinch on Willis Street (353325). A continuous edge does not establish a continuous 70 cm path. Sweep the route in the integrated level too.

## Choose a sidewalk finish

The [planner](regional_plan.py) sets district estimates for brick on parts of Caroline, William and Princess Anne. Elsewhere it starts with scored concrete. Use `STYLE_OVERRIDES` for individual road IDs and `SIDE_STYLES` for one-sided corrections. Left and right follow increasing station on the source line, independent of traffic direction. Keep a block's treatment consistent unless the references show a change.

Check the texture repeat in both directions. The concrete image covers 4.5 m along the street and 3.5 m across. Brick repeats every 2.4 m in each direction. When a finish changes at a corner, choosing a material independently for each triangle can leave a zigzag. Keep the corner triangles together and place the change on an edge running from the curb to the back of the walk. This rule assumes all vertices fall on one of those boundaries. If the mesh has interior vertices, define the dividing line explicitly. Recheck the material and texture scale on both sides of that edge.

The owner's street photographs and the [city's Caroline Street photographs](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/24005?fileID=23472) support brick in specific locations. The [Pathways plan](https://www.fredericksburgva.gov/DocumentCenter/View/11943/Fredericksburg-Pathways---A-Bicycle-and-Pedestrian-Master-Plan?bidId=#page=129) describes an existing concrete walk on William between College and Sunken. The [comprehensive plan](https://www.fredericksburgva.gov/DocumentCenter/View/30034/FXBG-Forward-Comprehensive-Plan) identifies possible gaps in Area 5 and distinguishes existing and proposed brick in Area 7. Use these documents as references only. Coverage, block limits and side choices remain estimates. Reuse the project's existing street materials.

## Check a partial result

- **Apparent pavement gaps.** Keep the original road ID across area boundaries and merge projected intervals separately on each side. At a junction another road may own the pavement under the centerline. Inspect the installed faces before treating an unassigned interval as a hole.
- **Short, disconnected walks.** Two stretches can cut the same large ground triangle without touching each other. Subtract their footprints together, then check the signed edges and heights of the complete replacement. If the footprints intersect, defer the conflict. The [mesh audit](regional_geo_check.py) checks joins and grade but cannot confirm individual door or stair clearances.
- **A corner breaks up despite enough space.** Start the gutter at the installed road height and keep the far edge tied to the existing ground. Check along-street and sideways grades separately. A 2.25 m verge gives 1.77 m of paving after the gutter and curb. The narrower 1.70 m option leaves 1.22 m. A local obstruction can narrow a whole run. Review long narrow runs and curb drops at patch ends before accepting them.
- **Distorted paving at corners.** Several vertices can project to the same distance along the street. Use a local planar projection in metres when texture coordinates collapse or reverse. A positive texture area still permits long, narrow stretching. Inspect joints from walking height and check stretch along both axes.
- **Unreal reports fewer triangles.** Check the coordinates at Unreal mesh precision. Two corners of a thin triangle may round to the same point. Record each collapsed face, check adjacent edges and compare the reloaded mesh with the packed transfer. Keep the count check for every other face.
