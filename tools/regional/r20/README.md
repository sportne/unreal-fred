# R20 · Lighting and weather

## R20 final check

The 1 January 2027 [packaged city](../baseline/README.md#reviewed-package) `cb6ce7a58eaa72e4` starts dry in DX11. The regional map keeps manual exposure, weather-dependent haze, wider lamp pools and the extended approach distance. F10 offers Rain and Thunderstorm. The standalone Market Square map remains the startup map.

### GTX day and weather

[One continuous day](cycle.py) ran from noon through dusk, overcast night, rain, lightning, drying and dawn to noon again. The clock advanced for 481 simulated seconds after the initial controls. The weather choices were scripted while the sun kept moving. All 48 camera positions, sky and lamp states, film and puddle checks passed, including the cloud and day clock wraps. The two shelter probes were 703 Lee and 920 Caroline. The nine dry and wet pairs are 69 simulated seconds apart. Use the held [R20F comparison](#r20f--rain-and-streetlights) to isolate the wet treatment. These fixed 30 Hz samples test integration. They do not test sound or measure frame rate.

| GTX 1650 SUPER | Measured frames | Paced FPS | p95 ms | Worst ms | Over 20 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dry | 360 | 60.00 | 16.67 | 16.69 | 0 |
| Rain | 360 | 60.00 | 16.67 | 16.70 | 0 |

The [single paced run](gtx_timing.py) used 1080p TSR at 80% input, DX11/SM5, driver 617.24, overcast held constant, muted offscreen rendering and a 60 FPS limit. Each condition covered Caroline at dusk and night at 4.500 m/s and William at dusk at 1.500 m/s. Measured speeds include every elapsed frame in each two-second window. Dry came first for each time of day. The limiter fluctuated around 16.667 ms, with 369 of 720 samples strictly over that interval. This measures short-route pacing only. Spare capacity, longer sessions, thunderstorm timing and display presentation were outside this test.

### 703 Lee

The porch and the house use two [separate source outlines](../buildings/production/Arc/outcomes.json), VGIN 2311676 and 2311685. A stepped edge left a gap of about 25.5 cm above the door. An [estimated overlap](../blocks/expansion/bnfronts.py) seats the inside corner about 5 cm into the wall. Both ends and the columns stay fixed. [The saved mesh check](lee_porch.py) found 12 changed source triangles of 110,000. The two reduced levels still have 39,600 and 15,399 triangles. Screen thresholds, collision settings and material assignments survived a fresh load. The lower edge is continuous from below in DX11. In the original virtual shadow setting the sunlit wedge above the door is gone.

### 4090 virtual shadows

Keep DX11 with cascades as the installed profile. The [short diagnostic](queue_study.py) eliminated the warning by limiting the sun to two directional clipmap levels. This loses too much distant shadowing for a city that supports flight. Leave that setting in the test harness. The unrestricted virtual shadow configuration still has the queue warning.

The RTX 4090 tested the repaired two-map build `befb07def1b56225` at 2560 × 1440 native TSR in DX12/SM6. Each configuration used one new process, 1,603 recorded frames, eight fixed cameras in clear noon light and a separate GPU pass check. These fixed steps are diagnostic, with no performance claim. Watch bit 0 of `OVERFLOW_FLAGS`. UE 5.9 logs only the first occurrence. In the control, 42 flagged samples occurred together at the start and 13 more were grouped near cuts. The shader processes excess page-marking work inline. This can cost time, and is separate from exhausting the physical shadow page pool. No other overflow flags appeared.

| Trial | Flagged samples |
| --- | ---: |
| Full range, original settings | 55 |
| Non-Nanite batching off | 55 |
| Directional resolution biases at zero | 52 |
| First level 11, 13 or 15 with normal range | 48, 46, 32 |
| Non-Nanite coarse pages excluded | 55 |
| Uncached with small casters retained | 1,428 |
| First level 11, last level 12 | 0 |

**Blind review.** Opus 5.6 at high effort examined 26 independently shuffled pairs, including close crops. The repaired porch won all five before/after views. Across eight shadow-setting pairs the reviewer preferred full range in four, limited range in one and tied three. The clearest loss was on Lafayette, where trees lost their ground shadows. The skyline looked flatter and a porch fascia showed stippling. Stair railings were a tie. The shop reflections and sheltered porch read well. Remaining concerns include weak light on the William landing and plaza, too little wet contrast on pale slabs and some puddles that read as stains. The lightning brightened the scene plausibly for a flash. The review covered stills.

**Checks.** [final_gtx.py](final_gtx.py) separates the GTX installation, photos and single paced timing run. For approved reference work only, [shadow_check.py](shadow_check.py) uses a temporary dual-target cook and the existing reference playtest location. Compare `vsm` and `near` on the same package. Recheck the retrieved files with `report` before retiring the experiment.

## R20G · Renderer comparison

**Keep the city on DX11.** If we introduce a high-end option, prefer DX12 with virtual shadow maps (VSM) for direct sunlight. The effect was small in rain and at night. No renderer setting, startup map or installed shader target changed. R20F's extended streetlight reach is active. The city opens dry and offers Rain and Thunderstorm in F10.

The 1 January 2027 Windows Development trial used package `951599db6a2a2d9d`, an i9-14900KF, RTX 4090, driver 621.47 and native 2560 × 1440 TSR. The [dual-target cook](../r185/cook_sm6.py) contained the same two maps and 4,645 cells as the working game. All three cases used the same package, classic meshes, screen-space reflections and no Lumen or hardware tracing. The [R18.5 stationary comparison](../r185/renderers.md) explains that choice.

| Renderer | Paced FPS | p95 ms | Worst ms | Frames over 20 ms | Peak local memory sample |
| --- | ---: | ---: | ---: | ---: | ---: |
| DX11 / SM5, cascades | 59.99 | 16.68 | 17.50 | 0 | 4,017 MiB |
| DX12 / SM6, cascades | 60.00 | 16.68 | 16.77 | 0 | 3,937 MiB |
| DX12 / SM6, virtual shadows | 60.00 | 16.68 | 16.79 | 0 | 4,587 MiB |

Each case used seven two-second windows, 840 measured frames in one process. Caroline, William and Lafayette were sampled at clear dusk and in overcast rain at dusk. Caroline also ran in night rain. Travel measured 4.497–4.500 m/s, 1.500 m/s and 89.993–89.999 m/s respectively. The limiter fluctuated around 16.667 ms. Counts strictly above that threshold were 459, 451 and 449. All frames including 22 level additions per case contribute. Initial teleports, warmup, photography and the final clear-noon GPU profile are separate. The local memory budget was 23,370 MiB throughout. Four DX11 and two samples in each DX12 arm lacked memory readings. These short capped samples establish pacing on this hardware only. They cannot measure uncapped headroom or longer-session stability.

**Review.** In 18 independently shuffled triptychs, the blind Opus 5.6 reviewer preferred virtual shadows at all four noon sites and four of eight clear-dusk sites. The other ten were ties, including every wet view. At Lafayette the extra shade on distant buildings also reduced color separation. At Market Square, the William stair shadow and the rail posts read more clearly. The [Caroline approach](renderer_trial.py) barely changed between the two DX12 settings. Over 60 frames, an average 0.23% of pixels differed by more than 10 of 255 brightness levels at dusk and under 0.001% in rain.

**Follow-up.** The startup queue warning and notch above the door at 703 Lee led to the [final shadow check](#4090-virtual-shadows).

**Test method.** After the experimental cook, use [renderer_trial.py](renderer_trial.py) with `dx11q base vsm` to check the plans offline. Use `--photos` for fixed-step images. For an authorized run add the reference host and use `--install` only for the first process group. Without a host, `--check` verifies local results. The original DX11 and DX12 photographic launches advanced extra camera poses before photography. Their uncapped timing was discarded. All reported motion timing comes from separate real-time runs with `t.MaxFPS 60`, verified elapsed speed, per-frame camera checks and no screenshots. A noon GPU profile confirmed the actual renderer passes. Compare settings within each weather condition since overcast also changes lighting.

## R20F · Rain and streetlights

The 1 January 2027 regional Windows Development build `301ed92f3e8ef47a` starts dry with the wider R20E pools. Use [F10 → Weather](../../../Plugins/FredDevMenu/README.md) to select Rain or Thunderstorm. Both hold the existing overcast sky. Leaving the storm for rain cancels lightning and thunder while retaining wet surfaces. Select Overcast to watch drying with the same sky. Market Square Main keeps its previous behavior.

**Approaching lamps.** The old selector ran out of its eight lights even inside its 65 m radius. The [new regional selector](../../../Plugins/FredLighting/README.md#street-lamps-and-haze) reaches 85 m and allows 24 lights, fading according to distance and nearby demand. On the same six-second Caroline approach at 4.5 m/s, the next curb lamp and one across the street first contributed on frames 19 and 91 of the R20E capture. Both were already lit at the start of the R20F capture, at 100% and 97.6%. The largest one-frame change in any lamp's fade weight fell from 10 to 1.64 percentage points at 30 Hz. A blind reviewer preferred the early illumination across the street. The route checks these two lamps. Different fixture density, streaming and gaps between pools can still affect other streets.

**Rain.** The first blind review distinguished the wet image in all 18 pairs. Reflections worked best at dusk and around shop windows. The reviewer flagged dark puddles, pale sheen, apparently dry crossings and streaks beneath a porch. We reduced puddle contrast, roughened the film, added wet crosswalk paint, dampened the William stair risers, raised the estimated Lee porch cutoff and strengthened the streaks. The [material list and shelter bounds](../../../Plugins/FredLighting/README.md#regional-rain) are explicit. The effect covers matching paving across the region. Grass, roofs, water flow, splashes and automatic shelter detection are outside this test.

**Thunderstorm.** A stationary dusk recording at MS01 used the packaged game with deterministic audio at 24 Hz. A single flash peaked at frame 35. The game reported active thunder at frame 77. The preview pairs these frames with the same first strike synthesized offline. Returning to Rain removed the storm layer. Switching to Overcast between lightning and thunder canceled the pending sound. Reset restored dry materials and stopped precipitation. The lightning is a glow across the scene, with no bolt geometry or indoor shadowing.

**Independent review.** In the final blind comparison, Opus 5.6 identified all three settings at all 18 sites, including MS01–MS06. It rated the storm most convincing and saw a dry porch at 703 Lee. The reviewer still found weak sheen on concrete, painted crossings and stairs, hard puddle edges and uneven reflections near lamps. Some exposed drops overlap shop windows from the camera's perspective. The images alone cannot tell whether they are inside an entrance. Keep both showers optional. The MS01 drying check found a damp film before pooling and after drainage, with all 584 temporary material overrides released by the last frame.

| Overcast night at 1080p, DX11, TSR at 80% | Mean frame (ms) | 95th percentile (ms) | FPS |
| --- | ---: | ---: | ---: |
| Eight slots, dry | 9.69 | 11.20 | 103.22 |
| Extended reach, dry | 9.69 | 10.87 | 103.25 |
| Extended reach, rain | 9.75 | 11.25 | 102.62 |
| Extended reach, thunderstorm | 9.82 | 11.34 | 101.82 |

The GTX 1650 SUPER stayed below 16.67 ms on all 2,400 scored frames. Each setting had 100 settled frames at six street cameras. The first three used balanced orders. The storm ran last in one continuous sequence. Timing excludes sound, storm startup and route streaming. These small differences give no evidence of a large frame cost at these locations.

Use [weather.py](weather.py) with `plan`, `bench`, `photos` or `motion` followed by a short run label. Use `--replace PREVIOUS` for the installed GTX package. The offline checks are `score`, `verify` and `frames`. The final label was `f21`. The motion comparison reused clear and dry clips from `f20` (`02c053a9`, same lights) and the R20E wider-pool control. Use `--wet-only` for the revised rain clip. No movement benchmarks were needed.

## R20E · Night lighting

**Adopted.** The regional city starts with wider lamp pools (`Fred.Night 1`). Extra sky fill remains optional. On Caroline, two curb lanterns are about 27 m apart. Even the wider 11.5 m pools leave a dark gap. At the William Street stairs, the building beyond the landing gains more light than the lower treads. A local source at either location should follow fixture evidence.

**Independent review.** Opus 5.6 high compared 17 shuffled sets of three images, each panel at 960 × 540. Both wider versions were preferred together in ten views. Five tied, including the sunset trees, the shaded door and shutters on Lee at dusk and the noon control. The two alley views split weakly between the wider options. A separate blind review of 16 sampled moments on Caroline also preferred both wider options, with a slight lean toward the cool fill. The reviewers flagged weak light from windows onto nearby pavement, dark ground near the alley and blue shadows. The warm walls at MS01 and Lee have real sources in the model, with a roadway arm behind the MS01 camera and two off to the right on Lee. These lights cast no shadows, so spill through walls is still possible.

**Verification.** The three versions matched on fixture positions and fade weights at all 17 cameras and across 180 frames each on Caroline. The largest per-frame change in a fixture’s fade weight was 0.10 at 30 Hz, consistent with the existing fade speed. The fixed exposure stayed at 1.0. These checks can detect sudden source reassignment. Sampled images can miss brief flicker. All versions disabled lamp light and sky fill at noon.

The 1 January 2027 Windows Development package `18c64f3cca86ea01` uses the new regional haze by default. The [night controls](../../../Plugins/FredLighting/README.md#night-lighting-experiment) compare the same eight available light slots and existing fixture positions. The nearest roadway lens is about 15.3 m from the foot of the William stairs. Increasing its radius from 13.9 to 20.5 m while lowering its peak tests whether the steps read more clearly without making the nearest surfaces too bright. Mode 2 also adds cool light from the sky to shaded areas.

| Mode | GTX 1650 SUPER at 1080p, DX11, TSR at 80% | Mean frame (ms) | 95th percentile (ms) | FPS |
| --- | --- | ---: | ---: | ---: |
| 0 | Existing lamps | 9.56 | 10.96 | 104.60 |
| 1 | Wider pools | 9.71 | 11.53 | 102.99 |
| 2 | Wider pools and cool sky fill | 9.74 | 11.35 | 102.65 |

The [six stationary night views](night_views.py) cover the stairs, the alley, three points on Caroline and a residential row on Lee. Each order ran once, with 100 settled frames per setting and location. All 1,800 scored frames took less than 16.67 ms. The small difference between modes 1 and 2 is inconclusive in one run. This test measures these street views only.

Use `--night` on the [stationary commands](#repeating-the-comparison) and [transition.py](transition.py). The January label was `e20`. Keep the original camera, contact shadows and ambient settings. The harness checks that the city starts with `Fred.Air 1` and compares lamp positions and fade weights. The six-second Caroline camera sweep travels 26.85 m at 4.5 m/s along an estimated pavement grade. This lighting comparison runs separately from timing and collision tests.

## R20D · Atmosphere

**Decision.** The regional city now starts with `Fred.Air 1`. It keeps the first 70 m clear and adds depth to the skyline as weather and daylight change. Cloud shadows remain optional. The moving sky follows the camera while its projected shadows stay anchored to the city, so their alignment is approximate. The existing directional fade stays in place and volumetric fog is off. The original Market Square map is unchanged.

The R20A–C results below predate this change. Their original games used the equivalent of `Fred.Air 0`. A new comparison in the current regional package inherits mode 1 unless it explicitly sets the atmosphere.

**Still review.** An independent Opus 5.6 high reviewer compared 16 shuffled grids of six versions at 832 × 468 per panel. The two options with stronger height haze were the top pair in six views, including the far bank, downtown, upper islands, clear weather, sunset and full overcast. The river crossing slightly favored volumetric fog and cloud shadows, with low confidence. Nine views tied, including all six Market Square cameras. The 96 original 1080p frames were captured at matching game times. The haze separates distant trees and buildings while preserving the bridge deck and nearby brickwork.

Carry the nearly black foreground trees at sunset and weak streetlamp coverage on Caroline into R20E. The reviewer also flagged streaked clouds, weak reflections beneath the bridge, a possible misplaced sunset reflection and repeating shingles on broad downtown roofs. These are shared observations, independent of the choice of atmosphere.

**Motion.** A second blind Opus review found no clear preference at 16 sampled moments per comparison. Cloud shadows moved subtly. In the six-second fixed view only 0.18% of pixels showed a change in the cloud effect greater than five brightness levels out of 255 from start to finish. At the same game times the wider fade still showed dark patches forming on roofs and by the alley during the flight. In each of the 180 frames fewer than 0.5% of pixels differed from the R20C control by more than five levels. The cause remains open. Sampled review can miss brief shimmer.

The 1 January 2027 [regional game trial](../../../Plugins/FredLighting/README.md#atmosphere-experiment) uses Windows Development package `bf20d850351bc9e6`. Six [stationary views](air.py) cover the deck of Chatham Bridge, the river crossing, the downtown roofs, the upper islands, William Street and the Market Square stairs. All were timed at partly cloudy noon, when the sun can cast cloud shadows. The original ambient light, exposure and contact shading were held fixed.

| Mode | GTX 1650 SUPER at 1080p, DX11, TSR at 80% | Mean frame (ms) | 95th percentile (ms) | FPS | Frames over 16.67 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | Current lighting | 10.99 | 14.23 | 90.98 | 0 |
| 1 | Weather-dependent haze | 11.04 | 14.47 | 90.56 | 2 |
| 2 | Moving cloud shadows | 11.02 | 14.26 | 90.72 | 0 |
| 3 | Volumetric fog | 12.23 | 15.70 | 81.74 | 13 |
| 4 | Wider fade at the far edge of sunlight shadows | 11.08 | 14.43 | 90.27 | 3 |
| 5 | Haze and cloud shadows | 11.02 | 14.30 | 90.78 | 0 |

Each mode contributed 100 frames per camera, occupying each position in the order once. No scored frames overlapped level loading or placement. All frames over 16.67 ms came from the downtown roof view, where volumetric fog lowered the average from 72.7 to 64.8 FPS. The other differences were under 1% in a single comparison. The weather preset stayed fixed while the painted clouds drifted, so individual timing windows saw different parts of the cloud field.

Use `--air` on the [stationary commands](#repeating-the-comparison) and [transition.py](transition.py). The January label was `d20`. Compare the cloud effect with its fixed-camera control. The clear-noon flight with the wider fade uses the original R20C control from `c20` on the [same camera path](shadow_walk.py). Each clip advances at a fixed 30 Hz. The stills and motion are separate from the performance test.

## R20C · Shadows

**Recommendation.** Keep the current settings. In a blind review of 15 shuffled grids by Opus 5.6 high, both variants with sun contacts were preferred at the steps of 719 Lee and the post base of 713 Lee. Both variants with stronger ambient occlusion had a slight advantage at the door of 703 Lee. The remaining 12 cameras tied, including MS01–06. Five comparisons used full-resolution crops, ten used scaled frames. The pole on Lee still meets the grass abruptly.

**Long views.** A second blind review of 20 sampled moments found no winner. All four flights show shadows strengthening close to the camera, particularly beside the alley at the start, across the gray roof on the right around 1.2–2.1 s and near the trees by the crossing around 4.8–5.7 s. The effect is also visible in the original captures. No clear new hard edge stood out. The samples cannot rule out brief shimmer. Check directional shadow range and fade separately from contact shading before changing the GTX profile. Broad repeating shingles and featureless roofs also affect the aerial view.

The [shadow controls](../../../Plugins/FredLighting/README.md#shadow-experiment) separate ambient occlusion at nearby surfaces from short contact shadows cast by the sun. The 1 January 2027 trial uses Windows Development package `400a37fd5d83ea77`, the original manual camera and the ambient cubemap off. The startup map is unchanged.

| Mode | Clear noon, GTX 1650 SUPER | Mean frame (ms) | 95th percentile (ms) | FPS |
| --- | --- | ---: | ---: | ---: |
| 0 | Current lighting | 10.58 | 13.95 | 94.55 |
| 1 | Near occlusion, intensity 0.70, fade width 70 m | 10.60 | 14.07 | 94.35 |
| 2 | Sun contacts, 12 cm world space at half strength | 10.77 | 14.24 | 92.83 |
| 3 | Both effects | 10.79 | 14.21 | 92.65 |

Each setting ran for 100 measured frames at each of [eight stationary cameras](shadow_views.py) with DX11, TSR and 80% input resolution at 1080p. Each mode occupied each position in the order twice. No levels loaded or finished placement in the scored windows. Three frames exceeded 16.67 ms, all in the combined downtown roof view, peaking at 18.16 ms. Near occlusion alone changed timing by roughly 0.02 ms, too little to distinguish from noise in a single run. Contact shadows cost about 0.20 ms and lowered average FPS at all eight cameras. The camera mix differs from R20B.

Use `--shade` on the [stationary commands](#repeating-the-comparison) and on [transition.py](transition.py) with the same label. The January label was `c20`. The [downtown flyover](shadow_walk.py) advances 60 cm per fixed 30 Hz tick at a constant heading. Compare its six seconds of motion separately from timing. The flight uses 960 × 540 per view, so check fine edges on the full-size stills.

## R20B · Exposure and grading

**Decision.** Retain the original manual camera. The new settings opened up shaded entrances but dulled some brick and sunlit trim. In a blind Opus 5.6 high review of 15 shuffled triptychs, nine tied. All six weak preferences favored the right-hand image, split between original (3), graded manual (2) and adaptive (1). Position bias is plausible. A separate blind review of 20 sampled moments from the walk leaned toward the original for brick contrast and white lettering. Neither review supports changing the city default. Check dark doors and shutters separately in the night pass.

The histogram responded smoothly over this path. Reported exposure moved from 1.148× to 0.920× relative to manual. The adaptive image averaged about seven levels brighter in shade and five darker in sunlight on an 8-bit scale than the graded manual view. The difference changed by at most 0.68 levels between consecutive frames. This whole-frame measure cannot exclude local flicker.

The 1 January 2027 trial in Windows Development package `c2eca686d6766ebc` keeps the ambient cubemap off. It tests the same 15 still views as R20A. Each view has at least three seconds to settle. Use [the plugin controls](../../../Plugins/FredLighting/README.md#exposure-and-grading-experiment) in the regional game. The startup map is unchanged.

| Mode | Noon settings | Mean frame (ms) | 95th percentile (ms) | FPS |
| --- | --- | ---: | ---: | ---: |
| 0 | Original manual, film slope 0.88, toe 0.55, shoulder 0.26 | 9.58 | 11.61 | 104.42 |
| 1 | Manual, slope 0.85, toe 0.52, shoulder 0.275 | 9.62 | 11.77 | 103.91 |
| 2 | Same curve as 1, histogram metering from −0.20 to +0.12 EV | 9.66 | 11.74 | 103.51 |

These are GTX 1650 SUPER results from six stationary positions at clear noon with DX11 and TSR at 80% of 1080p. All six orders were represented. None of the 1,800 scored frames exceeded 16.67 ms. The differences are below 1% in a single comparison. Both alternatives fade toward the original manual look at dusk. By night, even mode 2 uses manual exposure.

Use `--grade` on the [stationary commands](#repeating-the-comparison) for R20B. The separate [transition capture](transition.py) takes `collect` or offline `verify` and the same installation label. It follows the [William Street camera path](walk.py) at a fixed 30 Hz in each mode, with 960 × 540 images for motion review. The schedule simulates a 6.66 m walk with a turn toward the Visitor Center. It measures neither collision nor real-time travel performance. The January run used `b20`.

## R20A · Daylight in the shade

The [regional lighting plugin](../../../Plugins/FredLighting/README.md) adds an optional warm fill from below. It generates a 16 × 16 cubemap with five mip levels at runtime. This approximates light reflected by warm ground. The same light reaches every neighborhood, regardless of the actual ground color or distance to walls. It can also affect shiny surfaces. The original startup map is unaffected.

On 1 January 2027 the Windows Development package `5c18f1f6f0f3abc3` used the R19 city with three settings. The control keeps the extra pass off. Clear noon intensity is 0.12 for gentle and 0.30 for strong. The effect weakens under clouds and at dusk and switches off at night. All three use the same manual exposure.

### GTX 1650 SUPER

At 1080p DX11 with TSR at 80% input, the [stationary schedule](ambient.py) compared all six orders of the three settings across six views at clear noon. Each setting contributed 100 settled frames per view. Photography ran separately. There were no scored level loads or frames over 16.67 ms. These numbers describe the selected street views only.

| Setting | Mean frame (ms) | 95th percentile (ms) | FPS |
| --- | ---: | ---: | ---: |
| Off | 9.60 | 11.72 | 104.13 |
| Gentle | 9.82 | 12.07 | 101.81 |
| Strong | 9.81 | 12.05 | 101.91 |

The added pass cost about 0.21 ms. The difference between strengths was too small to use in choosing one.

### Visual decision

Keep the R19 lighting as the default. On the two covered entries and at 719 Lee, gentle fill showed more wood grain without making the underside of the roof look sunlit. The wider Lee Street row had stronger form with the original lighting. The strongest setting flattened the porches.

An independent blind review by Opus 5.6 high compared 15 shuffled triptychs. Gentle fill won those three close views. The original won the wider row. Eleven were practical ties, including all six Market Square views. The review used reduced stills. The 1080p captures showed a visible lift on the shaded alley brick, but both night controls remained effectively unchanged. This test did not evaluate motion or adaptation.

For R20B, start with the cubemap off and keep manual exposure as the reference. Compare the gentle setting again only if the covered entrances remain too dark. Check that bright siding, glass and sky retain detail.

### Repeating the comparison

Use [ambient.py](ambient.py) from the project root with the [packaged city](../baseline/README.md#one-local-game-two-maps). The `plan` action checks the camera schedule offline. For a new run use `bench` with a fresh label and `--replace` followed by the current GTX installation label. Use `photos` with that same fresh label only after the benchmark. The `score` and `verify` actions recheck existing timings and images offline. The January run used `a20`. The [view list](views.py) sets the clock and weather for each image after the initial clear-noon setup.
