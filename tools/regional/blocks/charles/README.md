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

The installed design keeps a continuous walkway at the four Charles court doors and turns eight dormers toward the court. The hip roof at 300 William uses sage panels and zinc seams. The shrub stems reached the turf even when they appeared to float. A low mulch bed helped ground them in street views.

Check reflections on the seams from the Market Square steps and the fine line at the William asphalt edge. The green roof can look bright from above. The pale roofs on George, opaque shop panels on Charles and plain rear walls remain estimates. See [integrated walking checks](../../baseline/README.md#block-integration-checks) and [effort across downtown](../README.md#effort-across-downtown).

## Local checks

The original trial ran from the project root with the local C1 publication, grade data, regional inventory and the verified pre-expansion city playtest. Use a fresh run name and an empty gallery destination.

```powershell
python -B tools/regional/blocks/charles/building_check.py
python -B tools/regional/blocks/charles/public_check.py
python -B tools/regional/blocks/charles/plants_check.py
python -B tools/regional/blocks/charles/pair.py example
python -B tools/regional/blocks/charles/gallery.py example
```

The gallery accepts a separate city capture with `--before NAME`. It checks the city fingerprint, original mesh list, recorded poses and order, frame sizes and coverage of the eight street fronts. If a camera changes, recapture both sides.
