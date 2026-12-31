# R17 · Landmark sightlines

**Fredericksburg station is in progress.** The first structural pass in `L_RegionalStream` replaces the blank platform edge visible from the parking lot. The existing depot, tower heights, canopies, ground, access barriers and river viaduct remain in place.

## Station structure

The [station recipe](station.py) uses the [bridge frame](../r16/bridges/alignment.py) and the published C315 deck grade. It removes 448 fascia triangles on about 121 m of railway and adds 17,552 visible triangles. Nine square piers divide Caroline into two vehicle openings and two outer bays. Twelve arch bays and eight intermediate piers support the longer platform. The open parapet, coping, paired tracks, sleepers and braced canopy posts share the existing bridge finishes. The Girder finish approximates the green metalwork.

The [hidden component](collision_release.json) on the original C315 solid actor adds 3,904 collision triangles for supports, canopy posts and parapets. The parapet slots are closed to the player. The rail plane still provides overhead collision. The visible underside hangs lower. The two modeled lane centerlines have about 4.3 m of visible clearance at their lowest sampled points. These are game measurements only.

All new geometry is original. The references below inform proportions, colors and layout only. No photographs enter the game. The [bridge source notes](../r16/bridges/README.md#what-to-look-for) cover the rail and road inputs, acquisition dates and reuse terms. Pier spacing, arch repetition, support heights, parapet openings, lights and track details are estimates.

### Rebuild and verify

1. From the project root use Python 3.12 with the retained regional NumPy and Shapely packages. Run `python -B tools/regional/r16/bridge.py` to recreate the pinned Cambridge repair when missing, then run `generate.py` and `bridges_test.py` in [bridges](../r16/bridges/). Run `python -B tools/regional/r17/check.py` to check the new collision extent, approach widths and overhead geometry.
2. With the editor closed, use the [bridge commandlet procedure](../r16/bridges/README.md) with [ue_station.py](ue_station.py) and `FRED_BRIDGES=apply`. It installs the visual mesh and attached solid component together in one session. Check the stored actor identities and the five other bridge tiles. Retain the previous receipts and packages until the checks pass.
3. Use the candidate `Saved/R16/Bridges/release.json` beside `ue_bridges.py` and `Saved/R17/collision_release.json` beside `ue_station.py`. Run `FRED_BRIDGES=verify` in a fresh process. Verification uses the adopted receipts. Cook and [audit the city](../baseline/README.md#check-this-integration), then run `python -B tools/regional/r15/walk.py station17 --full --legs tools/regional/r17/walks.json` with a fresh test label. The six round trips sample the crossing at each end and both Caroline lanes.

### Packaged checks on 31 December 2026

We compared the reviewed city `9477d6266f2c12c0` with the first pass `c11ce1e7251dcdc8`. The open parapet and divided crossing read from Caroline, but the drop-off still looked unsupported across the middle. Looking west beneath the deck exposed gaps at changes of thickness. The revision `1a38d22191e1a53d` adds the eight intermediate piers and closes the four steps. Fresh Unreal verification checked the render data, actor assignments and hidden collision. The package audit covered both maps, 4,645 cells and 1,245 required assets.

The final drop-off view shows the intermediate supports. Looking along the underside in both directions, the steps now close without visible sky slits. At noon with clouds, four of MS01–MS06 matched the R16 reference pixel for pixel. The largest mean absolute RGB channel difference across those six views was below 0.001 on a 0–255 scale.

All six 20 m [test paths](walks.json) passed out and back at 4.5 m/s with the game character, first with rendering and again on the revised package without rendering. The eastern Caroline route crosses a grass bank. Being able to walk it does not establish a continuous paved sidewalk. Check its grade and edge, the parking stair, the platform gaps by both towers, door heights and elevator approaches before signing off access. The intermediate supports are estimated. Confirm identification with an unguided observer.

## Original assessment

On 30 December 2026 we inspected 19 daylight views from the packaged city `38a1a3851fe77d73`. We took the first 16 before the last distance experiment and the three close station views after verifying restoration of the same game and source assets. A second reviewer separately ranked the station first. This was the original shortlist. Unguided recognition remains untested.

| Priority | Approaches | What would make a difference |
|---|---|---|
| 1. Station and immediate crossings | BLEnd, BLCourt, BLDepot, BLAir, BMBridge, BKTower, CarolinePortal, CarolineLane, PlatformEnd | Give the elevated railway a legible line of support. Keep the view along the underpass and the path through it. Check the stair and canopy ends from the drop-off. |
| 2. Chatham Manor | HVChatham, HVEstate | Check the roof and chimney silhouettes from the drive and the relationship between the building, its entrance and tree cover. Preserve the long views over the grounds. |
| 3. Civic buildings | OCol, OLantern, OHall, OAir, QPortico, QTower | The columns, roof lantern and towers already distinguish the block. Check the skyline and corner entrances before adding smaller details. |
| Other comparisons | TLibrary, CTCanal | Use the streets as context for checking future district transitions. |

## Station brief

1. Trace the deck, occupied ground and canopy ends from the current rail model, the [station block notes](../blocks/expansion/station.md) and close street photographs. Identify which details belong to Caroline. The overpasses differ. Preserve the [original canopy footprints](../../phase4c/PIPELINE.md#rail-and-station), full 2316729 and the supported portion of 2316747. Retain the [existing depot and elevator tower heights](../blocks/expansion/blfronts.py).
2. At Caroline, fit the deck underside, piers and open parapet around two traffic lanes and two outer walks. Use the arches along the platform wall where the photographs show them. Fit the canopy posts to the platform and check the stair and elevator connections. Continue the visible rails to the platform limits. Leave the longer rail corridor and the existing bridge work separate.
3. Recheck the same four BL views, then walk both ends and the route under the deck. Look for a supported silhouette, clear headroom, continuous paving and the correct relationship of doors to the slope. Confirm that traffic lanes and existing paths remain clear and collision matches solid supports. Check the six Market Square views for regressions. Stop when the station reads from the approaches and existing routes still work. Test unguided recognition separately.

## Where the models meet

At Caroline, VGIN_RCL 354688 crosses the C315 rail pieces NTAD_NARN 392021 and 392097:C3. The estimated crossing is 289.78 m east and 579.58 m south of the project origin. The published surface model puts the road at about 11.16 m NAVD88 and the upper rail plane at about 16.63 m. The visible edge beam drops about 1.5 m. That leaves roughly 4 m on screen while the collision plane is nearly 5.5 m above the street. These are model readings, unsuitable for real-world clearance decisions.

The [preserved canopy mesh](../../phase4b/streaming/source/batches.json) carries the two provisional roofs. The [R16 bridge alignment](../r16/bridges/alignment.py) owns the rail fascia and viaduct. Keep the existing tracks, C399 barriers and river spans intact during the station pass. Fit the underside to the sloping ground. On the depot side, extending the full beam depth across the width would leave only about 1.3 m at one sampled high spot. Check which bays really carry a path before closing any openings.

Before R17, the south approach (CarolinePortal) showed a blank beam, an uninterrupted opening across the road and a grass slope on the right. From under the deck (CarolineLane), the brick path on the right was only clear on the far side. From PlatformEnd, the sky showed through the space between the two platform edges and the pavement rose toward the depot.

These camera positions use the street surface rather than the topmost hit on the railway. Each line gives Unreal location in centimeters, then pitch, yaw and roll in degrees.

| View | BugItGo arguments |
|---|---|
| Approach from south of Caroline crossing | `29783.99 59567.15 263.50 9 -142.162 0` |
| Caroline below the rail plane | `28977.56 57957.90 221.52 5 -116.616 0` |
| Along the platform toward Princess Anne | `27308.40 58775.94 243.53 6 153.891 0` |
| Under the platform toward Caroline | `21797 61478 237 5 -26.11 0` |
| Caroline crossing from the north | `28007 56652 241 7 63.89 0` |

## Reference limits

- [March 2018 architectural survey, PDF pp. 48 and 50, figure 3-21 right](https://vapassengerrailauthority.org/wp-content/uploads/2022/09/Part28_Appendix_D4_Intensive_Architecture_Report_A_DC2RVA_FEIS.pdf#page=50) shows Caroline before rehabilitation. The deck runs straight across two center openings for vehicles and two outside walks. A side wall has an arch. The square columns have wider feet and capitals, and the concrete parapet has an open rectangular pattern. Recheck the current details against a post-rehabilitation Caroline view.
- [Clark Construction’s 2024 project gallery](https://www.clarkconstruction.com/our-work/projects/fredericksburg-station-rehabilitation) shows green canopy posts with curved braces, glazing and slotted parapets. Capture dates are uncertain. The [parking stair photograph](https://ctb.virginia.gov/media/ctb/agendas-and-meeting-minutes/2026/04/pres/ctb-fampco-presentation-2026-04.pdf#page=7) and [sidewalk approach](https://novatransit.org/uploads/meetings/2024/June2024presentations.pdf#page=61) show the straight flight and green rails at the May 2024 opening.

- [Historic Fredericksburg Foundation, 2024 annual meeting, pp. 47–48](https://hffi.org/wp-content/uploads/2024/03/Annual-Meeting-2024FINAL.pdf#page=47) shows the arches at the south end and the parapet and piers at Charles and Princess Anne. It includes construction photographs and a historical proposal. The proposal cannot establish present dimensions.
- [Virginia Railway Express](https://www.vre.org/vre-cuts-ribbon-on-fredericksburg-station-improvements/) and [STV](https://stvinc.com/project/fredericksburg-station-rehabilitation/) describe the platform, parking stairs, west elevator approach, bridges, lighting and walkways after rehabilitation. Use the newer configuration when older photographs disagree.
- [Existing aerial observations](../blocks/expansion/station.md) from 20 January and 17 March 2026 guide the roof and grounds. They do not show the construction underneath. Verify spacing and clearance locally. External images are references only and are excluded from the game and the review gallery.
