# R18D · Water material

The twelve river sheets share one world projection, including both arms of the upper river and the channels around the islands. The two canal pools use a finer projection. The materials remain opaque, lit and two-sided. Both keep the [R16](../../r16/river.md) solar backface fill, roughness, ripple map and broad colour variation. The graph changes neither the waterline nor collision.

## What the maps represent

- **Current.** Red and green encode local east and south drift. The river guides follow the published water batches. The canal follows its fitted centreline. Two overlapping phases move the ripples along those guides and fade each sample before resetting. A smaller wind ripple crosses them. Estimated speeds are 0.42 m/s on the river and 0.058 m/s on the canal. Canal slopes use 31% of the river strength for the main ripples and 43% for the wind ripple.
- **Depth.** Blue compares water and bed heights at each texel across C1, C2, C315, C320 and C321. It saturates at 2.5 m. On the seven outer tiles, the width of nearby wet ground estimates the transition to deeper colour. The canal compares its pool with the original terrain and saturates at 1.4 m. The filter softens narrow shelves, especially on the 3 m river grid. These are visual estimates. No bathymetric survey or hydraulic model was used.
- **Reflected banks.** Alpha records open water. A reflected ray projects onto an estimated canopy plane 10.5 m above the river or 5.1 m above the canal. The shifted mask mixes a muted bank colour with the horizon, using the sky collection's solar and cloud controls. The material cannot mirror individual objects, bridges or lights. It needs no scene capture.
- **Foam.** A separate 1024 × 1024 mask covers 160 × 128 m around the eight [Falmouth rock groups](../river/README.md#source-and-design-notes). The bake samples water height at each rock vertex, interpolates the intersection across the faces and draws broken contact lines with short downstream wisps. Wave slopes vary the brightness. No foam is assigned to the canal, sediment bars or normal bank.

All patterns are generated locally. The [river](../river/README.md) and [canal](../canal/README.md) describe the model inputs and their limits. Both use the project's USGS NHD data from 2004–21, presumed public domain, and public-domain 3DEP flown 27 December 2022, retrieved 13 December 2026. The models incorporate visual checks against imagery for general reference. The materials include no photographic pixels. Directions, colour, speed, canopy heights and wakes are artistic estimates.

## Rebuild and compare

Keep the original Phase 4C Blender publish caches used by [river.py](../../r16/river.py), the R18 pre-change terrain readback, C319 grade and the current river and canal geometry outputs. Use Python 3.12, the R9 NumPy and Shapely packages, and Pillow 13. Run from the project root.

```powershell
python -B tools/regional/r18/water/fields.py
python -B tools/regional/r18/water/check.py --sm5
```

The first command writes three images in `Saved/R18Water`. The canal reads only the first pool slot, `CanalWater`, excluding dry finishes. The second command checks direction, depth, tile continuity, foam extent and phase resets. The optional `--sm5` also uses Windows SDK FXC to compile the four shader bodies and test each comparison mode in isolation. The final river and canal bodies use seven and six samples respectively. The three added BC7 maps occupy about 8 MiB with mips, resident. Check performance in the packaged game.

In the R18 rendering commandlet call `ue_water.publish(True)`, then `ue_water.publish(False)` in a fresh process to check the saved graphs against the sources. The return value lists the five owned packages under `/Game/World/Regional/Corridors`. Rebuild the fields if geometry changes. The game needs only the installed assets.

For a temporary Development comparison cook, pass `review=True` to both calls. UE 5.9 reads `r.GeneralPurposeTweak` into `View.GeneralPurposeTweak` in SceneRendering.cpp. Shipping and Test fix this field to 1. Use the same view, clock and weather for every comparison.

| Value | View on the revised geometry |
| --- | --- |
| −180 | R16 water |
| −181 | Flow alone |
| −182 | Depth tint alone |
| −183 | Reflected banks and sky alone |
| −184 | Combined without foam |
| 1 | Combined |

Reset the variable to 1 and republish with the default `review=False` before the final cook. This removes the comparison branches and their texture reads. Check motion at the [R16 bank and bridge views](../../r16/river.md#review), Falmouth ledges, canal towpath and bends. Include views from above, beneath the sheet and near sunset. Shader body tests alone cannot establish image stability or cost.

## Changes after the first in-game comparison

The initial BankClose and UpperIsland views showed a pale shelf that blended into the adjacent land and a blue-green main channel. The revision retains flow and reflected banks, shifts the body toward green-grey, halves the shallow transition from 46% to 23% of the depth range and darkens the immediate water edge. PondCross prompted a slight increase in fine wind ripples on the canal.

At RockRise the first mask spread a diffuse highlight behind the rocks. The current mask follows 1,052 contact segments around the 24 rounded stones. Peak foam opacity is 57%. The shorter wakes keep the foam near the exposed ledges. Of the texels above 10/255 intensity, half lie within 19 cm of the projected contact lines and none exceeds 2.58 m. Rebuild this mask after changing the Falmouth stones or water level.
