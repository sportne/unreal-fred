# Rebuild a Market Square street

From the project root, run **one command** to generate and check the full perimeter. Use desktop Python 3.12 with NumPy and Shapely 2.1+ (GEOS 3.10+). If needed, install once with `python -m pip install numpy "shapely>=2.1"`.

```powershell
python tools/phase3m/run.py --recipe tools/phase3m/corrections.json --refresh
```

[corrections.json](corrections.json) builds four corners and eight crossings into `Saved/phase3m4/site/`. With `continuous` enabled, each pair of opposing extents must meet at the same station. The curb, gutter and asphalt continue across all four middle joins. Tapers belong at the exterior approaches. Keep both inward legs in each corner's ramp and stripe lists. The [local height corrections](block_profiles.py) near George’s retaining wall and the Princess Anne steps apply only to this mode.

Save work and stop Play. Run the following in the Unreal Python console to create or update `/Game/MarketSquare/Streets/L_MarketSquare_3M4` from the 3M1 template. To rebuild 3M3 instead, substitute [block.json](block.json) in both commands.

```python
import runpy, unreal
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
runpy.run_path(root + "/tools/unreal/import_streets.py")["run"](recipe_path="tools/phase3m/corrections.json")
```

**Finish the 3M4 update in Main.** Save changes and run [import_main.py](../unreal/import_main.py) via **Execute Python Script**. Both maps reference the same street meshes, but each stores collision on its own actors. [The collision check](../unreal/ground_collision.py) enables the visible `M_Ground` and disables the hidden `SM_Ground` on older maps. It can save the map during migration. Running the street importer with its default recipe targets the single corner in 3M2.

Check both alley mouths from the road and in profile. Trace across each curb, along both edges and through the center to the square. Compare hit elevations with the visible surface. Check the church wall from inside the lane for exposed turf and steep triangles. A continuous surface in plan can still hide a vertical lip or a second collision surface.

## Market Square frontages

The optional [frontages](frontages.py) settings are specific to this block. The owner's 13 December 2026 review and George Street photograph (capture date unknown, reference only) guide the finishes. Run `python tools/phase3m/concrete.py` with NumPy and Pillow to regenerate the original jointed sidewalk and formed ramp maps.

- `george_start` stops Caroline brick at the 900 storefront pier (u = 8.94 m). The estimated 1.50 × 1.75 m panels use one shared UV projection across the walking surface, shop thresholds and gate approach. The gate pad ends at v = 109.511 m under the fence. The importer paints the churchyard fence base independently of its garden paving.
- On Caroline, `alley_flare` sets both estimated curb transition lengths. The 7.10 m opening follows the 2B alley edges. Asphalt continues across the apron and along the original 41 m alley to the square. The replacement sidewalk takes over Caroline alley collision.
- On George, the owner's second driveway photo (same review, reference only) shows concrete across the entrance. Asphalt covers the side passage and service recess to the back edge of the walk. The estimated 3 m driveway uses `alley_flare` downhill and a longer 5.5 m transition uphill to accommodate the street grade. The [retaining wall and grade adjustment](upstand.py) follow the bank beside the church. Their dimensions are inferred. The replacement ground now carries its own collision in place of the original `SM_Ground`.
- The old height in each probe is the input height before street reconstruction. The 36 Caroline alley probes span the cut, both joins and the approach to the pavers. Four retained alley triangles at the uphill edge beside 922–924 exceed 20% slope (peak 23.17%). The apron itself is included in the regular patch grade checks.

## Recreate the single corner

```powershell
python tools/phase3m/run.py --refresh
```

This reads [william_caroline.json](william_caroline.json) and stages the geometry before publishing to `Saved/phase3m2/site/`. Check `report.json` for the actual footprint and grade checks. `site.json` supplies the meshes, `probes.json` the collision test locations, and `manifest.json` the SHA-256 digests. Identical builds leave files alone. A changed build archives the previous verified folder beside it as `site.prev-…`. An incomplete or edited folder stops publication. Use `--out Saved/experiments/try1` for a separate offline trial.

**Import into UE 5.9.** Save work, stop Play and run [import_streets.py](../unreal/import_streets.py) via **Execute Python Script**. This requires the existing 3M1 level, shared materials and meshes. First import creates `/Game/MarketSquare/Streets/L_MarketSquare_3M2`. Repeat the same script after regenerating to update it. Check both curb cuts, storefront entrances, the temporary joins, MS01 and the collision probes in Unreal.

## Make another corner

Copy [george_caroline.json](george_caroline.json) for a standalone trial. Run this example without creating a level.

```powershell
python tools/phase3m/run.py --recipe tools/phase3m/george_caroline.json --refresh
```

- **Location.** Pick `u_street` (William or George) and `v_street` (Caroline or Princess Anne). Positive u goes toward Princess Anne and positive v toward George. Both extents are metre offsets from the intersection and snap to inherited rows. Include the sidewalks and room to tie back into the existing surface. Opposite signs select opposite legs.
- **Shape.** Edit `profile` to override [perimeter.json](perimeter.json) defaults. Use metres for curb height, cap and gutter widths, corner radius, crossing offset and width, ramp depth, flare length, stripe sizes and transition `tie_length`. Slopes are fractions. `widen` sets the block-side bulge along the u street, with `amount` in metres and `full` and `end` controlling its taper. Zero amount disables it.
- **Treatment.** Choose `ramp_legs` and `stripe_legs` separately. Use `finish.block` and `finish.far` for the two walks and `tile_m` for material repeat distances. Override the block side per street with `finish.block_u` or `finish.block_v`. The George example keeps the model’s gray `SiteSidewalk` along George and `SiteBrick` along Caroline so both edges match. Check the actual brick return against photos before promoting it. Trial values are estimates.

**Retain earlier corners.** Each transfer replaces the full road and walk. Use a single object with `schema` set to 1 and a `junctions` array containing the shape, treatment and location fields of every corner to keep. Put `schema`, `ue`, `base`, `study` and `continuous` only at the top level. Leave a gap between isolated patches. For a new Unreal map, copy the William recipe’s `ue` object, choose an unused release number and change its `site` folder to match. Run the generator with that recipe, then use the Unreal Python console.

```python
import runpy, unreal
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
runpy.run_path(root + "/tools/unreal/import_streets.py")["run"](recipe_path="tools/phase3m/my_corner.json")
```

## Scope and checks

The optional project-relative `base` and `study` select compatible versions of [the 2B mesh](../../Art/MarketSquare-2B.json) and [the street layout](perimeter.json). The generator reconstructs the 3L.1 sidewalk in memory using the phase3f and phase3l source modules. It needs no saved level export. This grid and its stair/landing boundaries are specific to Market Square. Other blocks require new base geometry and control data. See [source dates and rights](../../data/README.md). The generator uses original geometry and no photo pixels.

The generator rejects broken seams, projected area changes, patch triangle altitudes under 1 mm, collapsed half-precision UVs and non-curb patch grades above 20%. The grade check excludes retained strips at the walls and steps. The [George bank](upstand.py) continues the neighboring ground material behind the walk from the retaining wall at u=59.96 m to u=72.59 m (3M3 starts at u=49.25 m). Its 0.875 m width leaves about 2.47 m to the curb cap. This treatment is a design estimate. Check the gate, stair landings and slopes in Play. For matching transfer hashes, use the same inputs and packages. Tested on Python 3.12.10, NumPy 2.5.5 and Shapely 2.2.0.

Run `python tools/phase3m/test_run.py` to exercise separate and combined corners, repeat builds, invalid inputs and safe publication in temporary folders.
