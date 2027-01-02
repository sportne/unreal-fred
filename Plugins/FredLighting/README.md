# Street lighting

Enable `FredLighting` explicitly in the project and build the Win64 Editor and Game targets. It runs during play in `L_MarketSquare_Main` and `L_RegionalStream`. Commandlets and editor viewports are excluded. The module works independently of the developer menu.

## Ambient light experiment

In the running regional city, use `Fred.Ambient 1` for gentle fill or `Fred.Ambient 2` for the stronger comparison. Use `Fred.Ambient 0` to return to the default. The [R20A comparison](../../tools/regional/r20/README.md) keeps the sky, lamps and manual exposure fixed between settings. `Fred.Lighting.Status` reports the current cubemap intensity alongside the fixture report.

## Exposure and grading experiment

In the regional game, `Fred.Grade 0` keeps the original manual exposure and tone curve. `Fred.Grade 1` adjusts the curve in daylight. `Fred.Grade 2` also meters scene brightness within a narrow range. All three leave the lighting assets alone. [R20B](../../tools/regional/r20/README.md#r20b--exposure-and-grading) compares them with `Fred.Ambient 0`. Use `Fred.Lighting.Status` to inspect the camera settings. The exposure readback lags the image by several frames.

## Shadow experiment

In the regional game, `Fred.Shade 1` strengthens ambient occlusion near the camera. `Fred.Shade 2` adds 12 cm contact shadows at half strength to the sun. `Fred.Shade 3` combines them. `Fred.Shade 0` restores the original lighting and is the default. Use `Fred.Lighting.Status` after the scene settles to check the post-process settings, shadow flags and sun overrides. [R20C](../../tools/regional/r20/README.md#r20c--shadows) holds the exposure and ambient fill at their original settings.

## Atmosphere experiment

Use `Fred.Air` with a number in the running regional game. The [R20D comparison](../../tools/regional/r20/README.md#r20d--atmosphere) holds the earlier experiments at zero. Use `Fred.Dev noon` and `Fred.Dev clouds` to see moving shadows. The sky and its shadows drift in game time even when the weather and sun positions are paused.

| Mode | Effect |
| --- | --- |
| 0 | Restore the original haze and directional light. Market Square Main keeps this setting. |
| 1 | **Regional default.** Increase distant haze with weather and sun angle. Keep the nearest 70 m clear. |
| 2 | Let passing clouds reduce direct sun by up to 28%. Clear skies, full overcast and night disengage this effect. |
| 3 | Add a 240 m volumetric grid to the original haze. Scattering can affect the painted dome. |
| 4 | Fade the last 45% of the existing 170 m directional shadow distance instead of 10%. Applies to conventional cascades only. |
| 5 | Combine 1 and 2. |

The [light function](../../tools/unreal/create_r20_cloud.py) uses the project's existing painted cloud field. The projection is anchored near William and Caroline. The sky follows the viewer, so individual clouds and their shadows diverge as the viewer moves away. Keep `/Game/World/Regional/Lighting` in the cook because native code loads the material by name. `Fred.Lighting.Status` reports the visible fog settings, light function attachment, renderer flags and game clock.

## Street lamps and haze

The [sky sequences](../../tools/unreal/import_sky.py) drive both effects. The regional game assigns up to 24 unshadowed point lights to existing fixtures near the camera. Full strength extends to 35 m. Lights fade to zero at 85 m or sooner if a 25th fixture is closer, with at least 10 m of falloff. More than 24 fixtures within 45 m can still cause visible changes. A light fades out before moving.

`Fred.Lighting.Reach 0` restores the original eight slots, 35–65 m fade and 2 m priority for occupied slots. Market Square Main retains that behavior. Positions are cached once per visible level at night and discarded on unload or at sunrise. The fixtures must stay fixed while loaded. Unshadowed light can spill through thin walls.

The source offsets are centers of the opal and lens material bounds measured in the project meshes on December 29, 2026. They include the [plaza lanterns](../../tools/phase3i/iron.py), [junction fittings](../../tools/regional/r16/square.md) and regional instances. The four wall lights embedded in `SM_3L_Alley_South` use local offsets 12.8 cm below the diffusers so the housings stay clear of the pool centers. Color, strength and range are artistic estimates for the maps' manual exposure.

Nonvolumetric haze starts at 70 m. The original haze reaches about 9% opacity at 1 km at the reference elevation and caps at 20%. The regional default raises the cap to 34% and increases density during daylight and twilight, especially under cloud. Both use a 10 km cutoff to exclude the painted sky.

## Night lighting experiment

The regional game defaults to wider pools (`Fred.Night 1`). Use `Fred.Night 0` for the original pools or `Fred.Night 2` for wider pools with cool light from the sky. The comparison keeps the existing lamp positions, colors, selection and [lens timing](../../tools/regional/r16/light.md). Market Square Main always uses the original pools.

| Fixture | Original radius (m) | Original peak | Wider radius (m) | Wider peak |
| --- | ---: | ---: | ---: | ---: |
| Plaza lantern | 7.8 | 2.8 | 10 | 2.85 |
| Curb lantern | 7.8 | 2.8 | 11.5 | 3.05 |
| Roadway arm | 13.9 | 4.75 | 20.5 | 4.25 |
| Lane arm | 10.6 | 3.4 | 15 | 3.15 |
| Alley wall lamp | 7.4 | 2 | 8.5 | 2 |

Peaks are unitless at full night and gain 1. The center of the [lower William landing](../../tools/phase3i/iron.py) is about 15.3 m from the [plaza roadway lens](../../tools/regional/r16/travel.py). The longer range carries light to the first step while the lower peak limits glare near the pole. The closely spaced alley lamps keep their peak to protect the brick beneath each diffuser. Gaps can remain between widely spaced lanterns and beyond the active fixtures.

Mode 2 adds a separate 16 × 16 ambient cubemap with a cool gradient strongest overhead. It reaches 0.10 at dawn and dusk, settles to 0.045 overnight and fades to zero by a solar Z of 0.25. This is an estimate of diffuse sky light across the city. It can also brighten sheltered surfaces and reflections. The fixture controls below affect the lamps independently of this fill.

Keep `Fred.Ambient`, `Fred.Grade` and `Fred.Shade` at 0 for comparisons. The daylight and night cubemaps overlap at dawn and dusk. If both experiments are enabled, Unreal can replace one cubemap with the other during blending even when both report as registered.

Allow 0.4 seconds of game time for a mode change and extra time for streaming. Check `Fred.Lighting.Status` for the active slot radii in centimeters, intensities and the `LogFredNight` line. A registered fill reports `fill=1` and `mips=5`. Compare the bottom tread at MS04, curb lanterns from MS01, and shaded doors and tree crowns at dusk. Return to noon and check for zero active lights and fill.

## Regional rain

Use **F10 → Weather → Rain** or `Fred.Dev rain` for overcast skies with rain. The city starts dry. Weather Auto resumes the sky cycle and stops the shower. The cycle does not start showers on its own. For controlled tests `Fred.Rain on` and `off` leave the sky alone. `Fred.Rain soaked` and `dry` jump directly to each endpoint.

The [rain field](Source/FredLighting/Private/FredRain.cpp) draws up to 1,024 moving streaks near the camera. The [paving overrides](Source/FredLighting/Private/FredWet.cpp) swap 12 matching materials on streamed meshes, including crosswalk paint, and restore them on unload or when dry. Pooling depends on surface slope, material and two scales of the project's painted cloud texture. This approximates water collecting on level surfaces. It does not simulate drainage or change collision.

**Thunderstorm** (`Fred.Dev storm`) adds up to 1,536 windblown drops, thickens the existing haze and darkens the scene over 2.5 game seconds. The [sky flash](Source/FredLighting/Private/FredStormSky.cpp) uses a cool tint and an unshadowed directional light. Expect one pulse about 4.5 seconds in and another every 13–24 seconds. The [thunder](Source/FredLighting/Private/FredThunder.cpp) uses six seconds of original synthesized sound per strike with a delay of 1.6–2.9 seconds. No external recordings. Switching out of storm cancels pending sounds. For tests `Fred.Rain storm` leaves the sky sequence alone.

[Estimated shelter bounds](Source/FredLighting/Private/FredWet.h) protect paving and filter individual drops at the Hall, 920 Caroline, Crown, Two Primitives and Picker's Supply. The porch at 703 Lee filters drops only. Other roofs have no automatic rain exclusion. Rebuild [wet materials](../../tools/unreal/create_r20_wet.py) after changing shared bounds. Both that script and the [rain asset script](../../tools/unreal/create_r20_rain.py) verify by default. Use `-WriteWet` and `-WriteRain` respectively to regenerate the regional assets.

## Check a Development game

Use [F10 or Fred.Dev](../FredDevMenu/README.md) and run `Fred.Lighting.Status` for a single `LogFredLighting` snapshot. The same command accepts a frame prefix in `-csvExecCmds`, e.g. `90:Fred.Dev night,105:Fred.Lighting.Status,180:Fred.Lighting.Status` during a 60 Hz CSV capture. Allow the cells to load, then check `pending=0`, `sky=1` and `active` between 0 and `budget`. Noon, dusk or dawn, and night should settle at factors 0, 0.6037 and 1 respectively. Main has 20 fixtures at night, including the four in the alley. Check a rotated roadway arm near William and Caroline, then leave and return in the regional game.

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
