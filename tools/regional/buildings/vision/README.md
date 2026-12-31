# Reading façades from aerial and street photographs

27 December 2026 · Eight buildings from the [48-site development set](../catalog/README.md). Six houses and two shops, chosen for architectural variety and paired photographs. This is a feasibility test with known subjects. No city geometry or production assets changed.

**Start with a measured shell and one correctly oriented oblique.** Leave unseen details unknown. Retain a procedural door when the entry is hidden and seek street views for shops, narrow attached fronts and obscured entrances. At 214 William a shop classification left the unseen display bays and entrances looking residential.

## Evidence and limits

Direct Luna Low readings won all eight aerial and seven street likeness comparisons against a local detector and detector-assisted reading. The local pipeline combined [Grounding DINO Tiny](https://huggingface.co/IDEA-Research/grounding-dino-tiny), [SigLIP](https://huggingface.co/google/siglip-base-patch16-224) and fixed rules. It took longer and missed more visible features. [Results](results.json) distinguish cue accuracy, inferred doors, art and likeness.

Only one complete ground-floor row was visible from above. On 25 visible cues where both sources agreed, the direct reader matched 24 from the air and 25 from street photos. A reviewer comparing the direct drafts against the older street photos preferred all eight street versions. The different dates and selected buildings limit transfer to other sites.

## Sources and permissions

The [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.29553579&x=-77.45594988) supplied one March 2026 oblique per target. Use the coordinates with **Search by Address** and **Go**, check the vertical photo, then rotate to face the street wall, zoom to fit and compare nearby exposures. The pin is at ground level. At 210 Princess Anne the first oblique suggested the adjacent pink roof. The vertical view, other angles and a second westward exposure put the house correctly under the gray roof. We replaced that crop and reran all eight with fresh readers. The rerun gives no guarantee of repeatability. At 214 William other angles showed roofs without resolving the shaded doors.

[Oblique records](aerial_sources.json) and [street records](sources.json) identify the source, camera or page, date, crop and hash. The [historic district survey](https://www.dhr.virginia.gov/wp-content/uploads/2020/02/SP-271_Recon_Survey_Frederciksburg_HDExpansion_Area_2010_WMCAR_cost_share_Public_Report.pdf) was published in 2010 after 2006–09 fieldwork. The individual picture dates are unknown. No reference photos ship with the study or the game.

For a larger test, first check availability and permissible use of a small parcel-linked sample. The [city reassessment specifications, page 6, item 8](https://www.fredericksburgva.gov/DocumentCenter/View/21939/RFP-23-0304-General-Property-Re-assessment-FINAL-Released-September-2-20?bidId=#page=6) requested improved-parcel photography with exceptions. They do not establish complete coverage, public bulk export or reuse rights. [EagleView describes programmatic imagery access](https://www.eagleview.com/blog/developer-overview-the-geospatial-building-blocks-of-eagleviews-imagery-platform/). Access and terms for this region remain unverified. No bulk acquisition was attempted.

## Replay

Run `python -B tools/regional/buildings/vision/pilot.py` from the project root, then repeat with `--aerial`. Both use compact saved reader outputs. `--live` also requires the matching local crops and unblinded observations. `render_test.py` checks synthetic geometry. Use Blender 5.2 in background mode with `--python-exit-code 1 -P tools/regional/buildings/vision/render_studio.py --` and append `--study Saved/regional-rollout/Vision/oblique` for the aerial set. Append `--check` to validate without rendering. The optional local model trial uses `detect_setup.py` and `detect.py` with a separate Python environment. It is unnecessary for replay.
