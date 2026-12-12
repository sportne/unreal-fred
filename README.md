# Fredericksburg, Virginia

A first-person reconstruction of Fredericksburg at 1:1 scale, built for Windows with Unreal Engine 5.9 and Blender 5.2. The long-term goal is a populated city. The current pilot is an exterior walk around **Market Square, circa 2026**.

The [1.22-hectare block](data/market-square.geojson) lies between William, Caroline, George and Princess Anne streets. From William and Caroline, follow Caroline to the alley, walk uphill toward the old Town Hall and return along William. The block is playable in greybox form. A separate level includes the first detailed exterior at 922–924 Caroline Street.

## Open the project

1. Install Git LFS and run `git lfs install`. After cloning, run `git lfs pull` at the repository root to fetch Blender scenes and Unreal packages.
2. Open [Fredericksburg.uproject](Fredericksburg.uproject) with Unreal Engine 5.9. Press **Play** and use **WASD** and the mouse.
3. To see the detailed storefront, open the Caroline level from the Content Browser.

| Level | Unreal package |
| --- | --- |
| Market Square greybox · startup | `/Game/MarketSquare/Greybox/L_MarketSquare_2B` |
| 922–924 Caroline Street | `/Game/MarketSquare/Caroline922/L_Caroline922_Review` |

## Edit and rebuild

Keep the [Blender assembly](Art/Caroline922.blend) and [shared library](Art/Library/README.md) in their relative locations. The assembly links to the library's meshes and materials. The [asset index](data/library.json) maps shared names to Unreal folders.

The supplied maps are ready to open. To regenerate them, save manual changes separately and stop Play. In the Unreal Editor, use **Execute Python Script** to run [import_2b.py](tools/unreal/import_2b.py) for the [greybox](Art/MarketSquare-2B.json), then [import_3a.py](tools/unreal/import_3a.py) for the [building](Art/Caroline922.json). The building importer uses the greybox as its template and requires the published shared assets.

## Coordinates and sources

William and Caroline anchor the [local grid](tools/blender/README.md#local-meters). The greybox stores east, north and NAVD 88 elevation in meters. Convert to Unreal centimeters with `(100x, −100y, 100(z−10))`. The [source notes](data/README.md) identify the geographic inputs and the approved design used for Caroline Street.
