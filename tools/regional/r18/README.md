# R18 · River, canal and rail

Play **L_RegionalStream** using the [city launcher](../baseline/README.md#one-local-game-two-maps). The level already contains these changes. The normal playtest needs no reference images, local analysis caches or intermediate geometry.

| Area | What changed | Where to edit |
| --- | --- | --- |
| Rappahannock | Graded the banks and islands, refit the bed, shaped the two launch approaches, exposed shoals and Falmouth rocks, and reseated 584 trees. | [Shore, evidence and 24 flagged samples](river/README.md) and [bank shading](bank_light.py) |
| Canal | Added calm water, raised banks, four path sections totaling about 2.33 km, two truss footbridges and a screened headwall. Removed 315 trees in the pool and seven in the path or decks. | [Canal sources and limits](canal/README.md) |
| Rail | Continued both tracks about 1.73 km, joined them to the station and viaduct, cleared the two terrain intrusions near Blue and Gray and fitted the Charles underpass. | [Rail sections and clearances](rail/README.md) |
| Water | Added flow, estimated depth color, sky and bank reflections and local foam. The canal moves more slowly. | [Materials, shader trials and maps](water/README.md) |

The water level, bed, visible bars, flow speeds and rock forms are estimates. The material reflects broad areas of bank and sky. It cannot mirror specific objects. The uppermost 600 m of uncertain canal is dry. The path has gaps at road crossings. The mill outlet is inferred to be covered. The original play limits remain, and players can still walk underwater. The river model retains a few small points along the upper side channel. The water has no swimming controls, underwater lighting pass or boat physics.

## Checking the installed city

The [release](release.json) records the new corridor assets, superseded packages and pre-change inventory digest. The 51 meshes, two opaque materials and three maps in `Content/World/Regional/Corridors` use 196 existing owners. Original donor packages remain available as sources. The [package check](../baseline/package.py) verifies the active packages and rejects superseded ones. The actor assignments and Market Square assets match R17.

```powershell
python -B tools/regional/baseline/increment.py final check
python -B tools/regional/baseline/package.py
```

The [11 approaches](approaches.json) passed in one packaged run of game `109e9b5e3f4b34be` at 4.5 m/s. The player walked out and back with collision enabled and continuous foot support on each route. The test ran without rendering and measures access only. It does not establish performance or guarantee passage at every point along the shore.

Each row specifies start and end in east and north metres, then starting elevation in NAVD 88 metres. Inspect the Charles sidewalk and road separately. Compare the two island approaches, launches, crossings, station ends, both Blue and Gray approaches, MS01–MS06 and Skyline in the packaged game. Check animated water from shore and above, with both a stationary camera and a short moving view.

### Visual review

Matched 31 city approaches to R17 game `58da93bd5341770e` at clear noon with a 78° field of view. Also checked MS01–MS06 and Skyline, low sun and a view from below the waterline. Review build `109e9b5e3f4b34be` changed the finishes at Old Mill, the upper island and the canal edge. The sharper soil edge near the truss and angular points on the upper channel remain visible.

The owner's motion review caught flashing steel along the footbridge deck and faceted boulders. In `973d63f4536b3e6e`, four lower girders sit 25 mm inside the slab edge across the two spans. Only 48 below-deck triangles moved in the canal mesh. The deck and railings retain their original geometry. The Falmouth shore mesh uses 4,228 triangles across 24 rocks with shared shading and a new foam mask. The riverbed collision stays unchanged.

Both 3.5-second water clips hold still for a second and then move at 0.96 m/s. The initial stationary frames reveal competing surfaces independently of camera motion. The canal clip comes from `009a81a5426470f1`. Only the river rocks and their foam changed afterward. The river clip and still checks at both bridges use `973d63f4536b3e6e`. These are fixed-step visual checks. See [R18.5](../../../ROADMAP.md#r185--matched-performance-baseline) for the separate matched performance test.

## Editing the source

The offline transfer started on R17 commit `02bc8907`. **Extract once from that source state** if reconstructing the transfer. Probing the installed R18 city would treat modified heights and trees as original inputs. The cook and the normal package checks above work independently. Use the source dates, permissions and original inputs linked in each section.

1. With the editor closed, run `python -B tools/regional/r18/release.py before` against the verified R17 city, then `python -B tools/regional/r18/run.py probe` and `python -B tools/regional/r18/run.py street`. They read world positions, material runs, component transforms and asset hashes into `Saved/R18`.
2. Run [canal and finish](canal/README.md#fit-and-transfer) and [river fitting](river/README.md#generate-from-the-installed-source). The tree adjustment uses the canal exclusion list. Run `python -B tools/regional/r18/bank_light.py` and the [rail generator](rail/README.md#offline-check). Charles starts from the adjusted C315 river terrain. Bake the [water fields](water/README.md#rebuild-and-compare) after the banks and ledges are settled.
3. Run `python -B tools/regional/r18/build.py`. The plan preserves each donor’s material slots and UVs on indexed edits. The new bed triangles and added surfaces use per-face material runs. Water and dry surface finishes have no collision. The underlying bed, banks, decks and rail supports provide footing.
4. Use `run.py assets`, then `run.py rehearse` to check the actor changes in memory before `run.py install`. Use `run.py verify` in a fresh process. These commands use the same path as the probe above. For a visual-only revision in the same working session, republish the changed assets and use `run.py update` to check for unchanged actors and collision. The optional `--review` material branches are for comparing effects only. Publish the final graphs without that flag.
5. Cook the [shared game](../baseline/README.md#one-local-game-two-maps). Run `release.py check` and then `release.py record` from the R18 tools after checking the installed changes. Verify the packaged city against the updated receipt. Keep review captures and working files temporary.
