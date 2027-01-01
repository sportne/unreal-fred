# Resolve conflicting references

1. Locate the façade by street direction, corner shape, adjoining bays and roofline. Check the camera position separately. A campus address can identify the wrong building. Two crops of the same photo count as one observation.
2. For each disputed feature, compare capture or survey dates with the target year. Keep retrieval and publication dates separate. Mark unknown capture dates. Prefer direct evidence of the feature over a newer proposal. At 314 William the 2025 addition proposal alone could not establish a second floor.
3. Record the chosen condition, conflicting evidence, confidence and reuse terms with the affected ID in the local review. Keep unverified dimensions adjustable. Check the choice against another angle or a height profile. Preserve the [source distinctions](../data/README.md#sources-and-reuse) when updating the model.

For openings, check counts separately from positions as fractions of façade width. Rectify oblique views before measuring, exclude shutters mistaken for openings and flag occlusion or ambiguous glazing. Keep guesses out of accepted geometry.

**A landmark is missing from the footprints.** Confirm a surveyed point and the roof outline on an aerial before using a nearby address. At [Chatham Manor](../tools/regional/r17/chatham/README.md#site-and-evidence) the two existing IDs describe other houses. The playable LiDAR clip ends before the house, but the scenery sample has 139 building returns. Those returns support the ridge heights. They cannot identify the house by themselves or distinguish every chimney from the roof.

## Choose an unfamiliar test building

Check street and unit aliases, parent IDs and attached parts against prior work. Compare both the source outlines and the simplified outlines used by the game. In the [ten-building study](../tools/regional/buildings/transfer/README.md), a piece at 1021 Winchester overlapped an earlier example after simplification. At 1079 the overlap was microscopic. It was easy to set that candidate aside for a blind test. Such a sliver alone cannot establish shared ownership or justify merging the actual buildings. Keep a record of uncertain associations such as the entrance cover between 516 and 518 Sophia.

## Mark the right building in an oblique view

An address can lead to another state or to the main building on a shared parcel. Choose a point inside the target footprint. In the [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30517743&x=-77.45943770), enter decimal latitude and longitude together in **Search by Address**, for example `38.30517743, -77.45943770`. Use the adjacent **Go**. Check for a red pin, zoom once and rotate through the four views. The link alone restores the location without the pin.

The pin marks ground level and can project below a roof edge. Confirm the same long axis, frontage and neighboring roofs in each view. At 101 Amelia the long wall faces Sophia and the perpendicular gable belongs to a neighbor. Record dates per view. Keep viewer images out of assets and reviews unless reuse is authorized.

**Two roofs touch.** Check the pin in the vertical view before choosing a façade. Rotate toward the front, zoom to fit the whole wall and try the adjacent exposure if a seam cuts across it. At [210 Princess Anne](../tools/regional/buildings/vision/README.md) the second exposure resolved the gray roof beside the pink one. The porch still hid the door. At 214 William the four upper windows were clear, but a shop classification alone gave no evidence for the display bays or recessed entries.

**The pin misses a wing or lands in the yard.** Place it inside the overlap of the source footprint and modeled outline, then check both again after rounding the coordinates. In the [R11 queue](../tools/regional/buildings/r11/README.md), 23 original centers missed their source footprints. Even a correctly pinned roof can share an address with other structures. Check access, roof direction and adjoining outbuildings before associating a parcel description with a specific entrance.

**A second outline appears to block a door.** A footprint records plan extent. At the [possible Amelia carport](../tools/regional/buildings/r11/README.md#height-check), a 2.2 m cutoff missed the low roof entirely. A lower cutoff also admits fences, cars and planting. Check supports and clearance separately before inferring access.

## Assign a sign to the right approach

Read the face in a rotated view, then find the same pole in a north-up view using fixed landmarks. Trace the curb back along the approaching road. Record the direction the driver comes from, the capture date and where the north arrow points. At [Bridgewater and Charles](../tools/regional/r16/traffic/pictometry.md#scope-and-checks) the rotated views initially put both signs on the wrong street. A bare post or a shadow alone leaves the sign uncertain. At a divided crossing like Cornell and Washington, distinguish the two median corners from the outer approach before counting signs.

## Check a displaced roof ridge

Compare centered and offset ridges on the assembled roof. Two stock shed pieces can reproduce unequal slopes. In the [R11 trial](../tools/regional/buildings/r11/README.md#automatic-fit-trial), the offset reduced median height error at 207 Amelia from 0.62 to 0.26 m. At 2317507 it increased the error from 1.19 to 1.41 m. Check the upper surface over the same returns, then inspect the junction from both directions. Count a porch roof when comparing visible height. Exclude it when checking whether the enclosed rooms have a roof.

## Stage 3 image trial

**Check what the test measures.** Giving the generator a known porch and grading against that same observation tests whether the kit can fit it. To measure identification errors, freeze the observation and compare against a separate reading. Include a visible absence where the rule could actually add a porch. An unmarked strip can hide a recessed porch, and a mapped strip can be an enclosed room. Report unscorable cases, bypassed rules and failed drafts separately. In [R11A](../tools/regional/buildings/r11/validation.py) only four of eight address hints were confirmed as ordinary houses.

Use the same wall or observed porch span to score entrance position in both versions. Changing the denominator can move an unchanged door from the middle third to the right third. A projection on another wall cannot define the frame. Keep the entrance unknown if the only evidence is the canopy.

Give Luna Low one attempt per building. Supply the stable ID, footprint dimensions, compass directions for numbered edges, street names, a point inside the footprint and access to the four permitted oblique views. Withhold addresses, assumed frontage, procedural picks and previous answers until the observation is complete. The [R11 ticket](../tools/regional/buildings/r11/inventory.py) gives nearby street names in alphabetical order. A corner or shared lot can have several plausible fronts. Record unknown style explicitly and keep later corrections separate from the original observation. Ask for one record with the view dates, pin checks, identification confidence, style, wall color and material, roof shape, color and finish, trim and uncertainties.

Separate confidence in the building match from confidence in individual features. At `2317277` the roof looked pale, but the membrane finish was inferred.

Record street appearance separately from occupancy. [1216 Caroline](../tools/regional/buildings/r11/frontage_sources.md) has a storefront even if used as an office. At 1100 Charles the brick record supports a material change but leaves the door location unresolved. A finish alone should never trigger a new cornice or recut an opening.

For improved greyboxes, check the number of floors, roof profile and porch against a pinned view before spending time on paint or window counts. In the [eight-building test](../tools/regional/buildings/r11/README.md#eight-unseen-buildings), 410 William read better as a bank but still had an extra floor. An isolated material trial can keep that error visible for comparison. Flag it before considering installation.

Request one row per edge, including hidden walls. Record `edge`, `doors`, `windows_by_floor` from ground up, `confidence` and notes on visibility. For example, edge 0 of `2317277` had `windows_by_floor: [1]` and `doors: null`. The window count gives no position and leaves the door decision open.

Check the pin and frontage as above. Hold all changes if identification falls below moderate or the reported roof shape is unknown or conflicts with the measured profile. In the Blender trial, use only moderate- or high-confidence counts. Apply each door count and each floor’s window count independently. Zero clears that category on that wall or floor. A missing, low-confidence or `null` count preserves the procedural choice. Keep any inferred spacing labeled as an estimate and [check access](entrances.md) before accepting the draft.
