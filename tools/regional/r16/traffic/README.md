# R16 · Street controls

Use `/Game/World/Regional/L_RegionalStream` for the full city. At William and Princess Anne, compare the through indications looking south on Princess Anne with the ones looking east on William. At Charles, turn toward William to see the stop signs, street names and one-way arrows. At Charles and Frederick, walk down the lowered curb and back. The smaller startup map retains the original square layout and gains live indications on its existing heads.

## Visit the corrected streets

In a development build of the regional city, use `Ghost` in the console and enter one of these views. Wait for nearby streets to load. Return to `Walk` on clear ground.

| View | Console command |
| --- | --- |
| Wolfe and Jackson, looking up at both names | `BugItGo -16442 70698 478 16.7 174 0` |
| Race stop facing Amaret | `BugItGo -119945 -134054 922 6 -111.6 0` |
| Amaret walk beside US 1 | `BugItGo -121018 -136183 920 -10 127.4 0` |
| Rocky Lane from Caroline | `BugItGo 43150 84970 489 -11 -26.7 0` |
| Rocky Lane from Sophia | `BugItGo 51786 80809 -546 -1 154.3 0` |

## What the coverage means

This is an intersection-by-intersection reconstruction for the playable area. No comprehensive sign register or field timing plans were available. A marked crossing, a stop bar and a pole carrying a sign are three different observations. Aerial paint is useful for the first two. Aerial views rarely resolve the third. Estimates are part of the model.

| Pass | Result in the model | Limits |
| --- | --- | --- |
| A · Inventory | Reviewed 382 junction nodes with 1,323 road ends. Grouped 41 of those nodes into 27 signalized intersections with 88 incoming approaches. | The screen starts at junctions with at least three road ends. A divided road can produce more than one node. Standalone driveways, mid-block signs and every sign outside the playable boundary are beyond this survey. |
| B · Furniture | 645 new street-name blades, 370 stop, 13 yield, 15 all-way, 124 one-way, 27 do-not-enter and 18 speed plates. Each of 103 pedestrian warnings has a separate direction arrow. | 313 additional named junctions and four Market Square corners. Downtown brown and outer green are estimates. A sign in the game is not evidence of its real location. |
| C · Paint | Of 235 crossing legs selected from the survey, retained 122 and added 113. Of 210 selected bars, retained eight and added 202. Added the William Street crossing and island at Adams and Stafford, plus two double-yellow runs on Maury. | Two of these routes now continue across the second half of US 1 at Fall Hill. The numbers include the [four special junctions](square_traffic.md). Counts refer to the original survey legs. The two continuations extend existing routes. Earlier markings outside the selection remain except for a misplaced crossing through the middle of Willis and Young. Two ambiguous transverse lines were held. |
| C · Curbs | Lowered 205 of 256 raised ends at 155 crossings. Of 274 crossings checked outside the four square junctions, 188 now have two near-flush, regraded or paved ends, 64 have one, 22 have neither. | The 274 include 55 legacy crossings beyond the aerial selection. The [landing record](landings.json) locates all 51 raised exceptions. Other exceptions include missing sidewalk, discontinuous ground and driveway transitions. A flush probe alone cannot establish an accessible route. |
| D · Indications | Across the city, 175 vehicle faces, 138 pedestrian faces and the original countdown use a common 64-second cycle with local offsets. The startup map has three vehicle and five pedestrian faces, plus the timer. | Two opposing traffic axes, parallel walks, flashing clearance, amber and all-red. Timings are illustrative. There is no vehicle simulation, turn detection, push-button call system or protected-turn controller. |

The 27 modeled signal groups include 23 with marked crossings. The [aerial survey](observations.json) shows stop lines but no clear crosswalk markings at Charles and Lafayette, Kenmore and Lafayette, Belman and Blue Gray, or US 1 at Hanson and Princess Anne. These remain vehicle-only in the model. At divided roads check the whole intersection before counting a missing crossing. One node can be the unmarked half of a controlled junction.

The 1,418 plates use one original [sign sheet](signs.md). The layer adds 577 signposts, 82 vehicle masts and 44 independent 4 m pedestrian posts. It reuses supports where possible. The [signal note](signals.md) covers display hardware, controller pins, cooking and the removal of an erroneous mast and its collision at Charles and William. The [street model](network.md) covers road direction, fitting and grade.

## Sources and decisions

- [VGIN Q3 2026 road data](../roads.md) provide names, classified links, widths and traffic fields. The source is CC0. Preserve the supplied direction separately from the modeled direction. The [network table](network.md#reading-the-network) lists 14 direction corrections and two links excluded from vehicle movements.
- On 30 December 2026 we inspected the [Virginia Base Mapping Program most recent imagery](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS/MapServer) at the junctions. Use the [coverage notes](../roads.md#coverage) for the 2025 tiles and [service terms](https://www.arcgis.com/home/item.html?id=0507f50c7db34ac9a726a59c65edd8e1). The city reports and aerials were visual references only. No imagery is part of the art or the packaged model. [Observations](observations.json) separate screening, visible markings, signal hints, grouped phases and manual decisions.
- The city's [FY 2024 plan, page 6](https://www.fredericksburgva.gov/DocumentCenter/View/26014/FY-2024-CIP-Volume-I#page=6) records the two-way conversion completed in October 2022. Twelve Washington, Maury and Fall Hill source segments still described one-way traffic. The local correction adds a fourth approach at Fall Hill and Germania.
- The [downtown study of existing controls](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/22236?fileID=21674#page=13) and [intersection diagrams](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/21916?fileID=21431#page=66) support side-street stops at Charles and William and at Charles and Amelia. A mast inferred from the overhead image at the former was misleading. The [earlier capital plan](https://www.fredericksburgva.gov/DocumentCenter/View/18665/7---Capital-Improvements-Plan#page=92) also provides context at George and Princess Anne. Use existing conditions instead of proposed future layouts. The [square study](square_traffic.md) separates retained hardware and estimates.
- [Control selection](inventory.py) uses observed evidence first, then through alignment and road class, traffic, width, rounded alignment and finally street name. A [Pictometry check](pictometry.md) covered 52 of the original 185 estimated nodes. We switched the stopped street at 12 crossings and removed six internal STOPs on Washington Avenue. We then [corrected the road connections](pictometry.md#road-connections) at Amaret and Rocky Lane. The rule supplies 188 STOPs at the remaining 164 estimated nodes, including nodes with no STOP. See the linked site table for unresolved corners.
- The [placement rules](streets.py) find safe positions, avoid double posting at controlled crossings and mirror the arrow when using the opposite shoulder. Check the canal crossing near Maury and the reverse approaches on Fall Hill where the shoulder has no suitable site. William at Washington (`353159s`) and Dixon at Caroline (`354526s`) have unresolved lines.
- The placed signs use 129 of 136 source names. Rocky Lane remains on the sheet to keep the other legends in position. It has no vehicle junction in the model. Cambridge splits under one name. Blue And Gray and Kings Highway change names at the edge. King barely enters the playable area. Fitzhugh links two bends. Lafayette Station appears to be an entrance. None is a second distinct street at an eligible unserved blade location. A street-level photo would improve confidence.

## Editing and testing

The current Unreal content is sufficient for play. The sequence below records the additions to the pre-traffic city at Git revision `49b09e85`. The original installation and the final corrections used different intermediate mesh signatures. They depend on the matching geographic inputs and intermediate road and street readbacks. Do not run an older street installer over the current meshes.

1. Build the [network and markings](network.md) and check the retained [Market Square geometry](square_traffic.md). Run `signs_check.py` and `signals_test.py --network` in this directory with desktop Python. The global plate layout comes from `streets.py`. It also writes the controller table, so rebuild the plugin if it changes. Use `bundle.py` to group meshes and stock instances by cell.
2. In separate Unreal PythonScript commandlets, run `ue_traffic.py` with `FRED_TRAFFIC` set to `assets`, then `install`. Run [short_post.py](short_post.py) with `FRED_SHORT_POST=install` and `FRED_SHORT_POST=verify` in separate processes. Finish with `ue_traffic.py` and `FRED_TRAFFIC=verify`. Keep the Charles correction together with its collision mesh. Preserve the 66 actor identities. The five meshes and materials under the `Displays` directory are explicitly cooked because the game loads them by path.
3. Follow the [curb sequence](network.md#lowering-selected-raised-ends) with a single writer. The five original multi-map terrain meshes stay intact. Regional copies carry the cuts. Keep sidewalk finish and collision changes together. The [Willis and lamp corrections](network.md#walking-checks) followed those curb cuts. The [median and Prince Edward update](network.md#skewed-intersection-and-median-corrections) changed four meshes in place. Its import script requires the exact earlier installation. Keep these edits in the next export.
4. After cooking the shared city build, run the [package check](../../baseline/package.py) and then run the commands below from the project root with a fresh tag. For a manual check, use `Fred.Traffic.Status` or hold the global clock with `Fred.Traffic.Time 16`. Restore it with `Fred.Traffic.Time -1`.

```powershell
python -B tools/regional/r16/traffic/phase_test.py main review
python -B tools/regional/r16/traffic/phase_test.py city review
python -B tools/regional/r16/traffic/walk_test.py review
```

The phase tests visit the two player maps, hold the signal clock in both directions at William and Princess Anne and let it advance again. The city run also visits all the controllers and checks their state as cells unload and reload. The original editor-only displays are static.

For an additional STOP correction, update [observations.json](observations.json) and the approach checks in [inventory_test.py](inventory_test.py). Use matching local network, curb, layout and pack data in `Saved/R16Traffic`. Keep the installed receipts intact. Regenerating them in place would discard the comparison data. Run the test, then stage the changed junction IDs with [priority.py](priority.py) in a fresh `Saved/R16Priority/integration` directory. Use separate Unreal PythonScript processes with `-AllowCommandletRendering` for `FRED_PRIORITY=apply` and `FRED_PRIORITY=verify` before cooking. The latter reloads the installed assets and refreshes the placement records. The older `pack/patch.json` describes a previous installation.

The [traffic check](connections.py) covers the [five junctions on three corrected links](network.md#amaret-and-rocky-lane) and every retained signpost. The [surface installer](ue_connections.py) now builds the reviewed result directly from the original readbacks. After its read step, run `race.py`, `rocky.py`, `race_test.py`, `rocky_test.py` and the installer’s desktop staging step before applying. Those inputs predate these changes. For the separate US 1 paint correction, use the installer’s `lines_read` mode, then `race_paint.py`, `race_paint_test.py` and the installer with `--lines`. Apply with `lines_apply` and check in a fresh process with `lines_verify`. For future work, read the installed geometry first so the rail, paths, curb returns and road paint survive.

[walks.json](walks.json) records each route's ID, category, start in Unreal world centimetres, heading in degrees and distance in centimetres. [walk_test.py](walk_test.py) uses the regular packaged player's collision and walking input. Run it with `--group 0` for the two moved lamps, the removed Charles mast and twelve crossings. The 294 original routes retain their survey groups. These are 186 with two low ends, 88 with initial landing concerns, 16 at the hand-built junctions and four away from junctions. The suite also includes two paths through the former Charles mast and two full-width routes through the new median paving. It checks the player's position, collision and floor at the start, far end and return. A walk within tolerance can pass over a step. It cannot establish continuous ground contact, accessibility or correct paint.

## Packaged results

### Sign mounts and road connections · 31 December 2026

The current Windows build `9477d6266f2c12c0` adds the [US 1 paint](network.md#amaret-and-rocky-lane) flagged during review. That last adjustment changed a single mesh with collision disabled. Unreal verified all 983 original faces and 76 additions. Across the entire correction, 67 of 11,066 packages changed. All 487 Market Square assets and 6,769 external actors matched the starting versions. The [two-map package audit](../../baseline/README.md) passed.

On the final build the player walked the entire 89.8 m from Caroline to Sophia and back through each opening beside the rail. The six MS01–MS06 captures matched the previous build byte for byte. Independent review confirmed the paint joins and post brackets in the close views. A faint crease remains in the Race lawn. White dash spacing tightens slightly at the infill. The US 1 sidewalk ends at the grass in the model. The plan shows no paved link there. These checks cover the walking model and signs. They do not test moving vehicles.

The [sign review](signs.md#shared-posts) and [three road links](network.md#amaret-and-rocky-lane) were checked in Windows build `76bee2ca0c909ae0`. Compared with `f7b507836e9b18f7`, 60 sign meshes, two post collision meshes and four regional surfaces changed. Unreal reloaded 250,254 faces on those four surfaces and matched the source and render geometry.

- We compared 49 matched views and checked 16 close views. The lower names on Wolfe, Parcell and Pitt are readable above the STOP signs. Looking up from directly under two crossing names can still hide part of the upper name. The street-name pair on its own post showed no visible change.
- The independent review found old curb returns across the Race walk and a grass seam where a side path met Rocky Lane. The revised views resolved both. The player completed 14 local round trips. Separate contact tests stopped at both walls and both sides of the rail.
- Both signal clocks passed. The startup test sampled three controllers 28 times in total. The city test sampled all 27 over 54 observations, including ten that unloaded and returned. All 42 round trips in groups 0, 3 and 18 passed.

### STOP corrections · 31 December 2026

Windows build `f7b507836e9b18f7` passed the [two-map package audit](../../baseline/README.md). We changed 12 visible sign meshes and 12 matching collision meshes. All 66 traffic actors kept their identities. All 11,042 other content files matched build `3237428bf7a0787f`, including the 487 Market Square assets.

- **Signs.** We compared 76 identical camera positions across the two builds. These covered all 64 incoming approaches at the changed nodes and 12 additional Washington Avenue approaches. A screen check at projected sign positions found all 37 expected STOP faces before and 31 after. Reviewers checked the extra red areas visually. None were STOP signs. This verifies the placement in the game. The [site readings](pictometry.md) give the evidence for the changes.
- **Street views.** The pedestrian warnings face Germania and the STOP signs face Charles. All 651 name blades remain. Sixteen pairs changed supports, including three now on shorter posts of their own. On Wolfe approaching Jackson from the southwest the STOP is on the left. No right-side position beside the workshop cleared the building setback. The sign was readable looking straight ahead. The six MS01–MS06 views showed no missing content.
- **Signals and walking.** Both clock tests passed, with three controllers in 28 samples on the startup map and 27 in 54 on the city map. Ten streamed groups unloaded and returned. The player completed all 42 round trips in groups 0, 3 and 18. This includes all four crossings at Charles and Germania and both long median walks at Fall Hill.

The independent art review could read all six street-name pairs up close at Wolfe, Parcell, Cornell, both Pitt posts and Mary Ball. On Wolfe, Parcell and the exterior Pitt post, the octagon can hide the lower edge of the name from an angle. In this build the STOP top overlapped the height of the first blade by 1.1 cm on 238 posts. The [shared mount revision](signs.md#shared-posts) addresses that overlap. At Mary Ball a small patch of grass also interrupts the far curb in both versions.

### Previous intersection build

Windows build `3237428bf7a0787f` passed the [two-map package audit](../../baseline/README.md). Unreal rechecked 2,898,341 faces on 75 street and terrain meshes after the corrections. The stored content hashes for all 487 Market Square assets stayed unchanged.

| Check | Result |
| --- | --- |
| Market Square | Three controllers in 28 time samples, including walk, clearance, amber and all-red. |
| Regional city | All 27 controllers in 54 samples. Ten streamed groups left the active set and returned with matching counts. |
| US 1 at Fall Hill | Both directions on the north and south crossings, five times each. The white figure, flashing hand, blank half of the flash, steady hand and amber interval matched the controller. |
| Player routes | 294 crossing routes passed in both directions, including the two moved lamps. Two additional walks passed through the former Charles Street mast location. The player also crossed both US 1 routes at Fall Hill from sidewalk to sidewalk and back, 22.18 m and 21.90 m each way. |

Two walks warranted another look. The player drifted 33 cm on Frederick at Charles and stopped just short of the far probe on Hanover at Princess Anne. Holding movement for three more input frames each way took the player 50 cm and 20 cm beyond those landings respectively. Both returned with collision active and a walkable floor at all three sample points.

A blind visual review of 36 comparisons preferred the first corrected build in 34 and tied two Market Square views. It caught the misplaced stop on Prince Edward and the unfinished median crossings on US 1. The second review preferred the revised layout in all 13 views of those sites. At the stop line, the view into the joining street is clear from the modeled driver position. The US 1 median finish still reads flat and its grass looks soft beside the sidewalks.

The survey includes 290 crossing legs at 115 junction nodes. The four other routes cover the Washington trail, Fall Hill and two crossings on Dunmore. After paving both median tips at US 1, 86 crossings still have at least one landing concern. They are spread across 60 nodes. The 51 raised ends are at 38 of those nodes. Use the [landing list](landings.json) for future grade work, even where the walker gets through.
