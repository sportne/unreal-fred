# 922–924 Caroline • masonry material

From the project root run `blender -b --factory-startup --python-exit-code 1 -P tools/phase3b/build.py` in Blender 5.2. This regenerates the maps, editable assembly and JSON from the original `Art/Caroline922.blend` and verifies the export against its JSON. Keep the adjacent maps and linked `../Library/Architecture.blend` in place. The build replaces local changes to the generated files.

## Scale and placement

The original model supplies an estimated 211 × 68 mm module, 203 × 60 mm faces, 8 mm joints and 105 mm alternate-row shift. The 12 × 36 repeat (2.532 × 2.448 m), red palette and approximately 3 mm of shaded relief are artistic choices. Both maps are generated from project colors and procedural noise by `tools/phase3b/brick_maps.py`. No outside image assets are embedded.

The old fields used individual quads 8 mm proud of the substrate. The new finish uses exterior faces only. Blender UVs are wall-local (X / 2.532, Z / 2.448) in metres across openings and face splits. The alley starts at Z = 0 on its Y = 0 substrate. The rear retains a bare skirt below Z = 1.386 and uses the previous Y = −0.008 exterior to clear perpendicular end faces. The rear adds 0.175 m to X to meet the alley corner. Its two infills keep their Y = −0.024 fronts and original surrounds. They add the rear-local origin (0.43 m upper, 3.78 m loading), plus five modules across and eight courses up to vary color without breaking the bond.

## Unreal

The four mapped mesh records add per-vertex `uv0` with V inverted and vertices split at seams. Use wrap addressing and tangent-space normals. For `BrickField`, sample `T_BrickField_C.png` as sRGB with linear roughness in alpha and `T_BrickField_N.png` as a linear DirectX normal. Blender inverts green in the shader. Unreal uses the stored green channel directly. Existing arches, sills, opening geometry and shared components remain in the assembly.
