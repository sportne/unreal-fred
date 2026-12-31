# Wolfe Street rendering cost

28 December 2026 · [Four-house integration](../wolfe/README.md) · [Production guide](../production/README.md)

**Keep Light houses separate and share the paint material.** Reviewers saw no meaningful difference with shared paint. Pairing complicated address picking without a useful street gain. The trial distance model lost slate variation and did not improve measured frame times.

On a GTX 1650 SUPER with D3D11 and Epic 1080p native TSR, shared paint cut dense street draw calls from 1,500 to 612 and raised median run FPS from 83.8 to 90.7. Wolfe itself stayed near 81. Overhead the trial reached 56.1 FPS, versus 53.5 with no test houses. Occlusion and shadows change with the houses, so this comparison cannot isolate their cost. The fast approach also missed 60 on R8i. The four profiles passed 48 packaged exterior round trips in total at 1.5 and 4.5 m/s.

## Method

Four address descriptions from [the transfer exercise](../transfer/README.md) feed the [Wolfe meshes](../wolfe/README.md). These fits preserve the five paths, six entrances and individual building IDs. Each profile restores only two scratch actor packages before installation. The four original owners leave batch 0196. The other 172 near owners retain 59,437 triangles, and the five earlier replacements keep their component fingerprint. Batch 0127 hosts a flat test surface about 3.9 km away. Neither the Market Square startup map nor the R8i reference is edited.

The field placed 144 houses on six parallel streets with a separate mesh asset per house or pair to prevent automatic instancing. Use the real street for thresholds and walking.

| Version | Unreal components per four | Material sections | Triangles | Change |
|---|---:|---:|---:|---|
| Light | 4 | 42 | 5,576 | Milestone 6 exterior, ordinary material slots |
| Shared paint | 4 | 12 | 5,576 | Store linear red and green in UV1 and blue and roughness in UV2. Preserve UV0, textured siding, brick and slate. |
| Paired | 2 | 10 | 5,576 | Combine 319 with 317 and 320 with 324 at export. A hit identifies the pair. |
| Distance | 4 | 12 near, 9 far | 5,576 near, 2,576 far | Keep shared paint up close. At projected screen size 0.15, use simplified trim, openings and roof details. Keep LOD0 collision. |

The distance test checks Unreal's switch using the actual authored model. A [transfer note](../../../../practices/transfer.md#baking-a-modular-house-into-one-mesh) covers the engine's automatic reduction setting. The simpler model retains the doors and paths but substitutes solid colors for slate and some brick. Existing long-range regional proxies remain unchanged.

### Source and limits

Visual observations come from January and March 2026 City EagleView obliques, [four dated descriptions](../transfer/fits) and the earlier Wolfe comparison. The images were for reference only. VGIN Q4 2026 footprints and Q3 roads are CC0. USGS 3DEP dated 27 December 2022 is public domain. No imagery entered an asset. No new reference research or building descriptions were needed. Rendered fixtures, derived buffers and temporary captures are disposable. The generators and decision remain in source control.

## Test inputs

**Historical Wolfe trial.** For current builds use the [production staging guide](../production/README.md#recheck-locally). The sequence below used the retired R8i project and game under `Saved/regional-rollout/R8i/`. [stage_trial.py](stage_trial.py) reads `region/` to seed the scratch world and checks both `region/` and `package/Windows/` during the audit.

Run the existing [Wolfe preparation](../wolfe/README.md) through geometry and the retained-neighbor export. Use desktop Python for `distance.py`, `routes.py` and `stage_trial.py seed`. The latter makes one scratch world from the checked R8i inputs. Each profile uses the same project and local playtest location.

1. Set `WOLFE6_PROFILE` to `light`, `palette`, `pairs`, `lod` or `empty`. Run `ue_trial.py` in two fresh commandlets using `WOLFE6_MODE=install`, then `verify`. Run the Wolfe probe in mode `probe` for the four house profiles.
2. Cook in the local playtest location. Use `stage_trial.py snapshot <profile>` and the Wolfe packaged walk in both speed modes. Before a different profile, use `stage_trial.py restore <profile>` for the current one.
3. Run [bench.ps1](../wolfe/bench.ps1) with the matching manifest and camera plan from `Saved/regional-rollout/M7`. Use the original R8i package with `reference.json`, the field-only control with `empty.json`, and the closing Light control with `repeat.json`. Use `approach.json` for untimed stills and `settle.json` for the additional residency check.
4. With the captures in local `<label>_gtx` directories, run `results.py light palette pairs lod reference empty repeat` and `resident.py light palette pairs lod empty`. Audit the reference with `stage_trial.py audit`. The scripts compare poses, build metadata and frame intervals. Estimates of differences between runs do not establish statistical significance.
