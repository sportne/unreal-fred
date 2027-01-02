# Check a suspected visual defect

When checking exposure changes, compare identical motion with manual exposure and allow for delayed GPU readback. A cut can reset adaptation. In the [William Street test](../tools/regional/r20/transition.py) at 30 Hz, calling `LogLoc` immediately after `BugItGo` reported the new pawn position and the previous camera rotation on all three passes. Check that offset across the sequence before diagnosing a route error. Settled stills should match the requested pose directly.

1. Compare a correction with the revision that showed the defect. Keep the original baseline for the overall comparison. Match camera position, orientation, lens and lighting. Verify eye height over the walk. A Sophia baseline camera sat inside the original porch. Recapture both views from a valid position. Test the first few metres of the sightline as well as the camera center. In [the Lafayette court](../tools/regional/blocks/expansion/lafayette.md), the original position was outdoors but faced a wall only 1.2 m away. A close doorway study can legitimately start that near. Judge clearance by what the view is meant to show.
2. Test perspective before reshaping geometry. At 1013 Princess Anne a close view hid the roof pitch. Back up, inspect an oblique view and compare the measured rise and run. If an opening disappears, inspect adjoining faces too. A stretched chimney wall hid the loft at 818 Sophia.
3. Verify the feature is visible before scoring the image. At 417 William a proxy tree hid both dormers even in the closer view. Keep the ordinary street shot and label any view with the canopy hidden as diagnostic. Use geometry checks to confirm contacts that images cannot resolve.
   For an opaque seed mass, compare the center sightline hit with the transferred building triangles to identify the obstruction inside a merged Unreal actor. At 1105 Princess Anne that identified the separate solid porch footprint. A single center ray can miss a visible façade or hit part of its recess, so inspect the whole render as well.
4. Repeat the flagged view and [block review](../BLOCK_WORKFLOW.md#integrate-and-review) in the reloaded level. Walk both approaches with neighboring buildings, fixtures and collision active. For each deferred check, record the build, paired views or route and outcome in the local review. Carry unresolved issues forward, including pre-existing gaps.

On a slope, an unseen connection may be below the sightline. On the [Hanson curve](../tools/regional/blocks/expansion/wellford.md), two walks looked like lawn from across the road. Both connected to the pavement. From the same review, a walk at the Gunnery parking lot stopped in grass before reaching the aisle. Follow the emitted paving to both ends before adding a second walk.

For previews that replace streamed actors, start where Unreal can load all originals together. At Mary Washington the terrace worked, while the quad left one batch unloaded. Recheck after each camera move because an original can reload. For distant sites such as [Chatham and Carter](../tools/regional/blocks/expansion/README.md#chatham-and-carter), split the run and count shared placements once.

For settled comparisons, check the first overhead frames for unloaded materials. At Germania two slate roofs showed checkerboards that cleared after warmup at the same camera poses. Keep cold-start evidence separately when assessing streaming. Investigate the material if the pattern persists.

Check a reused camera route against the street map before describing it. The [historical Town flight](../tools/regional/blocks/hanover/gtx/README.md#historical-comparison) follows Sophia even though the report called it Market Square. Repeating the recorded poses preserved the wrong label. Check points along the route where a road bends.

For views through railings, sample sightlines from eye height to several points across the space. At the [Hanover courts](../tools/regional/blocks/expansion/campus.md) a solid fence blocked all 120 samples. Open rails blocked eight. That isolates the fence. Check the complete view too, including the net, trees and grade.

For procedural alternatives, judge the street view before reading measurements. A plausible draft can still lose to the existing building. In [R11](../tools/regional/rollout/R11.md#walking-height-review), Kenmore lost its upper windows despite a close roof fit. The Charles entrance improved even though the roof still differed from the scan by 1.59 m. Use measurements to diagnose the issue a player sees. A picture alone cannot establish collision or access.

## Comparing street lamps

For [fixed fixtures](../tools/regional/r20/night_views.py), match mesh and world position before comparing fade weights along the same route. The 922 Caroline lantern occupied slot 0 in R20B and slot 5 in R20D. Different approaches can legitimately retain different nearby lamps. If the fixtures themselves move, match their source IDs instead.

## Comparing nearby shadows

To strengthen contact near the camera on the GTX profile, check the effective ambient occlusion settings first. In [R20C](../tools/regional/r20/README.md#r20c--shadows), increasing intensity from 0.50 to 0.70 and fade width from 50 to 70 m together kept the same nominal fade from 30 to 80 m. This depends on UE 5.9 GTAO with spatial filtering and the default power. With the spatial filter disabled, the intensity adjustment can be bypassed. Check a close porch and a distant roof view in the actual game before judging the change.

## Haze and the sky

Match game time as well as the weather and sun presets. The painted sky keeps moving when the sequences pause. In [R20D](../tools/regional/r20/README.md#r20d--atmosphere), matching each shot by fixed tick aligned the cloud field across six settings. Use partial cover to test cloud shadows, then clear and fully overcast skies as controls. The 10 km height-fog cutoff keeps analytic haze off the distant dome. Volumetric scattering is composited separately, so compare a strip of open sky as well as the horizon.

## Approaching lights and rain

Track a lamp by its world position before it enters the foreground. Compare its first visible contribution and its largest change per frame. In [R20F](../tools/regional/r20/README.md#r20f--rain-and-streetlights), two lamps were already inside the 65 m search range but had to wait for one of eight lights. Increasing the search radius alone would leave the delay. Where the lamps are already active, check their spacing against the size of each pool instead.

Hold the sky overcast to isolate rain. Look diagonally under cover so the camera can see both blocked and exposed drops. Looking straight out from a narrow canopy can legitimately give zero blocked drops. Check the paving from both directions as well. On the William stairs a head-on camera saw mostly risers, while the reverse view showed the wet treads.

## Facets on a slope

Find which mesh supplies the visible face. A constructed bank can sit above
the terrain and use the same material. Compare smooth corner normals first,
with positions fixed. In the [R19 study](../tools/regional/r19/README.md)
this softened the canal bank only after the separate bank mesh was included.
An angular waterline survived because shading cannot move a silhouette.
Inspect the profile before adding geometry or resampling heights. Match camera
order and settling time when comparing fine grain so texture streaming does
not decide the winner.

For path edges, check the visible material at the camera and across tile
boundaries. At UMW the mask was correct and three sod assignments succeeded,
yet the visible lawn used `MI_3L_Privet` on separate surface meshes. Trace
both sides of a path and verify projected hits against the image before
changing a shared material. A camera can also see triangles owned by
another tile. Check the actual
paving edge in the integrated view. At a shoreline join inspect both ends
from an oblique angle. Matching vertices can still leave a color seam.

## Match the checks to the edit

For an isolated visual repair, compare the affected view and a second angle in the integrated level. Check contact locally when the player can reach the change. Save full route repeats for a consolidated build or changes to the systems those routes exercise.

The [218 William sill](../tools/regional/r15/gtx/README.md) changed 12 triangles. A full rerun measured a median difference of 0.073 FPS against normal variation of about 1 FPS. By contrast, a distance switch on a shared street tree can affect many views at once. Check shared assets, shaders, lighting and streaming on representative routes before expanding them. Repeat the relevant movement tests when collision, loading or access changes.

## When faster rendering causes a streaming pause

Measure distance against elapsed time. With an uncapped camera advancing 3 m per frame, [the GTX trial](../tools/regional/r15/profile.md) actually covered 210 m/s. Keep those pauses in the throughput result. Repeat the same path paced at the intended 90 m/s to check streaming and record the initial teleport separately. A capped run cannot measure uncapped FPS.

For [R20G](../tools/regional/r20/README.md#r20g--renderer-comparison), the fixed step belongs to photography only. For measured travel remove fixed-step flags, confirm the limiter readback and report distance divided by elapsed seconds per window alongside the worst frame. An average can hide a hitch. When shortening a long UE command line with `exec`, check the macro dispatch, expanded command and resulting view. Seeing the macro name alone only proves dispatch.

## Check a foliage speedup

For [the GTX distance trials](../tools/regional/r15/gtx/DISTANCE.md), hiding distant trees made the depth pass substantially faster even though the triangle counter barely moved. UE 5.9 on D3D11 records draw calls on the indirect path without adding their GPU-selected instance triangles to `RHI/PrimitivesDrawn`. The counter includes direct indexed draws. Check the depth and base passes, total GPU time and a moving view with the original trees alongside it. A visible change in a still cannot show a delayed reappearance on a turn.

**A cheaper GPU pass can move work elsewhere.** Check the active pass settings and draw counters alongside the timings. In the [GTX canopy comparison](../tools/regional/r15/gtx/DISTANCE.md#canopy), a camera-facing tree reduced the depth prepass from 2.35 to 1.81 ms. With `r.VelocityOutputPass=0`, its depth moved into the motion-vector pass, which took 0.68 ms. Compare their sum and then total GPU time. If both passes run concurrently or velocity writes happen elsewhere, adding their durations can mislead. A missing timing only counted as zero here because all 220 frames also recorded zero velocity draws.

**Check the projected horizon before estimating LOD distances.** In the [canopy trial](../tools/regional/trees/experiment/README.md), Unreal preserved vertical framing. The stock camera used the `FOV 78` command at its 4:3 reference aspect and produced a horizontal field of 94.39 degrees at 16:9. A literal 78-degree horizontal estimate put the Lafayette horizon more than 80 rows too high on the 864-line input grid. Match a known silhouette in a rendered frame. Constrained cameras and other aspect settings can behave differently.

## A changed material works on only some meshes

After a parent swap, load a known instanced consumer in a fresh game
process. Search for `missing usage flag` and `Default Material will be used`.
In [R19](../tools/regional/r19/README.md#review-decision), white and cream
siding compiled but fell back on instanced meshes. A dedicated parent with
instancing enabled cleared both warnings in the same 35 views. This only
covers loaded consumers. Check any importer that requires a specific
parent separately.

For local wear on shared materials, check how each mesh maps the texture
before using its coordinates to select edges. The [Lee trial](../tools/regional/r19/trim.py)
uses the full 0–1 width of each stair nose. Sills use metres instead.
Thresholds can reuse some of that range, so include a neighboring door
in the comparison.

Check the **exported** UVs when a shader uses a special value to recognize
part of a building. The [regional trim](../tools/regional/r19/region_walls.py)
has constant Blender UVs of (0,0) on returns. They reach Unreal as (0,1).
Box ends share the marker. This test only applies to that export recipe.

For site-specific glass, take the [pane list](../tools/regional/r19/region_shop.csv)
from the final assembled openings. GE 2310634 kept 14 of 24 provisional
panes after the wings were joined. Retaining all 24 would project shelving
over doorways. Use each pane’s own facing and sill, especially at corners.

## Sunlight gets through a porch roof

Check the underside in both directions. At [703 Lee](../tools/regional/r20/README.md#703-lee) the two ends met the house, but a step in the surveyed outline left a triangular gap over the door. Check coverage along the entire wall and confirm it in oblique, sunlit views. Overlap in plan can still leave a vertical opening. Fix the joint before adjusting shadow bias.

When rewriting an existing multilevel static mesh with Geometry Script, compare the saved screen thresholds as well as triangle counts. UE 5.9 kept all three counts at 703 Lee but cleared the thresholds. [Wait for the reduced mesh, restore the thresholds and reopen the asset](../tools/regional/r20/lee_porch.py). A single-level mesh has no distance switch to restore.

## Windows disappear in a whole block

Compare the **default player camera** with the benchmark lens and move through a switch in both directions. At [Lewis Street](../tools/regional/r15/README.md), a 78° capture kept the white sashes while the same pose at the default field of view lost every sash. Unreal evaluates the projected size of the entire mesh. A camera can stand near the last house in a group and still be far from its center. Base a close-view margin on the rendered group bounds and the actual projection. Check the result in the game. A wider lens or a different LOD scale can shorten the margin. Distance-based streaming follows a separate rule.
