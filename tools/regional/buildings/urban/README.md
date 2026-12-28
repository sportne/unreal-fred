# Milestone 4 · Corners and larger buildings

**27 December 2026 · Blender study.** Four buildings from the [development catalog](../catalog/README.md) now use a shared description for adjoining wings, two street elevations, curved openings and independent doors. Use Light as the starting point for the next transfer trial. Keep the option of richer entrance details and cornices. The examples informed the controls. We have yet to test how easily they fit unfamiliar sites. No Unreal buildings, levels, original footprints or authored Blender scenes changed.

| Site | What carried the design | What we inferred |
| --- | --- | --- |
| U06 · 100 Hanover | A projecting shop bay, two timber galleries along Sophia, eight dormers, a cross roof and open parking under the long wing. | Ground doors shaded by canopies, gallery doors, post spacing and the service court. Two strips belong to the host, VGIN 2317225 and 2317232. |
| U05 · 410 William | Open front corners carry a continuous upper floor. A group of tall windows sits under the fascia. The roof follows a narrower rear wing. | The parking-side lobby and passage doors. Ground returns and aerials put the rear edge about 3 m inside the source outline. Keep the front corner outlines 2317270 and 2317275 with the bank. |
| U13 · 525 Princess Anne | Shiloh Baptist Church (New Site) faces Princess Anne with a cupola, round window, peaked hoods and arched fanlight. Wolfe has a separate window pattern. | Stained glass, lower service roofs, rear steps and paths. No proposed addition or ramp. |
| U22 · 1010 Charles | Divided shop glazing, asymmetric board shutters and a gabled loft. A side entrance separates two groups of windows. | The study shifts the hall about a metre to align with the measured ridge and eaves. The hidden side doors and paving are estimates. |

## How to change a design

1. [sites.json](sites.json) fixes the street frame, grade samples and source IDs. X runs right along the selected front and Y points inside. Heights are metres relative to an estimated main threshold.
2. [buildings.json](buildings.json) separates observations and estimates. Set the footprint, base and top of each volume. [massing.py](massing.py) removes shared wall areas only where the heights overlap. Give each exposed wall a finish and rows of named patterns. Use the X or Y station in the building frame even on a reversed face.
3. [Openings](urban_openings.py) cut actual recesses. [Arches](arched.py) use the same curve for masonry, returns and frames. Door leaves carry their own pulls and kick plates. [Exterior parts](streetside.py) follow the local wall direction. A board shutter can turn and change finish without duplicating its mesh.
4. [Roofs](urban_roofs.py) handle crossing ridges, grouped dormers, stepped parapets and the [cupola](cupola.py). Check adjacent pitches from above. The bank needs an inside corner in its parapet. At Shiloh the crossing slope stops at the main ridge.
5. [build.py](build.py) emits Light (`economy`) and Detailed using the same [placement format](../storefronts/form.py). A design mismatch fails the build. Site interpretation still requires a person or agent. Running the prepared descriptions requires no model calls.

## Comparison

| Building | Earlier triangles | Light | Detailed | Median roof difference, earlier → revised | 90th percentile | Matched / sampled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hanover | 13,392 | 15,082 | 29,796 | 1.10 → 0.28 m | 2.97 → 1.42 m | 3,795 / 3,795 |
| William | 9,714 | 8,664 | 14,462 | 0.06 → 0.04 m | 1.13 → 1.03 m | 1,920 / 1,960 |
| Princess Anne | 5,146 | 13,671 | 27,003 | 0.97 → 0.28 m | 5.05 → 4.34 m | 1,371 / 1,424 |
| Charles | 2,804 | 3,515 | 5,809 | 0.67 → 0.09 m | 1.71 → 0.20 m | 444 / 455 |
| **All four** | **31,056** | **40,932** | **77,070** | | | **7,530 / 7,634** |

Matched cameras show the saved R11 designs at William and Charles, a replay of the R11 draft at Hanover and the original Phase 2 church mesh. R11 held the church for a low sill. Its earlier entrance faces Wolfe. The comparison includes better site observations as well as new controls. Light used 47% fewer triangles than Detailed and 32% more than the earlier buildings, counting repeats. The three versions use 553, 1,053 and 1,512 placements in table order.

Two independent Astra reviewers each judged 20 shuffled triptychs before reading written observations. Neither compared the models directly against photos. Claude was at its five-hour limit. The first reviewer preferred Detailed at every entrance. Adding board divisions, canopy supports, brass plates and clearer step edges to Light cost 518 triangles across all four sites. Technical review also caught unsupported brackets and a possible buried step on steep cross slopes.

The second reviewer tied the new versions on three streets and favored Detailed at the bank for its beam and post trim. Detailed led up close at Hanover, Charles and Shiloh. It also led for resemblance at Charles and Shiloh. Hanover's storefront glass remains dark, the bank equipment looks boxy, Shiloh's glazing is simplified and the red Charles roof looks plain from above.

The [site check](site_evidence.py) compares absolute differences on the same high returns used in fitting. The revised roofs leave 104 points outside their outlines. Some returns include walls, equipment and vegetation. Shiloh has the largest remaining discrepancies near walls and lower roofs. We sampled the lowest solid step at 25 stations per ground entrance. All 14 cleared grade, with first rises of 6–20 cm. The 12 upper doors at Hanover meet galleries. These checks leave routes to the street, collision and runtime performance for the integrated test.

## Sources and use

- VGIN 2026 Q4 footprints and Q3 centerlines (CC0), USGS 3DEP flight 2 on 27 December 2022 (public domain), local regional grade and street exports. [Site records](sites.json) retain source limits and the earlier comparisons.
- EagleView obliques through the [city viewer](https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx?y=38.30173694&x=-77.45734155) dated 17 and 26 March 2026 and 20 January 2026 for Shiloh. Directions and links by site are in [buildings.json](buildings.json). [Hanover review](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/23155?fileID=22364#page=1), 6 May 2026. [Bank sign survey](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Agenda/_05112026-2163?packet=true#page=36), April 2026, and [street photograph](https://patch.com/virginia/fredericksburg/santa-photos-virginia-partners-bank-friday-dec-9-benefit-rappahannock-united), December 2016. [Shiloh review](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/ArchivedAgenda/_12142026-3007?packet=true#page=87), 9 December 2026, and [SAH Archipedia](https://sah-archipedia.org/buildings/VA-01-FR22). [Shop photo](https://media.shelf-awareness.com/theshelf/2025_Edit_Content/tails_and_tales_061025.jpg), June 2025. Reference only. The study distributes no source photographs.
- [Typesetting](typeset.py) uses the [Phase 3L font sources](../../../phase3l/signs.py) under SIL OFL 1.1. Oswald © 2016 The Oswald Project Authors and Alegreya © 2011 The Alegreya Project Authors. The project stores only two finished lines of lettering.

## Run from the project root

```powershell
$u = 'tools/regional/buildings/urban'
python -B -m unittest discover -s $u
python -B "$u/build.py"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup -t 14 --python-exit-code 1 -P "$u/render_urban.py" -- --models economy detailed
```

With the local R11, Phase 2 and regional inputs present, use `build.py --compare`, omit `--models economy detailed` to render all three, and run `site_evidence.py --models Saved/regional-rollout/Urban/models` to repeat the measurements. Outputs under `Saved/regional-rollout/Urban` are disposable.

**Development effort.** About 1.6 million Astra tokens excluding cache hits for the coordinator and six workers, including research, development, reviews and comparison. The weekly meter moved from 29% to 32% used and restarted at 0% during the study. It reached 1% by the final check. This is a development cost across the whole milestone. Measure the cost of applying the controls separately in [Milestone 5](../../../../REGIONAL_BACKLOG.md).
