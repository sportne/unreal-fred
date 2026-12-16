# F01 inclined interpretation stands

A reading assembly consists of one SM_Fred_PanelStand and one insert at
the same transform. The origin is at grade between posts spaced 868 mm
apart. The visitor reads from local −Y. Keep the frame upright. Its
sleeves extend from −140 to +78 mm at each post for sloping ground.
The tray is inclined 24 degrees. Overall width is 1.116 m, depth 0.591 m,
highest edge 1.099 m. The frame defaults to complex collision. The insert
is visual only. Keep the two earlier 3I court stands in place.

## Source record

The frame adapts the dimensions and paired supports of the 3I StreetLife
interpretive stands in tools/phase3i/iron.py. The tray section, post angle
cuts, retainers, sleeves, materials and exact dimensions are estimates.
Visual guides are for private comparison only, with reuse rights unverified.
WC03 uses Crown Jewelers' undated storefront photographs. WP11 uses the
2018 Lakelyn R. Wiley / UMW intersection view. AC04 uses Fredericksburg
ARB COA 2512-0160, 12 January 2026 packet p.33, exposure date unknown.
SQ02 uses the undated Historic Footsteps panel closeup in the local HMdb
archive. See the 4A survey source register. No source images, printed
body copy, logos or lettering facsimiles enter the art.

The titles below were checked against Historical Marker Database entries
on 15 December 2026. The text uses only the indexed headings. Each image,
locator diagram and decorative town silhouette is an original illustration.
The maps show an approximate block position. The people, buildings and
symbolic scenes are artistic interpretations, with no depicted identity
or historical architectural reconstruction implied.

- At William and Caroline, the three inserts are SM_Fred_PanelRights
  ([Inalienable Rights](https://www.hmdb.org/m.asp?m=148073)),
  SM_Fred_PanelCrisis ([Constitutional Crisis, number 14 in the city series](https://www.hmdb.org/results.asp?Search=Series&SeriesID=515))
  and SM_Fred_PanelCivil ([Civil Rights](https://www.hmdb.org/m.asp?m=148077)).
  The assignment of a title to each individual stand is provisional.
- SM_Fred_PanelAlley represents [Center of Eighteenth Century Urban Life](https://www.hmdb.org/m.asp?m=148548).
  The listing at 920 Caroline and AC04 at the alley mouth by 922 appear
  to describe the same panel. Its heading is inferred from the location.
- SM_Fred_PanelFootsteps represents [Historic Footsteps](https://www.hmdb.org/m.asp?m=148053)
  at William and Princess Anne. WP11 and SQ02 show a matching position
  beside steps and a blue and cream layout consistent with one panel.

## Editing

Edit Art/Library/Streetscape/Panels.blend directly. The background
panels_seed.py -- --seed command refuses an existing scene. Each insert
has an independent 1.000 × 0.580 m artwork island. Keep its UVs when
moving or editing other geometry. The other material faces have plain
projection UVs. Library positions only arrange samples for inspection.

For a corrected heading or a different illustration on the same tile,
edit panels.json, then run the following from the project root.

```powershell
python tools/phase4a/panels.py --paint
python tools/phase4a/panels.py --check
```

Painting uses Pillow 13.0.0 and EB Garamond Italic, copyright 2017
The EB Garamond Project Authors, SIL Open Font License 1.1. Use the pinned
[Google Fonts directory](https://github.com/google/fonts/tree/97b86ff6f36da243cc5de16185f9e82eebec2970/ofl/ebgaramond)
and place EBGaramond-Italic[wght].ttf and OFL.txt under
Saved/phase3l/type/ebgaramond. The script checks the font's SHA-256.
Only composed images are exported. The paint command updates
T_Fred_Panels.png and panels.hashes.json, preserving Blender edits.
The standard-library check_atlas(path) rejects unexpected paths and any
mismatch between recipe, receipt and image. Re-export and refresh the
Unreal texture through the regular assembly workflow after approval.
