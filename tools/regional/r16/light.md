# R16 windows and lanterns

The R15 Regional captures from package `d18bc270…` showed very dark residential
glass on Lee Avenue at noon, a fixed blue and brown reflection across several
shopfronts at dusk and dim plaza lanterns at night. The two maps have the same
manual exposure, bias 0, physical camera exposure disabled and bloom intensity
0.675. These settings and each map's independent Day and Weather sequences stay
in place.

## Sky and street lighting

The [F10 weather controls](../../../Plugins/FredDevMenu/Source/FredDevMenu/Private/FredPanel.cpp) provide Clear, Clouds, Overcast and Auto. They alter the sky and the light reaching the street. The current map has no falling rain, splashes or weather-driven wet pavement.

[ambient_run.py](ambient_run.py) adjusts each map’s existing Day sequence once. Use `FRED_R16_AMBIENT_MODE` with `inspect`, `apply` and `verify` in separate commandlets. Only 125 of the 241 ambient keys change per map. The night floor rises from 0.24 to 0.36, tapering to the earlier curve before the F10 dawn and dusk presets. Noon stays at 0.83. Verification checks the other twelve animated channels, both Weather assets, autoplay and the binding to each map’s own `MS_Sky` light. Apply only to the original pair. After an interrupted save restore both backups from `Saved/R16/ambient/before` with the editor closed.

The [street lighting plugin](../../../Plugins/FredLighting/README.md) assigns at most eight nearby lights, including four fixtures in the alley. [travel.py](travel.py) checks both maps in the packaged game. Use the running clock for comparisons. Older editor captures may force the previous ambient value.

## What changes

- The [window field](light.py) is an original procedural 1024 × 1024 linear BC7
  texture. Red and green carry a stylized opposite block and reflected light
  sources. Blue and alpha carry cloth, blinds and a soft room illumination mask.
  Each layer has a different apparent depth. Anchoring the folds to the wall
  keeps them nearly stationary while the reflection moves with the viewer.
  Opaque glass continues to write depth. Existing display geometry, modeled
  frames, wall returns, ordinary glass slots and shop interiors stay in place.
- [Glass and lamp expressions](light_plan.py) use `/Game/MarketSquare/Sky/MPC_MS_Sky`.
  Lamps fade with `1 - smoothstep(-0.03, 0.25, Solar.z)`, about 60 percent at
  F10 dawn and dusk, zero at noon and full at night. Windows also respond to
  cloud cover. Warmer pedestrian lanterns and slightly cooler roadway lenses
  have separate emission levels. The bulb and its translucent housing keep
  separate materials. A runtime system handles their local light pools.
- Both maps use the same shared packages. No light actors, level changes,
  geometry changes, texture captures, clock tracks or additional draw calls
  are required by this material pass. Windows sample the packed texture twice.
  The D3D11 SM5 body test counts zero samples for lamps. Verify actual cost
  and integration in the packaged game.

These are artistic estimates of reflection, cloth and activity. They do not
record present occupancy, interiors, or the street opposite any particular
window. All added artwork is original to the project, December 30, 2026.
The generator reuses the [3L periodic noise function](../../phase3l/surfaces.py).
No third-party pixels or new geographic inputs enter the build. The
[existing reference terms](../../../data/README.md) continue to apply.

## Scope and compatibility

The [allowlist](light_plan.py) contains 13 masters and eight instances.
The only new asset is `/Game/World/Regional/StreetFinish/T_R16_WindowField`.

| Material family | Change |
| --- | --- |
| Market Square `M_3L_Display` | Reuse the Street, Window and Sky swatches. Replace the fixed horizon gradient. |
| Library `M_Surface` | Two default-off static switches. Enable glazing on Glass, LightGlass, DarkGlass and BlueGlass, including Old Town Hall. Enable the bulb on `MI_MSI_Opal` only. |
| Germania `M_Color` | Default-off glazing switch on `MI_glass`, `MI_reflect` and R12 `MI_street_glass_8d37a227f38f`. |
| R12 `M_Palette_f89342a41022` | Keep UV1/UV2 base color and roughness. Run glass shading only within 0.0004 per channel of linear sRGB `#253d46` and roughness 0.115. |
| `M_MSI_Smoke`, Fred LanternGlass and LanternOpal | Update StreetLife, the original Fred materials and both ISM copies of the Fred materials. Preserve pane opacity 0.20. |
| Fred RoadwayLens | Update original and CityBlocks ISM versions for both arm lengths. |

The packed mask was checked against 100 glass faces at 715 Lee Avenue and
the [R12 recipe](../buildings/runtime/palette.py). Future opaque finishes
that reuse **both** its color and roughness will also light up. The R15 actor
inventory showed the Downtown and CityBlocks ISM palette copies serving
only vegetation, so those copies remain unchanged. The shared
`MI_Market_glass` is deliberately excluded because lectern panels use it.
Far silhouettes and flat façade atlases do not provide a distinct pane mask.
Night lighting will simplify at their handoff.

## Install or verify

Run from the repository root with Python 3.12, NumPy 2.5.5 and Pillow 13.0.0.
The offline steps generate and check the local PNG and manifest. Omit
`--sm5` to skip the Windows SDK FXC body test. Unreal still has to compile
the actual material permutations.

```powershell
python -B tools/regional/r16/light.py
python -B tools/regional/r16/light_test.py --sm5
```

Use fresh UE 5.9 PythonScript commandlets. Application calls the renderer
to compile changed materials. Verification only reads installed packages.

```powershell
$editor = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path Fredericksburg.uproject).Path
$script = (Resolve-Path tools/regional/r16/light_run.py).Path
$env:FRED_R16_LIGHT_MODE = 'apply'
& $editor $project -run=PythonScript "-script=$script" -AllowCommandletRendering -d3d11 -unattended -nop4 -nosound -nosaveconfig -NoAutoSave
if ($LASTEXITCODE) { throw 'Lighting apply failed' }
$env:FRED_R16_LIGHT_MODE = 'verify'
& $editor $project -run=PythonScript "-script=$script" -nullrhi -unattended -nop4 -nosound -nosaveconfig -NoAutoSave
if ($LASTEXITCODE) { throw 'Lighting verification failed' }
python -B tools/regional/r16/light_pins.py --refresh
```

Each first write checks the [originals](light_stock.py) and
[four Crown dependencies](light_pins.py). Subsequent runs check the installed
metadata and graph connections. A graph can receive a tuned shader body
without rebuilding its switches or changing assignments. Refresh accepts
matching apply and verification reports only while all 22 package digests
and the generator inputs still match. It writes only the four current
[successor digests](light_hashes.py). Leave the original release ledgers
unchanged. A verification-only run does not need to refresh anything.

Keep the generators, checker, installed packages and four successor digests.
Generated inputs and temporary reports under `Saved/R16/lighting` are
reproducible and can be retired after review.

## Integrated review

Match MS01–MS06 at noon and night on both maps. Check the Old Town Hall
arches, the passage into the square and the lamp glass obliquely at dusk.
On Regional compare Lee, LeeWalk, IPorch, TerraceWalk, WilliamWalk and Skyline
under the R15 poses. Inspect tilted reflections and curtain stability in
motion, the warm to dark window mix, the nearest lamp pool alignment and
the transition to simplified distant façades. Hold dawn, overcast and clear
in F10, resume Auto and reset. Check the packaged D3D11 shader log and
repeat the same timed 1080p Epic TSR route separately from captures.
