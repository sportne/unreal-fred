# Milestone 9 · One block on Lafayette Boulevard

28 December 2026 · [Roadmap](../../../../REGIONAL_BACKLOG.md) · [Site decisions and GTX results](assessment.json) · [Aerial readings](observations.json)

**Use Light selectively for simple houses, with review. Defer broad production.** At street level both reviewers preferred the new version at 16 of 17 stops. They agreed that 11 of 26 ordinary homes both improved and resembled the reference. Seven of nine modeled with a street-facing gable passed, compared with two of eight side gables and two of seven hips. That small group merits a supervised trial. No buildings were promoted. Market Square, the editable masters and the R8i regional reference remain unchanged.

## Which sites counted

We [locked the block](block.json) between Willis, Lafayette and Cobblestone before viewing any fits. The crossing at the bridge is grade-separated. None of 22 playable blocks of the right size was completely untouched. The [selector](selection.py) excluded protected owners, earlier visual studies and M5/M8 cases, then minimized prior mechanical tests. Four sites had appeared in R9, three of them ordinary homes. Two unused reserves had been screened. One of the 30 addressed sites covers 401 and 403 Willis.

All 34 principal sites counted. The 97 footprint records also include 43 linked parts, 19 small possible accessories and one accessory part. An ordinary home here means a single address, 55–230 m² and no recorded place. That proxy can misclassify a business or a multi-unit house.

| Group | Attempted | Drafts | Packaged | Both preferred | Both found a match | Both tests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Entire block | 34 | 28 | 27 | 25 | 12 | 11 |
| Ordinary | 26 | 24 | 24 | 22 | 12 | 11 |
| Ordinary without earlier fits | 23 | 21 | 21 | 19 | 11 | 10 |

The frozen [M8 rules](../automatic/README.md) took 4.84 s to survey and 1.51 s to describe the block from the prepared readings. The team made no per-house geometry edits. Four rear buildings lacked addresses. The stair at 812 Lafayette could not find support and squaring 808 would enter a neighbor. At 401 Willis the proposed nine shuttered bays and garden walk conflicted with the warehouse and paved forecourt. Those seven kept the earlier model. Sixteen additional drafts stayed visible in the test for diagnosis only.

## What the reviews established

Astra and Claude Opus 5.6 at high effort reviewed matched, unlabeled GTX views. They first chose between the two versions at 17 successive walking stops and then on shuffled center-house pairs. Sides were randomized and balanced within each set. Once votes were fixed, both compared the fronts to the same pre-fit written observations. Approximate likeness allowed simplified materials, window counts and trim. Both preferred R8i at 409 Willis despite the new brick house matching the observed form better. One called 700 Lafayette a tie. Astra found 12 credible matches and Opus found 14, including the same 12. Neither passed any earlier front. This measures consistency with a shared aerial reading. It does not establish resident recognition.

- **Visual gain** passed the 80% goal for ordinary homes at 22/26. Usable without further work fell short at 11/26. Even accepting either likeness vote with no blind loss would give only 13/26.
- **Recorded cues** carried through on 26/26 recorded floor counts and 3/3 visible door sides at 804, 714 and 710 Lafayette. The mixed-height corner at 912 lacked a single count. The other 24 door locations were inferred. A fourth observed door was at the held 812. Three matches cannot establish 90% entrance accuracy across the block.
- **Add a central cross gable over a side-gabled roof.** At 820, 818, 816 and 814 Lafayette the reader supplied the peak. The existing rule requires a hipped roof. Add paired lights where observed. Next consider glazed and upper porches. Thin canopies, repeated white fronts, excess shutters and empty yards also stood out.
- **Resolve linked façades before fitting.** At 910 the retained brick piece `VGIN:2309229` clips the cover and lip by up to 5.3 cm above the walk. At 670 the retained blue piece `VGIN:2315836` blocks the right bay without intersecting the shell. Neither qualified as a simple porch strip. Keep both sites out of production. The adjoining roof edges at 654–656 read as a valley despite touching.

## Integrated checks

We replaced 41 near owners including 14 linked strips across four batches. The 27 Light exteriors use 65 material sections and 55,438 triangles in place of 10,304. The remaining 151,648 triangles, five earlier assemblies, distant models and all 5,339 spatial actor assignments were preserved. The package grew 10.0 MiB. The six Market Square control views showed no visible change. Three matched pixel for pixel and the largest mean absolute channel change was 0.0034/255.

- The first transfer flagged four walk joins. A station 12 cm from the joint handled changes of grade at B03, B28 and B30. B12 needed a 5 mm inset per edge to clear a sliver. The maximum measured join difference was 8.6 mm. The Unreal readback at B08 needed a narrowly scoped check for UVs combined at the same vertex.
- Checked 445 window sills against terrain, 483 retained neighbors, 236 tree colliders and all approaches. All 60 packaged player round trips reached the exterior door and returned at 1.5 or 4.5 m/s. Each speed covered 24 sidewalks, three yards and three additional starts on the road where sidewalks were absent at 662, 658 and 656. No interior access was tested.

### GTX 1650 SUPER

Packaged UE 5.9 Windows Development, DX11, 1920 × 1080, Epic with R8i shadows and 100% TSR. R8i ran first. Each route used the same 240 poses, 220 measured frames, three launches per package. The camera advances 30 poses per simulated second. Rendering is uncapped. Values are medians of run statistics.

| Route | R8i FPS | Trial FPS | R8i p95 ms | Trial p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Walk at 1.5 m/s | 83.8 | 82.0 | 12.62 | 12.85 |
| West at 15 m/s | 85.7 | 84.6 | 12.45 | 12.72 |
| East at 15 m/s | 80.4 | 78.8 | 13.32 | 13.51 |
| Along the block at 39 m altitude | 79.0 | 78.1 | 13.57 | 13.61 |
| Inbound at 90 m/s | 54.3 | 53.4 | 22.01 | 23.67 |

Five of 2,640 local frames missed 16.67 ms versus one for R8i. The fast approach missed on 642/660 versus 615/660. No measured frame exceeded 33.33 ms. Median draw calls rose by 74–132 and process memory by 10–17 MiB. Peak local GPU memory rose from 1,311 to 1,554 MiB. Three of 15 launches showed a persistent extra ~252 MiB versus repeats, already present before scoring. Cause unresolved. One block cannot predict regional cost.

## Cost through 12:25 UTC

The rounded Codex weekly meter moved from 17% to 20% used, a shared change of **3 percentage points**. Spread across the batch including tooling, that is about 0.088 points per site, 0.115 per attempted ordinary home or 0.27 per agreed fit. This run exceeded the 0.10 target. The display cannot isolate a weekly charge for tooling or predict the next block’s marginal cost. The two Opus reviews use a separate allowance.

| Scope | New input | Output | Cache reads | New input + output |
| --- | ---: | ---: | ---: | ---: |
| Astra · entire rehearsal | 1,406,153 | 182,638 | 102,710,226 | 1,588,791 |
| Astra · initial export and Unreal tooling | 323,987 | 47,843 | 14,378,680 | 371,830 |
| Astra · remaining block work | 1,082,166 | 134,795 | 88,331,546 | 1,216,961 |
| Opus · two independent review calls | 72,033 | 9,657 | 39,480 | 81,690 |

The two Astra subtotals split the first row. The tooling estimate covers the export and Unreal workers through the 11:47 UTC checkpoint before integration. The remaining block work includes all coordination, field and site preparation, research, later integration, corrections, benchmarking, the technical peer, the blind art reviewer and reporting. This conservative split leaves some reusable setup in the block cost. Cache writes count as new input. No cache hits are included in the following averages.

| Cost spread over the same batch | 34 sites | 26 attempted ordinary homes | 11 agreed fits |
| --- | ---: | ---: | ---: |
| Astra including setup | 46,729 | 61,107 | 144,436 |
| Astra excluding the tooling estimate | 35,793 | 46,806 | 110,633 |
| Opus review | 2,403 | 3,142 | 7,426 |

Elapsed time was 51.2 minutes. The five Astra workers totaled 61.5 minutes across their active turns, in parallel with coordination. Opus took 90 seconds across two calls. Within the Astra total, targeting and recording the obliques took about 6½ minutes and 65,457 tokens excluding cache hits, including incidental coordination.

## Running the trial again

The [locked sites](block.json), [readings](observations.json), [initial review hold](holds.json) and [final assessment](assessment.json) are separate. Replaying the trial rebuilds the 27 measured exteriors, including those rejected at the final review. It uses the [combined city and original house inputs](../production/README.md#recheck-locally), terrain, survey and regional inventory. The standalone R8i benchmark is historical.

1. From the repository root run `python -B` on `describe.py`, `geometry.py`, `residual.py` and `routes.py` in this directory, in order. The optional `selection.py` check re-evaluates the selection without changing it.
2. Run `stage.py seed` in fresh M9 scratch space, then `stage.py menu`, `stage.py install`, `stage.py verify` and `stage.py probe`. Cook with `python -B tools/regional/playtest.py cook --city --project Saved/regional-rollout/M9/region/Fredericksburg.uproject`. Run `stage.py snapshot`, `walk.py`, `walk.py --full` and `stage.py audit`.
3. For a repeat measurement use [bench.ps1](../wolfe/bench.ps1) in the same GTX playtest location with each matching package and manifest. Use `views.json` for all flights and individual sites. Use views mode with the street, pavement, context, detail and control files for stills. [The runtime scorer](../runtime/results.py) reads the local `base_gtx` and `trial_gtx` directories via `analyze(root, ["base", "trial"])`. Its odd, even, pad, sweep and stream slots follow the table above.

All 43 M9 tests and 45 M8 tests passed with the trial inputs in place. The runtime suite passed 15 and skipped seven tied to earlier temporary meshes. Three M9 tests replay the temporary geometry and skip after cleanup. All 122 captures per package matched their commanded cameras. The review has 109 unique comparisons after collapsing 13 repeated entrance poses.

VGIN 2026 Q4 outlines and Q3 streets are CC0. USGS 3DEP from 27 December 2022 and NAD from 30 September 2026 are public domain. Overture Places from 18 November 2026 was used for local screening. The [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx) supplied EagleView obliques dated 26 March 2026 for visual reference only. Address pins and street order guided identification. No reference images were distributed or used as textures.
