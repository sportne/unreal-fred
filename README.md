# Fredericksburg, Virginia

Explore Fredericksburg at 1:1 scale on foot or in flight. The project uses Unreal Engine 5.9 and Blender 5.2 on Windows. The small startup map focuses on [Market Square](data/market-square.geojson), circa 2026. The streamed city runs from US 1 and Route 3 to the far bank of the Rappahannock, with visible scenery beyond.

[**Roadmap**](ROADMAP.md) · [City assets and packaging](tools/regional/baseline/README.md) · [Block workflow](BLOCK_WORKFLOW.md) · [Practical guides](practices/README.md) · [Sources](data/README.md)

## Play the city

1. Install Git LFS and run `git lfs install`. After cloning, run `git lfs pull` from the project root. Build the native [developer menu](Plugins/FredDevMenu/README.md) and [lighting and traffic](Plugins/FredLighting/README.md) plugins with the Unreal Windows C++ toolchain if prompted.
2. Open [Fredericksburg.uproject](Fredericksburg.uproject). Choose **Content → World → Regional → L_RegionalStream** for the full city. The editor can show only the always-loaded actors until you load a region. Press **Play** to stream the area around you.
3. Walk with **WASD** and the mouse. **F10** opens travel, flight, sky, visibility and timing controls in local development play. **Esc** closes the panel. In the editor viewport, hold the right mouse button and use **WASD** and **Q/E** to fly.

To visit the original block, open **Content → MarketSquare → L_MarketSquare_Main**. This is the default on startup. From William and Caroline, follow Caroline to the alley, walk uphill to Old Town Hall and return along William. The sky runs an eight-minute day and a separate three-minute cloud cycle.

### Packaged Windows playtest

If the [local game is built](tools/regional/baseline/README.md#one-local-game-two-maps), run one of these commands from the project root. All three use the same installation.

```powershell
python -B tools/regional/playtest.py play --city
python -B tools/regional/playtest.py play --city --gtx
python -B tools/regional/playtest.py play
```

The first starts the full city at native input resolution. The second uses the [GTX profile](tools/regional/r15/profile.md) with 80% input, 1080p TSR output and grouped woodland beyond 1 km. The third starts Market Square.

## Find the right source

| Task | Start here |
| --- | --- |
| Understand what's installed or check a cook | [City baseline](tools/regional/baseline/README.md) and [playtest care](practices/transfer.md#local-playtests) |
| Find a building, an area or its evidence | [Blender scene lookup](Art/World/Regional/Exteriors/README.md), [downtown blocks](tools/regional/blocks/README.md), [area index](tools/regional/blocks/expansion/README.md#find-a-block) |
| Edit façades or make a new block | [Building maturity](BLOCK_WORKFLOW.md#building-maturity), [parametric toolkit](tools/regional/buildings/README.md) and [shared Blender library](Art/Library/README.md) |
| Change roads, planting, surfaces or lights | [Regional street and environment guides](tools/regional/r16/README.md), [tree placement](tools/phase4roads/natural-features.md) and [ground cover](tools/phase4roads/ground-cover.md) |
| Edit an intersection or check a signal | [Street controls](tools/regional/r16/traffic/README.md) |
| Trace an earlier map or repair an export | [World boundaries and map sources](tools/phase4c/PIPELINE.md#world-boundaries) and [Unreal recovery](tools/phase4handoff/ue_c3.md) |

## Edit and rebuild the existing Market Square pilot

The square, Old Town Hall and [block exteriors](Art/MarketSquare/3L) are separate assemblies. Keep Blender files and their linked textures together under `Art/`. The saved maps can be played without regenerating geometry. For the original build, follow the [Market Square workflow](BLOCK_WORKFLOW.md#reproduce-market-square-legacy-phase-3). For neighboring buildings check [which scene or recipe owns the change](tools/regional/baseline/README.md#what-lives-in-the-level).

## Coordinates and sources

William and Caroline anchor the [local grid](tools/blender/README.md#local-meters). The greybox stores east, north and NAVD 88 elevation in meters. Convert to Unreal centimeters with `(100x, −100y, 100(z−10))`. See [Market Square sources](data/README.md) and [regional sources and reuse terms](tools/phase4c/PIPELINE.md#inputs-sources-and-recovery).
