# Street lighting

Enable `FredLighting` explicitly in the project and build the Win64 Editor and Game targets. It runs during play in `L_MarketSquare_Main` and `L_RegionalStream`. Commandlets and editor viewports are excluded. The module works independently of the developer menu.

## Street lamps and haze

The [sky sequences](../../tools/unreal/import_sky.py) drive both effects. Up to eight unshadowed point lights follow the nearest existing fixtures to the first player's camera. The lights fade from 35 to 65 m. A lit fixture gets 2 m of priority, and a slot fades out before moving. Positions are cached once per visible level at night and discarded on unload or at sunrise. The fixtures must stay fixed while loaded. Unshadowed light can spill through thin walls.

The source offsets are centers of the opal and lens material bounds measured in the project meshes on December 29, 2026. They include the [plaza lanterns](../../tools/phase3i/iron.py), [junction fittings](../../tools/regional/r16/square.md) and regional instances. The four wall lights embedded in `SM_3L_Alley_South` use local offsets 12.8 cm below the diffusers so the housings stay clear of the pool centers. Pool strengths are 2.8 for plaza and curb lanterns, 4.75 and 3.4 for long and short street arms, and 2 for alley lights. Color, strength and range are artistic estimates for the maps' manual exposure. Nonvolumetric haze starts at 70 m, reaches about 9% opacity at 1 km at the reference elevation and caps at 20%. The 10 km cutoff excludes the painted sky.

## Check a Development game

Use [F10 or Fred.Dev](../FredDevMenu/README.md) and run `Fred.Lighting.Status` for a single `LogFredLighting` snapshot. The same command accepts a frame prefix in `-csvExecCmds`, e.g. `90:Fred.Dev night,105:Fred.Lighting.Status,180:Fred.Lighting.Status` during a 60 Hz CSV capture. Allow the cells to load, then check `pending=0`, `sky=1` and `active` between 0 and 8. Noon, dusk or dawn, and night should settle at factors 0, 0.6037 and 1 respectively. Main has 20 fixtures at night, including the four in the alley. Check a rotated roadway arm near William and Caroline, then leave and return in the regional game.

| Console control | Default | Comparison |
| --- | --- | --- |
| `Fred.Lighting.Pools` | 1 | Set to 0 to fade out the local lights and stop fixture scans. |
| `Fred.Lighting.Gain` | 1 | Scale pool intensity from 0 to 3. |
| `Fred.Lighting.Haze` | 1 | Scale fog density from 0 to 3. Zero disables haze. |

## Traffic signals

[FredTraffic](Source/FredLighting/Private/FredTraffic.cpp) drives vehicle lights, pedestrian displays and the countdown while playing either map. The [controller table](Source/FredLighting/Private/FredTraffic.inl) assigns junctions to a 64-second clock with local offsets. Signals pick up the current phase when a street streams back in. The timing is illustrative and runs independently of the sky.

Use `Fred.Traffic.Status` in the game console to inspect loaded signals. Hold the clock with `Fred.Traffic.Time 16` and resume it with `Fred.Traffic.Time -1`. The editor viewport shows the authored static displays. Keep the [display meshes and material](../../tools/regional/r16/traffic/signals.md) in the cook under `/Game/World/Regional/Traffic/Displays`. The module loads them by path.

## Distant woodland in the city

The [GTX launcher](../../tools/regional/r15/profile.md) also uses this runtime module for [distant tree grouping](Source/FredLighting/Private/FredWoodland.cpp) in the Windows Development game. `fred.Woodland` defaults to 0. Only `play --city --gtx` enables it at startup. Native play, Market Square and editor previews retain the original canopy.

On regional map load the game fits distant crowns to clusters within 24 m. Shade and street trees keep individual positions. It registers the temporary, collision-free batches before changing the original draw distances. At 1 km the new layer appears. An overlap based on the largest displacement covers the transition. The current city uses 30.97 m. The overhead silhouette can visibly change during a climb.

Grouping needs GPU instance culling and unit view-distance scales. Unsupported settings at startup leave the originals alone. Use `Fred.Woodland.Status` to check for `enabled=1 ok=1` after launch. The command checks the live batches and reports drift. Relaunch after changing distance or culling settings. The game does not rebuild groups on every frame.
