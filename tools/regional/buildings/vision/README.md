# Reading façades from aerial and street photographs

27 December 2026 · Eight buildings from the [48-site development set](../catalog/README.md). Six houses and two shops, chosen for architectural variety and paired photographs. This is a feasibility test with known subjects. No city geometry or production assets changed.

## What we tested

One fresh Luna Low reader described the front in one pass. A local pipeline used [Grounding DINO Tiny](https://huggingface.co/IDEA-Research/grounding-dino-tiny) for boxes, [SigLIP](https://huggingface.co/google/siglip-base-patch16-224) for image classification and fixed layout rules. A separate Luna Low reader saw the same photos and the local suggestions and returned a single correction patch. No reader saw the addresses, reference answers, other source or rendered results. We ran each method once per final eight-photo batch, with no per-site tuning.

All three outputs went through the same R11 fitting and Manhattan components on isolated Blender test buildings. Each triple shares its own estimated frontage, lighting and two cameras. Colours from seven grayscale street views were ignored. Blank returns, simplified roofs, inferred doorways and stock finishes limit the resemblance of all three. A model can look plausible even when the reader knew little.

Independent Astra reviewers judged anonymous front and oblique renders in shuffled order, first for appearance without photographs, then for resemblance to the corresponding photograph. A separate reviewer saw paired grayscale direct-reader renders against the historical street photos. This last check favors the street input and shows what can be lost at sidewalk height. It cannot establish current conditions.

## Results

| Input and reader | Visible checks | Wrong / unknown | Exact rows | Inferred doors | Art wins | Likeness wins | Read time | Tokens excluding cache |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Aerial · Luna Low | 25/26 | 1 / 0 | 7/7 | 3 | 5 | 8 | 24.4 s | 5,477 |
| Aerial · local CV | 7/26 | 11 / 8 | 1/7 | 5 | 0 | 0 | 138.4 s | 0 |
| Aerial · CV + Luna | 22/26 | 1 / 3 | 6/7 | 3 | 1 | 0 | 158.9 s | 5,978 |
| Street · Luna Low | 32/32 | 0 / 0 | 8/9 | 0 | 5 | 7 | 21.7 s | 10,366 |
| Street · local CV | 17/32 | 9 / 6 | 2/9 | 2 | 0 | 0 | 102.8 s | 0 |
| Street · CV + Luna | 28/32 | 3 / 1 | 8/9 | 0 | 2 | 1 | 125.4 s | 7,012 |

Only outright wins count. Two aerial and one street art votes tied. Each method saw the same eight crops within a study. Street checks covered four selected characteristics per building. The aerial reviewer excluded six obscured or ambiguous items and counted three front dormers at 402 Hanover, where the street photograph shows two in full. The direct reader matched 24/25 aerial and 25/25 street checks when both references agreed. The borderline awning at 415 William accounted for the aerial miss. The score describes selected cues before fitting. It is not a percentage of whole-building accuracy.

Only **one aerial ground floor** could be counted in full. The other six scored aerial rows were upstairs. The row test counts door, passage and window groups in order, irrespective of spacing. A well-scored draft can still be a poor storefront. At 214 William, the reader recognized a shop, but the fallback filled the unseen lower row with an ordinary residential window, door and window.

In blind grayscale comparisons of the direct drafts, a reviewer with no references chose five street and three aerial designs. The aerial choices were 307 Caroline, 210 Princess Anne and 1307 Prince Edward. Another reviewer using the older street photographs chose all eight street drafts. Distinctive recessed entries, steps, porch openings and wide dormers drove the differences. The small selected sample and different photo dates limit extrapolation.

**Recommendation.** Start with the measured shell and one zoomed, correctly oriented oblique read by Luna Low. Preserve unseen details as unknown. Keep the existing procedural entrance when the door is hidden. Use a street reference selectively for storefronts, narrow attached fronts and occluded entries where a guessed layout would change the walk. Prioritize a shop-specific fallback and a porch landing aligned to its door. Skip this general detector as a required first step. It took longer, yielded fewer matches and did not consistently save tokens.

## Timing and usage

Times above cover the complete eight-image read. Local CV includes loading both models on six CPU threads. The warm image loops took 125.8 s for aerials and 90.0 s for streets. The assisted time adds 20.5 s or 22.6 s for a fresh review of the shared detections. The actual experiment ran detection once per batch. Initial environment setup took about 223 s. Each study took about one second for 24 mesh builds and checks, then 310 s and 326 s respectively for 48 Blender renders. The initial aerial selection and export took approximately 19 elapsed minutes including troubleshooting and overlapping work. Rechecking the pin and exposure added about six minutes. Manual sourcing dominates the reading time.

Tokens exclude cached input and include output plus tool interactions. The two final direct and two assisted passes together used 28,833 tokens excluding cache, 222,255 including cache. Model processing on the local CPU used no Codex tokens. See [the measured counts and review notes](results.json) for the input, cache and output breakdown. Through verification at 21:55 UTC the full team recorded 1,113,393 tokens excluding cached input. That includes 75,850 for four blind art reviews. Other costs include engineering, research, testing and the discarded aerial batch. Repeated long-session context accounts for 84,400,845 cached input tokens. The rounded weekly meter moved from 22% to 24% used. This snapshot excludes the final write-up and cleanup. It cannot predict a per-building weekly charge.

## Source handling and cost of collection

The [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.29553579&x=-77.45594988) supplied one March 2026 oblique per target. Use the coordinates with **Search by Address** and **Go**, check the vertical photo, then rotate to face the street wall, zoom to fit and compare nearby exposures. The pin is at ground level. At 210 Princess Anne the first oblique suggested the adjacent pink roof. The vertical view, other angles and a second westward exposure put the house correctly under the gray roof. We replaced that crop and reran all eight with fresh readers. The rerun gives no guarantee of repeatability. At 214 William other angles showed roofs without resolving the shaded doors.

[Oblique records](aerial_sources.json) and [street records](sources.json) identify the source, camera or page, date, crop and hash. The [historic district survey](https://www.dhr.virginia.gov/wp-content/uploads/2020/02/SP-271_Recon_Survey_Frederciksburg_HDExpansion_Area_2010_WMCAR_cost_share_Public_Report.pdf) was published in 2010 after 2006–09 fieldwork. The individual picture dates are unknown. No reference photos ship with the study or the game.

For a larger test, first check availability and permissible use of a small parcel-linked sample. The [city reassessment specifications, page 6, item 8](https://www.fredericksburgva.gov/DocumentCenter/View/21939/RFP-23-0304-General-Property-Re-assessment-FINAL-Released-September-2-20?bidId=#page=6) requested improved-parcel photography with exceptions. They do not establish complete coverage, public bulk export or reuse rights. [EagleView describes programmatic imagery access](https://www.eagleview.com/blog/developer-overview-the-geospatial-building-blocks-of-eagleviews-imagery-platform/). Access and terms for this region remain unverified. No bulk acquisition was attempted.

## Replay

Run `python -B tools/regional/buildings/vision/pilot.py` from the project root, then repeat with `--aerial`. Both use compact saved reader outputs. `--live` also requires the matching local crops and unblinded observations. `render_test.py` checks synthetic geometry. Use Blender 5.2 in background mode with `--python-exit-code 1 -P tools/regional/buildings/vision/render_studio.py --` and append `--study Saved/regional-rollout/Vision/oblique` for the aerial set. Append `--check` to validate without rendering. The optional local model trial uses `detect_setup.py` and `detect.py` with a separate Python environment. It is unnecessary for replay.
