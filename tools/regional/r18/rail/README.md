# R18 rail corridor

[The route](sources.py) follows the five two-track NARN records 396179, 392569, 392021, 392097 and 391413. [The profile](corridor.py) adds about 1.73 km of paired track and 5,034 sleepers across both station approaches and beyond the river viaduct. Its ends are about 280 m south of Blue and Gray Parkway and 319 m past the far abutment. [Gravel and grass](shoulders.py) follow the existing lower bed across the two side records with zero reported tracks. The viaduct has a shallow gravel trough between the original beds.

The [R16 crossing](../../r16/bridges/README.md) and [R17 station](../../r17/README.md#station-structure) supply the end sections, spacing and existing finishes. Keep their meshes, guards and collision. The rail under the parkway follows its original low grade. Two C314 backdrop patches have 25 lowered samples in addition to the previous 21. The [clipped overlap check](backdrop.py) finds minimum vertical gaps of 14 cm north and 12 cm south, replacing intrusions of 4.38 m and 1.20 m.

At Charles, two rows of estimated piers support the elevated deck west of the street. The [station references](../../r17/README.md#reference-limits) inform the arch motif. Neither the spacing nor the exact limits of this arcade are surveyed. On the south side the bank reaches the fascia about 38 m west of Charles. On the north side the structure remains exposed, with up to 2.5 m between fascia and ground, so the [arcade](approaches.py) continues to the Charles crosshead. The C315 hidden component covers the piers, arches and raised ballast. Keep the road open beneath.

The far C321 visual surface is locally lowered to remove a bank projecting through the rail at the end of the viaduct. Its original collision remains beyond the access barrier. The new ballast, rails and ties under Blue and Gray are visual only. Track profiles, embankment slopes and fastenings are approximations.

The [Charles cut](charles.py) lowers the existing east sidewalk and west grass wedge. The street keeps its original grade. A short retaining wall separates the walk from the bank. The hidden rail component carries the restored outer slope, wall and walk collision. One street fixture follows the new slab height. The wall position and height, grass limits and pier-aligned trim are estimates.

## Offline check

Use Python 3.12 with regional NumPy, Shapely and pyproj, the pinned C3 publishes, cached NARN and R8i heights. Include the C315, C2 and C321 binaries from the [bridge build with the station](../../r17/README.md#edit-and-verify). Run the regional street probe and river fit first. Charles uses the C315 river result as its base and the original street surface and fixture from `Saved/R18/geo/street.json`. From the project root run

```powershell
python -B tools/regional/r18/rail/corridor.py
python -B tools/regional/r18/rail/check.py
```

The regional installer reads the plan, mesh buffers, Charles edits and backdrop adjustments from `Saved/R18Rail`. The checks compare each railhead endpoint with its actual station or viaduct mesh, preserve the C321 perimeter and test road and rail overlaps. Minimum visible clearance is 3.89 m over Charles and 6.63 m from the wider rail corridor to the girders under Blue and Gray. The east sidewalk cleared the terrain at 28,200 samples. These are measurements of the model. Recheck both station joins, the far rail approach, the arcade, the two parkway approaches and passage beneath Charles after installation.

## Sources

[Source ledger and permitted use](../../../phase4c/PIPELINE.md#inputs-sources-and-recovery) covers BTS rail lines edited 10 February 2026 (US government work), VGIN 2026 Q3 roads (CC0) and USGS 3DEP elevations flown 27 December 2022 (public domain). Inputs retrieved 13 December 2026. Geometry is original. No reference images are included.
