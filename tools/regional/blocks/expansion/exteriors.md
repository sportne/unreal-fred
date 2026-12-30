# Expansion exteriors

These modules generate visual study meshes for the expansion comparison. They leave the published geographic inputs, authored edits and installed collision unchanged. Heights are metres in the source frame. In the building plans local positive u points toward Prince Edward, positive v toward Wolfe. This reverses both axes of the street and planting plans.

## Reading a plan

A VGIN number is the original source key. Start from the westernmost world-space eave vertex and number the walls counterclockwise from zero. The front edge and its bay count control ordinary openings. Additional edges can take explicit doors. A bay too close to a neighboring plan is left solid, and a blocked intended door stops generation. Recheck oblique views for projections, retained wings, canopy edges and local slopes.

Most plans use the installed Regional02 roof boundary. Earlier C1, C2, C314, C315 and C320 buildings use published mesh divisions and check the installed batch digest before replacement. The shared helper emits untouched neighbors exactly once with the original pivot for each tile. The railway platform roofs and their existing supports stay in the published provisional batch. R12 and earlier upgrades stay outside the replacement lists. The William and Prince Edward loft is an estimated infill on a gap visible in the earlier model. It has its own local ID and no invented geographic key.

Openings have recessed leaves or glazing and connecting wall returns. Roof heights, pitches, frontage divisions, stair geometry, porch posts, material selections and unreadable or obscured details are estimates. Shop names are illustrative. Small ambiguous accessory plans use simple eave-following forms. The parking structures are exterior studies with open levels and approximate slabs. Interior circulation and vehicle access are outside these meshes.

The Willis homes in FN follow the same convention as the William loft. Thirteen unnumbered local lots in two rows fit between Willis and the bend at Beatson. The 2026 obliques establish their approximate positions and appearance. These estimates do not change the parcel inventory. At FL and FM the narrow surveyed roof strips become upper bays or rear decks on their associated homes. Grades and sight lines along Princess Elizabeth required a few short eave and wall setbacks in the preview.

EP and ER retain earlier work. In EQ only the two plain parts of C320 shell 2320211 change. Where an installed mesh was already split for Elm and Germania, use the surviving owner ranges only. Check the existing owner and material receipts before exporting adjacent improvements. Water, shade fabric, missing buildings and other changes recorded in the dated notes apply to the visual preview only.

At 1801 Princess Anne (EO), College Avenue (EY), 1311 Seacobeck (GG) and lower campus (HS), eight previously plain buildings retain the published roof divisions. For courtyard planting, cut out the individual wings. Enclosing them in one polygon erased the green at 1801 Princess Anne. Check projected balconies separately, as at 1016 William. Check each visible part of a multi-part roof. At 1311 Seacobeck the narrow strip between the two ridges belongs to the same building. The adjacent mansard belongs to a different one.

At [the campus](campus.md) the short connection over Alvey meets the existing street elevation. The existing US 1 pedestrian bridge remains in place. At [the south end](southend.md) service aprons meet the measured cross-slope. On [the river side](riverside.md), II and IM use the same shared-owner procedure for bare shells 2317680 and 2324601. The bank near 1709 Caroline ends at the building, so the base on the river side follows the prior shell. The upper vents, stack dimensions and hidden façades are estimates.

[Shaw Court](cambridge.md) follows the installed eave outlines. The small plan at 199 has an uncertain use. At [Kinross](kinross.md) the seven north-facing homes on the south side use a short front setback to preserve a walk. Keep the garage plane fixed when making this adjustment. A narrow strip at a townhouse back represents an upper deck. A front projection is carried by the projecting upper bay, with its wall behind it. Two end homes on steep grades have single garage bays shifted uphill and deeper sides to the sloped entrance slabs. The panel and step checks cover the visual joins. They do not establish drivable grades.

The [Nolan, Ramble and Gilmore](keeneland.md) rows have both entry doors and garage bays on the street, with decks on the garden side. Small Greenbrier rear outlines are interpreted as ground-level terraces. The pool and deck in JC and the pad in JG are part of the street meshes. The six-square-metre outline 2308622 falls on the road and is omitted. The [utility grounds](farbank.md) use simplified visual forms. The observed empty area at 2315962 is left clear. The [Sophia and interchange](infill.md) buildings use the same source boundary checks. At the [river shelters](river-shelters.md), JQ uses a single open roof and slab over the two adjacent outlines 2322066 and 2322067. Both original ranges are suppressed in the preview.

## Source and verification

Use the geographic inventory and licensing notes in [data](../../../../data/README.md). Published city geometry, project material instances and in-project procedural details supply the render data. The dated block notes record the visual references used for architecture. No reference imagery is embedded.

Run both checks from the project root after a recipe or shared helper change.

    python -B tools/regional/blocks/expansion/building_check.py
    python -B tools/regional/blocks/expansion/north_building_check.py

The transfer checks inspect float32 triangles, material slots and retained tile pivots. The balcony checks trace short vertical rays from raised openings to the slabs, and compare the plan clearance between adjacent runs in Washington Court and on Frederick. They also compare Sophia door centers to the front edges of the matching porticos. A view check traces six sightlines from AWGable to the two end windows above the lower roof. The opening checks probe glazing and returns, door approaches, separate gallery posts, thresholds and selected stair or solar details. They complement integrated camera review. They cannot settle recognition, hidden buildings across other batches, circulation around trees and lights or the playtest collision state.

For raised access on slopes, compare both ends of the lowest tread and the center to local grade. Where a stair runs into a rising slope, test the exposed part and the adjoining walk instead of assuming equal visible risers. A roof plate has to fit a single slope, including any changes of direction inside its boundary. On oblique lots, align the ridge to a measured wall and check all corners of equipment and glazed roof monitors against that building. The rear decks on Beatson include an upper door, with three points checked for bearing on the same landing.

The assembly step reads `REGIONAL` when a block contains both ordinary and shared batches. Keep each key in the corresponding original batch only. In II the club at 2317680 belongs to C2. Routing every key in `BLOCKS` to Regional02 caused an unknown-owner error even though the building alone passed its mesh checks. The shared-selection test compares the two lists, and `pair.configure` exercises the actual combined lookup.
