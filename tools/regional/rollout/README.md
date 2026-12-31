# Regional integration sources

The scripts here built and checked the isolated [regional foundation](../../../ROADMAP.md#regional-foundation). The release used UE 5.9 on Windows, Blender 5.2.1 and Python 3.12.10. To edit the actual buildings and tree meshes, use the [building](../buildings/) and [tree](../trees/) exporters. Use the [city baseline](../baseline/README.md) for current work and [R8i](R8i.md) for the earlier performance measurements. Use [one local staging location](../../../practices/transfer.md#local-playtests) for routine tests.

## Regional coverage

The retired R6 package (`R6-5ea4b57b89739529`) and [R8i](R8i.md) covered 36 districts across 115.5 km² including scenery. These counts predate the [city expansion](../baseline/README.md). Use the local `Saved/regional-rollout/R6/` files `delivery.json`, `coverage/summary.json` and `coverage/edge.json` to trace the accepted inputs. The pre-rollout restore point is Git `3266d1d` with LFS.

| Layer | Coverage and limits |
|---|---|
| [Roads 06](../../phase4roads/regional.md) | 264.70 km of road alignments and 99.29 km of sidewalk edges. Reserve the 662 breaks in `R2-test/gaps.json`, including 366 up to 10 m. Watch the Willis pinch, Day obstruction and perimeter contacts. Most outer local roads and 1.269 km of highway approaches outside play are missing. Four links had midpoints outside their tiles, mainly I-95 in C300 and C306. Check whole lines at the boundary. |
| [Buildings](../../../Art/World/R3a/README.md) | 23,140 active records include 22,766 procedural, 265 kit, 12 custom shells and 97 retained or authored. The 240 new sites cover only 11 of 27 populated districts. Of these, 233 have estimated flat roofs. Use `R3a/inventory/handoff.json` for the revised inventory and mask, retaining the R3 originals. |
| [Ground](../../phase4roads/ground-cover.md) | 111,515,341 terrain samples have finishes, 21,292,145 inferred. The possible Bunker Hill path and paving at Charles and Chatham remain uncertain. For planting use `R4a/ground/handoff.json` and `surface.py`. Restrictions include 371,136 extra hard or bare cells. |
| [Canopy](../../phase4roads/natural-features.md) | R5a removed the remaining 20,213 placeholder crowns. Of 337,813 trees, 15,651 are in play, 11,089 in the next 200 m and 311,073 farther out. Of the last group, 249,315 lack local height samples. C305 had no eligible sites. Planting is sparse at the river. |

See `R5a/trees/handoff.json` and `projection.json` for the fitted crowns. Estimated overlap with 2021 mapped canopy rose from 31.9% to 40.2% regionally but fell from 36.2% to 33.7% in play. The estimate includes R5 placeholders, excludes protected trees and ignores transparency. Height error against 13,116 common input peaks fell from 4.03 to 2.15 m. Individual placements remain estimates.

R5a matched 1,024 routes and 15,533 surface probes with 535 existing contacts. R6 verified 1,711 references, 2,203 actor descriptors, MS01–MS06 and 30 packaged collision probes. Continuous walking needs separate testing.

## Check a checkout

Run these commands from the project root. The first command compiles Python in memory. It works without local inputs, a compiler or Unreal.

~~~powershell
python -B tools/regional/rollout/prepare.py check
~~~

The scripts resolve the repository and sibling steps from their location. Some receipts hash the actual code bytes. Git preserves them with [attributes](.gitattributes). In a **separate, clean scratch checkout** run the following command to restore the original layout under ignored `Saved/regional-rollout/`. It removes the final `.in` suffix, creates no runtime projects and refuses an existing or redirected destination.

~~~powershell
python -B tools/regional/rollout/prepare.py stage
~~~

Populate the scratch copy with the local inputs for the intended step. Copy only trusted data, including the original relative paths. Never overlay an accepted release or run the templates in place. The scripts write beside their inputs. Use fresh Python processes with assertions enabled, since several steps import different modules with the same name.

On a machine with the retained release data, run this read-only audit. It compares staged code, checks the [local prerequisites](inputs.txt) and follows SHA-256 records for the masks, inventory, building transfers, both sets of textures, tree placements, two working projects and R6 package. It needs no Unreal process. It reports missing files on a fresh checkout. Matching receipts alone cannot verify collision, appearance or runtime behavior.

~~~powershell
python -B tools/regional/rollout/prepare.py verify
~~~

## Continue from the accepted inputs

The original R3a and R5a staging projects (`world/region`, `R5a/region`) and R6 package were retired on 27 December 2026. The full historical `verify` above needs those outputs rebuilt. The [checker](prepare.py) lists the handoff manifests whose `pins` identify the bulk data. Keep the R2-test road transfers and R5-test leaf and projection inputs that these files reference. The scripts use original, pinned exports of the buildings and tree forms. Compare new exports first and review any changes to placements, paths or materials before updating the dependent steps.

For local generation, use a Python 3.12 environment with the versions used in the release. Earlier installations in `Saved/research/lidar/packages`, `Saved/phase2a/packages` and `Saved/ground-study/lib` can take precedence. The native helpers use x64 MSVC 14.44.35207 under `C:/BuildTools/VS2022` and Windows SDK 10.0.22621.0. The Unreal launch scripts expect the Epic Games Launcher UE 5.9 installation under Program Files. A different compiler path requires a new working copy of the compile command. Changing pinned files changes the corresponding release identifiers.

~~~powershell
python -m pip install numpy==2.5.5 scipy==1.18.1 shapely==2.2.0 pyproj==3.8.0 pillow==13.0.0 tifffile==2026.12.12
~~~

For a repeat export from the frozen classifications and fitted tree records, run these commands **only in the scratch copy**. Compare the generated hashes to the original receipts before adopting a change.

~~~powershell
$work = 'Saved/regional-rollout'
python -B "$work/R4a/ground/bake.py"
python -B "$work/R4a/ground/seams.py"
pwsh -NoProfile -File "$work/R5a/trees/compile.ps1"
python -B "$work/R5a/trees/export.py"
~~~

The ground export uses R3 grade and R3a mask metadata, R4 topology and grain, and R4a totals, finish, method and confidence arrays. The tree export additionally uses the R5 legacy records, original far transfers and audit, R5a assets, fitted candidates, reasons and clearance disks, and the earlier `Saved/phase4a1/transfer` tree meshes. The original outputs have 37 terrain pages plus grain, 114 joins and 337,813 placements. Match per-file hashes as well as counts.

## Where to make changes

| Step | Scripts and boundaries |
| --- | --- |
| R1 and R2 | `checkpoint.py` captures a clean production baseline. `install.py` applies the 33 approved Roads 06 packages. R2-test supplies mesh ownership, coverage and sidewalk gap inputs to later steps. |
| R3 and R3a | R3 builds grade, land cover, a spatial mask and the inventory. R3a preserves per-face near and distant ownership. `prepare.py` in R3a pairs retained neighbors with the selected kit sites. After an approved install and readback, refresh and bind the revised inventory. Keep the original R3 mask available. Never reseed an existing scene. |
| R4 and R4a | R4 establishes the terrain and exclusion grids. R4a infers the visible surface while retaining the stricter placement query. For a changed grid, run infer, reserve and bake with their repeat checks, then seams, checks and publish. Use `surface.blocked` and the current mask over the whole footprint. |
| R5 and R5a | R5 supplies the earlier survey, candidate arrays and retained-crown comparison. Its alternative trial is a pinned input to that handoff. R5a uses size, profile, seeds, fit5a, export, metrics, leaf, loss and bind in order. Compile trees and crowns before using the native routines. R5a starts from R4a and retires 15 generated groups. |
| R6 | Stage the approved R5a project into a new copy before cook. The cook changes only that copy's startup and packaging settings. Collect, reload and verify check the package and source. Coverage checks include full-line highway intersections. Recheck with the [transfer guide](../../../practices/transfer.md#check-a-packaged-regional-build). |

Historical installation and full replay require additional local state. Examples include the R1 snapshot, Roads 06 preview, old batch pickles, prior Unreal projects, independent camera and route records, staged cook, and test logs. Those files do not come with the scripts. Historical build IDs and exact counts intentionally stop a changed input from being silently accepted. Reconcile a new revision in isolation before advancing its pins.

See the [geographic ledger](../../phase4c/PIPELINE.md) and [source notes](../../../data/README.md). The 2021 [Chesapeake Bay land cover](https://doi.org/10.5066/P14BEBRC) is CC0. USGS 3DEP heights are public domain. Building fits, inferred ground finishes and tree placements are estimates. Original imagery, transfers, review packages and game binaries stay local.
