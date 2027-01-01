# R17 · Landmark sightlines

The [city playtest](../baseline/README.md#one-local-game-two-maps) includes Fredericksburg station, the [UMW Centennial Campanile and court](campanile/README.md), [Chatham Manor](chatham/README.md) and the [civic buildings on Princess Anne and Hanover](civic/README.md). The station has two closed elevator exteriors and a walkable stair from the parking lot. The depot and the river viaduct keep their previous designs.

## Visit the landmarks

In the regional development game, open the console with the tilde key. These commands set the view near the ground. The campus arch faces southwest toward the fountain.

| View | Console command |
|---|---|
| Station parking lot | `BugItGo 28706.9 60088.1 345 -4 -116.11 0` |
| Platform facing the north elevator | `BugItGo 21444.1 60915.8 834 -4 -116.11 0` |
| South approach to the Caroline crossing | `BugItGo 30102 58739 248 0 -116.11 0` |
| UMW bell tower from the lawn | `BugItGo -117490.2 34673.2 3653 20 194 0` |
| Campus court and fountain | `BugItGo -121344 34475 3736 -5 -20 0` |
| Chatham Manor from the river lawn | `BugItGo 31355.54 -51307.00 1858.08 7 -43.236 0` |
| Chatham from the garden | `BugItGo 37912.42 -57472.00 1962.94 4 136.764 0` |
| City Hall on Princess Anne | `BugItGo 2325.51 28800.56 829.55 12 -19.654 0` |
| Courthouse near Charlotte | `BugItGo 5590.17 35777.09 600.21 18 -27.248 0` |
| Fredericksburg United Methodist Church | `BugItGo -4159.09 27682.52 1130.61 19 60.709 0` |

Chatham is scenery beyond the playable bank. These console views let a developer inspect the house and grounds without moving any travel limits.

## Chatham and the civic buildings

The earlier HV view showed a different house. The [surveyed west door, aerial outline and roof returns](chatham/README.md#site-and-evidence) place the manor in a gap in the footprint data. The Blender scene owns this separate house. Its [walled garden and paths](chatham/grounds.md) follow the terrain and leave the existing trees in place. Parking, beds and the gate alignment are estimates.

For City Hall, the courthouse and the Methodist church, the [street references and recipes](civic/README.md) belong to the original three building IDs. The [transfer](landmarks/README.md) replaces just their portions of two shared meshes. It retains 149,079 neighboring source triangles and 2,258 distant faces. The manor and the two civic blocks reuse three actor packages and two existing skyline actors. Keep the original mesh sources when cleaning up exports.

To repeat the packaged walk checks, use a fresh output name for each run. The [new routes](approaches.json) include both approaches to the curved steps, the garden paths, the drive entrance, the Charlotte corner and both Hanover doors. Each route is a separate round trip. The [station and campus walks](walks.json) remain useful regression tests.

```powershell
python -B tools/regional/r15/walk.py LandmarksFast --full --nullrhi --legs tools/regional/r17/approaches.json
python -B tools/regional/r15/walk.py LandmarksFoot --legs tools/regional/r17/approaches.json
python -B tools/regional/r15/walk.py StationAndTower --full --nullrhi --legs tools/regional/r17/walks.json
```

## Station structure

The [station recipe](station.py) uses the [bridge frame](../r16/bridges/alignment.py) and the published C315 deck grade. It removes 448 fascia triangles on about 121 m of railway and adds the station structure and fittings. Nine square piers divide Caroline into two vehicle openings and two outer bays. Twelve arch bays and eight intermediate piers support the longer platform. The open parapet, coping, continuous ballast bed, paired tracks, sleepers and 16 braced canopy posts share the existing bridge finishes. The Girder finish approximates the green metalwork. The [fittings](station_fittings.py) carry the canopy over both waiting areas, add a segmented yellow warning strip, and stop the guards beside each upper doorway.

The [elevator exteriors](elevators.py) replace the two BL proxy towers in tile 0197. Each has recessed steel doors at street and platform level, green-framed glazing, a call station, louvers and a light parapet. [STV's rehabilitation photos](https://stvinc.com/project/fredericksburg-station-rehabilitation/) informed the palette and detailing. The date of the individual photos is unknown. Door positions, tower footprints, glazing and entry pads are estimates. The upper landings sit at 16.72 m and 16.75 m NAVD88. The street pads fit the existing slope. No lift machinery, interior or doors that open are included.

At Caroline, a [local cut](grade.py) gives the brick sidewalk a continuous grade between the wing walls. The 2018 survey below supports the recessed arch motif. The two blind arches, retaining wings and coping are estimates. The cut also trims the overlapping lawn and old brick surface on the street tile.

The [hidden component](collision_release.json) on the original C315 solid actor adds 4,224 collision triangles for supports, canopy posts, parapets, stairs and landings. The parapet slots are closed to the player. The rail plane still provides overhead collision. The visible underside hangs lower. The two modeled lane centerlines have about 4.3 m of visible clearance at their lowest sampled points. These are game measurements only.

All new geometry is original. The references below inform proportions, colors and layout only. No photographs enter the game. The [bridge source notes](../r16/bridges/README.md#what-to-look-for) cover the rail and road inputs, acquisition dates and reuse terms. Pier spacing, arch repetition, support heights, parapet openings, lights and track details are estimates.

### Edit and verify

The saved map runs without the scratch exports. The following notes are for rebuilding the affected pieces. Use Python 3.12 with the regional NumPy and Shapely packages. For Unreal steps use separate rendering PythonScript commandlets as described in the [bridge guide](../r16/bridges/README.md). Existing assets carry signatures. Compare them before replacing an edited asset.

1. **Bridge and approaches.** From the project root run `python -B tools/regional/r16/bridge.py` if the Cambridge repair is missing. Run `generate.py` and `bridges_test.py` in [bridges](../r16/bridges/) and [check.py](check.py) here. Use [ue_station.py](ue_station.py) with `FRED_BRIDGES=apply`. After checking the actor identities and five other tiles, put the candidate `Saved/R16/Bridges/release.json` and `Saved/R17/collision_release.json` beside their respective scripts and rerun with `FRED_BRIDGES=verify`. The [C399 barrier](../r16/bridges/access.py) has a separate release. It opens at the two landings and removes four internal panels at the meeting of rail records 392021 and 392097. Use [access_run.py](../r16/bridges/access_run.py) in verify mode for the installed asset.
2. **Sidewalk.** For a fresh cut, the inputs are **both** original packages from `372e54bc` under `Content/World/Regional/` — `Traffic/SM_Curb_C315.uasset` and `CityBlocks/SM_X101Y102_Surface00_0a642bf2f836.uasset`. Acquire those inputs in the build workspace before the cut. [grade_ue.py](grade_ue.py) checks the pinned hashes in `FRED_GRADE=read` mode. Run [grade.py](grade.py) with desktop Python. Then run the commandlet in `apply` and `verify` modes. A previous local cut can be upgraded from retained uncut input. Applying the first pass to the installed mesh again is unsafe.
3. **Elevators.** Run [elevators.py](elevators.py), then [elevators_check.py](elevators_check.py) with the generated stair collision. For the street pad check use the original grade readback from step 2. Use [elevators_ue.py](elevators_ue.py) with `FRED_ELEVATORS=apply` then `verify`. The three unmodified tile meshes are still the inputs. Pinned source ranges keep the adjoining wing that overlaps the north tower bounds. If the donor changes, use `probe` and check those ranges first.
4. **Integration.** [Cook and audit the city](../baseline/README.md#check-this-integration). Run `python -B tools/regional/r15/walk.py station17 --full --legs tools/regional/r17/walks.json` with a fresh test label. The [paths](walks.json) cover the two lanes, sidewalks, stair, landings, four door approaches, both 75 m platform runs, both campus arch axes, paths around the basin and hedge opening. They test passage and floor contact. Use the walking views to check wall returns, thresholds, surface seams and recognition separately.

## Where the models meet

Caroline Street (VGIN_RCL 354688) crosses the railway about 290 m east and 580 m south of the project origin. The road here is near 11.16 m NAVD88 and the upper rail plane near 16.63 m. The deeper end beams leave room for two lanes and two walks at Caroline. The deck is shallower over the high ground beside the depot. The roof outlines follow the [preserved canopy mesh](../../phase4b/streaming/source/batches.json) and [station block notes](../blocks/expansion/station.md). The north eave extends over the waiting area.

[Track profiles and rail inputs](../../phase4c/PIPELINE.md#rail-and-station) supply the geometry. The two lines of support at the ends, stone trim and extent of the gravel bed are visual estimates. There are no operating trains.

## Review

The 19-view city assessment on 30 December 2026 ranked the station first for the unsupported deck and unclear approaches. The initial stairs and tower in `bd67770c398980cf` passed eleven walks. Subsequent close views exposed railings at the upper doors, grass through the east sidewalk and bare ground at the tower.

In the next build `f221c4bd2d63b1b5`, all 20 short walks passed. Two longer walks stopped after 33.0 m and 41.3 m at the same railway join. Matching the four transverse end panels to their original source records preserved an unrelated guard between them in the export. A separate review of eight unlabeled images identified both the station and the UMW tower with high confidence. The underpass alone was ambiguous. The art review prompted the final canopy supports, continuous ballast and rounded planting. The follow-up review accepted all three changes. The gravel still looks smooth up close and the buildings around the tower are simpler than the landmark.

The 31 December 2026 [city package](../baseline/README.md#reviewed-package) `ebde4149d6a20a4d` passed all 22 round trips at 4.5 m/s with rendering disabled. The two 75 m platform runs also passed in both directions with rendering enabled. All 45 inspection views were captured from the same package, including MS01–MS06. Those six views showed no change to Market Square geometry. The sky moved between captures. Four separate Unreal traces confirmed that the outer guards still stop a crossing at either side of the join.

An independent reviewer saw ten unlabeled views of `42b7f5d67c8f8579`. They recognized the manor from the long wings and steps and read the City Hall and courthouse inscriptions. The unequal towers suggested the Methodist church with less certainty. A review against the photographs led to the revised sanctuary window, clearer round openings on Princess Anne and softer garden beds. The last close views prompted dark paneled doors and closed soffits on Hanover. The tower proportions, courthouse dormer surrounds and planting remain approximate.

On 31 December 2026, `744b4d69c9c619af` passed 55 round trips at 4.5 m/s with rendering disabled. The 22 station and campus routes, 13 downtown approaches and 20 developer routes on the manor grounds totaled 2.08 km. Seven downtown routes passed at 1.5 m/s. With rendering enabled, the three City Hall stair approaches passed at both speeds. We moved four test lines off street furniture and corrected the [stair collision](civic/README.md). Repeating the full suite for visual edits added no new findings.

In `58da93bd5341770e`, only the visible church mesh and the actor referencing it changed. All three collision assets matched the tested build byte for byte, with the same placements. We carried those movement results forward. The six Market Square views showed no visible change against `ebde4149d6a20a4d` and all 487 Market Square assets matched. The original neighboring buildings retain 408 faces with collapsed UVs on the 0199 mesh. None of the four new exteriors or the garden had that issue.

## Reference limits

- [March 2018 architectural survey, PDF pp. 48 and 50, figure 3-21 right](https://vapassengerrailauthority.org/wp-content/uploads/2022/09/Part28_Appendix_D4_Intensive_Architecture_Report_A_DC2RVA_FEIS.pdf#page=50) shows Caroline before rehabilitation. The deck runs straight across two center openings for vehicles and two outside walks. A side wall has an arch. The square columns have wider feet and capitals, and the concrete parapet has an open rectangular pattern. Recheck the current details against a post-rehabilitation Caroline view.
- [Clark Construction’s 2024 project gallery](https://www.clarkconstruction.com/our-work/projects/fredericksburg-station-rehabilitation) shows green canopy posts with curved braces, glazing and slotted parapets. Capture dates are uncertain. The [parking stair photograph](https://ctb.virginia.gov/media/ctb/agendas-and-meeting-minutes/2026/04/pres/ctb-fampco-presentation-2026-04.pdf#page=7) and [sidewalk approach](https://novatransit.org/uploads/meetings/2024/June2024presentations.pdf#page=61) show the straight flight and green rails at the May 2024 opening.

- [Historic Fredericksburg Foundation, 2024 annual meeting, pp. 47–48](https://hffi.org/wp-content/uploads/2024/03/Annual-Meeting-2024FINAL.pdf#page=47) shows the arches at the south end and the parapet and piers at Charles and Princess Anne. It includes construction photographs and a historical proposal. The proposal cannot establish present dimensions.
- [Virginia Railway Express](https://www.vre.org/vre-cuts-ribbon-on-fredericksburg-station-improvements/) and [STV](https://stvinc.com/project/fredericksburg-station-rehabilitation/) describe the platform, parking stairs, west elevator approach, bridges, lighting and walkways after rehabilitation. Use the newer configuration when older photographs disagree.
- [Existing aerial observations](../blocks/expansion/station.md) from 20 January and 17 March 2026 guide the roof and grounds. They do not show the construction underneath. Verify spacing and clearance locally. External images are references only and are excluded from the game and the review gallery.
