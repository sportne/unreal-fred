# Entrance walks pilot

27 December 2026 · UE 5.9 · Windows Development · `R11Paths-33c5d72bab9bfbd8`

The pilot adds a visible route across a front yard to the bottom step. It uses [R11E](../rollout/R11.md) houses, installed R2 sidewalks, terrain, R4a ground finishes and existing obstacles. Private paths and materials are estimates. No new imagery or geographic data entered the build. The [regional inputs](../rollout/README.md) and [building source terms](../buildings/r11/README.md#sources-and-use) still apply.

The fitter starts at the lowest tread, checks the full width up to the first same-side sidewalk and follows the ground. It matches the sidewalk finish and widens the last panel slightly. Of 114 entrances screened, 51 produced a candidate. The fitter left 45 likely paved yards, 11 without a direct sidewalk, three terrain conflicts, two paving overlaps and two very short gaps alone. The estimated hard surface is the largest uncertainty. Check a sample before using it to skip whole streets.

## What changed

The [12-site selection](pilot.json) includes eight concrete walks and one brick walk, 0.83–11.07 m long. The other three show a near-flush threshold on Winchester, a paved-looking forecourt on Princess Anne and a sidewalk gap on Pitt. A straight walk on Pitt would lead into the road. An angled connection there needs a clear route to a real sidewalk end.

An independent reviewer preferred all nine walks across matched street, sidewalk and overhead views. Caroline's brick courses and the off-center Prince Edward steps worked especially well. Kenmore's slope and the wider join at Pelham were noticeable. Seven mesh assets added 1,532 triangles to existing streamed groups in an isolated copy. R11E, Market Square and the working project stayed unchanged.

Eleven sites had a sidewalk start. In each build the player reached the closed door and returned at 1.5 and 4.5 m/s, passing 22 round trips. The yards were already walkable. All 1,009 sampled floor contacts inside the nine walks used the new paving. Pitt and access through doors were outside the movement test.

## Local tools

The R11E and path experiment builds and temporary projects were retired on 27 December 2026. Offline fitting still uses the original measurements. Replaying the historical Unreal tests below requires rebuilding the corresponding R11E inputs. For a new serial test use the shared [local playtest directory](../../../practices/transfer.md#local-playtests). The stage command accepts `--side-by-side` when two packages need to coexist.

Use the original R11E review inputs under `Saved/regional-rollout/R11/E` and the regional inputs they reference. The scripts depend on that local snapshot. Run from the project root with the project's Python environment.

- `python -B tools/regional/approaches/fit.py` writes candidates under `Saved/regional-rollout/R11/paths/fit`. Run `python -B tools/regional/approaches/test_fit.py` for the geometry and local selection checks.
- On a fresh output location, `python -B tools/regional/approaches/stage.py stage prepare` copies the pinned R11E inputs and selects the pilot. Check `paths/engine/selection.json` before running the same script with `install verify package audit`. The script refuses to overwrite an existing stage.
- `python -B tools/regional/approaches/walk.py base` tests R11E. Use `trial` for the pilot and repeat both with `--full` for 4.5 m/s. The test restores walking after positioning, applies normal movement input and records the supporting mesh in both directions.

## Five combined experiments · 27 December

The straight comparison build `R11Paths2Control-8ee8f6c0e8ae5364` placed **all 51** original fits. The trial `R11Paths2-bfbaea1bc15dbf40` placed **62** on the same 114 R11E sites. These are isolated reviews. Both use the same houses and streets. Eleven more sites received visible paving. Both versions already allowed the player to walk across the yards.

| Trial | Result | Interpretation |
| --- | --- | --- |
| Recheck 45 apparently paved yards | Retain 24, defer 18, try walks on three | Compare the strip and one metre on each side with the original 2021 Chesapeake Bay land cover (2024 release, CC0) and the R4a fill method. A broad forecourt and an inferred stripe through turf need different treatments. |
| Reach an offset sidewalk | Five diagonals and two single turns add seven sites | Start straight. Try small offsets before turning. Check both path margins, terrain, buildings, trunks and the actual sidewalk end. Eight sites still lack a suitable join. |
| Step and landing | Kenmore and Pierson each gain one step and a 1.05 m landing | These replace sloping sections on two existing routes. The remaining slopes can still be steep. |
| Vary width and finish | 42 concrete, seven concrete with brick edges, 13 brick. Widths of 0.96–1.22 m | One narrower walk resolves an overlap. Styles are stable proposals based on the entrance, house and street. The brick band covers the outer fifth of the top in total. |
| Tie into a possible drive | Four of eight options replace working walks | The four use less new paving, but measured trips from their respective sidewalk starts increase by 1.95–4.44 m each way. A hard strip does not establish a driveway or parcel rights. |

Two other entrances were almost flush. For the [separate 48 IDs](fresh_ids.json), 28 produced drafts and 24 had an eligible frontage. Offline fit counts went from six to ten. All four gains were diagonals. No player traces exist for this sample.

The 21-site comparison includes the eleven additions, all four driveway alternatives, both steps, two finish changes and two unchanged yards. All 84 round trips to closed doors passed at 1.5 and 4.5 m/s across the two Windows builds. All 6,369 interior samples on the 19 trial walks hit the intended mesh. The two steps concentrated 12.5–15.3 cm of player rise in a 20 cm interval, compared with 3.0–3.5 cm on the slopes. These are player movements, not an accessibility assessment. The trial added 3,044 triangles and 191,086 packaged bytes. All 585 Market Square entries retained their content hashes. No frame-rate comparison was attempted.

**Blind art review.** An independent reviewer saw two matched angles per site with sides randomized separately at every address. All eleven additions and Hawke's full-brick walk won. The reviewer preferred the four original direct walks, both original slopes and plain concrete on Charles. Both unchanged yards tied. All seven bordered paths have a brick band on the top. Some short vertical edges remain concrete. The review measures plausibility, not the actual layout at these addresses.

**Recommendation for review.** Preserve direct routes. Use diagonals, one-turn joins, width adjustments and selective rechecks of mixed ground to recover missing approaches. Use plain concrete and occasional full brick. Hold isolated steps and inferred driveway connections for sites with visible supporting evidence.

### Local rerun

- Run `python -B tools/regional/approaches/combined.py` for both rosters. The script checks any prior outputs for drift. The separate sample uses `python -B tools/regional/buildings/r11/batch.py --ids tools/regional/approaches/fresh_ids.json --out Saved/regional-rollout/R11/paths2/fresh-buildings`, then `combined.py --fresh`. The sample uses a fixed hash order among playable IDs without earlier C, D or E fits, excluding previously reviewed cases.
- Use the stage sequence above with `--control` and `--second` separately. Test each with `walk_routes.py control` or `walk_routes.py trial`, then repeat with `--full`. The generated builds, logs and galleries are temporary. Run the component tests with `python -B -m unittest discover -s tools/regional/approaches`.
