# Installed city and local playtest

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
| [Horizon trees](../trees/distant.py) | A six-triangle distant level for four intermediate tree shapes and [optional woodland groups](../horizon/README.md#packaged-city-check) | Keep the card atlas, near levels and instance transforms. Run `python -B tools/regional/trees/distant.py adopted` after an update. |
| [River crossings](../r16/bridges/README.md) | Chatham, Falmouth, rail viaduct and Blue and Gray Parkway | Keep the visible structures and player collision separate. Walk from the road onto each deck and back. |
| [R15 buildings](../r15/README.md) | Two distance levels on 197 of 198 building parts | The importer generates these for new visual parts only. Check the camera at street level and where it crosses the distance threshold. |
| [R16 streets and lighting](../r16/README.md) | Square furniture, road markings, campus paths, Lee gardens, surface finishes and light | Keep new ground geometry under `Content/World/Regional/StreetFinish`. The [native module](../../../Plugins/FredLighting/README.md) reuses the existing lighting fixtures. |
| [R16 traffic](../r16/traffic/README.md) | Street controls, paint and curb transitions in the regional city, plus timed signals on both maps | Read back the installed geometry before editing. [Sign mounts](../r16/traffic/signs.md#shared-posts) and the [Amaret, Race and Rocky Lane connections](../r16/traffic/network.md#amaret-and-rocky-lane) supersede the first survey. |
| [R17 landmarks](../r17/README.md) | Fredericksburg station, UMW Centennial Campanile, Chatham Manor and garden, City Hall, courthouse and Fredericksburg United Methodist Church | Keep the [original mesh sources](../r17/landmarks/README.md) and Chatham’s editable Blender scene. The level uses trimmed copies on existing actors. Rebuild the [tower court](../r17/campanile/README.md#edit-and-install) against the installed terrain. |
| [R18 river, canal and rail](../r18/README.md) | Banks and launches, two islands, canal pools and path, extended railway and water materials | The corridor meshes use the original regional actors. Keep shared bed edges together, preserve the walking grade under the tracks and exclude soil finishes from collision. |
| [R19 surfaces](../r19/README.md#installed-selection) | Regional terrain lighting and detail, C320 banks and towpath shoulders, shared Caroline brick, painted walls, street finishes, residential glass and step edges | Keep the installed shoulder mask separate from campus trials. The terrain retains its pre-existing coordinates. The original siding is still installed. |
| [R20 lighting and weather](../r20/README.md) | Weather haze, earlier lamp activation, wider light pools, wet streets, rain and thunderstorms | F10 controls the regional sky and rain. The city opens dry. Keep the 16 assets in `World/Regional/Lighting` with the native lighting module. |

The three blocks cover 57 addresses on 22 footprints. Twelve exterior groups changed and one gallery received a UV correction. Seven additional neighbors share the affected actors. The address count here is separate from the residential tally. The [Lee proposal](../streetscene/street.md) was reconciled against the four existing lamps and the wider paving in the installed block.

The downtown actors stay loaded as in the earlier city. Component draw distances limit visible detail. Hidden geometry supplies collision for building shells, solid fixtures, tree trunks and the Amelia fence. Streets and sidewalks retain the regional walking surface. Five driveway aprons add sloped contact surfaces at the curb. Fine trim, striping and low plants are visual. The shop entrances are closed exteriors.

## Reviewed package

The 1 January 2027 Windows game `cb6ce7a58eaa72e4` includes [R20 weather and lighting](../r20/README.md), the repaired porch at 703 Lee and the [R19 regional rollout](../r19/README.md#regional-rollout). The package check verified 1,308 required meshes across two maps, including the rain mesh. The regional map still has 5,659 spatial and 1,108 persistent actors across 4,645 generated cells.

- **Streets.** The 84 StreetFinish actors use the existing grid. Of 126 StreetFinish assets, 122 remain active after R18 replaced the river material. The [bridge revision](../r16/bridges/README.md) superseded three [Cambridge Street meshes](../r16/bridge.md) and kept them as inputs. The original C3 packages remain intact.
- **Traffic.** The 66 traffic actors stream in 23 cells. The 212 source assets include five regional copies of shared terrain and the signal displays. R18 replaces four terrain copies in the packaged city. Seventy curb meshes changed only in the region. The 487 protected Market Square assets retained their hashes across the traffic pass. Animated indications run on both maps. The new paint and furniture at four hand-fitted junctions appear in the regional city.
- **Landmarks.** The [five updated actors](../r17/landmarks/release.json) use 12 new meshes, including two distant replacements and three hidden collision meshes. The two original civic meshes and two distant predecessors stay in the checkout as build inputs. All four were absent from the packaged game. The [station and tower routes](../r17/walks.json) and [new approaches](../r17/approaches.json) cover entrances, sidewalks and garden paths. The 487 Market Square assets match the pre-landmark inventory.
- **Corridors.** The [R18 release](../r18/release.json) adds 51 meshes, two materials and three textures. R19 updates 18 corridor meshes in place. The [installed inventory](content.json) records current hashes, and the R18 release retains original hashes and exclusions. All 40 superseded packages are absent from the game. The 11 [new routes](../r18/approaches.json) passed in a single out-and-back run. Market Square’s 487 source files match R17.
- **Review.** Use the [R16 routes](../r16/README.md#what-the-game-checks-covered) for access and lighting. The [GTX comparisons](../r15/gtx/README.md) and [renderer tests](../r15/profile.md) describe earlier builds. Keep the build, route, input resolution and presentation settings together when comparing results.

## Check this integration

Run `python -B tools/regional/baseline/increment.py final check` to compare loaded Git LFS files against [the installation inventory](content.json). This check reads the saved sources without old test projects or captures. It identifies a specific snapshot, so later edits will change the result. After cooking, run `python -B tools/regional/baseline/package.py` to check both maps, streamed cells and required assets against the local package and matching cook log.

The first combined city is in Git and Git LFS at `d2919d66`. The [one-time transfer](region.ps1) used temporary projects that have been retired along with the standalone R8i game, launcher, source ZIP and promotion backups. Start new work in the main project. See [house staging](../buildings/production/README.md#recheck-locally) for the small set of inputs used to regenerate residential groups.

The [block source notes](../blocks/README.md#what-to-look-for) cover the street, planting and façade estimates, including the March 2026 oblique views. The [geographic notes](../../../data/README.md) document source dates and permitted uses. The game contains modeled geometry and materials. No aerial photographs were added.

## How the block previews fit together

The [Hanover](../blocks/hanover/README.md) and [Charles](../blocks/charles/README.md) descriptions supply D–G. The [outward study](../blocks/expansion/README.md) supplies another 271 areas, including the furniture and planting pass. Each outward preview started from the same city. Stacking those previews directly would bring back old geometry every time two areas shared a mesh.

[Source collection](blocks_source.py) rebuilds D–G from their recipes and checks the 56 outward comparison groups against the reviewed geometry and placements. It combines the cuts on each original mesh once and carries over neighbors outside the cuts. The two views of HV use a common site plan. [Packing](blocks_pack.py) places street work by physical location in 250 m squares so that Chatham and Carter can stream independently. Repeated objects share meshes. The 8,001 exterior entries include wings, porches and other attachments. They do not measure unique addresses or change the count of individually accepted homes.

[Collision](blocks_collision.py) preserves the earlier solid shells for ordinary buildings. It removes 454 retired outlines and uses the revised geometry at 40 open structures and passages. Simple barriers cover trunks, furniture and posts. Low plants and paint are decorative. A new porch or entrance can still differ from the old walking boundary. The [packaged walks](blocks_walk.py) sample open routes and obstructions, including the length of the JQ shelter.

Two original CityBlocks surfaces on [Hanover Street](../r16/hanover.md) carry an additional `R16_Hanover` tag. Use `hanover_run.py` in verify mode to check them. The historic block importer rejects those adjusted meshes because their original triangle counts describe a longer sidewalk.

The [installer](blocks_build.py) transfers from the **previous** city once. Opening, playing and cooking the saved level do not need the intermediate files. With the editor closed the transfer order was `probe`, `blocks_source.py`, `blocks_pack.py`, `blocks_collision.py`, `blocks_pack.py --collision`, then `assets`, `install`, `verify`, `sample` and `audit` in the installer. [Unreal](ue_blocks.py) reopens the saved level and checks the actor assignments together. Reading source geometry in batches limits peak memory. The [cook audit](package.py) is separate from that installer.

## Block integration checks

The 29 December addition combined the four downtown blocks and 271 outward areas. It added 19,403 low plantings, 1,295 street trees and 1,926 freestanding lamps. These are modeled placements. The [earlier GTX comparison](../blocks/expansion/gtx/README.md) measured the expansion before R15. The [first GTX measurement](../blocks/hanover/gtx/README.md) predates that expansion.

Use these cases to check a changed batch.

- Check the JQ shelter and the 16 m visitor parking aisle with the player. At posts, test both clear passage alongside and a stop on direct contact.
- Walk to the actual door plane. A step can be climbable. At 2316723, the inherited collision sits about 21 cm forward of the closed leaves, with a further 7.5 cm at one sill. Check the ground at 324 Wolfe and the Sophia lot. The CQPorch approach crosses lawn.
- Look for a porch hiding the upper windows at 1204 Washington Avenue, the steep bank at BMBridge and the transition from the station to the Caroline underpass. MS04 sees changed buildings across the street even when the square itself matches. Keep the [site notes](../blocks/expansion/README.md#find-a-block) with their evidence dates.

The original integration passed 117 downtown route checks and 85 obstruction checks. The expansion added 11 packaged round trips. These samples establish particular routes only. Review changed streets in both directions after cooking.
