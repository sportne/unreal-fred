# One city in the main project

Open `Fredericksburg.uproject` and choose **Content → World → Regional → L_RegionalStream**. Press **Play** to stream the neighborhood around the player. Use **F10** to travel, fly, land or change the sky. **Market Square** remains the startup map and has its own level.

## One local game, two maps

Run these commands from the project root. An existing game only needs the last command.

```powershell
python -B tools/regional/playtest.py plan --city
python -B tools/regional/playtest.py cook --city
python -B tools/regional/playtest.py play --city
```

Plain `play` starts Market Square. The city uses DX11 at 1920 × 1080 with 100% TSR input and two 1024 shadow cascades. For the **GTX 1650 SUPER** use the following launcher option with the same game.

```powershell
python -B tools/regional/playtest.py play --city --gtx
```

The [GTX settings](../r15/profile.md) use TSR to reconstruct 1080p from 1536 × 864 and group woodland beyond 1 km. Remove `--gtx` to return to native input and the original canopy. Both maps and profiles share `Saved/LocalPlaytest`. The cook checks the previous game before reusing its directory. See [playtest care](../../../practices/transfer.md#local-playtests).

## What lives in the level

| Source | Installed work | How to edit it |
|---|---|---|
| [R8i](../rollout/R8i.md) | Roads, sidewalks, terrain, ground finishes, trees and regional buildings | Work from the [regional sources](../rollout/README.md). The [R8i measurements](../rollout/R8i.md#gtx-comparison) describe the earlier standalone game. |
| [R12C Arc](../buildings/production/Arc/README.md) | 134 homes on 17 existing streamed actors | Keep the stable building IDs, individual house descriptions and the untouched portions of each shared mesh together. The [67 open addresses](../buildings/production/Core/recovery.md) retain their earlier exteriors. |
| [Three downtown blocks](../blocks/README.md) | Both sides of Caroline north of William and the river side opposite the square | Edit the block descriptions and sources. The three existing downtown actors keep their identities. Their exterior meshes, street furniture and planting use dedicated assets under `Content/World/Regional/Downtown`. |
| [Block expansion](../blocks/expansion/README.md) | Four more downtown blocks and 271 surrounding areas with their street furniture and planting | Edit the district recipes. The combined geometry under `Content/World/Regional/CityBlocks` uses 98 existing building actors and 170 new spatial actors for street work. |
| [Horizon trees](../trees/distant.py) | A six-triangle distant level for four intermediate tree shapes | Keep the card atlas, existing near levels and instance transforms. Run `python -B tools/regional/trees/distant.py adopted` after an update. |
| [River crossings](../r16/bridges/README.md) | Chatham, Falmouth, rail viaduct and Blue and Gray Parkway | Keep the visible structures and player collision separate. Walk from the road onto each deck and back. |
| [R15 buildings](../r15/README.md) | Two distance levels on 197 of 198 building parts | The importer generates these for new visual parts only. Check the camera at street level and where it crosses the distance threshold. |
| [R16 streets and lighting](../r16/README.md) | Square furniture, road markings, campus paths, Lee gardens, surface finishes and light | Keep new ground geometry under `Content/World/Regional/StreetFinish`. The [native module](../../../Plugins/FredLighting/README.md) reuses the existing lighting fixtures. |

The three blocks cover 57 addresses on 22 footprints. Twelve exterior groups changed and one gallery received a UV correction. Seven additional neighbors share the affected actors. The address count here is separate from the residential tally. The [Lee proposal](../streetscene/street.md) was reconciled against the four existing lamps and the wider paving in the installed block.

The downtown actors stay loaded as in the earlier city. Component draw distances limit visible detail. Hidden geometry supplies collision for building shells, solid fixtures, tree trunks and the Amelia fence. Streets and sidewalks retain the regional walking surface. Five driveway aprons add sloped contact surfaces at the curb. Fine trim, striping and low plants are visual. The shop entrances are closed exteriors.

## Street and building update · 30 December 2026

The building distance models leave all close geometry, the 98 building actors and collision intact. The 84 StreetFinish actors share the existing stream grid. Adding local centerlines created four new actors without changing the cell assignment of any of the previous 6,697. The bridge build (`38a1a3851fe77d73`) and the [woodland update](../r15/gtx/HORIZON.md#packaged-city-check) (`b0def536cbc03cbc`) each have 5,593 spatial actors and 1,108 persistent actors across 4,645 generated cells. The package check covers 1,044 required meshes, the rail underpass terrain and the materials. Of 126 StreetFinish assets, 123 still appear on the active list. The [bridge revision](../r16/bridges/README.md) supersedes the three original [Cambridge Street](../r16/bridge.md) meshes and preserves them as inputs. The original C3 packages are unchanged. All 6,447 original actor assignments, 170 CityBlocks assignments and four grid settings still match. The street fixtures in both maps ride on the existing junction actor.

The [R16 intersection update](../r16/traffic/README.md) in Windows build `3237428bf7a0787f` adds 66 streamed actors in 23 cells. The package check found 5,659 spatial and 1,108 persistent actors in 4,645 generated cells. It checked 1,243 required meshes. The 212 traffic assets include five regional copies of shared terrain meshes and the runtime displays. The curb work also updates 70 meshes used only by the regional city. The original Market Square packages stay intact. Animated indications appear during play on the two maps. The four hand-fitted junctions receive their new street furniture and paint in the regional map.

The [31 December STOP corrections](../r16/traffic/pictometry.md) in Windows build `f7b507836e9b18f7` changed 12 sign meshes and 12 post collision meshes. The next build, `76bee2ca0c909ae0`, [separates street names from traffic plates](../r16/traffic/signs.md#shared-posts) and [corrects Amaret and Rocky Lane](../r16/traffic/network.md#amaret-and-rocky-lane). It updates 60 sign meshes, two post collision meshes and four regional surfaces in place. The final paint adjustment in `9477d6266f2c12c0` closes the 21 m gap in the double yellow on US 1. It changes only the StreetFinish X95Y95 mesh. All three builds retained the actor, cell and mesh counts above.

The [native comparison](../r15/gtx/README.md) measures the earlier city revisions. The [GTX experiments](../r15/gtx/RENDERER.md) cover the latest city and the lower input resolution. Use the [R16 review routes](../r16/README.md) for paint, access and lighting. The William Street arrival is close to the signal mast. The player capsule is clear by roughly 8 mm in the landing test. Keep an eye on it if moving the mast or changing the player.

## Check this integration

Run `python -B tools/regional/baseline/increment.py final check` to compare loaded Git LFS files against [the installation inventory](content.json). It needs no original test projects or captures. It identifies a specific snapshot, so later edits will change the result.

The first combined city is in Git and Git LFS at `d2919d66`. The [one-time transfer](region.ps1) used temporary projects that have been retired along with the standalone R8i game, launcher, source ZIP and promotion backups. Start new work in the main project. See [house staging](../buildings/production/README.md#recheck-locally) for the small set of inputs used to regenerate residential groups.

The [block source notes](../blocks/README.md#what-to-look-for) cover the street, planting and façade estimates, including the March 2026 oblique views. The [geographic notes](../../../data/README.md) document source dates and permitted uses. The game contains modeled geometry and materials. No aerial photographs were added.

## How the block previews fit together

The [Hanover](../blocks/hanover/README.md) and [Charles](../blocks/charles/README.md) descriptions supply D–G. The [outward study](../blocks/expansion/README.md) supplies another 271 areas, including the furniture and planting pass. Each outward preview started from the same city. Stacking those previews directly would bring back old geometry every time two areas shared a mesh.

[Source collection](blocks_source.py) rebuilds D–G from their recipes and checks the 56 outward comparison groups against the reviewed geometry and placements. It combines the cuts on each original mesh once and carries over neighbors outside the cuts. The two views of HV use a common site plan. [Packing](blocks_pack.py) places street work by physical location in 250 m squares so that Chatham and Carter can stream independently. Repeated objects share meshes. The 8,001 exterior entries include wings, porches and other attachments. They do not measure unique addresses or change the count of individually accepted homes.

[Collision](blocks_collision.py) preserves the earlier solid shells for ordinary buildings. It removes 454 retired outlines and uses the revised geometry at 40 open structures and passages. Simple barriers cover trunks, furniture and posts. Low plants and paint are decorative. A new porch or entrance can still differ from the old walking boundary. The [packaged walks](blocks_walk.py) sample open routes and obstructions, including the length of the JQ shelter.

Two original CityBlocks surfaces on [Hanover Street](../r16/hanover.md) carry an additional `R16_Hanover` tag. Use `hanover_run.py` in verify mode to check them. The historic block importer rejects those adjusted meshes because their original triangle counts describe a longer sidewalk.

The [installer](blocks_build.py) transfers from the **previous** city once. Opening, playing and cooking the saved level do not need the intermediate files. With the editor closed the transfer order was `probe`, `blocks_source.py`, `blocks_pack.py`, `blocks_collision.py`, `blocks_pack.py --collision`, then `assets`, `install`, `verify`, `sample` and `audit` in the installer. [Unreal](ue_blocks.py) reopens the saved level and checks the actor assignments together. Reading source geometry in batches limits peak memory. Run [package.py](package.py) after cooking to check the maps, streamed cells and required assets.

## Expanded city · 29 December 2026

The [GTX 1650 SUPER benchmark](../blocks/expansion/gtx/README.md) measured **49.13 FPS** across the same 39 runs that previously averaged 63.11. The 60 FPS target at native 1080p TSR remains open. Walks averaged 56.10 FPS and the 4.8 km flight averaged 44.99. No graphics or quality settings were retuned.

Windows build `d18bc270c7d241f0` replaces `cc88894657ef1032` in the local playtest. The two-map game grew from 1,724 to 2,553 MiB. The saved change touches 440 MiB in Content. The 734 new assets include 705 meshes and 29 materials for instancing. Of 10,561 content files, the only changed originals were the 98 external actor packages. All 487 Market Square files, 172 R12 files and 111 original downtown assets matched their previous hashes.

All 6,447 previous actor assignments and four grid settings matched the earlier cook. The 170 street actors are grouped by 250 m squares and stream in 38 existing 600 m Buildings cells. The game includes 4,645 generated cells, 5,509 spatial actors and 1,108 persistent actors. The package audit checked both maps, every generated cell, 946 required meshes and all 29 new materials.

The combined work includes 19,403 low plantings, 1,295 street trees and 1,926 freestanding lamps, in addition to the earlier city. These are estimates of plausible street scenes. They include the four downtown blocks that preceded the [outward inventory](../blocks/expansion/README.md#furniture-and-foliage).

Eleven packaged round trips passed at 1.5 m/s. The player crossed 17.15 m under the JQ shelter, where the previous build stopped at 2.01 m. At two posts the player could pass alongside and stopped on direct contact. The William and Caroline crossing, H West edge, 16 m visitor parking aisle and 18.65 m climb through the apartment lot were clear. Two paths to 2316723 reached the closed façade. At that house the inherited solid sits about 21 cm forward of the recessed door leaves, with a further 7.5 cm at one sill. This sample does not establish accessibility at every site.

Of 16,299,871 full-detail triangles in the replacement building parts, 5,174,953 each cover less than 100 cm². Together those small triangles account for 31.75% of faces and 0.22% of their total surface area. This counts modeled surfaces including backs and concealed faces. It suggests testing a simpler distant representation while preserving the street view. The counts alone do not identify the performance bottleneck.

The two packaged cities were captured from 68 matched positions, including MS01–06. A blind artist preferred the integrated view in 18 of 20 sampled pairs. Both unchanged square controls were ties. This was a visual comparison without reference photographs. The railway overpass at Caroline still looks like a plain slab, and the Carter Street gable and lawn are sparse. The short approach at CQPorch remains unpaved. The view out of Market Square at MS04 changes because the buildings across the street are now visible in their revised form.

## First combined city · 28 December 2026

The combined content has 9,657 files. All 487 Market Square files matched the original. Windows build `cc88894657ef1032` included both maps, all 4,645 generated cells and 253 checked residential and downtown meshes. All 5,339 spatial and 1,108 persistent actors kept their R8i assignments. The menu passed its keyboard test, started in Market Square by default and supported travel, flight, landing and sky changes in the city.

In the installed map, 117 downtown routes, 85 solid obstructions and seven retained roofs passed. In the packaged game the player completed 12 downtown round trips and 16 sampled residential trips at 1.5 m/s across 14 homes on six streets. The earlier [146 trips at two speeds](../buildings/production/Arc/README.md) were on the residential build. Two early downtown checks predicted a stop at the step. The player could climb it, then stopped one capsule radius from the door. Using the door plane for the approach and return corrected the test.

The review matched 67 camera positions. A blind reviewer preferred the combined city in 17 of 18 pairs, with a tie in the Market Square alley. Sixteen pairs isolated the region, homes or downtown changes. The last two showed views from the square. Check the porch obscuring the upper windows at 1204 Washington Avenue, ground contact near 324 Wolfe and the Sophia lot, and the angular riverbank in future work. These are visual observations. The 67 deferred addresses and the Lee Avenue planting study remain separate.

### Local rendering cost

Compared with residential build `a06a04aed8f8647b`, the combined city took **7.9% longer per frame** on the local Intel Iris Xe. Each packaged run sampled 400 frames at 1080p with DX11 and 100% TSR. The camera revisited the same four locations after a trip out of downtown.

| Median frame time | Residential | Combined |
|---|---:|---:|
| Skyline | 101.27 ms | 109.59 ms |
| Caroline | 79.79 ms | 86.98 ms |
| Garden gate | 76.56 ms | 83.22 ms |
| Market alley | 80.92 ms | 84.29 ms |
| All sampled frames | 80.94 ms | 87.31 ms |

The 95th percentile rose from 106.98 to 113.31 ms. Median reported local GPU memory use rose from 1,370 to 1,525 MB. These two short runs measure the difference on this machine. The [first GTX measurement](../blocks/hanover/gtx/README.md) covers that same city before expansion.
