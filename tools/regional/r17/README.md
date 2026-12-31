# R17 · Landmark sightlines

**First recommendation — Fredericksburg station.** In the current game you can see through most of the space under the platform from the parking lot. Its broad blank edge and thin supports make it look suspended. The station building already has the low hip, center gable and arched windows. Start with the visible structure around it.

## What we checked

On 30 December 2026 we inspected 19 daylight views from the packaged city `38a1a3851fe77d73`. We took the first 16 before the last distance experiment and the three close station views after verifying restoration of the same game and source assets. A second reviewer separately ranked the station first. This is a shortlist of visible gaps. We have yet to test recognition or build the changes.

| Priority | Approaches | What would make a difference |
|---|---|---|
| 1. Station and immediate crossings | BLEnd, BLCourt, BLDepot, BLAir, BMBridge, BKTower, CarolinePortal, CarolineLane, PlatformEnd | Give the elevated railway a legible line of support. Keep the view along the underpass and the path through it. Check the stair and canopy ends from the drop-off. |
| 2. Chatham Manor | HVChatham, HVEstate | Check the roof and chimney silhouettes from the drive and the relationship between the building, its entrance and tree cover. Preserve the long views over the grounds. |
| 3. Civic buildings | OCol, OLantern, OHall, OAir, QPortico, QTower | The columns, roof lantern and towers already distinguish the block. Check the skyline and corner entrances before adding smaller details. |
| Other comparisons | TLibrary, CTCanal | Use the streets as context for checking future district transitions. |

## First work package

1. Trace the deck, occupied ground and canopy ends from the current rail model, the [station block notes](../blocks/expansion/station.md) and close street photographs. Identify which details belong to Caroline. The overpasses differ. Preserve the [original canopy footprints](../../phase4c/PIPELINE.md#rail-and-station), full 2316729 and the supported portion of 2316747. Retain the [existing depot and elevator tower heights](../blocks/expansion/blfronts.py).
2. At Caroline, fit the deck underside, piers and open parapet around two traffic lanes and two outer walks. Use the arches along the platform wall where the photographs show them. Fit the canopy posts to the platform and check the stair and elevator connections. Continue the visible rails to the platform limits. Leave the longer rail corridor and the existing bridge work separate.
3. Recheck the same four BL views, then walk both ends and the route under the deck. Look for a supported silhouette, clear headroom, continuous paving and the correct relationship of doors to the slope. Confirm that traffic lanes and existing paths remain clear and collision matches solid supports. Check the six Market Square views for regressions. Stop when the station reads from the approaches and existing routes still work. Test unguided recognition separately.

## Where the models meet

At Caroline, VGIN_RCL 354688 crosses the C315 rail pieces NTAD_NARN 392021 and 392097:C3. The estimated crossing is 289.78 m east and 579.58 m south of the project origin. The published surface model puts the road at about 11.16 m NAVD88 and the upper rail plane at about 16.63 m. The visible edge beam drops about 1.5 m. That leaves roughly 4 m on screen while the collision plane is nearly 5.5 m above the street. These are model readings, unsuitable for real-world clearance decisions.

The [preserved canopy mesh](../../phase4b/streaming/source/batches.json) carries the two provisional roofs. The [R16 bridge alignment](../r16/bridges/alignment.py) owns the rail fascia and viaduct. Keep the existing tracks, C399 barriers and river spans intact during the station pass. Fit the underside to the sloping ground. On the depot side, extending the full beam depth across the width would leave only about 1.3 m at one sampled high spot. Check which bays really carry a path before closing any openings.

The south approach (CarolinePortal) shows a blank beam, an uninterrupted opening across the road and a grass slope where the right walk should be checked. From under the deck (CarolineLane), the brick path on the right is only clear on the far side. From PlatformEnd, the sky shows through the space between the two platform edges and the pavement rises toward the depot. Fit the structure and both walks together before placing small details.

These three camera positions use the street surface rather than the topmost hit on the railway. Each line gives Unreal location in centimeters, then pitch, yaw and roll in degrees.

| View | BugItGo arguments |
|---|---|
| Approach from south of Caroline crossing | `29783.99 59567.15 263.50 9 -142.162 0` |
| Caroline below the rail plane | `28977.56 57957.90 221.52 5 -116.616 0` |
| Along the platform toward Princess Anne | `27308.40 58775.94 243.53 6 153.891 0` |

## Reference limits

- [March 2018 architectural survey, PDF pp. 48 and 50, figure 3-21 right](https://vapassengerrailauthority.org/wp-content/uploads/2022/09/Part28_Appendix_D4_Intensive_Architecture_Report_A_DC2RVA_FEIS.pdf#page=50) shows Caroline before rehabilitation. The deck runs straight across two center openings for vehicles and two outside walks. A side wall has an arch. The square columns have wider feet and capitals, and the concrete parapet has an open rectangular pattern. Recheck the current details against a post-rehabilitation Caroline view.
- [Clark Construction’s 2024 project gallery](https://www.clarkconstruction.com/our-work/projects/fredericksburg-station-rehabilitation) shows green canopy posts with curved braces, glazing and slotted parapets. Capture dates are uncertain. The [parking stair photograph](https://ctb.virginia.gov/media/ctb/agendas-and-meeting-minutes/2026/04/pres/ctb-fampco-presentation-2026-04.pdf#page=7) and [sidewalk approach](https://novatransit.org/uploads/meetings/2024/June2024presentations.pdf#page=61) show the straight flight and green rails at the May 2024 opening.

- [Historic Fredericksburg Foundation, 2024 annual meeting, pp. 47–48](https://hffi.org/wp-content/uploads/2024/03/Annual-Meeting-2024FINAL.pdf#page=47) shows the arches at the south end and the parapet and piers at Charles and Princess Anne. It includes construction photographs and a historical proposal. The proposal cannot establish present dimensions.
- [Virginia Railway Express](https://www.vre.org/vre-cuts-ribbon-on-fredericksburg-station-improvements/) and [STV](https://stvinc.com/project/fredericksburg-station-rehabilitation/) describe the platform, parking stairs, west elevator approach, bridges, lighting and walkways after rehabilitation. Use the newer configuration when older photographs disagree.
- [Existing aerial observations](../blocks/expansion/station.md) from 20 January and 17 March 2026 guide the roof and grounds. They do not show the construction underneath. Verify spacing and clearance locally. External images are references only and are excluded from the game and the review gallery.
