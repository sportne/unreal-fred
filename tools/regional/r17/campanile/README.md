# UMW Centennial Campanile

The [editable Blender study](../../../../Art/World/R17/Campanile.blend) is the source for the installed tower in `L_RegionalStream`. Its 16 visible objects contain 21,868 triangles. The hidden Collision collection has 252 triangles. Open it in Blender 5.2 and press F12 to see the freestanding model. Preserve the Blender edits, including the procedural brick finish. The generator below exports the initial geometry to a separate directory.

The study used the two photographs below for visual comparison on 31 December 2026. The revised model has layered brick arch returns, wider bell openings and a ribbed octagonal dome. The main brick courses use estimated spacing. The trim is plain. The installation replaces the campus placeholder in both the visible and collision meshes of tile 0116. The two original assets remain as inputs. The estimated centre is 1,201.10 m west and 340.20 m south of the origin, with a base at 45.20 m NAVD88 and Unreal yaw −29°. The 2022 LiDAR peak near 72.26 m supports the overall height.

## Court and approaches

The [court](court.py) carries brick through all four arch openings. Narrow stone edging stops where the apron meets the campus walks. The path splits around a shallow circular basin southwest of the tower. Two timber benches face the basin. On the other side of the tower, clipped hedges curve around the corners and leave the path open. The court adds 9,017 visible triangles and 315 collision triangles. The water surface is still. The court follows the installed footpaths and does not reconstruct Double Drive.

The [2014 ground view](https://thenandnow.umwhistory.org/all/bell-tower/) and [YouVisit aerial](https://s3-external-1.amazonaws.com/youvisit-img/Assets/img/locations/83082/1280_profile.jpg?v=1781038199) guided the garden treatment. The aerial date is unknown. [VBMP imagery](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS/MapServer) and the [2025 tile index](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS_Tile_Index/MapServer/4) for DO_N16_7779_43 and DO_N16_7779_40 guided the layout. Exact flight dates are unknown. All were checked on 31 December 2026 for visual reference only. The 2.23 m basin diameter, 6.47 m offset, hedge opening, seating and stone border are estimates.

## Edit and install

1. Export the saved scene with [export_tower.py](export_tower.py) in Blender 5.2. The [original study generator](campanile.py) below is separate from the edited scene.
2. Use [ue_tower.py](ue_tower.py) in a rendering PythonScript commandlet with `FRED_TOWER=probe` to sample the visible and collision surfaces. Run [court.py](court.py) with desktop Python, NumPy and Shapely 2.1 or newer. It checks the brick and collision against the ground and each junction with the path.
3. Use `FRED_TOWER=apply` then `FRED_TOWER=verify` in separate Unreal processes. The same actor carries the retained neighborhood meshes, tower, court and their collision. The installed tower uses shared Unreal finishes including porcelain for the light dials. The [regional walk checks](../README.md#edit-and-verify) include both arch axes and routes around the basin.

### Original study

```powershell
python -B tools/regional/r17/campanile/campanile.py
python -B tools/regional/r17/campanile/check.py
```

Writes `campanile.obj`, its `.mtl` and `campanile_collision.obj` to ignored `Saved/r17/campanile/`. Units are metres, Z up, origin at the base center. Edit `Spec` for proportions.

| Feature | Evidence |
| --- | --- |
| 88 ft (26.82 m) height, near George Washington Hall and Campus Walk | [UMW release, 2 May 2007](https://www.umw.edu/news/2007/05/02/umw-to-hold-ribbon-cutting-for-centennial-campanile-may-11/) |
| Base of "21 square feet", modeled as 21 ft per side | Same release, read through search extracts |
| Two open brick arch tiers, layered brick trim down the jambs, pale keystones and springing blocks, matching cornices, upper balcony rail | [UMW Then & Now](https://thenandnow.umwhistory.org/all/bell-tower/), photo of 19 February 2014 |
| White clock tier with recessed panels, Roman dials and paired corner columns, balustrade, open octagonal belfry with a bell; seamed octagonal gold dome and finial | [UMW events photo](https://adminfinance.umw.edu/events-av/files/2020/04/Fredericksburg-3-2.jpg), date unknown |
| Bronze bells by Paccard | [UMW, 13 March 2018](https://www.umw.edu/news/2018/03/13/campanile-bells-ring-founders-day/), read through search extracts |

## Dimensions

Only the height is sourced directly. The rest are scaled by eye from the photographs, using the 21 ft base and correcting roughly for perspective.

| Stage | Width | Elevation |
| --- | --- | --- |
| Lower brick, 2.50 m wide arch, crown at 4.50 m | 6.40 m | 0–6.50 m |
| Upper brick, 2.10 m wide arch, crown at 10.95 m | 5.20 m | 7.55–12.60 m |
| Clock tier, 1.26 m dials | 4.30 m | 13.60–18.10 m |
| Octagonal belfry, across flats with 0.72 m openings | 2.60 m | 20.55–22.60 m |
| Octagonal dome, across flats | 2.76 m | 23.34–24.95 m |
| Finial | | to 26.82 m |

## Uncertainties

- The 88 ft is assumed to include the finial.
- All four elevations are assumed alike, including balcony rails and dials. The photographs show one brick elevation and two clock faces.
- The aerial photo crops the bottom of the clock tier, so its panel base and column bases are estimated.
- Dentils, baluster profiles, the IIII numeral, the 10:10 hands and all colors are estimates.
- One bell is modeled because one is visible. The total count is unknown. A dark rectangular fitting inside the upper brick arch is unidentified and omitted.
- Dome seams are modeled only at the eight corners. Trim projections and the 0.30 m brick return are estimates.
- The freestanding Blender scene omits landscaping. The courtyard is a separate Unreal asset. Individual garden gates are omitted.

## Collision

The fifteen convex pieces include two boxes for each L-shaped pier, leaving the arches and inner corners open, then solid stages up to the dome. The upper brick opening and belfry are hollow visually but solid in collision. Balustrades and the finial have no collision.

References are for observation only. The geometry is original and no source image is included.
