# UMW Centennial Campanile

The [editable Blender study](../../../../Art/World/R17/Campanile.blend) is separate from the installed city. Its 16 visible objects contain 21,868 triangles. The hidden Collision collection has 252 triangles. Open it in Blender 5.2 and press F12 to see the freestanding model. Preserve the Blender edits, including the procedural brick finish. The generator below exports the initial geometry to a separate directory.

The study used the two photographs below for visual comparison on 31 December 2026. The revised model has layered brick arch returns, wider bell openings and a ribbed octagonal dome. The main brick courses use estimated spacing. The trim is plain. Verify the site, grade, paths and existing campus assets before installation. The trial has no Unreal actor or in-game collision test.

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
- The fountain, garden and gates are omitted. Exact position and orientation are unconfirmed.

## Collision

The fifteen convex pieces include two boxes for each L-shaped pier, leaving the arches and inner corners open, then solid stages up to the dome. The upper brick opening and belfry are hollow visually but solid in collision. Balustrades and the finial have no collision.

References are for observation only. The geometry is original and no source image is included.
