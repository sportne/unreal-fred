# Market Square map inputs

The two GeoJSON files are small snapshots of Virginia Geographic Information Network (VGIN) data from 2026-12-12. Coordinates are WGS 84 longitude, latitude in decimal degrees. Neither file contains elevation. Use a projected or local metric frame for measurement and modeling.

| Layer | Contents | Intended use |
| --- | --- | --- |
| [market-square.geojson](market-square.geojson) | One polygon following the four street centerlines, starting at William and Caroline | Stable study area for data queries and scale checks |
| [footprints.geojson](footprints.geojson) | Four source polygons with their original IDs, height and story fields | Rough horizontal massing and alley alignment |

The boundary includes roadway. It defines neither a property line nor a collision wall. The footprints combine adjoining buildings. Blank height and story fields mean **unknown**. Verify roof breaks, individual façades and the actual clear width of the alley before splitting or extruding the shapes.

## How to reproduce the selection

1. Query [VGIN road centerlines, layer 5](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VBMP_RCL/FeatureServer/5) for `RCL_ID IN (353506,353033,353047,353450)`. Request GeoJSON with `outSR=4326` and `geometryPrecision=8`. Check street names and endpoints, as the service changes over time.
2. Traverse William toward Princess Anne, Princess Anne toward George, George toward Caroline and Caroline back to William. Keep intermediate vertices and join shared endpoints once. The closed ring has six distinct vertices and encloses approximately 12,170 m².
3. Query [VGIN building footprints, layer 0](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Building_Footprints/FeatureServer/0) for polygons intersecting that ring. For an Esri polygon input, reverse the exterior ring to clockwise and set `inSR=4326`. Request the same output settings and fields `OBJECTID,BLDGHEIGHT,NUMSTORIES`. Keep complete returned features.
4. Compare the new selection to the saved one before replacing anything. Source object IDs may change. Keep authored corrections and local building identifiers separate from source records.

## Sources and reuse

- **Block and building outlines.** VGIN released the [2026 Q3 road centerlines](https://www.arcgis.com/sharing/rest/content/items/cd9bed71346d4476a0a08d3685cb36ae/info/metadata/metadata.xml?format=default&output=html) and [2026 Q4 building footprints](https://www.arcgis.com/sharing/rest/content/items/994d0afa44c046498f9774613671ce9a/info/metadata/metadata.xml?format=default&output=html) under CC0. The four pilot records were updated on 10 August 2026.
- **Terrain and roof heights.** The [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) [Northern Virginia point cloud](https://usgs-lidar-public.s3.amazonaws.com/VA_NorthernVA_2_B22/ept.json) is public domain. The local flight was on 27 December 2022. The project retrieved the data on 12 December 2026. Roof divisions, surfaces and steps are interpretations of the returns.
- **922–924 Caroline Street.** The model follows [Wack’s revised elevations and schedules dated 2 December 2025, pp. 42–48](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Agenda/_01122026-2110?packet=true#page=42). The [city approved the design on 12 January 2026, minutes p. 2](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Minutes/_01122026-2110#page=2). Construction details still need field confirmation. Use these drawings as references only. Rights to redistribute the drawings or photographs have not been established.

- **Square and surrounding buildings.** DHR’s 2014 rear elevation photograph, Lakelyn R. Wiley’s 2018 street views, Billy Wilson’s October 2022 photos (CC BY-NC 2.0), the museum’s undated aerial and owner references received 12–13 December 2026 informed the model. The owner images have unknown capture dates. These are private visual references only. The geometry and surface maps are original. [Sign lettering](../tools/phase3l/signs.py) uses fixed outlines drawn with SIL Open Font License 1.1 typefaces, with credits and source revision in the script.
- **Street layout.** Spring 2025 VGIN imagery, the [city corridor study](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/22236?fileID=21674), VGIN centerlines retrieved 13 December 2026 and owner observations inform the streets. Curb dimensions, slopes, joint spacing and paving limits are estimates. [Street profiles](../tools/phase3m/perimeter.json) record the four segment IDs and traffic directions. The [cloud field](../tools/phase3n/clouds.py) is procedural.

[The library index](library.json) maps reusable asset names to their Blender file and Unreal folders.

## Optional source downloads

The supplied Unreal levels and transfer files work without these downloads. To populate the local modeling caches under `Saved/`, run from the repository root with network access. The live footprint service can change over time.

```powershell
python -m pip install --target Saved/research/lidar/packages numpy laspy lazrs
python tools/phase2a/lidar.py
python tools/phase2a/footprints.py
```
