# Offline procedural exteriors

Run from the repository root with Python 3.12, NumPy, Shapely 2 and Blender 5.2 on PATH. The planner looks in Saved/research/lidar/packages first. It reads existing local [Phase 4C caches](../../phase4c/PIPELINE.md) under Saved/phase4c including C1 and C2 published JSON, C3 final tiles and approved divisions, protection masks and work/ept_d*_play.npy. A Git checkout alone lacks these inputs.

~~~powershell
python tools/phase4b/procedural/test_region.py
python tools/phase4b/procedural/test_plan.py
blender -b --factory-startup --python-exit-code 1 -P tools/phase4b/procedural/test_blend.py
python tools/phase4b/procedural/plan.py --run trial01 --ids VGIN:2317243 VGIN:2317277 VGIN:2317330 VGIN:2317466
blender -b --factory-startup --python-exit-code 1 -P tools/phase4b/procedural/blend.py -- Saved/phase4b/procedural/trial01/plan.json --chunk-size 250
~~~

Use a fresh run name for every trial. Under Saved/phase4b/procedural/<run>, plan.json freezes geometry and choices by full ID and skipped.json gives a reason for each rejected candidate. Blender creates preview/part-*.blend and preview/stats.json with the file for each generated ID and any additional skips. Existing run and preview folders are refused. Keep the plan with the previews. Edit a working copy and bring accepted changes into the owning scene by hand per the [block workflow](../../../BLOCK_WORKFLOW.md). These scripts do not publish assets or change a source scene.

## Scope and limitations

By default, only simple, nearly rectangular footprints with adequate roof samples and entrance clearance can pass. The planner reads cached geometry and registered provenance. It cannot detect manual edits outside those records, including changes in unpublished Blender scenes. Check the owning scene before reusing any result. Preview only, with no publishing step.

For a regional preview use a fresh name in both commands. Preserve the historical `regional02` export used by the [Sophia transfer](../streaming/source/README.md#update-the-sophia-correction).

~~~powershell
python tools/phase4b/procedural/plan.py --regional --fallback --run regionTrial
blender -b --factory-startup --python-exit-code 1 -P tools/phase4b/procedural/blend.py -- Saved/phase4b/procedural/regionTrial/plan.json --chunk-size 250
~~~

The optional `--fallback` flag keeps successful survey fits as `full`. For eligible two-level raw VGIN shells, including provisional estimates, `simplified` keeps the existing flat cap and seed height and estimates a clear entrance. Distant scenery, courtyards, complex outlines and failed entrance checks receive `minimum` material treatment on original triangles. Fallback roofs use membrane. The plan records the reason for each tier. Protected, authored, divided, duplicate and unsupported bodies stay excluded. Seed heights and suggested entrances can be wrong at local grade.

## Select an area

- Replace the ID list and its flag with e.g. `--bbox -200 -120 100 100 --limit 20` to consider intersecting footprints in local east/north metres relative to William and Caroline. A limit by itself also works. It caps attempted IDs in lexical order before filtering. Protected and unsupported cases count toward the limit.
- Use `--regional` explicitly for all cached candidates. The spatial context is loaded for any selection. The play-area LiDAR cache limits coverage. A regional run can take substantial time and memory, and leaves many skips by default.
- Supply `--seed 123` to vary estimates. For full and simplified previews each field has a separate random draw per stable ID. Changing the selection leaves neighborhood evidence intact. For exact replay use the saved plan, since changing the inputs can change the odds or inferred roof.

## Review the estimates

The [geographic inventory](../../phase4c/PIPELINE.md) documents CC0 VGIN 2026 Q4 footprints, 2026 Q3 road centerlines and public-domain USGS 3DEP Northern Virginia 2022 returns. Regional sources were retrieved 13 December 2026. City footprint files date to 12 December with retrieval unlogged. Road surfaces, ground, fitted roof planes, wall heights, materials and entrances are estimates. Compare the saved LiDAR residuals and slopes with permitted reference views before accepting a fit.

The planner weights sash, cottage and workshop proposals from roof type and up to six nearby footprint shapes within 35 m. These proxies for local frequency are provisional. Wall and roof options also depend on style and this neighborhood mix. Every roof triangle must fit a common finish. Estimated rise/run bands allow membrane below 0.08, zinc or steel from 0.08 through 1 and slate from 0.33 through 1. These are visual rules. Review slopes outside the original near-flat and roughly 0.41 trial profiles.

Wall strips require more than 3 m clear in plan. Check suppressed edges manually for partly exposed bays. A road entrance requires a facing street within 50 m and clear 1.3 m wide strips from the wall midpoint and actual proposed door. Otherwise the deepest clear yard wins up to 40 m, with length breaking ties. Yard routes remain unverified. Check local grade, thresholds, obstructions, jambs and heads at walking height before integration.
