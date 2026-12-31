# Two recessed storefronts

27 December 2026 · [Development catalog](../catalog/README.md) · [Ten-site transfer](../transfer/README.md)

**Start with Light for street views.** In the two Blender examples the reviewer preferred Detailed for its louvers and panel bases up close. Light reused the layout with 60% fewer triangles. The examples informed the controls. These checks leave Unreal collision and timing open.

## What carries over

- [sites.json](sites.json) keeps each street frame, neighboring footprints, sampled grade, mapped recess, floor outlines and estimated roof planes under a stable VGIN ID. Local metres run right and inward from the front left, with zero height at the landing. A floor can step back independently. Plane triples give the height at the origin and the slopes along those two axes.
- [buildings.json](buildings.json) separates visible features from estimates. Rows start at street level and list openings from left to right as fractions of frontage width. [build.py](build.py) accepts observations inline or by an existing [aerial reading](../vision/aerial_readings.json) with a matching building ID. It converts them to metres once. Contradictory floor counts stop the fit. A missing view of a secondary door leaves a warning when its position is unresolved. The main shop entrance survives an obscured ground floor.
- [form.py](form.py) and [form_shop.py](form_shop.py) share the structural layout between Light (`economy`) and Detailed. Adjust the recess, door leaves, display base and returns, transom span, sash pattern, finishes and cornice independently. Windows and doors sit inside openings. [routes.py](routes.py) checks each separate approach against the sidewalk and landing, including a detached or misplaced step. Two door leaves can share one threshold.

**1216 Caroline.** Use the existing 0.77 m recess once. The upper wall spans it. The [earlier shop variations](../manhattan2/storefront_examples.json) informed the central entry and [212 William](../../../phase3l/william.py#L376) informed the square returns. The actual frontage is 7.31 m. Side window positions and lower glazing are estimates. The [city packet](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/20811?fileID=19355#page=4) contains a map dated 18 February 2025 and undated photographs.

**415 William.** The [17 March 2026 oblique](../vision/aerial_sources.json) shows the left door and upper rows. A tree hides part of the shop. Use [DHR figure 69 and the 2024 listing](../r11/frontage_sources.md) as supporting evidence. The second entrance, its 1.42 m recess, colors and precise rear roof breaks are interpretations. The two approaches have different steps. The historic canopy was omitted. All imagery was for reference only. No source images became materials or project assets.

The three paths reached the original sidewalk mesh. Ground outlines overlapped the VGIN 2026 Q4 plans (CC0) by over 99.9% intersection over union. Rear shapes remain approximate even after fitting to USGS 3DEP flight 2 returns (27 December 2022, public domain).

## Run locally

From the project root in PowerShell, the two new versions need only their records, the saved vision reading and Python. Rendering uses Blender 5.2.1 in an unsaved session.

```powershell
$shops = 'tools/regional/buildings/storefronts'
python -B -m unittest discover -s $shops
python -B "$shops/build.py"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup -t 14 --python-exit-code 1 -P "$shops/studio.py" -- --models economy detailed
```

For all three versions, run `build.py --compare` with the original local R11 façade placements available, then use `--models previous economy detailed`. The optional `site_evidence.py` rechecks the records against the original local R11 inputs, point samples, terrain and sidewalk exports. Outputs go to `Saved/regional-rollout/Storefronts`. The scripts rebuild both versions without new model calls.
