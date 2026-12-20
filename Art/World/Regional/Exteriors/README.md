# Find an editable regional building

Search the [batch index](../../../../tools/phase4b/streaming/source/batches.json) for the full stable ID, such as `VGIN:2317465`. The ranges below cover the 23,066 IDs in `SM_Regional02_*` batches. Some numbers are absent. Use the numeric part to find the file, then search Blender's Outliner for the full ID. The object's `source_id` matches its name.

**Edit `VGIN:2317466` only in [SophiaNorth.blend](../SophiaNorth.blend).** The earlier version in part-0007 remains for comparison with the original transfer. Exclude it from further edits and exports. See the [Sophia decision](../decision.json).

For batches 0122, 0123 and 0149, search the [Elm index](../../ElmPilot/index.json) including `mapped_parts` and `retired`. Follow the corrected `art_parent` to the [individual exterior](../../ElmPilot/README.md). Batch 0149 also contains the 11 [Germania–Progress exteriors](../../GermaniaPilot/README.md) in the [Germania index](../../GermaniaPilot/index.json). The original regional objects remain the procedural baseline. Exporting them over the streamed replacements would undo both block edits.

| First ID | Last ID | Editable scene |
| ---: | ---: | --- |
| 2279770 | 2302012 | [part-0001.blend](part-0001.blend) |
| 2302013 | 2305498 | [part-0002.blend](part-0002.blend) |
| 2305499 | 2307825 | [part-0003.blend](part-0003.blend) |
| 2307826 | 2310502 | [part-0004.blend](part-0004.blend) |
| 2310503 | 2312746 | [part-0005.blend](part-0005.blend) |
| 2312747 | 2315136 | [part-0006.blend](part-0006.blend) |
| 2315137 | 2317465 | [part-0007.blend](part-0007.blend) |
| 2317466 | 2317466 | [SophiaNorth.blend](../SophiaNorth.blend) |
| 2317467 | 2319872 | [part-0008.blend](part-0008.blend) |
| 2319873 | 2322089 | [part-0009.blend](part-0009.blend) |
| 2322090 | 2324874 | [part-0010.blend](part-0010.blend) |
| 2324875 | 2327887 | [part-0011.blend](part-0011.blend) |
| 2327889 | 2332065 | [part-0012.blend](part-0012.blend) |

The twelve Blender 5.2 files preserve the Regional02 scenes used for the 18 December 2026 transfer. Keep their original project textures packed. Preserve the object names, IDs and placements when editing. The [incremental Unreal update](../../../../tools/phase4b/streaming/source/README.md) currently supports only the Sophia correction. Review other changes against their entire batch before publishing.

These are project-generated estimates based on CC0 VGIN 2026 Q4 footprints and Q3 road centerlines, and public-domain USGS 3DEP returns from 27 December 2022. The [regional source notes](../../../../tools/phase4b/procedural/README.md#review-the-estimates) describe the survey coverage and assumptions about roof shapes, finishes and entrances.
