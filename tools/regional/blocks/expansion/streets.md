# Street surfaces in the expansion previews

Each preview follows the installed roads and terrain. See the [block notes](README.md) for observation dates and source limits. Paving limits, stall counts, fixtures and obscured routes are estimates.

## Following a block through the export

For [GF](gfstreet.json), the [public module](gfpublic.py) calls [street_group.block](street_group.py) to supply geometry and surface queries to the preview, planting and entrance checks.

* A negative link reverses the surveyed centerline. Offsets measure metres to the left along the signed loop. Convert east and north by `xy @ GRID.T` and return by `uv @ GRID`.
* Assign each crossing once. Check both sides and diagonal neighbors in [public_check.py](public_check.py). A single preview may omit another group's landing.
* [Street](street.py) and [yard](yards.py) plans share masks. `COURT.plan(key)` applies inset and wells. `yards()[key]` then excludes lawns, walks, reservations and earlier yards. Put entrances before parking courts and leave corresponding gaps in the stall rows. Cut tree wells through every overlapping layer.
* A row starts on its continuous stripe. Signed depth chooses the occupied side. Rotation precedes the optional axis swap. Reverse the bearing when swapping axes to keep the same frontage.

## Checking a change

From the project root, run both checks for the edited block and any affected neighbor.

    python -B tools/regional/blocks/expansion/public_check.py GF
    python -B tools/regional/blocks/expansion/plants_check.py GF

The public check reconstructs packed float32 surfaces, probes grade and checks landings, fixtures, buffered fences and opposing stall rows. Parking paint sits 14 mm above grade. Check the full footprint and vertex heights before treating apparent breaks at oblique angles as missing paint.

Walk from each landing past porch columns, hedges and parked areas in the combined preview. Check terraces from downhill for exposed foundations. Preview geometry leaves collision unchanged.
