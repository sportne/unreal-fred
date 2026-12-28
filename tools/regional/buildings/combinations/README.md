# M10 · Combining house features on Lafayette

28 December 2026 · [Roadmap](../../../../REGIONAL_BACKLOG.md) · [M9 baseline](../rehearsal/README.md) · [Per-site votes and measurements](assessment.json)

**Keep the combinations for supervised use. Defer broad production.** Both reviewers found 19 of the 26 ordinary homes recognizable from the notes and better than their regional versions (73%). That is two homes below the 21 needed for 80%. The four central peaks and both linked-front replacements are worth carrying forward. Check the same fixed rules on a new block with one structured reading per site before making a regional decision. This experiment changed no production assets.

## What changed

We repeated the same [34 sites](../rehearsal/block.json) using the [M9 observations](../rehearsal/observations.json), site surveys and street routes. The team translated nine existing readings into additional [categorical cues](cues.json). Those are estimates based on the notes, scan and inventory. No new photography or hand-modeled replacements entered the trial. The generator cuts openings, checks support and fits the roof planes. It never switches geometry by address. This is a development set, so success here does not establish performance on a new block.

| Combination | Lafayette Boulevard | Evidence and limits |
| --- | --- | --- |
| [Cross gable](peaks.py) on a side gable | 820, 818, 816, 814 | All four gain a peak. Three gain a pair of inset lights. The host pitch controls the join. |
| Hip dormers and stacks | 910, 906, 824, 702, 658, 654 | Two single dormers and five chimneys. Widths, setbacks and stack positions are estimates. Some are hidden from the street. |
| [Glazed and stacked porches](porches.py) | 826, 822, 810, 702 | Includes a shed over a front room, a partial sunroom, a steep metal roof over an upper gallery and an open two-story porch. The enclosure at 810 is inferred. The low street wall at 912 could not support an upper gallery, so the earlier fit remains. |
| [Porch returns and projecting rooms](wings.py) | 910, 700, 670 | The low L at 910 became a porch return. The tall linked piece at 670 became a two-story bay with a hood and paired sash. Its lower left extension is still simplified. The offset and stepped hip at 700 are estimates. |

These combinations overlap on some houses. Fifteen of 27 replacement meshes changed. Twelve remained byte-identical. Four unaddressed structures, one warehouse and two houses with grade or neighbor conflicts kept their regional models. Twenty-six sites meet the existing ordinary-home proxy, including the two residential holds. All three visible entrance sides and 26 floor counts recorded for the fitted houses stayed the same. Three cases provide little evidence of entrance accuracy elsewhere. Other door positions remain estimates.

### How much came from the existing inputs?

We ran the same replay and mesh export a second time in memory, passing an empty set of extra cues to `replay`. It held the same seven sites, kept all 27 ground approaches and produced 56,512 triangles in 5.22 seconds. These meshes were checked by hash. The Unreal comparison used the complete settings.

- Seven changes followed the existing structured M9 fields exactly. Those were the four cross gables and the three houses that gained only a chimney.
- Three houses gained some features from those fields. At 910 the porch return needed a new cue. At 906 the dormer color needed one. At 702, the chimney appeared but the stacked porch required another cue.
- Five houses changed only when the additional porch or projection fields were supplied. Twelve other meshes stayed identical to M9 in both runs.

This is a test of reusable geometry and the value of recording those features explicitly. Someone still needs to identify the cues. No one adjusted meshes by hand.

## Independent review

Astra and Claude Opus 5.6 at high effort reviewed paired GTX images with independently shuffled sides. They rated each street view, then each centered front, then compared the revised fronts to the earlier R8i images from the M9 review. Only after voting did they see the original written aerial notes and judge each side for approximate likeness. This measures agreement with those notes. It cannot establish resident recognition.

| Blind comparison | Both M10 | Both M9 | Both tied | Split |
| --- | ---: | ---: | ---: | ---: |
| Street stops | 9 | 0 | 7 | 1 |
| Changed fronts | 9 | 2 | 3 | 1 |
| Unchanged fronts | 0 | 0 | 12 | 0 |

- All four central gables, both dormered houses, the enclosed front at 826, the double porch at 702 and the wing at 670 won both votes. Replacing the two obstructions helped at 910 and 670. Neither reviewer preferred the three chimney-only changes. The projecting bay at 700 divided opinion. They split at the ninth street stop over the cream gable against white walls.
- We used one correction round. The first blind panel favored the open porch at 822 and split on the dormer at 906. We moved the glazing 36 cm behind the posts, divided the panes, returned the rail into the wall and lowered the dark dormer by 73 cm. Only those two meshes changed. A fresh Astra reviewer and a separate Opus session preferred the lower dormer. The open M9 porch still won both votes.
- At 810 and 822 the reviewers agreed that M10 better matched the notes, yet both preferred M9 visually. At 810 the broad windows looked heavy over thin posts. At 822 the lower window group competed with the railing. The first panel had preferred the same 810 mesh, so the reversal shows some reviewer variability.

**Same-panel comparison.** Of 26 ordinary sites, both reviewers found 9 M9 and 20 M10 matches. Eleven additional ordinary homes passed for likeness and no house lost that agreement. Both preferred M10 over the regional version at 23 of 26. Nineteen passed both checks. Seven fell short. The two holds were 812 and 808. The remaining issues were the ridge at 824, extension at 804, window and shutter treatment at 714, stepped cornice at 700 and the upper window band at 656. Only three ground entrance sides could be checked.

**Historical comparison.** M9 recorded 11 of 26 passing both checks with its original panel. The result moved to 19 in M10. Some votes changed even on identical geometry. For example, 409 Willis gained agreement and 804 and 714 Lafayette lost it. Use the paired likeness counts to judge the effect of the generator. The R8i comparison used the original M9 baseline captures, with no new R8i benchmark.

## Integrated checks

In the test level, the four regional batches replace 43 near owners including 16 linked pieces. Two of these replace the obstructions at 910 and 670. The 27 fitted meshes increased from 55,438 to 58,465 triangles and 65 to 71 material sections. The palette stayed at 25 finishes and the package grew by 0.25 MiB. Subtracting 267 retired triangles from those two earlier pieces gives a net change of 2,760 triangles. Five earlier upgrades and the distant representations were preserved.

The Unreal probe checked 461 window openings, 481 remaining neighbors, 236 tree colliders and all 27 ground doors. We checked the upper door at 702 against its supporting deck separately. All 60 packaged player round trips reached an exterior door and returned. Each speed (1.5 and 4.5 m/s) covered 24 sidewalks, three yards and three additional street starts. Interiors were outside the test.

All 5,339 spatial actor assignments were preserved. The production inputs, R8i source and R8i package passed the final hash audit. Each build recorded 144 matching camera poses, yielding 131 distinct comparisons. The largest mean absolute channel difference in the six Market Square controls was 0.038 out of 255. A fresh cook of M9 reproduced all 109 original review views within a mean of 0.73 per channel in every compressed image.

With temporary inputs available, 26 combination tests, 43 M9 tests, 45 M8 tests and 15 runtime tests passed. Seven older runtime cases lacked prior temporary fixtures and skipped.

### GTX 1650 SUPER

Packaged Windows Development, Unreal 5.9, DirectX 11, Epic, R8i shadows and 100% TSR at 1920 × 1080. Each route used 240 camera positions at 30 simulated poses per second with uncapped rendering. Results are medians of three runs measuring the middle 220 positions. Counts over budget sum all 660 measured frames. We measured a fresh M9 first, then the initial M10, then the corrected M10 in the same playtest directory.

| Camera | M9 FPS | M10 FPS | M9 p95 ms | M10 p95 ms | Frames over 16.67 ms, M9 → M10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sidewalk at 1.5 m/s | 82.21 | 82.00 | 13.03 | 12.93 | 2 → 0 |
| West at 15 m/s | 84.78 | 84.61 | 12.57 | 12.60 | 0 → 0 |
| East at 15 m/s | 79.20 | 78.64 | 13.45 | 13.47 | 0 → 1 |
| Overhead at 39 m | 78.35 | 78.08 | 13.61 | 13.70 | 0 → 2 |
| Inbound at 90 m/s | 53.86 | 53.83 | 22.96 | 22.07 | 633 → 632 |

All four local routes exceeded 60 FPS on both packages. The fast approach still missed the target in both. No measured frame exceeded 33.33 ms. Median draw calls rose by about 6–16 locally. Peak reported GPU usage varied between launches and reached 1,557 MiB in M9 and 1,546 MiB in M10. One block does not predict regional cost.

## Cost

Through 14:15 UTC, the rounded weekly Codex meter moved from 20% to 22% used (2 points). That averages 0.059 points per site, 0.077 per ordinary home and 0.105 per ordinary home that passed both checks. The estimate is close to the 0.10-point goal. The shared, rounded meter is too coarse to confirm that target. This includes new tooling, two builds of M10 and the repeat of M9. It excludes the original work of gathering the M9 evidence. The result cannot establish what the next block will cost.

| Scope | New input | Output | Cache reads | New input + output |
| --- | ---: | ---: | ---: | ---: |
| Astra total | 1,149,193 | 160,827 | 81,578,124 | 1,310,020 |
| Feature implementation | 455,523 | 68,341 | 19,678,312 | 523,864 |
| Independent review and technical checks | 220,778 | 10,125 | 4,122,379 | 230,903 |
| Coordination, integration, GTX and reporting | 472,892 | 82,361 | 57,777,433 | 555,253 |
| Opus 5.6 high | 144,912 | 17,387 | 84,015 | 162,299 |

The three Astra categories subdivide the total. New input includes cache writes. Cached reads are separate. Output already includes reasoning. The four successful Opus calls use a separate allowance. One attempt hit the five-hour limit with no tokens reported.

Elapsed time was 83.6 minutes including the wait for the Opus reset. Six Astra workers spent 43.0 active minutes in parallel with coordination. Opus reported 165 seconds of successful calls. With the M9 inputs ready, the final procedural replay and export took 6.47 seconds.

## Recheck

1. Follow [the M9 instructions](../rehearsal/README.md#running-the-trial-again) through its snapshot. Record baseline flights and stills on the GTX. Keep its temporary generated descriptions and views available.
2. Run `python -B tools/regional/buildings/combinations/run.py`. It checks the original signatures, replays the extra readings, verifies unchanged ground approaches, checks replacement ownership and exports to `Saved/regional-rollout/M10`.
3. In the original M9 profile run `python -B tools/regional/buildings/rehearsal/stage.py restore`. Set `$env:FRED_LAFAYETTE='M10'` in that shell. Repeat the M9 install, verify, probe, cook, snapshot, walk and audit commands using the same M9 scratch project and the new M10 manifests. For a further M10 revision restore in the M10 profile before reinstalling. Clear the variable after the trial.
4. The standard flights and cameras still work with [bench.ps1](../wolfe/bench.ps1) and [results.py](../runtime/results.py). The extra diagnostic angles were for this review. Run `python -B -m unittest discover -s tools/regional/buildings/combinations` for the new tests. The integrated replay checks use generated local inputs when present.

The [M9 sources and permissions](../rehearsal/README.md#running-the-trial-again) still apply. The city viewer supplied oblique views dated 26 March 2026 for visual reference. Only written observations and estimated parameters were carried forward. No city imagery was redistributed or applied as a texture.
