# Low planting for the Lee Avenue preview

These three summer garden forms are proposals from 28 December 2026. Variety,
flowering, pruning and size are estimates. They do not establish what grew
at an address. Use the placement evidence separately when judging a frontage.

| Logical mesh under `/Game/LeePlants/` | Local X × Y × Z in cm | Triangles | Construction |
| --- | --- | ---: | --- |
| `SM_Lee_Hedge` | 120 × 60 × 75 | 1,080 | Two staggered rows of clipped leafy shoots |
| `SM_Lee_Shrub` | 85 × 85 × 70 | 1,204 | Fanning canes with seven pale flower heads |
| `SM_Lee_Clump` | 42 × 42 × 34 | 756 | 54 bending strap leaves with shaded roots |

[The recipes](lowplants.py) produce geometry in Unreal centimeters. The
pivot is the center of the bottom of the bounding box. Fit local X along a
hedge run, rotate the root plane to the soil and allow a little overlap
between hedge sections. Use each full scaled box for clearance checks.
The visual preview uses seed 16. Alternate seeds change the growth within
the same envelope. Check root contact and read the silhouette from both
walking directions before using a new seed.

## Source and reuse

All shapes and colors are original project work. Folded sprays reuse the
project's [3I procedural atlas](../../../Art/MarketSquare/3I/T_MSG_Sprays.png)
and two-sided `M_MSG_Leaf`. See the [atlas generator](../../phase3i/garden.py)
and [material recipe](../../unreal/import_3i.py). Stems, blossoms and blades
use the existing [M7 palette](../buildings/runtime/ue_palette.py). UV1 and
UV2 carry linear RGB and roughness. The trial needs no external media or
new asset license. No photographs or geographic data enter these meshes.

## Preview and checks

Run `python -B tools/regional/streetscene/test_lowplants.py` for the offline
checks. The [Unreal bridge](lowplants_ue.py) is for the uncooked R12C preview.
Names in the table select recipes in memory. There are no corresponding
asset files to install. The preview hashes the generated triangles, colors,
UVs and referenced project packages. Each placed actor owns a dynamic mesh.
The bridge checks triangle counts, material slots, visibility, disabled
collision and samples positions, normals and UVs at both ends of every
material group. Actors disappear on exit.

Inspect thin leaf edges and pale flower visibility in the matched game
views. The 54 low plants total 46,600 triangles across four frontages. The trial provides no seasonal variation, wind, collision or distance
models. Triangle counts alone do not measure mask overdraw or the cost of
many separate actors.
