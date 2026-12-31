# Entrance walks

27 December 2026 · Isolated Windows Development builds on UE 5.9

**Start at the lowest tread.** Follow grade toward the first same-side sidewalk and check both path margins, buildings and trunks. Preserve direct routes. Try a shallow diagonal or one turn to a real sidewalk end when needed. Use plain concrete and occasional full brick. Leave inferred driveway connections and isolated steps for sites with supporting evidence.

The pilot adds a visible route across a front yard to the bottom step. It uses [R11E](../rollout/R11.md) houses, installed R2 sidewalks, terrain, R4a ground finishes and existing obstacles. Private paths and materials are estimates. No new imagery or geographic data entered the build. The [regional inputs](../rollout/README.md) and [building source terms](../buildings/r11/README.md#sources-and-use) still apply.

## What transferred

The [first 12 sites](pilot.json) included nine new walks and three unchanged controls. Eleven had sidewalk starts and passed round trips at 1.5 and 4.5 m/s in both builds. At Pitt a straight walk would have led into the road.

On all 114 R11E sites, `R11Paths2-bfbaea1bc15dbf40` fitted 62 walks, up from 51. Both builds already allowed yard traversal. The 21-site comparison passed all 84 round trips. An independent reviewer favored all eleven additions and Hawke’s brick paving, but preferred direct walks over all four drive options and the earlier slopes over both steps. These routes end at closed doors.

- Recheck apparently paved yards against the original 2021 Chesapeake Bay land cover (2024 release, CC0) and the R4a fill method. Compare the strip and 1 m on each side. Three of 45 yards gained walks. A hard surface alone cannot establish a driveway.
- Five diagonals and two single turns, including Pitt, added seven routes. A narrower path restored one more. Trial widths ranged from 0.96 to 1.22 m. On [48 other IDs](fresh_ids.json), diagonals raised offline fits from six to ten. Those had no movement tests.

## Local tools

The R11E and path experiment builds and temporary projects were retired on 27 December 2026. Offline fitting still uses the original measurements. Replaying the historical Unreal tests below requires rebuilding the corresponding R11E inputs. For a new serial test use the shared [local playtest directory](../../../practices/transfer.md#local-playtests). The stage command accepts `--side-by-side` when two packages need to coexist.

Use the original R11E review inputs under `Saved/regional-rollout/R11/E` and the regional inputs they reference. The scripts depend on that local snapshot. Run from the project root with the project's Python environment.

- `python -B tools/regional/approaches/fit.py` writes candidates under `Saved/regional-rollout/R11/paths/fit`. Run `python -B tools/regional/approaches/test_fit.py` for the geometry and local selection checks.
- On a fresh output location, `python -B tools/regional/approaches/stage.py stage prepare` copies the pinned R11E inputs and selects the pilot. Check `paths/engine/selection.json` before running the same script with `install verify package audit`. The script refuses to overwrite an existing stage.
- `python -B tools/regional/approaches/walk.py base` tests R11E. Use `trial` for the pilot and repeat both with `--full` for 4.5 m/s. The test restores walking after positioning, applies normal movement input and records the supporting mesh in both directions.
- Run `python -B tools/regional/approaches/combined.py` for both rosters. The script checks any prior outputs for drift. The separate sample uses `python -B tools/regional/buildings/r11/batch.py --ids tools/regional/approaches/fresh_ids.json --out Saved/regional-rollout/R11/paths2/fresh-buildings`, then `combined.py --fresh`. The sample uses a fixed hash order among playable IDs without earlier C, D or E fits, excluding previously reviewed cases.
- Use the stage sequence above with `--control` and `--second` separately. Test each with `walk_routes.py control` or `walk_routes.py trial`, then repeat with `--full`. The generated builds, logs and galleries are temporary. Run the component tests with `python -B -m unittest discover -s tools/regional/approaches`.
