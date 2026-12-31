# Corners and larger buildings

Four examples from the [development catalog](../catalog/README.md) shaped these controls on 27 December 2026. In Blender, Light saved 47% of the triangles against Detailed. The street views tied at three sites. Detailed led at the bank for its beam and post trim. See the [ten-site transfer](../transfer/README.md) for later use.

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

## Checks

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
