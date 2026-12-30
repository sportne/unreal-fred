# George to Hanover streets and yards

This visual comparison uses [public.py](public.py) as the `hanover.public` group. The original streets and collision remain in place. The [fixture and walk layout](street.json) uses the Blocks01 frame in metres from William at Caroline. X increases toward Sophia and Y toward Amelia. Edit the [road marks and seats](street.py) and the [yard plans](yards.py) separately.

## Evidence and design

The coordinator inspected Fredericksburg Parcel Viewer EagleView obliques and vertical imagery from 17 and 26 March 2026. These are private visual references. Only written observations informed this work. No imagery is included. The [project geographic sources](../../../../data/README.md) cover VGIN streets and footprints from Q3 and Q4 2026 respectively (CC0) and the 27 December 2022 USGS 3DEP flight (public domain). The [2021 Chesapeake Bay cover](../../../phase4roads/ground-cover.md) from the 2024 USGS edition (CC0) helped identify yard limits. High returns near proposed poles can also come from trees and roofs.

| Area | Observations | Interpretation |
| --- | --- | --- |
| Caroline | Brick walks, dark lanterns, corner bins, broken white line, T markings and hatching | Use two northbound lanes with the same estimated dash pitch as Market Square. The striped area near the east passage, sign blanks and bay lengths are approximate. |
| George and Princess Anne | Pale upper walk, redder paving by Caroline, paths at the garden and rear service lane | Join the cross paths to the 817 entrance. Carry the service lane between the wings to Hanover. |
| Marked junctions | Four approaches at each crossing of Caroline and Princess Anne with George and Hanover | Keep four existing approaches at Market Square. Fit twelve ladders to the remaining legs. Bar counts and alignment are estimates. |
| Hanover and Sophia | Parallel bays on this side of Hanover, brick at Sophia, lamps and gray posts | Mark parallel bays except at likely exits. The angled row opposite the site is outside this study. |
| Behind the river-side shops | Pale wall and three white objects by a grass strip, dark striped lot beside a buff yard, short divider | Model the white objects as service enclosures and the wall as capped masonry bonded into two blind walls. Use the project limestone texture for pale gravel. Estimate 18 stalls including two wider bays with a striped aisle. Access, use of the enclosures and parking restrictions remain uncertain. |

The 48 fixtures comprise 33 lanterns, eight timber poles, five bins and two signs. The five sloping shoes support upright castings. The 17 walk sections, two road finishes, three driveway aprons and yard details reuse the [Blocks01](../street.md), [Phase 4A](../../../phase4a/README.md), Market Square and R12 project assets. The 8 mm finish lift follows the surveyed ground faces. The beveled curbs and aprons are visual only. No new traffic logic, lights or blocking collision were added.

## Local verification

Run `python -B tools/regional/blocks/hanover/public_check.py` with the pinned local rollout inputs, building recipes and tree list. The checker reads both C1 and C2 since the last metres at Princess Anne and Hanover lie beyond C1. It checks 98 placements and 11,575 dynamic triangles, compares projected paving to grade, checks for overlapping finishes and keeps a 1.2 m strip behind each fixture. It includes both retained R8i stems, the earlier street assets, the proposed trees and 84 modeled door approaches. The closest additional fixture clearance at a door measured 0.415 m. A lamp raised 20 cm failed the check.

The original C1 and 3M4 faces meet near Y = −132 m on George. Rounding leaves submillimetre plan seams and local height changes up to about 48 mm near the service lane. In Lane and Garden, a 12 mm wide concrete return spans that height change by following both original edges over 39.63 m. At Steps the forecourt reaches the recessed wall and wraps the shrub bed. The concrete now runs across the entire driveway. The east drive reaches a continuous regional surface, so it needs no extra return. At Hanover, asphalt covers two bare corner patches and the gap between the gravel exit and rear shop walls. The asphalt has an 18 mm vertical return at the Hanover junction. The gravel uses a 2.45 m repeat with a rotated grain and gradual offsets across the lot. The checker probes the emitted buffers for coverage and verifies that the returns join the correct edges. These checks do not establish accessible routes, vehicle maneuvering clearance or in-game collision.
