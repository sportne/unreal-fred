# R16 street and masonry finishes

The two game maps share these material packages. Existing meshes keep their UV0
coordinates, joint layouts and material slots. The [offline generator](surface.py)
adds worn aggregate, broom marks, pits and scuffed edges to the original maps.
A local height estimate from the tangent normals locates mortar, stone shoulders
and slate laps. Relief and wear follow those features across the tile boundary.
The added wear is an artistic estimate for dry surfaces, not a field survey.

## Inputs and credits

The only image inputs are project-authored PNGs in `Art`. The
[recipe and material list](surface_plan.py) gives each source, repeat size in
millimetres, seed, original package and replacement pair. The revised PNGs and
Unreal textures are original project artwork. No third-party pixels enter the
build. [Project source notes](../../../data/README.md) record the reference
restrictions and dates.

- [Street mix](../../phase3m/surfaces.py) and [concrete](../../phase3m/concrete.py)
  retain the estimated 4 m road repeat, staggered 1.50 × 1.75 m sidewalk slabs
  and separate seamless ramps. The owner's George Street reference received
  13 December 2026 has no known capture date.
- [Square paving](../../phase3h/pavers.py), [steps and running bond](../../phase3h/masonry.py)
  and the [cooler 3I finish](../../phase3i/paving.py) draw on the museum's
  undated image, Dawn Bowen's 2007 view, Lakelyn R. Wiley's 2018 views and
  Billy Wilson's October 2022 photographs (CC BY-NC 2.0). Those references
  remain private comparisons. The street brick and cooler plaza brick keep
  different colors and share one normal.
- [Caroline common brick](../../phase3b/brick_maps.py), [Old Town Hall brick
  and slate](../../phase3d/stone.py) and [cut stone](../../phase3l/surfaces.py)
  retain their existing palette, bonds and scale. The museum and 922–924
  Caroline Street references have the [existing use restrictions](../../../data/README.md).
  The owner's R33 image guided the original roof color only.

## Installation

Run from the project root with Python 3.12, NumPy 2.5.5 and Pillow 13.0.0.
The 27 generated 1024 × 1024 maps and their SHA-256 manifest are local under
`Saved/R16/surface`. Commit the scripts and installed packages. Recreate the
PNGs before a later verification or import.

```powershell
python -B tools/regional/r16/surface.py
python -B tools/regional/r16/surface_test.py
```

With the editor closed, run [surface_run.py](surface_run.py) in separate UE 5.9
commandlets for application and verification. Apply needs `-AllowCommandletRendering`
and an active graphics backend to compile materials. It checks for compile
errors before saving each changed graph. Verification can use `-nullrhi` and
also works by itself with regenerated maps and the installed packages.

```powershell
$editor = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path Fredericksburg.uproject).Path
$script = (Resolve-Path tools/regional/r16/surface_run.py).Path
foreach ($mode in 'apply', 'verify') {
    $env:FRED_R16_SURFACE_MODE = $mode
    $render = @('-nullrhi')
    if ($mode -eq 'apply') { $render = @('-AllowCommandletRendering', '-d3d11') }
    & $editor $project -run=PythonScript "-script=$script" @render -unattended -nop4 -nosplash -nosound -nosaveconfig -NoAutoSave
    if ($LASTEXITCODE) { throw "Surface $mode failed" }
}
```

Only these 17 existing assets under `/Game` change. Each new texture path is
`/Game/World/Regional/StreetFinish/T_R16_<key>_C` or `_N`. The `Seat` color
uses the `Paver` normal. Color is sRGB with linear roughness in alpha. The
normal maps use DirectX tangents. The shader still takes two texture samples.
Six instances of `MarketSquare/Exteriors_3L1/M_3L_Finish` keep their original
tint, roughness multiplier and metallic value. Eleven material graphs change
only the texture references on the existing sample nodes.

| Package directory | Material or instance | Texture key |
| --- | --- | --- |
| MarketSquare/Streets | MI_3M_Asphalt | Asphalt |
| MarketSquare/Streets/3M4 | MI_3M_SiteSlab, MI_3M_Concrete | Slab, Formed |
| MarketSquare/Exteriors_3L1 | MI_3L_Stone, MI_3L_Limestone, MI_3L_pale | Limestone |
| MarketSquare/Exteriors_3L1 | M_3L_PaintedBrick | BrickField |
| Fredericksburg/Library/Masonry/CarolineBrick | M_BrickField | BrickField |
| MarketSquare/Detail | M_MS_Brick | Paver |
| MarketSquare/StreetLife | M_MS_Brick, M_MS_Panel, M_MS_Cobble, M_MS_Stone, M_MS_Walk | Seat, Panel, Cobble, Step, Walk |
| Fredericksburg/Buildings/OldTownHall | M_OTH_SlateField, M_OTH_Brick, M_OTH_Flemish | Slate, HallBrick, Flemish |

The earlier source tags identify the original recipes. The additional
`R16Surface` tag identifies the active tile on each target and the PNG digest
on each imported texture. Earlier package hashes and historical graph
checks describe their respective commits. Reapply this pass after any
legacy reimport that restores the original references. Regenerate
[finish stock hashes](pack.py) after changing materials used by that build.
Other levels using these packages also see the changes. Flat context shaders,
alternate siding and roof families, glass, curbs, paint and the R12 palette
stay outside this pass.

## Checks and limitations

[The offline checks](surface_test.py) compare encoded color means, roughness,
wrapped seams, normal length and 8 × 8 texel averages. On asphalt, relative
luminance variation after that averaging rises from 3.7% to 7.7%, and the
root mean square magnitude of the normal's tangent XY component rises from
0.012 to 0.038. Average asphalt roughness remains matte at 0.81.
A 16 mm Gaussian separates broad color patches from the aggregate. After
averaging over 125 mm squares, the revision reduces relative luminance
variation from 5.7% to 3.6% compared with the first R16 pass. The normal map
and roughness channel remain unchanged. These are
source texture measurements before GPU compression and lighting.

The UE verification reads texture references, compression, addressing, tags,
channel connections and instance values back from the packages. Check the
packaged game at noon and dusk. Use MS01, MS02 and MS06 for aggregate, color
and repeating marks, MS03 for herringbone and cobbles, MS04 and MS05 for the
steps and walls. Check the alley from BrickClose, the curb and sidewalk on
LeeClose, the road from PaintControl and the slate from MSCrossing. At grazing
angles the effects are limited by mip filtering and the original flat geometry.
Watch for an obvious 4 m road repeat, bright spots in shadow or loss of the
light mortar against clay.

## Next surfaces

The December 30 inventory counted material references on the installed
visual meshes. A reference could be one trim piece or an entire wall.
These counts help choose test locations. They do not measure screen area.

1. **Painted walls.** At least one of the [three common tints](../blocks/expansion/fronts.py) appeared on 182 of 198 building
   parts in 90 of the 98 CityBlocks groups. `ChCream`, `SoBlock` and
   `NpBuff` have constant roughness 0.87 with no relief. Try restrained
   mineral grain and a little variation across the finish. Check UV scale
   on a long wall and on a small return. Preserve the three tints and
   limit the trial to the selected instances. Other materials share the
   parent.
2. **Wood siding.** Of 134 R12 houses, 102 use the existing Germania
   siding normal through six material instances. Keep the board grooves.
   Try roughness variation in the color texture's alpha channel and
   compare highlights across the boards at dusk.
3. **Porches and steps.** All 134 houses use the [shared palette](../buildings/runtime/palette.py). Nine, including 715 Lee,
   use it exclusively. Only add wear to faces with a known role. Keep the
   glass keys in UV1 and UV2 intact and leave the vegetation copies alone.

Compare matched sidewalk and oblique views in clear and overcast light.
A texture that looks convincing close up may make an entire block
look dirty or repetitive. Test a second block before broad adoption.
