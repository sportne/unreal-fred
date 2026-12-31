# George to Hanover · Two-block visual trial

**28 December 2026 · R13 and R16.** This visual trial extended the city one block south on both sides of Caroline. The [city baseline](../../baseline/README.md#how-the-block-previews-fit-together) now includes D and E. The comparison instructions below describe the earlier in-memory trial.

| Block | Cross streets | Address records | Footprints | Revised exteriors | Other structures retained |
|---|---|---:|---:|---:|---:|
| D | Princess Anne to Caroline | 33 | 11 | 6 | 5 |
| E | Caroline to Sophia | 21 | 8 | 7 | 1 |
| Both | George to Hanover | 54 | 19 | 13 | 6 |

[Street loops](gallery.py) use the regional centerlines. The [inventory check](../district.py) agrees with the footprint and address catalogs. Two long rows alone contain 33 records. The 13 revised exteriors include a separately modeled porch (2317296). Count 12 buildings when comparing production effort.

## What changed

- [Buildings](buildings.md) · Worked from the editable William Pilot geometry. Preserved individual roof breaks, shop bays, the paired dormers and the existing church silhouette. Fitted windows, frontages, 42 recessed displays, shutters, trim, materials and illustrative trade signs. Six smaller buildings retain their earlier models.
- [Street and yards](public.md) · 17 sidewalk sections, 48 fixtures, 12 crossing approaches, three driveway aprons and two parking surfaces. The George service lane meets the existing sidewalk. A short vertical edge closes a visible gap without moving the original terrain.
- [Planting](plants.md) · 32 additional trees, including six flowering crowns, beside 120 shrubs and other low plants. Two earlier trees remain in the model. Flower colors, season, species and precise positions are estimates.
- [GTX results](gtx/README.md) · The unchanged package includes the previous three blocks and 134 homes. Four walking routes averaged 66.62 fps at native 1080p TSR. The Caroline terrace averaged 58.84 fps and the central 15 m/s flight 51.94 fps. The [later comparison](../expansion/gtx/README.md) measured these blocks together with the expansion.

The [city Parcel Viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.302208&x=-77.4590378) provided EagleView reference views dated 17 and 26 March 2026. The team used oblique views and the vertical view for visual guidance only. The project stores original geometry and estimated placements. No viewer images or extracted textures enter the assets. See [source dates and terms](../../../../data/README.md) and the individual work notes for the geographic inputs.

## Integration and review

The [transfer](pair.py) used the same checkout and source fingerprint as the benchmark. It hides only the render component of each affected batch for the duration of a standalone game. Twenty-nine other owners keep their original geometry, materials and UVs. A thirtieth shares a base with the previously installed Baptist church, whose trim stays active. The packed meshes contain 256,058 triangles, including preserved owners and shared templates. This count cannot estimate runtime draw cost.

Review of 29 district views and eight controls found a gap at the service lane and issues with roof and wall finishes. The revised lane and garden closed the opening. Recheck uneven paving, the fine seam at Hanover, the church forecourt, the rear walls and the foreground pole. The reviewed planting stayed in place. Compare from the same camera positions and inspect access in the [installed level](../../baseline/README.md#block-integration-checks).

The [downtown effort comparison](../README.md#effort-across-downtown) separates the building count from the benchmark work.

## Local checks

The original visual comparison used the city before D and E were integrated. For changes to the saved city, check the existing owners before using these historical inputs.

Use desktop Python from the project root, with the project's existing C1 and C2 sources, regional inventory, grade data and verified city playtest. Use a fresh run name in place of `example`.

```powershell
python -B tools/regional/blocks/hanover/building_check.py
python -B tools/regional/blocks/hanover/public_check.py
python -B tools/regional/blocks/hanover/plants_check.py
python -B tools/regional/blocks/hanover/pair.py example
python -B tools/regional/blocks/hanover/gallery.py example
```

The comparison uses the same map in two fresh standalone sessions. To reuse a measured city pass, supply `--before NAME` to the gallery. It checks the source fingerprint, hidden components, requested camera order, actual poses and frame sizes. The [benchmark](gtx/README.md) uses the separate, unchanged packaged city.
