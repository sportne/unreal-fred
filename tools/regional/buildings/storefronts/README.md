# Two recessed storefronts

**Milestones 1 and 2 · 27 December 2026.** Both [development sites](../catalog/README.md) use one generator. A change to a shop description reaches the floor outlines, wall openings, entrance checks and both versions of the model. The site records and architectural choices still required interpretation. This Blender study left the working Unreal region and Market Square unchanged.

## Results

| Triangles, including repeated parts | R11 | Light | Detailed | Light reduction vs Detailed |
| --- | ---: | ---: | ---: | ---: |
| 1216 Caroline | 1,998 | 2,789 | 5,141 | 46% |
| 415 William | 3,006 | 3,495 | 10,751 | 67% |
| Both | 5,004 | 6,284 | 15,892 | 60% |

R11 uses the earlier reference-assisted placements. The new versions also benefit from better evidence. Compare **Light against Detailed** to isolate the effect of ornament. Cameras, lighting, grade and surrounding masses match across all three versions. Each has a front view, two sidewalk approaches, a close entrance view and a roof view. Light places 344 parts across the pair and Detailed places 481. We have no Unreal timing or collision result from this study.

An independent Astra reviewer ranked shuffled images before seeing the references, then checked resemblance. Detailed won both sites, followed by Light, then R11. The pair of blue doors, continuous transom and shuttered windows at Caroline and the four-bay upper rows and distinct entrances at William carried most of the improvement. Louver shadows and paneled bases helped up close. The new versions nearly tied for resemblance at William. After review we softened the display reflections and lightened the William shop door. The reviewer confirmed the door read better and kept both rankings. Glass still looks uniform, Caroline's brick and shutters look light, and the rear walls are plain.

**Recommendation.** Test Light on unfamiliar shops first. Use Detailed where the sidewalk brings the viewer close enough to see the trim. These two sites helped develop the controls, so the comparison cannot establish how well they transfer.

**Development effort.** Over about 38 minutes the coordinator and five Astra agents recorded 1.08 million new input tokens and 168,000 output tokens, excluding 84.51 million cached inputs. The rounded weekly meter went from 24% to 26% used. About 930,000 uncached tokens went into the first 21 minutes, including initial review. A further 318,000 covered revisions, verification, documentation and the gallery. Those tasks overlapped. Preparing a new record still takes judgment, but rebuilding the four new models from the two prepared records took a median 43 ms in 20 local trials, excluding renders.

## What carries over

- [sites.json](sites.json) keeps each street frame, neighboring footprints, sampled grade, mapped recess, floor outlines and estimated roof planes under a stable VGIN ID. Local metres run right and inward from the front left, with zero height at the landing. A floor can step back independently. Plane triples give the height at the origin and the slopes along those two axes.
- [buildings.json](buildings.json) separates visible features from estimates. Rows start at street level and list openings from left to right as fractions of frontage width. [build.py](build.py) accepts observations inline or by an existing [aerial reading](../vision/aerial_readings.json) with a matching building ID. It converts them to metres once. Contradictory floor counts stop the fit. A missing view of a secondary door leaves a warning when its position is unresolved. The main shop entrance survives an obscured ground floor.
- [form.py](form.py) and [form_shop.py](form_shop.py) share the structural layout between Light (`economy`) and Detailed. Adjust the recess, door leaves, display base and returns, transom span, sash pattern, finishes and cornice independently. Windows and doors sit inside openings. [routes.py](routes.py) checks each separate approach against the sidewalk and landing, including a detached or misplaced step. Two door leaves can share one threshold.

**1216 Caroline.** Use the existing 0.77 m recess once. The upper wall spans it. The [earlier shop variations](../manhattan2/storefront_examples.json) informed the central entry and [212 William](../../../phase3l/william.py#L376) informed the square returns. The actual frontage is 7.31 m. Side window positions and lower glazing are estimates. The [city packet](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/20811?fileID=19355#page=4) contains a map dated 18 February 2025 and undated photographs.

**415 William.** The [17 March 2026 oblique](../vision/aerial_sources.json) shows the left door and upper rows. A tree hides part of the shop. Use [DHR figure 69 and the 2024 listing](../r11/frontage_sources.md) as supporting evidence. The second entrance, its 1.42 m recess, colors and precise rear roof breaks are interpretations. The two approaches have different steps. The historic canopy was omitted. All imagery was for reference only. No source images became materials or project assets.

**Site checks.** The ground outlines retain over 99.9% intersection over union with the VGIN 2026 Q4 plans (CC0). All three approaches reach the original sidewalk mesh. Compared against the same 27 December 2022 USGS 3DEP returns used for fitting (flight 2, public domain), median absolute roof height differences fell from 0.20 to 0.05 m at Caroline and 2.92 to 0.12 m at William. More than 12 m behind the front, William improved from 4.41 to 0.25 m, but the 90th percentile still reached 3.09 m. Caroline's rear 90th percentile rose slightly from 2.43 to 2.47 m across 34 returns. Treat the rear shapes as approximate.

## Run locally

From the project root in PowerShell, the two new versions need only their records, the saved vision reading and Python. Rendering uses Blender 5.2.1 in an unsaved session.

```powershell
$shops = 'tools/regional/buildings/storefronts'
python -B -m unittest discover -s $shops
python -B "$shops/build.py"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup -t 14 --python-exit-code 1 -P "$shops/studio.py" -- --models economy detailed
```

For all three versions, run `build.py --compare` with the original local R11 façade placements available, then use `--models previous economy detailed`. The optional `site_evidence.py` rechecks the records against the original local R11 inputs, point samples, terrain and sidewalk exports. Outputs go to `Saved/regional-rollout/Storefronts`. The scripts rebuild both versions without new model calls.
