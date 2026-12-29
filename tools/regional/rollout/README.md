# Regional integration sources

The scripts here built and checked the isolated [R1–R6 rollout](../../../REGIONAL_BACKLOG.md). The release used UE 5.9 on Windows, Blender 5.2.1 and Python 3.12.10. To edit the actual buildings and tree meshes, use the [building](../buildings/) and [tree](../trees/) exporters. Use the [city baseline](../baseline/README.md) for current work and [R8i](R10.md) for the earlier performance measurements. Use [one local staging location](../../../practices/transfer.md#local-playtests) for routine tests.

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
