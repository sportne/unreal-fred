# Vehicle and pedestrian indications

The runtime module drives the signal displays in both game maps. Original
Market Square and Downtown assets keep their authored static aspects in the
editor. New placements use the dark three-lens housing and the stock hand
before play starts. No field timings are known. The animation estimates a
two-phase intersection, with parallel through movements and pedestrian
crossings sharing a phase. It does not model protected turns, detectors,
actuated calls, actual drivers or traffic-law compliance.

## Hardware and evidence

[The original junction layout](../../../phase4a/junctions.py) records
WP01–WP04, WC07 and CG01. Famartin’s 24 July 2016 view, Lakelyn R. Wiley’s
2018 photos, the undated Crown Jewelers and Apartment List views and the
June 2026 review packet informed that work. They are private visual guides.
The [head](../../../phase4a/signal_heads.py), [walk pictograms](../../../phase4a/walk.py)
and [timer](../../../phase4a/countdown.py) are project artwork. No third-party
image or font enters the displays. The other five masts retain the estimates
from [Blocks01](../../blocks/street.json) and [Charles](../../blocks/charles/street.json).
[Road sources and reuse](../roads.md) apply to the fitted sites. Applying the
same fittings across town, sign dimensions, signal stations, brightness and
timing are design estimates. The original one-digit timer receives a narrower
two-digit readout during play.

The first street views showed empty shafts rising far above the walk
displays. [short_post.py](short_post.py) builds a 4 m variant from the
original 7.35 m post. It retains the base, both bracket sections and the
cap profile. Only the 44 new independent supports in 17 groups use this
mesh, carrying 56 brackets. At US 1 and Fall Hill the upper brackets
on two median posts and two outside posts face the continuing crossings.
All four added heads use controller J353552s, phase 1, parallel to Fall Hill. The original 4A asset remains available for
taller installations. [short_post_test.py](short_post_test.py) checks the
mesh against the original and the placement list.

[signals_existing.py](signals_existing.py) checks the Crown placement ledger
for the three square vehicle heads, five walk displays, one timer and their
bases. It also reconstructs ten other vehicle heads from the installed source
frame, two stations and the sampled base heights. If an old street is moved,
resample its base using the cited layout and grade functions.

### Retired Charles mast

The [junction inventory](observations.json) resolves J353127s as a stop on
Charles in both directions, with William continuing through. This supersedes
the inferred Street_FW_Signal shown in the old Charles study. Keep it in
the historical comparison roster and omit it from active controllers.

[signals_charles.correct](signals_charles.py) takes the installed
CityBlocks_X99Y100 actor and an apply flag. It preserves every unrelated
component and the original cell identity. Both visibility flags suppress
four visual components including the two head and two lens instances.
The runtime also skips hidden components. The shared X99Y100_Proxy00
retains 5,832 of 5,868 collision triangles. The helper matches the
original ten-sided base by its 36 oriented faces. It signs the remaining
faces, UVs, normals and slots in R16_Charles metadata. Run the helper
with False in a fresh process to verify. The original CityBlocks transfer
still describes the earlier collision count and visible mast.

Before saving, the helper checks the original actor and proxy package
hashes and backs up both under Saved/R16Traffic/signal/before. For
rollback, close the editor and check for subsequent work on both
packages. If clear, restore the two matching original packages together
from this backup or the pre-change Git LFS revision. Check William in
both directions, the new Charles stop plates and an unobstructed walk
through the old footing. Keep the original shared signal assets.

[signals.py](signals.py) accepts east, north and absolute NAVD88 metres.
Facing points toward the viewer. For a driver approaching from due north,
the display faces north. A side +1 arm runs east from the driver's right
mast, along (fy, −fx). The arm axis is 5.95 m above the base. The upper walk
fitting clears the first by 72 cm and scales its straps to the narrowing
shaft. For signs on the same shaft use the identical EN face vector with
[signs.place](signs.md). Its side +1 projects to the viewer's right. The
raw Unreal meshes have opposite local front axes. Avoid copying the yaw
of a signal directly to a sign mesh.

## Installation

1. Generate the placements and run signals.write_table on the reviewed
   controller list before building FredLighting. The generated
   [table](../../../../Plugins/FredLighting/Source/FredLighting/Private/FredTraffic.inl)
   stores UE centimetres, the primary EN axis reflected into Unreal,
   integer cycle offsets and optional individual head assignments. Supply
   exact head pivots for skewed and divided junctions. A pin matches within
   1 cm per axis. Unpinned legacy heads use the closest controller within
   40 m and the nearest of its two perpendicular movement axes.
2. The traffic commandlet calls [signals_materials.prepare](signals_materials.py)
   with True to create missing displays and False to verify both source
   and rendered triangles. Include `/Game/World/Regional/Traffic/Displays` in the
   cook. The runtime loads SM_SignalLens, SM_SignalWalk, SM_SignalHand and
   SM_SignalBar. All four reference M_Signal. The plugin keeps the old
   static displays if these packages are unavailable.
3. Run `python -B tools/regional/r16/traffic/signals_test.py` from the root.
   The timing tests use MSVC /Zs or another compiler's syntax-only mode.
   Add `--network` after the offline site fit to check the legacy directions
   against inbound streets and exercise candidate fits.

## Check a Development build

[FredTraffic.cpp](../../../../Plugins/FredLighting/Source/FredLighting/Private/FredTraffic.cpp)
registers collision-free, unshadowed batches once per visible level.
Each batch shares a controller, movement axis, indication and draw range.
Only visibility changes during a cycle. The clock follows game time across
streaming boundaries and stays independent of sky presets. The runtime
restores the original heads on level removal.

Run `Fred.Traffic.Status` during play. Check for `unassigned=0` and
`mismatch=0`. The latter counts registration and visibility mismatches
and checks the total lit vehicle count. It cannot check whether another
object blocks the view. For the original square expect three vehicle
faces, five walk faces and a timer. Regional counts change with streaming.
Run `Fred.Traffic.Time 0` to hold the global clock at zero and
`Fred.Traffic.Time -1` to restore play. For a particular junction use
the desired time below minus its reported offset, adding 64 if negative.

| Controller seconds | Axis 0 vehicle | Parallel pedestrian |
| --- | --- | --- |
| 0 to 8 | Green | White walker |
| 8 to 25 | Green | Flashing hand and 17 to 1 where a timer is present |
| 25 to 26 | Green | Steady hand |
| 26 to 30 | Amber | Steady hand |
| 30 to 32 | Both red | Steady hand |
| 32 to 64 | Red while axis 1 repeats the sequence | Steady hand |

At William and Princess Anne inspect each direction, the hand turning off
between flashes and both digits during clearance. Check the Crown pair
from opposite sidewalks, an ISM junction beyond the square, departure and
return, dusk and noon. Repeat MS01–MS06. Look for the original red or
green still lit beneath the moving display, cast shadows from inserts,
floating lights beyond the pole's draw range and loose attachments.
