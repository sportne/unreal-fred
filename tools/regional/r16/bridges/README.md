# River crossings

These changes are in **L_RegionalStream**. They use the existing bridge actors and the original upper road and rail profiles. The [Cambridge fix](../bridge.md) is the predecessor at the Route 1 landing. Its travel limits remain in place. The [current visuals](release.json) and [collision](access.json) identify the successor packages and the exact source versions they replaced.

## What to look for

The [R17 station pass](../../r17/README.md#station-structure) now shares the C315 visual asset. Use the station commandlet for a full rebuild or verification so it also checks the hidden pier collision. The original river spans, Cambridge and Blue and Gray repairs retain their own source checks.

The R16 counts below describe the original crossing work. With R17, the six visible bridge meshes contain 154,948 triangles in total. The hidden C399 barrier mesh has 8,528 triangles. Four panels end at the station landings and four redundant panels across the platforms have been removed. The [access checks](access_check.py) include both platform routes and guard contacts on either side of the rail record join.

| Crossing | Features | Interpretation |
|---|---|---|
| Chatham | Open rails, promenade, overlook, lamp standards, edge beams, bearings and pier detail | [VDOT](https://www.vdot.virginia.gov/projects/fredericksburg-district/route-3-business-chatham-bridge-bridge-superstructure-replacement/) and [the project engineers](https://amtengineering.com/chatham-bridge-named-sashto-region-winner-for-2022-americas-transportation-awards-competition/) show a ten-foot shared path, separation and overlook. The model fits a roughly 2.36 m strip, flaring to 2.78 m inside the existing collision boundary. The separator is a low curb. Lamp positions are estimates and the lamps have no new light sources. |
| Falmouth and Cambridge | Heavier cast rails, two walks, understructure and supported landings | The 14 spans follow the Route 1 inventory count. Pier spacing is estimated from the available deck length. The [VDOT project information](https://www.vdot.virginia.gov/media/vdotvirginiagov/projects/fredericksburg/508_Dec5_2024FalmouthBridge_FrequentlyAskedQuestions_acc.pdf) describes the crossing. Some shoulders still step at the bank. |
| Railroad viaduct | Five large arches and one shorter arch with open spandrels, piers, sleepers, ballast and paired tracks | The [architectural survey](https://railroads.dot.gov/sites/fra.dot.gov/files/fra_net/17409/Part%20140_Appendix%20R-Attachment%20R16_Architectural%20Survey%20-%20Structures.pdf#page=54) and [Daniel Simon’s railway photographs](https://www.railpictures.net/photo/800869/) guided the silhouette. Arch curves and the track fittings are estimates. Original access restrictions remain. |
| Blue and Gray Parkway | Twin decks, girders, bridge rails, piers and abutments, including the inland rail crossing | Follow the existing deck and pier evidence. Cross sections and finishes are inferred. The rail corridor below the parkway still has a plain surface. |

Reference check on 30 December 2026. External images informed proportions and colors only. No external imagery is embedded. All new geometry comes from project code. Ten new material instances derive from project concrete and six slots use existing materials. [Geographic sources and reuse terms](../../../phase4c/PIPELINE.md) cover VGIN 2026 Q3 road centerlines (CC0), BTS rail lines dated 10 February 2026 and FHWA bridge records dated 20 June 2025 (US government works), and USGS 3DEP elevations flown 27 December 2022 (public domain). Inputs were acquired 13 December 2026.

## Review

In a blind comparison of fourteen views the reviewer preferred the revised crossing in each. A second round examining the underpass and overlook fixes preferred seven of ten corrections and tied three at the viewing size. The final packaged game `38a1a3851fe77d73` retains a visibly stepped shoreline. The two modelled track beds end with the viaduct. The rest of the corridor needs its own pass.

## Geometry and access

The six visual meshes contain 130,978 triangles including 3,576 retained from unrelated portions of those actors. Shared rail and girder runs follow the deck before splitting between actors. Road paint, rail access, the player radius and the far-end barrier remain unchanged. The visual promenade and sidewalk surfaces stand 1.7–6.7 cm above the supporting collider over 19,857 samples.

Eight hidden panels originally crossed open lanes at US 1 and Route 3 joins. The revised C399 mesh replaces these with six longitudinal guard joins and fills three slivers of missing deck. It has 8,536 triangles. In the packaged game four 12 m through tests that previously stopped at about 5–6 m completed in both directions. The 42 m Chatham test, both 32 m Falmouth sidewalks and all four 34 m Cambridge lanes also passed at 1.5 and 4.5 m/s. Verify stops separately. The standard walk runner assumes an open route and reports a stop as a failure. For a guard, compare first contact against [the expected capsule offset](access_check.py). Two angled walls permitted about 48 cm of lateral sliding. All six joins and five earlier Cambridge stops held.

The **rail underpass** exposed an 8.8 m high projection of the coarse ground through the railway. Twenty-one samples had to move down. Only the noncolliding backdrop `R8gDistant_C314_150_150` changed. The [intersection check](clearance_test.py) measures the clipped triangles of both rail tiles and the 10 m grid. It found at least 12 cm clearance across the repair. Four in-engine rail probes, the border normals and the saved mesh were checked separately. Two more overlaps are outside this crossing. About 95 m north, a separate backdrop sampled the bank instead of the track and protrudes 4.38 m at local (−150, −1450) m. A smaller overlap starts 69 m south of the repair.

## Earlier crossing estimates

The original [geographic fit](../../../phase4c/PIPELINE.md#world-boundaries) left two visual checks open. At the US 1 overpass look up from William for gaps under the ends of the fascia. Preserve William’s grade below. This is a different crossing from the Falmouth bridge landing at Cambridge Street. At Chatham, compare the pier spacing from the river with close references. The [pier detail](highway.py) wraps existing collision piers and does not establish their real positions. Recheck the installed geometry before treating either observation as a current defect.

## Verification and later edits

With UE 5.9 closed, run one PythonScript commandlet at a time with `-unattended -AllowCommandletRendering -RenderOffscreen -d3d11`. The conventional invocation is in the [lighting guide](../light.md#install-or-verify). The installed checks use project assets and source records after the local generation folders expire.

| Script | Environment variable for verification |
|---|---|
| [bridge_run.py](../bridge_run.py) | `FRED_BRIDGE=verify` for the earlier repair |
| [access_run.py](access_run.py) | `FRED_BRIDGE_ACCESS=verify` |
| [ue_bridges.py](ue_bridges.py) | `FRED_BRIDGES=verify` |
| [clearance_run.py](clearance_run.py) | `FRED_CLEARANCE=verify` |

To edit the visible structures, work from the original C1–C3 published inputs and the [Cambridge construction](../bridge.md). Use the regional Python environment with NumPy and Shapely 2. Run [generate.py](generate.py) followed by [bridges_test.py](bridges_test.py). Check [access_check.py](access_check.py) and [clearance_test.py](clearance_test.py) when their inputs change. Check the affected span and its opposite bank. Existing access and clearance packages only require verification for a visual edit.

The `apply` mode of [ue_bridges.py](ue_bridges.py) reads the new geometry and updates only changed references. Check the candidate `Saved/R16/Bridges/release.json` against the previous version before copying it beside that script. A fresh verify reads the adjacent approved record first. Check that unrelated actor identities, materials and source hashes are intact. Retire a replaced derived mesh only after checking references. Keep the source meshes. Recheck the [packaged city](../../baseline/README.md), including both daylight approaches, side and underside views, and the relevant walks.
