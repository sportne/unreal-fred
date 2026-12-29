# One city in the main project

Open `Fredericksburg.uproject` and choose **Content → World → Regional → L_RegionalStream**. Press **Play** to stream the neighborhood around the player. Use **F10** to travel, fly, land or change the sky. **Market Square** remains the startup map and has its own level.

## One local game, two maps

Run these commands from the project root. An existing game only needs the last command.

```powershell
python -B tools/regional/playtest.py plan --city
python -B tools/regional/playtest.py cook --city
python -B tools/regional/playtest.py play --city
```

Plain `play` starts Market Square. The city launch uses R8i’s 1080p DX11, 100% TSR, two shadow cascades and 1024 shadow resolution. Both maps use the same Windows Development build under `Saved/LocalPlaytest`. The cook checks the previous game before reusing its directory. See [playtest care](../../../practices/transfer.md#local-playtests).

## What lives in the level

| Source | Installed work | How to edit it |
|---|---|---|
| [R8i](../rollout/R8i.md) | Roads, sidewalks, terrain, ground finishes, trees and regional buildings | Work from the [regional sources](../rollout/README.md). The standalone R8i package is a historical measurement reference. |
| [R12C Arc](../buildings/production/Arc/README.md) | 134 homes on 17 existing streamed actors | Keep the stable building IDs, individual house descriptions and the untouched portions of each shared mesh together. The [67 open addresses](../buildings/production/Core/recovery.md) retain their earlier exteriors. |
| [Three downtown blocks](../blocks/README.md) | Both sides of Caroline north of William and the river side opposite the square | Edit the block descriptions and sources. The three existing downtown actors keep their identities. Their exterior meshes, street furniture and planting use dedicated assets under `Content/World/Regional/Downtown`. |

The three blocks cover 57 addresses on 22 footprints. Twelve exterior groups changed and one gallery received a UV correction. Seven additional neighbors share the affected actors. The address count here is separate from the residential tally. The [Lee Avenue lamps and planting](../streetscene/street.md) remain a separate study.

The downtown actors stay loaded as in the earlier city. Component draw distances limit visible detail. Hidden geometry supplies collision for building shells, solid fixtures, tree trunks and the Amelia fence. Streets and sidewalks retain the regional walking surface. Five driveway aprons add sloped contact surfaces at the curb. Fine trim, striping and low plants are visual. The shop entrances are closed exteriors.

## Check this integration

Run `python -B tools/regional/baseline/increment.py final check` to compare loaded Git LFS files against [the installation inventory](content.json). It needs no original test projects or captures. It identifies a specific snapshot, so later edits will change the result.

The installation was a one-time transfer. The [PowerShell runner](region.ps1) checks the earlier checkout against R8i, then applies the house and downtown changes in that order. It requires the original local inputs and an unmodified starting state. It is unnecessary for ordinary editing and play. The original [comparison](../blocks/README.md) used temporary actors, so the final checks also examine saved components, collision and a packaged game.

The [block source notes](../blocks/README.md#what-to-look-for) cover the street, planting and façade estimates, including the March 2026 oblique views. The [geographic notes](../../../data/README.md) document source dates and permitted uses. The game contains modeled geometry and materials. No aerial photographs were added.

## Integration results · 28 December 2026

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

The 95th percentile rose from 106.98 to 113.31 ms. Median reported local GPU memory use rose from 1,370 to 1,525 MB. These two short runs measure the difference on this machine. The 60 FPS GTX target still needs an R15 test.
