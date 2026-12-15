# Phase 4C offline pipeline

Builds the whole-world greybox offline from pinned public sources. Nothing here writes Unreal assets. Run every command from the repository root with desktop Python.

These commands reproduce the geographic inputs to the planned [Blender handoff](../../PHASE_4C.md). After a scene is seeded, edit its Blender source. Rebuild comparisons into a separate folder and preserve the edited scene.

## Environment

Use CPython 3.12.10 (64-bit). The packages are not installed into the interpreter. `common.py` reuses the project's local folders instead:

- `Saved/research/lidar/packages`: numpy, shapely, pyproj, Pillow, pyshp, laspy, lazrs and requests
- `Saved/phase2a/packages`: scipy
- `Saved/research/review/overturelib`: pyarrow

[requirements.txt](requirements.txt) pins the verified versions. Run `python tools/phase4c/pipeline.py env --check` to compare them with the installed versions.

## Commands

```powershell
python tools/phase4c/pipeline.py list                     # stages, dependencies, inputs, outputs, acquisition
python tools/phase4c/pipeline.py verify                   # pinned inputs against inputs.lock.json
python tools/phase4c/pipeline.py build --out NAME --target world   # isolated build in Saved/phase4c/builds/NAME
python tools/phase4c/pipeline.py build --out NAME --stages greybox # one layer plus whatever it needs
python tools/phase4c/pipeline.py status --out NAME
python tools/phase4c/pipeline.py tiles +00_+00,-02_+03 --out NAME # rebuild tiles inside a full build
python tools/phase4c/pipeline.py compare NAME             # against the accepted baseline Saved/phase4c
python tools/phase4c/test_b2.py -v                       # fast synthetic crossing, support, exit and collision checks
python tools/phase4c/pipeline.py build --out NAME --stages test    # full world checks including repeat subsets
python tools/phase4c/pipeline.py build --out NAME --stages check   # checks without subset rebuilds
python tools/phase4c/test_partial.py [--world NAME]       # pipeline mechanics
python tools/phase4c/pipeline.py gitplan --out NAME       # source checks against the initial workspace
```

The `world` target runs `boundary → scenery, coordinates, protect → coverage → greybox → alignment`. The `docs` target runs `provenance`, `preview`, `viewer` and `overview`. `all` adds `test`. The `test` stage writes `tests/report.json` and `check` writes `tests/report_quick.json` in the build root. Either stage exits unsuccessfully on a failed assertion. World timings are in each stage stamp.

Isolated builds record hashes of any existing coordination edits to AGENTS.md, BLOCK_WORKFLOW.md and README.md, the untracked checklist and untracked B1 Python files when the build is created. `gitplan --out NAME` and the regression verify these against the original state. New text tools in phase4c and phase4handoff are allowed subject to the size and credential checks. Use a fresh build for a later workspace revision. Plain `gitplan` still flags tracked edits. The 748 protected hashes are checked separately against the accepted inventory.

`test_partial.py --world NAME` works on a disposable copy under the build's `tests/partial_*` folder. Its real replacement exercise also regenerates the VA 3 and Dixon crossing with one owner omitted, checks neighboring supports, tree and barrier bytes and restores the original tile. Global barriers and backdrop remain full-build outputs. The full regression independently compares the four origin tiles and regenerated globals, with two fresh generations for each of the untouched and replacement cases.

To overlap the four repeat builds with a long world build, after the upstream stamps exist, set `PHASE4C_OUT` to the absolute isolated root and `PYTHONHASHSEED` to 0 in a separate process and run `python tools/phase4c/test_pipeline.py --prepare-repeats`. Wait for this process before starting the test stage. The latter checks the environment, test script, greybox fingerprint, upstream files and repeat hashes and consumes the prepared record once. Without preparation the test stage runs all four builds itself. Only one process may prepare the repeat directories.

- **Isolation.** `--out NAME` sets `PHASE4C_OUT` to the build root. Outputs, logs, stamps and docs stay in that root. `PHASE4C_DOCS` and `PHASE4C_OFFLINE` are removed from each stage's environment. Every build reads pinned inputs from the baseline. Isolated builds run offline: an uncached input raises `MissingInput` rather than downloading. Writing to the accepted baseline requires `--baseline`. Even then, `greybox.py` refuses to write `Saved/phase4c/greybox` directly; only the pipeline's staging swap may replace it. The tools also add new files under the baseline folder without overwriting accepted ones: `cache/` (hash cache, full lock), `builds/`, `scratch/` and `tests/pipeline_report.json`.
- **Freshness.** Each stage is stamped in `<root>/.pipeline/<stage>.json`. The stamp holds a fingerprint, its components (stage script, shared libraries, pinned input groups and upstream output hashes), the Python and package versions, and the hashes of the stage's own outputs. `status` reports `ok`, `stale` (listing what changed), `modified` (outputs edited by hand), `missing` or `blocked`. `build` checks each stage again after its upstream runs, so unchanged upstream outputs don't trigger downstream reruns. File hashes are cached by size and modification time.
- **Failure.** A stage's stamp is removed before it runs. A failed stage stays stale, the build stops and downstream stages stay blocked. The greybox is written to `greybox.staging`. It is checked, so every declared output exists and every tile in its manifest is present, and swapped in only after that check passes. The previous good build is kept as `greybox.prev` (timestamped in the baseline).
- **Tiles.** `tiles` builds only the listed tiles into `greybox.partial` and replaces those tiles atomically. A tile that becomes empty is removed, as a full build would remove it. It then updates the manifest and stamp, and records the change in `partial_updates`. It refuses unless the greybox differs from its last full build only by `greybox_overrides.json`. After a code or input change, use `--allow-code-change`, then run a full greybox build: `status` stays `stale`. Subset builds still profile every bridge and approach deck, so deck-dependent content matches the full build. `report.json`, `diagnostics.json`, the actor plan, `T_barriers` and `T_backdrop` cover the whole world and still describe the last full build.
- **Replacements.** Put overrides in `<root>/greybox_overrides.json`, for example `{"VGIN:<OBJECTID>": {"height": 12.5}}` or `{"suppress": true}`. The file is a greybox input, so a replacement persists through every rebuild. Overrides are keyed by object ID: building IDs are unchanged, while rail IDs gained a part suffix on 14 Dec 2026.
- **Manifest.** In `greybox/manifest.json`, `inputs` now hashes the build's own upstream files, with keys relative to the build root. It also adds `pinned:<sample>` and `overrides` entries. Before 14 Dec 2026, keys were `Saved/phase4c/...` and always hashed the baseline copies. `compare` hashes the tile files themselves. It reports manifest and file mismatches, unlisted files, and object, metadata and mesh-attribute changes.

### Stable IDs

- **Tiles** are named `T_<i>_<j>` on a 500 m grid, where `i = floor(x/500)` and `j = floor(y/500)` in local transverse Mercator metres (`+00_-01`). `T_barriers` and `T_backdrop` are global.
- **Objects** keep their source IDs: `VGIN:<OBJECTID>` (buildings), `VGIN_RCL:<RCL_ID>` (roads), `NTAD_NARN:<FRAARCID>` (rail), `canopy:<i>:<j>` (20 m canopy cells) and `water:<tile>`. A rail line that the world clip splits into several parts gets `NTAD_NARN:<FRAARCID>:<k>`, numbered in clip order. Before 14 Dec 2026 two lines reused one ID across three tiles.
- **Barriers** use `edge:<s>`, `parapet:<road>:<k>`, `under_deck:<n>` and the exit IDs from `boundary/exits.json`.

`compare` checks that each kind and ID pair occurs once across the world.

## Inputs, sources and recovery

[inputs.lock.json](inputs.lock.json) pins 16 input groups. Each group has a digest of `path sha256` lines, its retrieval dates and a recovery command. The per-file list is in `Saved/phase4c/cache/inputs.lock.json`. Every download is logged with its URL, time and SHA-256 in `Saved/phase4c/sources.jsonl`. Run `pipeline.py lock --write` only after deliberately replacing an input, and record the reason.

| Group | Source, date | Terms, credit | Recover |
| --- | --- | --- | --- |
| `raw_vgin_rcl`, `raw_vgin_bldg` | VGIN road centrelines (2026 Q3) and building footprints outside the city (2026 Q4), retrieved 13 Dec 2026 | CC0, VGIN | `retrieve.py vgin_rcl` / `vgin_bldg` |
| `raw_narn_rail`, `raw_nbi` | NTAD rail lines (edited 10 Feb 2026) and the National Bridge Inventory (as of 20 Jun 2025), retrieved 13 Dec 2026 | US Government work, BTS / FHWA | `retrieve.py narn_rail` / `nbi` |
| `raw_nhd` | USGS NHD large-scale service, feature dates 2004–2021, retrieved 13 Dec 2026 | USGS public domain (presumed) | `retrieve.py nhd` |
| `raw_dem` | USGS 3DEP elevation export: 4 m world, 2 m core, NAVD 88; 1 m source flown 27 Dec 2022; retrieved 13 Dec 2026 | Public domain, USGS | `retrieve.py dem dem_core` |
| `raw_ept`, `ept_samples` | USGS 3DEP EPT VA_NorthernVA_2/3_B22, coarse levels (2022 flight). Nodes retrieved 13 Dec 2026; samples derived from them the same day (file dates) | Public domain, USGS | four `ept.py fetch` commands (`pipeline.py list`) |
| `vgin_city_roofs`, `vgin_city_limit` | VGIN city footprints (2026 Q4) and city outline; file dates 12 Dec 2026, retrieval not logged | CC0, VGIN | `tools/phase2a/footprints.py`; outline has no script |
| `overture` | Overture Maps building and segment extracts; file dates 12 Dec 2026; release not recorded | ODbL for OSM rows: heights and paths are reference only until reuse is approved | no script; restore from backup |
| `pilot_lidar`, `pilot_ept_cache`, `wesm` | Pilot EPT crop (2022 flight; retrieved 12 Dec 2026 per data/README) and NOAA 2023 COPC sample; USGS WESM outlines; file dates 12 Dec 2026 | Public domain / CC0 | `tools/phase2a/lidar.py`, `tools/phase2b/noaa_check.py`; WESM has no script |
| `authored` | Market Square transfers (`Art/`, `data/`, `Saved/phase3m4/site`) | Project | Git and `tools/phase3m/run.py` |

- **Bootstrap cycle.** The EPT sample regions were cut with an earlier boundary, and `boundary.py` measures bridge decks from those samples. The pipeline therefore treats `ept_samples` as pinned inputs instead of rebuilding them. Re-sampling changes the regions and requires a new lock and a full comparison.
- **Missing inputs.** Rerun the recovery command with network access. Then run `verify`. If an input differs from the lock, review it with `compare` before running `lock --write`.
- **City GIS.** City of Fredericksburg GIS layers are not used.

## Scripts

`pipeline.py inventory` classifies every script and fails on any it can't classify.

- **Entry:** `pipeline.py`.
- **Libraries:** `common`, `layers`, `dem`, `grid`, `bridges`, `overture`, `ept`, `protect` and `render`.
- **Acquisition:** `retrieve` and `ept`.
- **Stages:** see `list`.
- **Tests:** `test_pipeline` (world), `test_partial` (pipeline), `test_b2` (synthetic preflight), `check_farbank` (fast boundary subset) and `test_dbg` (checks on subset builds).
- **Diagnostics:** `registration`, `zoom` and `geo_b2` (stream B2: `crossings`, `rail`, `seam`, `heights`, `shore`, `reach`, `views`; writes `Saved/phase4c/builds/<out>/b2/` and `docs/phase4c/geography/`). `shore` and `reach` fetch USDA NAIP crops (public domain, USGS The National Map) serially into `builds/geo_b/b2/imagery/` with their own `sources.jsonl`; nothing is written to the baseline source log.

### B2 geometry and checks (14 Dec 2026)

`bridges.grade_profiles` assigns 3DEP class-17 returns to the nearest generated road or rail centreline (≤ 4.5 m), forms 5 m bin runs, and keeps a run as that line's own deck only when it stands ≥ 2 m above bare earth and lands on the line's own ground at an end. A line passing under a deck sees a short high run that never lands, so it stays on bare earth. Where no class-17 returns exist, a crossing whose upper line dips > 2.5 m in the DEM (and the other < 1 m) gets a rim-to-rim chord (estimate). River decks take priority. Lower road ribbons at playable and near crossings follow the centreline as well as both edges. Crossing evidence is in `greybox/diagnostics.json` under `grade_separations`.

- Grade supports flank LiDAR-backed crossings using the lower ribbon width, support depth, width and crossing angle. River support positions use estimated equal spacing under the shared NBI span budget. Each support must remain inside its deck and clear every other ribbon, protected geometry and buffered local Overture path by 1 m. The pier sides follow the emitted deck triangles. No guessed pier is required at a rejected site. Supports, edge beams and parapets remain estimates.
- Perimeter walls follow the actual rings between station IDs and cover the full DEM, bed and deck elevation range. Exit blockers follow the same edge through grouped carriageways. Per-exit elevations in diagnostics describe the road reference, not the bottom of the invisible geometry. Actual collision, overlapping barriers, side access and pedestrian headroom require a live review.
- Use all of the retained SM_RoadExtension for clipping. Its inventory mask subtracts an overlap allowance. Outside it, new terrain and road ends interpolate the original edge and blend over 10 m (estimate). The seam audit distinguishes internal joins between retained surfaces from the exterior facing generated terrain. It checks the latter directly and traces outward probes for multiple heights and gaps.
- Each deck edge gets at most one parapet under its original source and station ID. Its collision sheet, visible parapet and beam share the emitted deck vertices. The tests catch duplicate sheets near river crossings, low copies at water level and open seams in the beam.
- Playable building batches block. Scenery batches carry the `_Scenery` suffix and do not block. Keep simplified parts at least 4 m² for compatibility. When simplification shrinks a qualifying original below 4 m², use the original part. The `excluded_small_footprints` diagnostic preserves all IDs below threshold in both representations without exporting empty mesh ranges. Reconcile B1 using IDs before any seed. Local Overture heights and path clearances remain subject to reuse review.

For an isolated B2 evidence package, use a new alphanumeric report folder and a fresh build name.

```powershell
python tools/phase4c/geo_b2.py summary --world NAME
python tools/phase4c/geo_b2.py handoff --world NAME --before iso_a
python tools/phase4c/geo_b2.py seam --world NAME --out NAME
python tools/phase4c/geo_b2.py heights --world NAME --out NAME
python tools/phase4c/geo_b2.py views --after NAME --folder REVIEW
python tools/phase4c/pipeline.py compare iso_a NAME --folder REVIEW
```

The handoff report maps old and new building ID records and replays the C0 road probes offline. Views use estimated cameras and a depth buffer. The Market Square comparison uses the retained 2B and 3M4 transfer geometry. It cannot certify the live Unreal actor set.

### C1 William Street trial

`python tools/phase4c/c1_check.py final` validates the frozen 500 m pilot and refreshes its local checks. For a deliberate comparison in a **fresh** folder only, run `python tools/phase4c/c1_surface.py NAME` and `python tools/phase4c/c1_check.py NAME`. Outputs stay in `Saved/phase4c/c1/geo/NAME`. The extractor is specific to the pinned B4 manifest, near bridge sections and retained street ends. It does not update Blender scenes. Ordinary pavement uses a partition of the terrain surface. The Chatham approach and deck remain separate where elevated.

The pilot source and registries are limited to `Art/World/WilliamPilot/WilliamPilot.blend`, `source.json`, `registry/C1.json`, `registry/placements.json` and the optional `tools/phase4handoff/ue_pilot_registry.json`. Allow Unreal map and asset packages under `Content/World/WilliamPilot` and its Meshes, Materials and Sky folders. Route Blender and Unreal packages through LFS. New isolated builds fingerprint pre-existing untracked pilot files. Historical workspace guards still report later additions and checklist edits.

One-off exploration scripts and the superseded `run_build.py` and `run_post.py` runners live in ignored `Saved/phase4c/scratch/`. Each starts with a `sys.path` shim.

## Git and LFS

| Where | What |
| --- | --- |
| Git (text) | Pipeline, handoff and reference scripts, runbooks, requirements, input lock, checklist and portable source and identity records |
| Git LFS | William pilot scene and Unreal packages. Retain authored Blender scenes and their linked libraries (`*.blend`) and production Unreal packages (`*.uasset`, `*.umap`, `*.ubulk`). Keep experiments local. |
| Local only (ignored) | `Saved/` (raw retrievals, caches, EPT samples, builds, greybox tiles of about 75 MB, scratch, tests and supervision) and `docs/` (review pages, renders, comparisons) |

Rebuild generated tiles from pinned inputs rather than committing them. Keep raw retrievals local: the lock and recovery commands reproduce them, and the Overture rows have ODbL terms. Run `pipeline.py gitplan` before any commit. It reports untracked files outside this plan, binary or large commit candidates, credential or e-mail patterns, paths that should be ignored but aren't, and tracked changes.
