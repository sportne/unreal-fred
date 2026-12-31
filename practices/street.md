# Screen a street before fitting

1. Freeze the candidate parent IDs and baseline. Check eye height and sightlines from both sidewalk approaches before fitting. Check [dated evidence](references.md) against each frontage, adjoining [porch and canopy footprints](footprints.md), grade coverage and existing hand edits. Record holds and the evidence needed to release them. A solid porch can hide every new opening behind it.
2. Group neighboring untouched seeds with clear wall runs and similar profiles. Describe the observed opening rhythm, roof silhouette and main color breaks before adding trim. Route edited shells and exceptional roofs to a manual copy. Hold unresolved divisions, blocked fronts and unsupported [landings](entrances.md). Keep uncertain cases separate because one revision invalidates the batch cache.
3. Use one assignment and [checked handoff](../tools/phase4b/street/README.md#build-a-checked-preview) per group. Give each writer complete parents. Share a short roster, pinned receipt and matched contact sheets with independent reviewers. Point to full evidence by ID. Return findings together and rerun affected [views](views.md) after fixes.
4. Score each parent for technical soundness, reference fidelity and street appearance. Verify the actor and hit location on opening probes. A clear center trace can miss a downhill jamb gap. A foundation hold allows comparison only. Keep held changes out of any installation candidate and recheck the exact revised transfer through [Context review](../tools/phase4b/README.md#review-in-unreal). Count [preview and installation outcomes](budget.md) separately.

## At a crossing

Check the [City's existing traffic pattern](../tools/regional/r16/traffic/README.md#sources-and-decisions) before relying on direction flags. Twelve one-way records still described traffic before the 2022 conversion. Keep the input and record a local override. A stripe can support a bar without establishing the sign or the right of way. Trace a changed link from end to end, including any barrier midway along it. At [Amaret](../tools/regional/r16/traffic/network.md#amaret-and-rocky-lane) only the stretch from US 1 to Race is one-way. Extending an arrow past Race would send drivers the wrong message. Rocky Lane remains a walking route. After closing a side street, check for old curb returns and breaks in through-road paint. The old Race junction left a 21 m gap in both US 1 stripes.

In an oblique view, trace the sign face to the incoming lane and check the driver's right shoulder from another angle. The corner alone put the [Bridgewater STOPs on Charles](../tools/regional/r16/traffic/pictometry.md#scope-and-checks) on first reading. At a divided street, check each exterior approach and both ends of the median together. Cornell had one exterior STOP and two extra ones in the model. Lewis has a one-way connector, and some medians can have their own controls. A hidden shoulder stays unresolved.

For [shared signposts](../tools/regional/r16/traffic/signs.md#shared-posts), set the lowest street name above the highest traffic plate on either face. Check the lettering from the sidewalk and the approach lane. At Wolfe and Jackson a 1 cm overlap hid letters from below. Crossed names can still obscure each other from directly beneath the post. Check another angle before raising the post again.

At a skewed crossing, project the painted path onto **each** curb. Check the deck, walking surface, finish and collision under the same route. At Washington and Maury a point on the deck had no suitable landing beside it. For a shared mesh, check the full changed triangles against the protected footprint before ruling out the entire tile. This recovered 31 sites near the square while preserving the original map. See the [network checks](../tools/regional/r16/traffic/network.md).

On a skewed approach, project the observed stop line onto that road’s axis before looking for a sign site. At Prince Edward and Kenmore the line is about 22 m from the shared node, where a post fits on the right. A default setback of 7 m forced it to the left. The offset is specific to this junction. At Powhatan the markings could belong to either service-road segment, so the estimate remains. On divided roads, follow the painted route all the way to the other sidewalk. A walk that stops at the median misses the far lane.

Walk the route forward and back with the [packaged player](../tools/regional/r16/traffic/walk_test.py). At Canal and Princess Anne a 7 mm step passed the height check, but a lamp stopped the player. If progress stalls, try a small lateral shift to locate the obstacle. Move the fixture and collision together. Check paint visually too. The misplaced stripe at Willis and Young had no collision and could never fail a walk.

## At the edge of a hand-built block

The [Market Square trial](../tools/regional/blocks/street_ground.py) found 21 tree and fixture positions with no regional ground hit. The existing sidewalk supplied the grade. Include the retained street, its road extensions and regional surfaces when fitting to exposed ground. Check the finish at the wall and at the gutter too. Under a bridge, pick the intended deck or lower path explicitly because the highest surface can be wrong.

For a bright seam between adjoining surfaces, sample the heights on both sides. At the [George service lane](../tools/regional/blocks/hanover/public.md), a 1 mm span crossed a 47.5 mm drop. A narrow vertical face closed the view through the ground while keeping both grades. The east drive changed only 0.33 mm over the same distance and needed no repair. Keep intentional curb faces and driveway transitions.

For [shared streets and gardens](../tools/regional/blocks/expansion/pitt.md), clip the final lawn around the actual paths, vehicle aisles and pool surrounds before placing shrubs. Check both new and retained tree centers against the result. At Hawke a revised lane conflicted with an existing trunk, and the Caroline lot needed five planting wells. Move a proposed edge when practical. A tree in a hardscape cutout can be correct even if it sits outside the main lawn.

When a porch moves, check its new position against the planting plan. At [Dixon](../tools/regional/blocks/expansion/cxfronts.py) the original canopy outline left half the door exposed. Centering the roof protected the entrance but put it over the planned lawn. Update the garden cut to the final extent of the porch. Keep any part of the old cut still used by other geometry.

When foliage appears to block a door in a street view, check the plant's outline against both the paving and the approach in plan. The Parcell shrubs cleared the walk by 78 cm despite the apparent overlap. A clear path can still look uninviting from the sidewalk. On [Shepherd Street](../tools/regional/blocks/expansion/enrich.json), moving two hedge sections under the window improved the view without moving the rest of the planting group.

For a tree well on a numbered sidewalk, keep the face name separate from the tree number. The [planting check](../tools/regional/blocks/expansion/plants_check.py) needs the face direction to test the clear walking strip. For example, `JC01` uses face `JC`. Stripping the digits works for the current 33 sidewalk trees, but a name like `DQC201` would be ambiguous between faces `DQC` and `DQC2`.

Check a parking area from the air as well as at the curb. At [Greenbrier](../tools/regional/blocks/expansion/keeneland.md), tree centers cleared the pavement, but the spaces between the trunks still read as an asphalt lot. Group close wells into planted islands where the stall layout allows. At Keeneland, a broad commercial lot extended over three residential plots. Trace the route to each door after subtracting buildings and planting. Include retained paving across a block boundary.

For a [garage court](../tools/regional/blocks/expansion/beatson.md), follow the paved run through the sidewalk to the gutter. A continuous paved area behind the curb still left a raised edge across 27 garage approaches. A sloped apron covers the edge in a visual study. Check the full width of each opening, and skip doors already opening onto asphalt or served from the side. Test the installed collision separately. On [the Highland terraces](../tools/regional/blocks/expansion/highland.md), tracing connected paving exposed a parking island even after its short walks met the sidewalk. Check the connection width as well. Two surfaces can touch at a point without providing a usable route.

Trace paths through the **finished** paving, including each landing and parking aisle. At [Young Street](../tools/regional/blocks/expansion/beatson.md), a play surface split the trail. After rerouting, the trail still ended at an isolated pad behind a house. On Ludlow the stripes fit, but parallel spaces left no room to enter. Check the maneuver from the street. A sidewalk can continue across a driveway if the crossing is flush.

Check a [bike rack](../tools/regional/blocks/expansion/test_furnish.py) with a parked bicycle in the intended orientation. At CivicSteps a parallel bicycle leaves a 1.30 m aisle. A crosswise bicycle occupies part of that aisle. For [railings](../tools/regional/blocks/expansion/amenities.py), use the surface that actually carries each post. At the Greenbrier pool, sampling the terrain under the raised court would bury some posts by over half a metre.

For edits keyed to triangle numbers, [pin the reviewed face order and material slots](../tools/regional/blocks/buildings.py) separately from the current export. Regenerating both the mesh and its index can otherwise move a garage to the wrong wall while the two files still agree. Stable opening IDs avoid this dependency.

Check thin triangles after the final pivot and precision conversion. On [Caroline](../tools/regional/blocks/hanover/buildings.md), face 2426 of 2317268 collapsed at float32 precision while a second sliver survived. An area cutoff on the source alone would risk discarding valid surfaces.

## Joining paving beside a tree

Check the visible finish and the collision separately. At [Ball Circle](../tools/regional/r16/campus.md), a straight walk already passed with 90 cm of brick because terrain supplies the collision. Widening the path required comparing heights at the combined grade breaks on both sides of the join. Compare UVs using one integer offset for the entire triangle. Testing each corner separately missed an extra repeat across a face. Check both ends from walking height. This test assumes the same projection and material on both sides. A deliberate curb or edging course needs a different join.

## Striping over existing streets

When adjacent carriageways have different lane counts, check both directions in an aerial and compare the painted width to the actual mesh. On [US 1 at Hanson and Cambridge](../tools/regional/r16/roads.md), a four-lane attribute covered sections with just two northbound through lanes. At Cambridge even the divided-road flag missed the separate southbound surface. Check the full length of each stripe independently. The dashes fit the southbound deck, but a continuous outer line would have crossed a 90 cm gap in its supporting surface. Keep all four lanes where the road or a clear view supports them. A missing count in the middle of an intersection may need no stripe at all.

Check one-way flags against the individual block before choosing its paint. The [Washington Avenue aerial](../tools/regional/r16/roads.md#local-centerlines) shows a yellow pair north of Maury despite the `TF` direction code. On 353049 between Pitt and Mary Ball, the same code accompanies a single carriageway beside a median. The view there gives no clear reason to add a centerline. Keep the direction attribute and record paint exceptions separately.

Compare paint against the **installed pavement and previous paint**, including later resurfacing and adjoining blocks. The [R16 road pass](../tools/regional/r16/roads.md) found 17 conflicting links that looked clear against the original road plan. End the lines before the actual crossing, then check in the game at street level. Compare heights wherever surfaces overlap in plan. Clipping every overlap would have cut gaps across bridges with more than six metres of clearance.

Check a bend in plan and in profile before changing its shape. On [Washington Avenue](../tools/regional/r16/roads.md#two-approaches-checked-again-from-the-street), a long flat chord created a sharp turn in the stripes. On Prince Edward the apparent bend followed a change in grade. Smoothing the plan there would have moved the paint off its intended line.

## When a sidewalk climbs the bank

Measure the slope across the walk as well as along it. On [Hanover Street](../tools/regional/r16/hanover.md) the ground rose 1.87 m across a strip just 3.31 m wide. The pavement layer had followed the whole hillside. The curb and partial walk evidence helped locate the likely end. Before removing a finish, check which mesh provides the visible ground and collision, including where the tiles meet. Keep the surface if it supports the player or bridges a hole.

## Where a bridge splits into two roads

Join the connected deck surfaces at the same elevation before placing rails. At [Cambridge Street](../tools/regional/r16/bridge.md), closing the three road records separately left walls across the lanes. Keep the short outside returns where the width changes. Test straight walks in each lane and collisions toward the median and sides. A narrow opening can still let one diagonal walk pass. Use the first loss of forward speed to locate a stop. A capsule can slide along a sloping barrier after contact.

At a grade separation, check each layer against the surface immediately below it. At [Blue and Gray](../tools/regional/r16/bridges/README.md), rail collision was correct but a coarse terrain patch rose 8.8 m through the track. Test the overlapping triangle interiors and look along the lower route. We could repair one patch because the changed normals were interior. A change near the border needs adjacent height samples.

Check stripe support separately. A steep triangle at that join carried the player but failed the paint slope filter. Combining surfaces by plan alone can hide a real gap over a lower road.
