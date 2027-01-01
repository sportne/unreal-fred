# Blender exports, Unreal integration and playtests

[Context](#diagnose-a-merged-context-transfer) · [Streamed meshes](#check-a-streamed-copy) · [Collision](#collision-and-movement) · [Frame timing](#streaming-and-frame-timing) · [Playtests](#local-playtests) · [Packaging](#check-a-packaged-regional-build)

## Diagnose a merged Context transfer

Inspect triangle crossings and normals before handoff. Run the [Blender preflight](../tools/phase4b/README.md#check-the-transfer-before-unreal-review) on the merged preview. Its self-intersection test skips triangles sharing a vertex. Review building contacts manually even on success.

**A fix vanished after merge.** Compare the source path and hash in the accepted stage report with the artist handoff. After a correction, record the replacement folder, hash, affected IDs and superseded copy in the local review. Restage and recheck. Start new work from the installed scene.

**A receipt and export disagree.** If the mismatch is unexplained, preserve both, stop publication and report the paths and hashes to the coordinator.

**The exporter reports `Outside trial folders`.** Reviewed scenes can be archived under the batch workspace. To verify a reopened archived scene, stage a hash-checked copy inside the C1 exporter's trial directory and compare the result with the receipt. The approved installed scene has its own read path. Using a trial directory cannot repair a broken linked asset or sibling registry. See the [checked handoff](../tools/phase4b/street/README.md#build-a-checked-preview).

**Seams or intersections.** Inspect the welded parent at transfer precision. A child can be open at a shared seam. Move both sides together. For an existing open foundation, verify continuous burial along the exposed edges. Compare neighbor contacts with the baseline and distinguish seated canopies from walls crossing other buildings.

**A contact disappears after a roof edit.** Compare the shared corner coordinates at the foundation and eave and inspect the joint from both directions. At 415/417 William the sloped front pulled back above the eave while the lower corners stayed together. A changed triangle count alone cannot establish a gap. Investigate any movement at the foot separately.

**Sky shows beneath an overhang.** Look up from the sidewalk and test with one-sided rays. The [Hanover spires and turret](../tools/regional/r17/civic/README.md) had complete silhouettes but open eaves. Close the exposed underside to the actual support outline, which can be off center. Check the face winding from below and avoid doubling an existing soffit.

**Folded faces.** Edge pairing can pass while a wall diagonal crosses a roof. Compare triangle normals with the source polygon normal. Check the exported triangles in plan. On a steep roof, two triangles with nearly opposite normals can still face upward and meet only along their diagonal. Retriangulate actual folds in Blender and repeat the check. Inspect slivers that collapse at export precision in Unreal.

**Unused batch slots.** Trace the unused finish to its source mesh. Remove only empty slots in the owned copy, preserving shared finishes. Re-export and compare per-face material names and geometry outside the intended change. Slot numbers can shift.

## Baking a modular house into one mesh

At [Wolfe Street](../tools/regional/buildings/wolfe/README.md) each panel carried its own texture scale and offset. Apply them once before converting V and use fixed-UV finishes on the combined mesh. Leave instance data intact on pieces that still use the instance shader. Compare the source faces exactly. When Unreal merges coincident corners during build, check face count, order around each face, material and UVs against submitted corners. Verify shading in oblique views separately.

**Unreal shows a different distant mesh.** In the [Wolfe runtime trial](../tools/regional/buildings/runtime/README.md), Geometry Script in UE 5.9 imported 516 authored triangles at LOD1 but rendered 568, exactly half the near model. For an authored LOD1, set its reduction base to itself and its triangle fraction to 1. Reopen the asset and compare the rendered faces and material sections with the supplied mesh. Keep the lower fraction and source base when automatic reduction is intentional.

**An added LOD can change the bounds of the whole mesh.** In the [tree comparison](../tools/regional/trees/experiment/README.md), an upright quad stayed inside the original box but raised BroadTree’s sphere radius from 5.34 to 5.63 m. Compare both bounds after a fresh load. We could center and shrink the resting quad because the shader reconstructs it from UVs. On a conventional mesh that would shrink the visible tree. Check the displaced silhouette in motion near the edge of the view, too.

## Instances shift after reopening a level

Compare the saved world transforms with the intended positions after loading the level in a fresh process. A whole group displaced by the negative of its actor origin points to a lost parent offset. A correct readback during import can miss this.

In the [landscape trial](../tools/phase4roads/landscape_tree_ue.py), the static actor and its instanced mesh component could both use identity transforms. Supplying explicit local transforms then preserved all 109 trees and 109 trunk colliders. Verify rotation and scale as well as position. For a moving parent or an offset level, convert the intended world transforms into the actual parent space instead. Check terrain contact and blocking independently of visible foliage.

## Check a streamed copy

**A render mesh differs slightly on reload.** In [the neighborhood test](../tools/regional/buildings/rehearsal/ue_weld.py), Unreal merged coincident corners in the rendered mesh. First verify the source faces exactly. Then compare the same material, pigment, winding and face count using existing position and UV pairs. A newly combined position and UV still fails, even if both values are close.

In [the three downtown blocks](../tools/regional/baseline/ue_downtown.py), a rendered triangle in material slot 4 reused two complete vertices from slot 3. The triangle itself stayed in slot 4. UE 5.9’s `MeshBuild.h` compares UVs within 1/1024 per axis. For these full-precision meshes we checked texture UVs within that bound and kept position, palette and face material exact. Recheck the builder settings for half-precision UVs or meshes that remove degenerate triangles.

**A regional collision check reports a missing actor or sidewalk.** Around the map origin, three partition helpers had missing or repeated labels. The [probe](../tools/regional/buildings/rehearsal/ue_probe.py) resolves loaded objects by path and checks the package. For a material mismatch, check the importer before editing paving. C1 and C2 map `SiteBrick` to `M_MS_Brick`. Keep the original hit and check the joint height even when the name is expected.

**A walk fails at a tile boundary.** At 321 Wolfe and 510 Charlotte the player crossed two ground meshes between the road and the landing. Compare the [recorded walk](../tools/regional/buildings/rehearsal/walk.py) with the ordered surfaces from the route probe, then reverse that order on return. A single unexpected surface still matters. Mesh names alone cannot distinguish duplicate colliders or a shifted boundary.

**Two selections touch one regional mesh.** Rebuild its cut from the original owner ranges with the entire active set. Test adding a second street, withdrawing a house and restoring it. Check all linked parts and surviving neighbors midway, then compare the final cut with the initial one. A separate, untouched actor should remain byte-identical. In [R12A](../tools/regional/buildings/production/README.md), Sunken and Franklin shared actor 0118. Checking Shaw alone on 0221 would have missed a lost sibling.

**A building changed but the placement map looks identical.** In the regional kit rollout, all 203 affected cell sections still contained buildings after the swap. A cell flag cannot tell you which footprint is present. Pin the site list, per-instance assignments and geometry to the installed revision. Remove only the old face ranges for each replaced ID. Query the new faces and check that the old ranges are absent and neighbors still match. For buildings spanning a zone line, count the site once and test its footprint on both sides. Check the unloaded and reloaded level separately for rendering and collision.

**A house has the right parts but the wrong paint or position.** At Elm, checking the mesh name and instance count missed a moved panel and a paint swap. Compare [the installed group records](../tools/phase4b/streaming/ue_stream.py) with the approved version. Include resolved material paths and keep each transform together with its texture mapping in instance order. Check package or source hashes separately for a material edited in place. Its path may stay the same.

**One site edit can overwrite its neighbors.** The [Sophia transfer](../tools/phase4b/streaming/source/README.md) rebuilds a 24-building mesh from one edited scene and 23 frozen neighbors. Check the accepted revision, current scene, export and installed package before writing. Compare the other members by stable ID, geometry, UVs and material. If a second site changed, reconcile both edits against the current batch first. Refresh the near mesh and its proxy together. A changed footprint or pivot needs a new partition check.

**A clean dependency report can miss a stale reimport path.** Unreal can render cached pixels even when the import source points into a deleted trial. At Germania we imported from the tracked swatches, reopened each package and checked the resolved source path and file hash. Scan for stale trial paths and compare matched views before retiring the copy. For textures created entirely in Unreal, check the generating assets instead.

### Collision and movement

**Only the visible mesh changed.** For the [Hanover church](../tools/regional/r17/README.md#review), we could reuse the walk results after checking that the new mesh had collision disabled and the collision assets, profiles and placements still matched. Inspect the changed views. Repeat affected routes if the walking surface, obstacle placement, streaming or player movement changed. A mesh that supplies its own collision needs a movement check.

**An open passage can still have blocked corners.** For L-shaped piers, probe the inside recess as well as the center and edges of each opening. The [campanile test](../tools/regional/r17/campanile/check.py) checks the recess diagonally, then checks for a solid hit farther out. A single box around each pier passed the center test but filled the recess. Solid rectangular piers need no recess test. Check headroom separately.

**Sky shows through a continuous deck from below.** Check both directions along the underside. Where two open-ended spans change depth, join the exposed edge rings and face the return toward the shallower span. Check the sides too if the width changes. The [station platform](../tools/regional/r17/station.py) needed four returns. The equal-depth [viaduct joins](../tools/regional/r16/bridges/viaduct.py) already meet and would produce degenerate faces. A walking test can miss this gap because the deck collision is separate.

**A cold commandlet misses collisions or reports oversized bounds.** Run identical traces on the source and the copy. In the regional trial both missed thousands of hits until the test read the mesh triangles and probed each hidden barrier before scoring. At Germania the actor bounds temporarily extended to the world origin. Read the triangle count of every component mesh before checking the exact bounds. Compare rays in both directions and check short joins with a player-sized capsule. Test the active cells separately in a running game as the camera moves out and back.

**A door test missed lost window trim.** At Germania, approach tests passed while 154 sideways sweeps lost contact with projecting casings. Sweep parallel to the wall at several offsets and heights and probe obliquely across the jambs. For static closed boxes with the same collision response, remove only faces strictly enclosed by another solid. Preserve exposed relief. Even enclosed faces can matter for rays starting inside, multi-hit queries and parts that move independently.

**Two identical walks diverge at a corner.** At 2405 Charles the player reported walking before the terrain loaded. A fixed delay left the pawn 20 cm above grade and shifted the final approach by 12 cm. For a fixed start on static terrain, wait for both walking mode and the expected floor height. Compare positions by movement tick from first input. A straight capsule sweep can stop where the player slides along a wall, so replay the turn with the actual character.

### Streaming and frame timing

**Check that a control stayed comparable.** Freeze time and weather, read both back at the start and end, and verify the GPU actually ran the intended passes. In the [4090 study](../tools/regional/r185/renderers.md), dusk removed shadow work in setup runs. A later control kept the same scene but lost most of its GPU memory budget to another workload. Keep that result separate. Equal budgets alone cannot establish equal load.

**Measure camera speed against elapsed time.** A 3 m step at 30 simulation ticks per second becomes 450 m/s on a machine rendering 150 FPS uncapped. Use [stationary views](../tools/regional/r185/README.md) for throughput. For real travel, use the verified paced runner, cap rendering at 30 Hz without a fixed simulation timestep, and check distance and elapsed time on each straight leg. Count pauses during travel. Report the initial placement separately. A paced pass cannot prove 60 FPS. Never launch a legacy moving batch directly.

**A distant proxy can keep its original mesh loaded.** After an HLOD rebuild, compare the expected and inspected package lists, including the HLOD layer, actors, meshes and materials. Fail on a missing entry. Query direct hard dependencies in the Asset Registry. Editor metadata can mention a source without loading it. A clean direct check still leaves indirect references and runtime residency untested. Measure memory separately.

**A downtown flight can miss every streaming transition.** Pair the warmed downtown route with a camera crossing a known activation threshold and an elevated skyline view. Compare distant silhouettes to the fully loaded source. Keep screenshots, forced collection and distance-field builds out of the timing runs.

**Visibility snapshots can miss completed level additions.** Enable `CsvCategory LevelStreamingDetail enable` before recording. Compare `AddToWorldLevelCompleteCount` and `AddToWorldLevelIncompleteCount` with `LevelStreaming/NumLevelsMakingVisible`. The last counter can stay at zero throughout a successful crossing. Mark missing columns as unavailable. Check matched images for gaps and avoid pairing mesh names with visibility flags from different frames.

**Test collision placement, readiness and delay separately.** In [R8d](../tools/regional/rollout/R8i.md#trunk-collision), hidden instances could report empty bounds on a cold commandlet reload. Check serialized bounds and actual cooked cell assignments, then pair runtime level visibility with physical queries at boundaries and reversals. Time a separate run without diagnostic queries. A successful hit after teleport can conceal a blocking load. These tests cover the active streaming source only and do not establish readiness for distant AI or navigation.

**Verify streaming in the packaged game.** Whole triangles can push an actor's bounds beyond the nominal section size. In [R8g](../tools/regional/rollout/R8i.md#terrain-and-curbs) the 250 m cuts needed a 252 m grid. Check the cooked cell assignments for grouping or promotion, then move away and return. Compare visible sections, loaded mesh objects and peak memory separately. An unload event alone cannot tell you whether the mesh was released.

**A small edge error can hide a visible surface change.** In the [curb trial](../tools/regional/rollout/R8i.md#terrain-and-curbs), the reduced edge stayed within 1 mm vertically, but new diagonals across sloped faces produced visible shading seams. Check the inside of changed triangles and compare a close oblique view with walking height. When measuring drawing changes, retaining the original collision mesh avoids changing which surface a player stands on. Measure the extra memory too.

**Long scripted flights can exceed Unreal's command-line limit.** The [90 m/s flight](../tools/regional/rollout/R8i.md#current-fast-route) schedules eight poses per command file. Verify positions and directions against CSV rows, including stationary turns. UE 5.9's three-digit log frame counter wraps every 1,000 frames. Use the same scheduling method in both builds to control for its overhead.

**Worst frames can coincide with camera queries.** Report all frames first. Repeat the calculation excluding five frames either side of each query to check sensitivity. A query and real streaming work can coincide, so keep the original timings and avoid assigning cause from the timestamp alone.

**The CPU spike can appear one CSV row early.** In the [R8c GTX captures](../tools/regional/rollout/R8i.md#trunk-collision), UE 5.9 recorded elapsed `FrameTime[i]` at the next tick boundary. Match it to exclusive game-thread scopes at `i−1`. Check that offset against Unreal Insights on the same run before reusing it. GPU, render, camera and aggregate thread counters can have different timing. Test a suspected cause separately with a matched control.

**A successful cook can omit assets.** The first GTX cook reported zero warnings in its summary despite missing 308 dependencies. Search the full cook and runtime logs for missing packages, including display messages. Check the staged IoStore listing against expected assets, then confirm visible materials in a matched shot. When restoring dependencies, repeat the editor comparison on the same corrected inputs.

**Splitting a mesh can change its rendered UVs.** New Geometry Script meshes in [R8e](../tools/regional/rollout/R8i.md#terrain-and-curbs) defaulted to half precision, changing texture coordinates on all 772,846 UV-mapped paving, gutter and curb triangles. World-projected ground can hide this problem. Copy the original mesh build settings and verify the actual render LOD after reopening. Compare attributes by triangle, including the effective material after component overrides. Matching source UVs and triangle counts alone missed this regression.

When updating [218 William](../tools/regional/r16/passage.md#sill-at-218-william), UE 5.9 Geometry Script’s default copy options disabled degenerate removal. Pass the original settings for degenerate removal, normal and tangent recomputation explicitly and check them again after reload. If moving to authored split normals, choose the new settings deliberately and verify the shading.

**A pause in `UnrealEditor -game` can come from editor-only work.** Before changing the streaming grid, repeat the crossing in a warmed Development package with the same camera and content. In UE 5.9 the GTX editor trace showed static mesh compilation waits inside `AddToWorld`. The corresponding asset compilation calls in `World.cpp` are guarded by `WITH_EDITOR`. Check adjacent ticks for mesh waits and use a separate trace to identify other work. A clean warm flight leaves first-use and long-session behavior untested.

**A jump can stall even when the same route flies smoothly.** Time both directions continuously and repeat the jump with the same lead-in. In a separate trace, follow one cell through `RemoveFromWorld` and `RouteActorEndPlay`. At Germania a removal spanned two passes. Starting and stopping the streaming pause screen took 50 ms of a 61 ms frame. Inspect `BeginStreamingPause` and `EndStreamingPause` inside `BlockTillLevelStreamingCompleted` before changing geometry. Total removal time alone cannot predict a pause. One run exceeded the nominal 1 ms allowance and finished without the screen.

**A quick return can hide the reload cost.** Repeat a return to the same camera before and after Unreal collects unused objects. Log the wait away, pending levels, completed export bundles and time spent in `FlushAsyncLoading`. At Elm both returns added seven levels. The early jump peaked below 19 ms with 14 levels pending cleanup. With none pending, loading blocked for 184–231 ms. If the assets stay in memory through collection, the test still measures reactivation. Check a continuous approach separately.

Unreal can append CSV counters mid-run. At Germania the first header had 310 columns and the last had 316. Verify the shorter header is an exact prefix. Keep valid frame times and report coverage for each late counter, treating absent fields as unavailable. Repeat the run if columns move or core timings are missing.

## Combine adjoining previews

Collect the active building IDs by original Unreal mesh before cutting the [remaining faces](../tools/regional/baseline/blocks_source.py). Seven previews shared batch 0122. Their individual remainders held 38,595 to 64,125 triangles, yet only 4,812 belonged in the combined remainder. For a partial installation include only the selected groups. An edited exterior takes precedence over another group's retained copy. When a site was reviewed twice, check the geometry and transforms before counting a repeated placement once.

Compare the collision cuts with the visual cuts. At JQ the merged pavilion kept one of two old IDs. Removing the other left a wall across the path. [Substituting the open shell](../tools/regional/baseline/blocks_collision.py) kept the columns and removed that wall. Check a route across the former obstruction and an unchanged neighboring solid.

Some street meshes share an origin across distant lots. At HV a single surface spanned 1.86 km. [Group whole triangles by their world centers](../tools/regional/baseline/blocks_pack.py) before rebasing to a local pivot. Keep shared fixture instances intact. A tiny edge can collapse when Unreal stores the local coordinates as floats. Check those edges after rebasing if the render triangle count falls short.

## Relocate an editable scene

Open it in a clean checkout with Git LFS. A successful open can hide missing materials. Resolve each image relative to its owning library. The [tree scenes](../Art/World/R5a/README.md) kept their relative link to `Planting.blend` at the same directory depth. Moving one level higher broke it. The [houses](../Art/World/R3a/README.md) needed new links to the existing Elm maps because the old paths pointed into a sibling folder under `Saved/`.

Compare the exported placements, texture hashes and buffers before retiring the old path. Use the documented NumPy version for binary comparisons. Switching from 2.5.5 to Blender's bundled 2.3.4 changed 20 of 158 building array hashes through rounding below 0.000000000001 m.

## Local playtests

**An editor plugin is missing from the packaged game.** In UE 5.9, the default-enabled project plugin produced a generic UnrealGame cook. Explicitly enable the runtime plugin in the project, disable implicit loading in its descriptor and build the project editor and game targets. Check the packaged command in game. The older content-only projects still use UnrealGame. Match captures to the current input receipt as well as the package hash, since a finish change can leave every camera pose identical.

**A packaged startup option appears to do nothing.** In the UE 5.9 Windows Development game, `PostLoadMapWithWorld` ran before the initial `-ExecCmds` took effect. [Woodland grouping](../Plugins/FredLighting/Source/FredLighting/Private/FredWoodland.cpp) waits for the frame counter to advance, reads once at `OnBeginFrame` after the scalability update and cancels pending work on world cleanup. Verify the effective setting with a later status command. For streamed levels or a player that may arrive later, check readiness separately.

Use an existing project for ordinary tests. When a packaged Win64 test is useful, run `python -B tools/regional/playtest.py plan` at the project root. Check the project and default map first. Substitute `cook` to build and `play` to launch. The [helper](../tools/regional/playtest.py) accepts `--project <path>` for a different working source. A cook can write project settings. Use `git diff -- Config` to check for changes.

Successive cooks reuse `Saved/LocalPlaytest/Windows`. The helper checks the previous package before replacement, stores play data outside it and blocks a second session during use. For a failed cook, inspect the pending marker and output before clearing the failed stage. Retire extra projects and comparison builds when the experiment ends.

**The linker reports LNK1104 on an editor plugin.** A background `UnrealEditor-Cmd -game` capture can hold the DLL open. Finish linking the editor before starting captures. For the [city integration](../tools/regional/baseline/README.md), the editor plugin had already passed its keyboard test and its source was unchanged, so UAT could reuse it with `-nocompileeditor` while building the native game. Rebuild the editor first if the plugin or its dependencies changed.

**Two projects share a level name.** For the combined [city](../tools/regional/baseline/README.md), use `cook --city` and `play --city`. Plain `play` opens the startup map. The city receipt links the package to the project path, asset hashes, settings and native plug-in sources. Check it before attributing walks or measurements to an installation. Editing the sources later leaves the old game playable but invalidates it for those comparisons.

[Windows application rules](https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/rules) use the executable path. Reuse helps avoid repeat prompts. Standalone tests pass `-NoTraceServer -UDPMESSAGING_TRANSPORT_ENABLE=false` to reduce background services. UE 5.9 Development still opened trace control on TCP 1985 during an R8i test. A new path can still prompt. Omit these options when testing tracing or messaging.

For unattended menu checks, start with the [offscreen Slate test](../Plugins/FredDevMenu/README.md#check-a-regional-development-game). R12A reused the same playtest folder yet changed the inner executable from UnrealGame to Fredericksburg. Windows asked for network access. The Slate test exercised focus and movement without a desktop click. It cannot confirm a physical mouse click or eliminate Windows prompts for a new executable.

## Check a packaged regional build

**A project copy is missing its mid-distance trees.** Filter generated folders by their location. A recursive exclusion for `Intermediate` removed six shipped assets under `Content/RegionalVegetation/Intermediate` in the [R18.5 renderer trial](../tools/regional/r185/cook_sm6.py). Copy the entire Content tree and compare its inventory with the source before cooking. Exclude a native plugin’s generated `Intermediate` directory at the plugin root. Unreal reported the missing dependencies at Display level, so counting warnings alone missed them.

**A better fit can silently change an older selection.** Finer path segments made 1417 Sunken eligible after the R12A review. Record earlier exclusions explicitly and compare the accepted IDs and mesh hashes when rebuilding. Release a held address separately so it gets its own visual and access review.

**A cut removes the right number of triangles but leaves the wrong wall.** Compare the full owner array to the pinned triangle ranges for each ID before applying either the old or new mask. A one-triangle shift can preserve the total. The [R11E tests](../tools/regional/buildings/r11/test_trial_transfer.py) reject displaced owners and compare every surviving triangle, including its material and UVs. Re-exported meshes with reordered triangles need a fresh ownership map.

**Siding stretches after transfer.** Check the material parent and read the instance data back from Unreal. R11E found the same mist finish on `M_Relief` and `M_Panel`. Only the panel path consumed the four UV values per instance. Solid colors and fixed UV meshes do not need those values.

**A ray misses at a shared edge.** Check either side of the join and sweep a character-sized capsule. Compare with the untouched build. In [R11E](../tools/regional/rollout/R11.md), eight destination rays missed the exact terrain and road junction in both builds. Both surfaces supported the capsule. A wide gap, a height discontinuity or a blocked approach still warrants investigation. A static hit alone cannot establish walkability.

**A material appears to have been replaced.** Compare the exact paths in the UnrealPak listings first. In the Windows [R9 trial](../tools/regional/rollout/R9.md), eight shared assets changed case alone, including `MI_Zinc` and `MI_zinc`. Check that each case-insensitive package name is unique on each side and the content hashes match before accepting a spelling difference. Investigate collisions or changed hashes separately. Keep original filenames for source control and case-sensitive targets.

**A profiler event shows zero cost.** Check how many scored frames actually recorded the counter. During [R8i](../tools/regional/rollout/R8i.md), the control had no level-add column at Market Square and 107 blank samples on each sidewalk boundary pass. Compare totals on routes with matching coverage, such as the two stress flights. Use a separate unload probe if the removal counter is absent.

**A long frame reports zero draw passes.** Keep the whole elapsed time when the log confirms a synchronous streaming flush. The [R15 Fast check](../tools/regional/r15/gtx/measure.py) retained a 149 ms stall after matching the two adjacent draw samples, four explicit zeroes, the full CSV event number and the Critical → FlushAsyncLoading → Good sequence. Both adjacent samples were idle during a 321 ms [canopy test](../tools/regional/r15/gtx/canopy.py) stall. The preceding game-thread spike, full CSV event and matching load sequence confirmed the delay. Missing counters, cancelled loads or a warning with the same three-digit frame number require investigation. On this route eight concurrent loads helped on repeat flights. Check the cold lap separately before relying on that setting elsewhere.

**A character passes through a known blocker.** In UE 5.9 Development, `BugItGo` puts the possessed character in ghost mode. For a walking test, issue `Walk` after positioning, let the capsule settle and sample movement mode throughout the approach and reversal. Check the stopping distance against the sum of the two radii. In the [R8i controls](../tools/regional/rollout/R8i.md) the player flew through both trunks until walking was restored. A slope can still switch the character to falling mid-test. Leave deliberate camera flights and fixed-pose ray tests in ghost mode.

**The staged configuration changed during cooking.** Hash an independent copy before applying the launch settings, immediately before cooking and again afterward. In the [R6 review](../tools/regional/rollout/README.md#regional-coverage), Unreal 5.9 appended Android File Server editor defaults to the staged configuration. Check the entire original prefix and allow only a single verified section with the expected keys. Investigate a changed prefix, duplicate section, unknown setting or changed runtime asset. Keep the local settings values out of review reports.

**The loaded actor count differs.** Check stable actor identities against the accepted map. The R6 readback omitted the generated editor-only minimap. Verify editor-only status before excluding a label. A missing player, terrain or distant actor still fails. Inspect the cooked container for referenced assets and partition cells, launch without a map override and check the actual game on both sides of a streaming boundary. A clean cook alone can leave the wrong startup map.

**A district looks empty.** Compare eligible source alignments, transferred geometry and final surface samples separately. R6 found all eligible road upgrades yet the southwest scenery lacked both I-95 approaches. An earlier export chose tiles by the midpoint of each road. Intersect the full line with the world boundary and check pavement along the clipped portion. A missing road ID at a shared junction can still have complete pavement. Record the location, length and actual fallback either way.

## Before extending to C2 or C3

**`Protected source changed C1`.** The [C3 publisher](../tools/phase4handoff/c3_publish.py) checks both inner scenes and their available transfers against [protected hashes](../tools/phase4handoff/c3_registry.json). Stage11 changed the C1 scene and transfer. C3 still expects their pre-4B versions. The [geography check](../tools/phase4handoff/c3.py) also pins the earlier transfer. The [Unreal package checks](../tools/phase4handoff/ue_c3_reader.py) can pass independently. Changing C2 can also invalidate C3.

Preserve the accepted C1 scene, Context and shared Unreal packages. Never bypass the checks or restore an older pilot to satisfy them. Rehearse a reviewed migration in isolation. Check the C1 scene and transfer against the approved replacements and verify all other protected hashes stay unchanged. Test one shape edit with the existing finish. Verify the intended ID and batch, cross-boundary contacts, collision and walking views. Repeat for stability and test recovery. Multiple finishes per batch need separate importer work.

## Adding stripes to existing surface meshes

A new material slot can shift the index of every face after it. For [new road paint](../tools/regional/r16/ue_finish.py), count each triangle by its material path and packed vertices, including all UV channels. Check that the new pack still contains the full count of every old triangle. This caught changed faces even when total counts matched. A triangle with rotated vertex order has a different byte sequence. Use a separate spatial overlap check for duplicated paint and an angled game view to catch gaps.

**Paint disappears after road simplification.** Test the difference in height at every original and replacement vertex and where old and new triangle edges cross. Even a change of diagonal with four unchanged corners can move the middle by 5 mm. In the [distant ground trial](../tools/regional/horizon/GroundCheck.py) the strip lift was 6 mm. We kept changes within 2 mm and retained the original pavement where needed. Separate bridge decks before comparing heights. Two decks sharing the same plan position can otherwise register a large difference with no change at all.

## A packed material gets the wrong finish

When checking a reused skyline mesh, compare the displayed sRGB byte and bound the change in linear color. The [landmark transfer](../tools/regional/r17/landmarks/ue_landmarks.py) preserved every neighboring byte, although Geometry Script moved one linear channel from 0.068211153 to 0.068211146. Comparing linear floats exactly rejected this valid import. Comparing bytes alone could hide small changes in a mask, so this check also bounds linear error at 0.000001. Keep exact position checks separate.

For [the regional glass](../tools/regional/r16/light.md), the shader can distinguish panes by the combination of linear color and roughness because the kit writes a constant pair per face. Testing the same color at paint roughness catches false positives. Inspect decoded UV values on a known pane and a negative example after import. Check the components that actually use a material copy. Two nearly identical instanced palettes in the city serve plants. This shortcut fails when two finishes share the same values, or when a new tint falls outside the mask. Give those cases an explicit material identity.

## A just-loaded texture reports the wrong dimensions

In a UE 5.9 commandlet the size getter can read a placeholder until platform data finishes compiling. The [R16 road textures](../tools/regional/r16/surface_run.py) passed on import and failed on a fresh reload. Load the batch, issue `unreal.SystemLibrary.execute_console_command(texture, "Editor.AsyncTextureCompilationFinishAll")` once and then check every size. All 27 textures passed on a fresh reload. Keep the check. A small source image or platform LOD bias can still produce the wrong dimensions.
