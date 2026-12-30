# Charles to Princess Anne · Two-block visual trial

**28 December 2026 · R13 and R16.** The original trial ran in memory on the city with 134 residences and three earlier downtown blocks. The [city baseline](../../baseline/README.md#how-the-block-previews-fit-together) now includes F and G alongside [George to Hanover](../hanover/README.md).

| Block | Between | Address records | Footprints | Buildings revised | Separate attachments | Unchanged |
|---|---|---:|---:|---:|---:|---:|
| F | William and Amelia | 24 | 11 | 4 | 2 | 5 |
| G | George and William | 27 | 19 | 12 | 3 | 4 |
| Total | | 51 | 30 | 16 | 5 | 9 |

The [exterior study](buildings.md) uses the William Pilot meshes. It keeps the corner shop, raised George Street row, church and office silhouettes. It adds recessed displays, court doors and dormers, stair rails and roof detail. The [street work](public.md) covers eight street fronts, 15 sidewalk sections, 13 crossings, 46 fixtures, five driveway aprons and the parking courts. The [planting](plants.md) adds 46 trees, 91 flowering shrubs, 116 smaller clumps and 41 hedge sections.

[City Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.3029366&x=-77.4611349) EagleView obliques dated 17, 20 and 26 March 2026 informed the design. The team worked from written observations. No reference images enter the project. Individual openings, finishes, shop graphics, plant types and fixture locations include estimates. See [geographic sources and permissions](../../../../data/README.md).

## Review

The first capture led to a continuous walkway in front of four Charles court doors, eight dormers facing the court, better crossing landings and revised cameras. The independent technical reviewer checked all 41 camera pairs, 56 entrance panels, the pitched glazing and the adjoining buildings. Opus 5.6 at high effort preferred the preview on all 32 district views, the shared bank crossing and the skyline from MS04. Seven neighboring or Market Square views tied. The reviewer saw shuffled pairs and written reference notes.

The review caught a stone finish assigned to the hip roof of 300 William and a shrub group that looked suspended in the air. The team gave the roof sage panels and zinc seams. The shrub stems reached the turf, but a low mulch bed makes their grounding easier to see. A second blind comparison of nine views against the first preview favored the corrections in seven and tied two. The bed grounds the shrubs from across the street. The green matches the written observations better, although it is bright in aerial views. Sunlight catches the seams above the Market Square steps. Check for shimmer in motion before installation.

A fine line remains at the edge of the William asphalt. The return closes the gap. George’s light roofs, opaque shop panels on Charles and plain rear walls are visible limitations. Walking collision, streaming and incremental frame cost remain open for integration.

## Cost

On 29 December 2026 from 01:40 to 02:17 UTC the shared Codex weekly reading went from 6% to 8% used. This gives roughly 0.125 weekly points per previewed building including street, planting, coordination, corrections and review. The residential target is 0.10 per completed building. The meter rounds to whole points, may include other activity and excludes later installation.

Across the three downtown studies, uncached input plus output for the building workers fell from 37,661 per building (11 buildings) to 18,081 (12) to 10,774 (16). The latest building worker used 172,380 tokens. All Codex work used 798,610 uncached input and 119,231 output. Separately, the Opus reviews used 60,907 new input and 6,844 output. The earlier Hanover interval also contained a GTX benchmark. The separate [accounting notes](../../../../practices/budget.md) explain the counts.

## Local checks

Run from the project root with the local C1 publication, grade data, regional inventory and verified city playtest. Use a fresh run name and an empty gallery destination.

```powershell
python -B tools/regional/blocks/charles/building_check.py
python -B tools/regional/blocks/charles/public_check.py
python -B tools/regional/blocks/charles/plants_check.py
python -B tools/regional/blocks/charles/pair.py example
python -B tools/regional/blocks/charles/gallery.py example
```

The gallery accepts a separate city capture with `--before NAME`. It checks the city fingerprint, original mesh list, recorded poses and order, frame sizes and coverage of the eight street fronts. If a camera changes, recapture both sides.
