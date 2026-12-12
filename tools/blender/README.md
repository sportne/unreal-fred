# Market Square foundation scene

Run from the repository root in PowerShell with Blender 5.2. The default command rebuilds both [MarketSquare.blend](../../Art/MarketSquare.blend) and [MarketSquare.json](../../Art/MarketSquare.json). Save any hand edits separately before regenerating. No add-ons or network access are needed.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender/generate.py
```

## Local meters

The first [boundary](../../data/market-square.geojson) vertex anchors William and Caroline at WGS 84 longitude −77.45962408°, latitude 38.30369769°. One Blender unit is one meter. The local axes point east (+X), true north at the origin (+Y) and up (+Z). Ground is temporarily flat at Z = 0, with no surveyed elevation datum.

The generator evaluates the east and north radii of curvature of the WGS 84 ellipsoid at the anchor. It holds those scales constant over this block. For longitude and latitude in decimal degrees, the forward and inverse formulas are

```text
x = (longitude + 77.45962408) * 87469.00659678514
y = (latitude  - 38.30369769) * 111002.2313198129
longitude = x / 87469.00659678514 - 77.45962408
latitude  = y / 111002.2313198129 + 38.30369769
```

Reassess the linear approximation before expanding across the city. The script checks the inverse on every source vertex. The William centerline measures 100.601 m over its two segments and Caroline measures 121.134 m. Measure along the centerline of the 30 cm ribbon to avoid including the mitered corners.

## Transfer contract

The eight meshes comprise four provisional 3 m building masses, the six-edge boundary ribbon, the scale cube and two labeled compass arrows. VGIN supplied the [CC0 outlines](../../data/README.md) on 12 December 2026. The foundation scene omits roof variation and surveyed grades. Blender supplies no ground plane.

Each JSON object contains a stable mesh name, world-space vertices in meters, outward-facing zero-based triangle indices and a linear RGB color. The cube base is centered at (2.5, −1.5, 0). Its translation is already included. For this flat scene, convert meters to Unreal centimeters once with `(100x, −100y, 100z)`. The [playable greybox](../../README.md#coordinates-and-sources) uses a separate elevation offset. Use the mesh names as reimport keys.
