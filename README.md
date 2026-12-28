# Fredericksburg, Virginia

A first-person reconstruction of Fredericksburg at 1:1 scale, built for Windows with Unreal Engine 5.9 and Blender 5.2. The long-term goal is a populated city. The current pilot is an exterior walk around **Market Square, circa 2026**.

The [1.22-hectare block](data/market-square.geojson) lies between William, Caroline, George and Princess Anne streets. From William and Caroline, follow Caroline to the alley, walk uphill toward Old Town Hall and return along William. Buildings beyond this block are simplified.

## Open the project

1. Install Git LFS and run `git lfs install`. After cloning, run `git lfs pull` at the repository root to fetch Blender scenes and Unreal packages.
2. Open [Fredericksburg.uproject](Fredericksburg.uproject) with Unreal Engine 5.9. The editor and game start in **`/Game/MarketSquare/L_MarketSquare_Main`**. The [developer menu](Plugins/FredDevMenu/README.md) uses a native project plugin. Building it on a fresh checkout needs the Unreal Windows C++ toolchain.
3. Press **Play** and use **WASD** and the mouse. The sky runs an eight-minute day and a separate three-minute cloud cover cycle. To fly in the editor, hold the right mouse button and use **WASD** and **Q/E**.

Press **F10** during local play to travel, switch between walking and flight, hold the sky at a preset, or inspect timing and visibility. **Esc** closes the panel. These controls are available in new development builds. The existing R8i executable is unchanged.

For the latest [Market Square surroundings](tools/phase4b/README.md), open `/Game/World/MarketStreets/Context/L_MarketContext` and press **Play**. This separate level combines the street fixtures with the revised building greyboxes. Main remains the default.

## World expansion

The [regional roadmap](REGIONAL_BACKLOG.md#production-and-city-systems) tracks residential production. The [R12C playtest](tools/regional/buildings/production/Arc/README.md) includes upgrades at 133 of the first 200 addresses plus 324 Wolfe. After staging it, run `python -B tools/regional/playtest.py play` and use **F10** in `L_RegionalStream`. The [recovery plan](tools/regional/buildings/production/Core/recovery.md) covers the 67 remaining addresses. The [Lee Avenue planting and lamp trial](tools/regional/streetscene/street.md) uses a separate visual comparison. The installed levels and R8i reference remain intact.

The [regional rollout](REGIONAL_BACKLOG.md) uses [R8i](tools/regional/rollout/R8i.md) as its local working build. Run `Saved/regional-rollout/R8i/Launch.cmd` for native 1080p TSR. See [R10](tools/regional/rollout/R10.md) for scope and source recovery. The package and geographic inputs stay local. The [integration tools](tools/regional/rollout/README.md), [240 building sources](Art/World/R3a/README.md) and [two mature trees](Art/World/R5a/README.md) are in Git.

Open **Content → World → Regional → L_RegionalStream** after pulling Git LFS. This [streamed level](tools/phase4b/streaming/README.md) is the earlier version in Git. The R8i package uses the same map name and includes the later regional changes. Press **Play** to start at Market Square. The editor may show only the always-loaded parts until you load a region. The game streams nearby buildings and shows simplified silhouettes farther away. Market Square remains the startup level.

Use the [Blender scene lookup](Art/World/Regional/Exteriors/README.md) to find an exterior by stable ID. The [Sophia Street correction](Art/World/Regional/decision.json) and 37 individually editable exteriors on the [Germania–Progress](Art/World/GermaniaPilot/README.md) and [Germania–Elm](Art/World/ElmPilot/README.md) blocks take precedence over the original procedural buildings in the streamed level. The optional historical import and batch update tools use additional local inputs.

The [building maturity guide](BLOCK_WORKFLOW.md#building-maturity) outlines how individual greyboxes progress to detailed exteriors. For new houses, see [when to use shared panels or a custom shell](BLOCK_WORKFLOW.md#choose-the-residential-assembly).

The [parametric building studies](REGIONAL_BACKLOG.md#next-procedural-work) include the [48-building catalog](tools/regional/buildings/catalog/README.md), [ten example descriptions](tools/regional/buildings/transfer/README.md) and [four-house Unreal comparison](tools/regional/buildings/wolfe/README.md). Git contains the generators, editable descriptions, tests and results. The Wolfe Street houses were tested in a temporary build. Neither the editor level nor the local R8i reference includes those replacements.

Open **Content → World → C3 → L_Fredericksburg** in Unreal and press **Play** to explore the [full greybox](PHASE_4C.md) between Route 1, Route 3 and the far bank of the Rappahannock.

Start at Market Square. Go east on William Street for Chatham Bridge or west toward the Route 1 overpass. Scenery continues beyond the playable area. The outer buildings are rough volumes and the green forms show canopy cover. River depth and bridge supports are estimates. Expect unfinished grades and invisible limits at the perimeter.

The full map combines the existing block, the two smaller areas below and [37 editable regional scenes](tools/phase4handoff/c3.md). Edit the scene that owns the object. Keep the registry alongside each scene and export only the changed groups. Follow the [Unreal update and recovery guide](tools/phase4handoff/ue_c3.md) to preview the changes and verify the map.

### Walk across Chatham Bridge

Open **Content → World → C2 → L_Downtown** and press **Play**. Follow William Street east from Caroline to cross the bridge. The walk ends at the far abutment. This 1 km square includes the pilot below and has temporary limits at its outer edges. Trees represent canopy cover and most buildings are still simple masses.

The surrounding ring has its own [Blender scene](Art/World/WilliamRing/WilliamRing.blend) and [export guide](tools/phase4handoff/c2.md). The central area still uses WilliamPilot.

### Explore the William Street pilot

Open **Content → World → WilliamPilot → L_WilliamPilot** in Unreal and press **Play**. Head east on William Street from Caroline toward the river. The 500 × 500 m sample keeps the finished Market Square block and adds rough surroundings. Temporary invisible boundaries stop movement at the edges, partway across Chatham Bridge. Open **Content → MarketSquare → L_MarketSquare_Main** to return to the original level.

Edit the new surroundings in [WilliamPilot.blend](Art/World/WilliamPilot/WilliamPilot.blend) and follow the [Blender export instructions](tools/phase4handoff/README.md) and [Unreal reimport and recovery guide](tools/phase4handoff/ue_pilot.md). Keep the neighboring registry files. The source scene contains only the new geometry. Unreal assembles it with the existing block. Follow the [block workflow](BLOCK_WORKFLOW.md) for later additions.

To inspect the row opposite Market Square, search the Blender Outliner for `VGIN:2317350`. Its 14 editable pieces describe ten estimated frontages. Select `VGIN:2317350/C0011` for the taller roof behind the frontage. Follow the [shared-edge editing instructions](tools/phase4handoff/README.md#reviewed-divisions-in-an-existing-scene) when changing adjoining roofs. Unreal keeps these pieces in a common mesh batch.

## Edit and rebuild the existing Market Square pilot

For the next block, follow the [block workflow](BLOCK_WORKFLOW.md). It covers source checks, fast greyboxing, individual building passes and the final Unreal review.

The checked-in level runs without a build step. Keep the Blender scenes, shared [architecture library](Art/Library/README.md) and texture maps together under `Art/`. The square, Old Town Hall and the individual [block exteriors](Art/MarketSquare/3L) are separate assemblies. Keep manual edits separate from generated outputs.

- Follow the [street recipe](tools/phase3m/README.md) to update the existing street meshes. The importer uses the 3M1 template and builds the 3M4 static level. These meshes are shared with the main level.
- After a street import, stop Play, save your work and run [import_main.py](tools/unreal/import_main.py) via **Execute Python Script**. On an existing Main it can migrate and save ground collision, then checks the shared meshes and sky sequences. Other actor changes in 3M4 need explicit integration into Main.
- When creating Main from 3M4, the importer binds new day and weather sequences to that level’s lights. If rebuilding the sky assets from scratch, run `python tools/phase3n/clouds.py` first with NumPy and Pillow.
- [Building generators](tools/phase3l/build.py) and [site details](tools/phase3l/site_detail.py) write local transfers under `Saved/`. Recreate the underlying site with `python tools/phase3f/square.py` and `python tools/phase3k/block.py` before running them.

## Coordinates and sources

William and Caroline anchor the [local grid](tools/blender/README.md#local-meters). The greybox stores east, north and NAVD 88 elevation in meters. Convert to Unreal centimeters with `(100x, −100y, 100(z−10))`. See [source notes and reuse terms](data/README.md).
