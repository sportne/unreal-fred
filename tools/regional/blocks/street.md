# First three blocks · street details

This is a visual trial on the temporary R12C game. The [layout](street.json)
places 46 fixtures along 12 block faces. The [builder](street.py) expands
them to 69 visible parts and fits 13 walk sections, four road finishes,
five marked crossings and five driveway bevels to the retained surfaces.
The original map, collision, lights and timing stay unchanged. There is no
new blocking collision at posts or furniture.

## Reading the layout

Start at William and Caroline. In metres, x increases toward Sophia and y
toward Amelia. These are the negatives of the Phase 4A u and v axes.
The first letter identifies the block. The second is the street initial.

| Block | Observations used | Modeling decisions |
| --- | --- | --- |
| A, northwest | Five dark light standards along William, a cycle rack, brick changing to concrete on Princess Anne, poles along Amelia, paired lights at the church steps | Fitted the rack to the downhill grade. Used historic lanterns for the white globe pair. An inclined shoe keeps a corner of the awning lamp base from floating on the 15% modeled crossfall. |
| B, northeast | Lanterns and bins along Caroline, two lamps at the long William wall, power poles toward the east end of Amelia and along the Sophia parking edge | Bins paired with two lamps. Kept poles outside the estimated drive breaks and clear of the trees. |
| C, southeast | Dark lamps along Caroline, bins near corner returns, pole row and low sign on William, mast by Sophia, one pole near the open lot, lamp on the George return | Used a blank sign and estimated head types, pole spacing and which terrace bay is nearest the lamp. |

Positions, dimensions and bases are estimates. Some observations identify
only pole silhouettes. The signal arms reuse two head positions per mast and
static red or green lenses. Facing, phase, count and exact support corners
are inferred. The existing William and Princess Anne assembly remains intact.
No new cables, hydrants or regulatory text were placed.
The imagery indicates striped crossings at Amelia. On the five approaches
beside this group, each ladder uses 12 bars of the existing Market Square
stripe material, 40 cm wide on 85 cm centers. Position, count and spacing
are inferred. The trial adds no new curb cuts at crossings.

## Paving revisions

In the first Blocks01 captures, narrow green bands separated the shops from
their walks. The roads on Caroline and Princess Anne looked much lighter
and smoother than those at Market Square. The revised brick and concrete
reach across the ground strips by the fronts and at the corner masts.
On Caroline and Princess Anne north of William and on William and George
east of Caroline, the existing road triangles carry the Market Square
asphalt finish (`MI_3M_Asphalt`, 4 m repeat). A 19 cm strip of
`MI_3M_Curb` rises 21 mm above it on 4 cm shoulders, about 28 degrees
relative to level ground. The strip tapers over half a metre at the
approaches. Existing paint remains visible.
The second R12C trial views at Turret, Gables and WilliamEast show continuous
brick and asphalt and clear crossing paint at Turret. The curb reads as a
light line at a distance. Surfaces beyond these blocks still change color.

In the second Wharf view, a sharp curb runs across the two garage drives
and service lane. A subsequent detail fits five 47 cm wide concrete bevels
within the Sophia curb and gutter. Two follow the estimated lot entrances,
one lines up with the lane, and two follow the shutter jambs on panels 1091
and 1481 in [the building trial](buildings.py). Their ends taper over 50 cm.
The bevels use the same `MI_sidewalk` as the concrete walk sections,
at a 1.6 m repeat. The top and toe sit 3 mm above their supports. The
32.85 cm run between them falls about 15 degrees, easing to about 6 degrees
at the existing low curb near the southern lot entrance. The finish stops
about 7 mm short of asphalt. The bevel and driveway widths are inferred.
The original step of up to 96 mm remains in collision.

## Evidence and use

The [city Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.3043734&x=-77.4594297)
was inspected by the coordinator on 28 December 2026. EagleView imagery
from 17 and 26 March 2026 informed the locations, finishes and street
silhouettes. The view dates and locations are recorded with the placements.
Only written observations informed the trial. No imagery is bundled or
licensed here for redistribution.

[VGIN and USGS sources](../../../data/README.md) underpin the modeled road
alignment and grades. VGIN Q3 2026 centerlines are CC0. USGS 3DEP on
27 December 2022 is public domain. Winter returns near Sophia helped
separate trees from estimated pole sites. All visible parts come from the
project's [Phase 4A](../../phase4a/README.md), [StreetLife](../../phase3i/iron.py)
and [Market Square](../../phase3m/README.md) assets. The brick overlays
repeat at 2.4 m. Their edges, corner joins and 8 mm lift are design choices.

## Check the trial

Run `python -B tools/regional/blocks/street_check.py` with the existing
regional caches and the dependencies used by the Lee Avenue trial. The
[ground query](street_ground.py) uses the pinned C1 pavement and terrain,
the retained 2B road extensions and 3M4 street reconstruction. It rebuilds
the last of these from source into the ignored Blocks01 street scratch
directory when needed. Only the local grade and finish are sampled.

The check tests new fixture seats and neighboring bases against the 71
retained 4A blockers, R8i trunk file, proposed trees, C1 buildings and 92
door approaches. Each fixture reserves 1.2 m of walkable surface behind
it. This can include regional hardscape where a sidewalk ends. The nearest
door strip has 0.38 m additional clearance. The check also tests the mast
arms and lens contacts, upward winding, surface heights and paving overlaps.
The 8,452 surface triangles include 282 paint triangles. The check compares
apron vertices, edge midpoints and centers with the original curb and gutter,
and checks the garage jamb alignment and clearance to asphalt. Deliberately
reversing an arm, moving a lens 3 cm, raising a lamp 20 cm, sitting a
lamp in the road or blocking the door at x=−22.02 all failed the checks.

These are local plan checks. In-game walking, collisions at new fixtures and
continuous accessible routes remain unverified. The unchanged ground beside
George between x=51 and 67 reaches 36% slope. Inspect this area, the
Princess Anne shoe, the transition to the garden path on Amelia, and the
curb seats from both directions. Rounding at original road joins leaves
thin edge slivers totaling about 0.02 m² over the group. The check limits
these overlaps to submillimetre seams.
