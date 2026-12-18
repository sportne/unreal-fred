# Resolve conflicting references

1. Locate the façade by street direction, corner shape, adjoining bays and roofline. Check the camera position separately. A campus address can identify the wrong building. Two crops of the same photo count as one observation.
2. For each disputed feature, compare capture or survey dates with the target year. Keep retrieval and publication dates separate. Mark unknown capture dates. Prefer direct evidence of the feature over a newer proposal. At 314 William the 2025 addition proposal alone could not establish a second floor.
3. Record the chosen condition, conflicting evidence, confidence and reuse terms with the affected ID in the local review. Keep unverified dimensions adjustable. Check the choice against another angle or a height profile. Preserve the [source distinctions](../data/README.md#sources-and-reuse) when updating the model.

For openings, check counts separately from positions as fractions of façade width. Rectify oblique views before measuring, exclude shutters mistaken for openings and flag occlusion or ambiguous glazing. Keep guesses out of accepted geometry.

## Mark the right building in an oblique view

An address can lead to another state or to the main building on a shared parcel. Choose a point inside the target footprint. In the [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30517743&x=-77.45943770), enter decimal latitude and longitude together in **Search by Address**, for example `38.30517743, -77.45943770`. Use the adjacent **Go**. Check for a red pin, zoom once and rotate through the four views. The link alone restores the location without the pin.

The pin marks ground level and can project below a roof edge. Confirm the same long axis, frontage and neighboring roofs in each view. At 101 Amelia the long wall faces Sophia and the perpendicular gable belongs to a neighbor. Record dates per view. Keep viewer images out of assets and reviews unless reuse is authorized.

## Stage 3 image trial

Give Luna Low one attempt per building. Supply the stable ID, footprint dimensions, compass directions for numbered edges, street names, a point inside the footprint and access to the four permitted oblique views. Withhold the procedural picks and previous answers until the observation is complete. Ask for one record with the view dates, pin checks, identification confidence, style, wall color and material, roof shape, color and finish, trim and uncertainties.

Separate confidence in the building match from confidence in individual features. At `2317277` the roof looked pale, but the membrane finish was inferred.

Request one row per edge, including hidden walls. Record `edge`, `doors`, `windows_by_floor` from ground up, `confidence` and notes on visibility. For example, edge 0 of `2317277` had `windows_by_floor: [1]` and `doors: null`. The window count gives no position and leaves the door decision open.

Check the pin and frontage as above. Hold all changes if identification falls below moderate or the reported roof shape is unknown or conflicts with the measured profile. In the Blender trial, use only moderate- or high-confidence counts. Apply each door count and each floor’s window count independently. Zero clears that category on that wall or floor. A missing, low-confidence or `null` count preserves the procedural choice. Keep any inferred spacing labeled as an estimate and [check access](entrances.md) before accepting the draft.
