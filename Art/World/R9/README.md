# R9 building density study

[R9.blend](R9.blend) is a separate Blender 5.2 assembly with 20 editable stage 2 estimates. [sites.json](sites.json) records original local corners, fitted dimensions, street, grade at the entrance, estimated front clearance, roof basis, batch and the previous hold reason by stable ID. The source plan uses east, north and elevation in meters. In each building frame the street is on the negative Y side and the door is at X = door_u. The four possible shopfronts stand in for workshop proxies. Neither occupancy nor visual identity has been verified. Earlier holds remain in force.

The [R3a inventory](../R3a/README.md) left 2,544 candidates on hold in the playable area and first 200 m. Of these, 912 had nonrectangular outlines, 673 lacked modeled façades, 431 had yard access only and 153 had neighbor or party wall conflicts. The original 240 installations used seven mesh shapes with 233 flat roofs. The R9 sample exercises all seven shapes plus eleven additions, each shared by at least three sites. The additions include transomed display lights, two-over-two sash, hip and shed roofs, posts, shutters, awnings, a cornice and adapted residential vents, canopies and porch roofs. The 20 sites include four rear wings, nine porches, six gables and three hip roofs. Recessed inserts occupy real wall cuts. The original sample has 1,400 placements and 57,098 triangles before instancing.

## Edit and check

Open the saved scene after pulling Git LFS. Select the collection by VGIN ID. Keep each building root, batch and placement_id. Preserve positive upright transforms, materials and the normalized panel UVs. Move wall cuts with their openings. Adjust finishes at object level and use d_ materials only on wall_unit and gable. A shared mesh edit affects all uses. Keep the seven stock meshes intact. The solid property identifies geometry requested for collision. The choices property records the seed estimates, not a live survey. Check grades again after moving a door.

Run from the repository root. The first command creates a transfer from the saved scene. The second reopens it and checks the output byte for byte. Neither command saves the scene.

~~~powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$tool = 'tools/regional/buildings/r9/export.py'
& $blender -b --factory-startup --python-exit-code 1 --python $tool -- export --samples-only
& $blender -b --factory-startup --python-exit-code 1 --python $tool -- verify --samples-only
~~~

The output is Saved/regional-rollout/R9/kit/samples.json plus its audit. For the disposable workload, omit --samples-only. This requires the matching local R9/sites/sites.json under Saved/regional-rollout and combines the saved placements with 218 temporary assemblies in kit/transfer.json. Source edits are preserved across exports. The seed command refuses to replace the scene. Fitted roofs, flat fallbacks and assumed pitches are distinguished in roof_basis. The benchmark retains existing far silhouettes. Differences in parapets, roofs and fitted volumes need review before any production adoption.

## Credits

The [R3a source receipts](../R3a/evidence.json) identify regional02, roads and inventory inputs. VGIN 2026 Q4 footprints and Q3 road centerlines are CC0. USGS 3DEP Northern Virginia terrain and height returns from 27 December 2022 are public domain. The project retrieved regional geography on 13 December 2026. The [residential library](../../../tools/phase4b/residential/README.md), [ElmPilot maps](../ElmPilot/) and new geometry use the project's own artwork. The fitted outlines, access, openings, finishes and volumes are estimates. No reference photographs are included.
