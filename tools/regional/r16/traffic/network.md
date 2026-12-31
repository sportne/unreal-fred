# R16 junctions, crossings and curb transitions

## Rebuild the inventory and traffic paint

Use Python 3.12 with the [regional road dependencies](../roads.md) from the project root. Keep the original geographic files, readbacks and generated intermediates outside source control. The scripts use project-relative paths under `Saved`. Run with assertions enabled.

```powershell
python -B tools/regional/r16/traffic/network.py
python -B tools/regional/r16/traffic/network_check.py
python -B tools/regional/r16/traffic/inventory.py
python -B tools/regional/r16/traffic/crossings.py
python -B tools/regional/r16/traffic/cross_check.py
```

The source dates, datums, credits and use terms follow [geographic inputs](../../../../data/README.md), the [regional plan](../../../phase4roads/regional.md) and [road paint](../roads.md). VGIN Q3 2026 centerlines, retrieved 13 December 2026 under CC0, supply street identity, names, classifications and traffic fields. USGS 3DEP from 27 December 2022 is public domain. Use the signed Roads 06 pavement, extension and R2 terrain readbacks with R3 ground. Modeled widths, corners, walking surfaces and grade are estimates. The building seeds and R5a trees supply exclusion areas. Earlier street layouts locate existing fixtures, crossings and planned sidewalk finishes. The city boundary here is the project's playable draft.

### Reading the network

`Saved/R16Traffic/network/junctions.json` groups the endpoints of playable road records where at least three meet at identical plan and geographic coordinates. Each arm ID combines **RCL_ID** with **s** or **e** for the first or last vertex in the source. Prefix the first incident arm in source ID order with **J** for the junction ID. Preserve both ends of short connectors and both halves of divided junctions. Geometric crossings alone cannot establish a junction at a bridge. The 382 groups include 358 ordinary multi-name sites, 17 single-name groups, four reserved for Market Square and three where only the through road carries vehicles. Three Cobblestone Boulevard yield arms get separate site searches within the single-name groups.

The local frame is east, north, absolute NAVD88 metres. `lonlat` preserves the source vertex. Station increases away from the junction. The arm's `out` unit vector uses the first 10 m chord. Individual sites use their own local tangent. Positive offsets are on an approaching driver's right. `width` is the full modeled width of this carriageway. Keep the raw lane and speed fields distinct from a fitted section. `one_way` preserves the source. Use `direction` for the model. FT follows source vertex order, TF reverses it and B allows both directions. A null direction removes that leg from vehicle movements while keeping both source endpoints. The [traffic review](README.md) records the local evidence. The original centerlines stay unchanged.

| Street | Source records | Raw | Modeled |
| --- | --- | --- | --- |
| Blue Gray Parkway westbound | 353123 | B | FT |
| Washington Avenue | 353012, 353223, 353431, 353655, 783032 | TF | B |
| Maury Street | 353485, 353486 | TF | B |
| Fall Hill Avenue | 353013, 353139, 353240, 353278, 353393 | FT | B |
| Amaret Street from US 1 to Race Street | 626146 | B | TF |
| Former Race Street link to US 1 | 353710 | B | No drive |
| Rocky Lane between Caroline and Sophia | 354624 | B | No drive |

The two-way corrections add an incoming Washington signal and bar on 783032e at Fall Hill and Germania. The bar sits 10.25 m from the junction behind the crossing at 8 m. Both Maury bars use the inbound half of their approaches.

Candidate poles sit 0.85 or 1.28 m beyond a measured road edge. Check the center and eight points around a 22 cm radius. Reject the curb, gutter, missing ground, 46 mm or more of variation from center or a 60 cm difference from the road. Allow at least 55 cm to pavement, 1.50 m to building outlines, 1.55 m to fixed fixtures, 1.80 m to R5a trunks and 1.45 m to known expansion driveway mouths. Hanson, Powhatan and Augustine have short approaches at the boundary. Their sites can extend less than 10 m beyond it. Markings allow the same visual margin. This run found 13,718 alternatives on 1,218 of 1,323 arms, with a right-side choice on 1,010 incoming arms. Use `streets.py` for actual placements.

### Reconciling paint

[Inventory](inventory.py) combines [observations](observations.json) and model decisions in `Saved/R16Traffic/controls.json`. The `bars` list, when present, limits stop paint independently of the selected controls. Protect the existing 97,028 regional faces, the custom square, parking, earlier crossing layouts and stop bars. Of 175 earlier crossing records, 170 matched approach IDs and five remained separately protected. Records can overlap near the square. Do not interpret them as 175 unique crossings. The new run resolved 235 requests with 111 additions, 108 retained matches and 16 reserved for the square. The 210 bar requests gave 198 new bars, two existing bars and ten reserved for the square.

The 102 ladders and nine parallel crossings use the existing project dimensions. Fit each shape to the actual road triangles, lifting by 6 mm or 14 mm where an 8 mm resurfacing is present. On 353669s and 353469e the road boundary bisects one shape, so include the adjoining same-grade owner. On College at Payne leave the yellow pair between rungs. At Dixon and Charles use 353668s, 14.5 m out, with the bar inset 62 cm to clear the older approach lines. `network/paint.npz` contains 7,960 white and 618 yellow triangles, each with three XYZ and UV0 corners in Unreal world cm. Combined paint covers 1,539.085 square metres. Convert from the survey with `(100e, -100n, 100(z - 10))`. Keep cast shadows and collision off. `network/markings.json` identifies each face range, station, preliminary landing tests and held items. Use `--trial` on both paint commands to test an alternate controls file separately.

The [2025 VBMP imagery](https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VBMP_Imagery/MostRecentImagery_WGS/MapServer) reviewed 30 December 2026 and the [city's 2020 plan](https://www.fredericksburgva.gov/DocumentCenter/View/17920/News-Changes-Coming-to-William-Street-082120?bidId=) support the William crossing between Adams and Stafford. See [road paint](../roads.md) for the tile index and coverage. [VGIN terms](https://www.arcgis.com/home/item.html?id=0507f50c7db34ac9a726a59c65edd8e1) limit the imagery to general information. The imagery and city materials serve as visual references only. No images enter the build. Use one skewed ladder at 11.4 m on 353117s. Estimate the yellow tapered island and hatch at stations 14 to 105 m west of Stafford on 353324s and a white dashed divider alongside it. The modeled 10.973 m road narrows the island. Omit uncertain arrows here.

The same VGIN imagery informed these individual fits. All stations and widths here are model estimates.

- **Washington at Maury.** Both end views of 353011 show the canal trail crossing on the south bank, roughly 28 m out. At 15.6 m the deck drops more than 3 m to the ground on each side. The fitted station of 29.5 m leaves the last rung inside that road record and puts both central probes within 4 cm of grade. A continuous walk remains unconfirmed.
- **Maury.** The aerial shows a yellow divider from each stop approach to a break at Green. Use the regional pair of 11 cm stripes centered 11.2 cm either side of the axis. Begin 45 cm beyond each stop bar center. End 6 m short of Green on 353485s and 8.5 m short on 353486e. The runs are 85.04 and 117.71 m long. Stripe count and exact spacing are less clear than the line itself.
- **Blue Gray at Lafayette.** The ladder sits west of both junction nodes. Align stations 27.5 m on 353010s and 40.75 m on 353123s across the median. A pitch of 83 cm and a 65 cm bar inset clear the earlier edge stripes. Include three rungs across the adjacent 353531 merge. The north edge lies 6.14 m from the modeled highway axis. Extend both the search for pole sites and the indexed ground far enough to cover the outlying ladder.
- **Princess Anne at Amaret.** The aerial shows a crossing roughly following Princess Anne. The modeled mouth fans out much farther across Freedom Lane and Van Buren. Fit a 22-rung ladder at 17° west of north with a 21.42 m crossing section. Both central probes are within 3 cm of grade, but some side probes miss the narrow north landing. Clip the few overlapping strips of the separately quantized source faces before triangulation.

## Lowering selected raised ends

The screen includes 111 new crossings and 163 earlier matches outside the four reserved square junctions. It excludes seven prior records inside those junctions and five unmatched layouts. The earlier crossings keep their original paint. A near-flush end requires the center and at least three of four side probes to differ by less than 5 cm. Some walk extents come from plans before trimming. The screen and the ensuing game geometry do not certify a continuous accessible route or describe field conditions.

| Initial screening result | New ends | Earlier ends |
| --- | ---: | ---: |
| Near flush | 117 | 116 |
| Raised curb | 67 | 189 |
| Grade change | 15 | 19 |
| No confirmed walk | 18 | 1 |
| Missing landing | 5 | 0 |
| Driveway | 0 | 1 |
| Total | 222 | 326 |

### Reproduce the combined plan

Use the original source readbacks and the completed traffic layout. The workflow below records the sequence used for this revision, including the initial 52 installed cuts. Keep a single writer, preserve every pre-edit input and backup under `Saved/R16Traffic/ramp`, and use the PythonScript commandlet described in [ue_curb.py](ue_curb.py) for UE operations. Each UE receipt identifies the asset, actor origin, material order, UV channels, binary hash and package hash. Do not regenerate original readbacks from revised meshes.

1. Generate the complete pole layout with `streets.py`. Prepare the affected package lists with `ramp.py`. On the original project baseline, use `FRED_CURB=read` for the optional Charles and Frederick pilot or `read_more` for all 52 initial candidate packages. Use `inspect` to record original ownership before any mutation.
2. Run the first group offline. The optional first two commands exercise the three-end pilot. The expanded pass tests 65 candidates outside the central tile. The full pass adds seven narrower or shifted cuts, freezing C315 and X100Y102 byte for byte. It checks 52 landings on 45 assets. Use `FRED_CURB_PLAN=full` for the initial apply and fresh verification. Never apply overlapping pilot and expanded edits to a single mesh.

```powershell
python -B tools/regional/r16/traffic/ramp_build.py
python -B tools/regional/r16/traffic/ramp_check.py --plan output
python -B tools/regional/r16/traffic/ramp_build.py --all
python -B tools/regional/r16/traffic/ramp_build.py --full
python -B tools/regional/r16/traffic/ramp_check.py
```

3. Clear `FRED_CURB_KEYS` for the extension. Run each commandlet read indicated below between the corresponding offline commands. The first survey adds 25 packages. The next survey adds five more for the outlying streets on C1. Keep the intermediate extended plan offline and apply the combined plan once with `FRED_CURB_PLAN=core`, first `FRED_CURB=apply` and then `FRED_CURB=verify` in a fresh commandlet.

```powershell
python -B tools/regional/r16/traffic/ramp_extended.py --survey
# UE read of additional inputs with FRED_CURB_PLAN=extended and FRED_CURB=read_more
python -B tools/regional/r16/traffic/ramp_extended.py
python -B tools/regional/r16/traffic/ramp_check.py --plan extended
python -B tools/regional/r16/traffic/ramp_extended.py --core --survey
# UE read of remaining inputs with FRED_CURB_PLAN=core and FRED_CURB=read_c1
python -B tools/regional/r16/traffic/ramp_extended.py --core
python -B tools/regional/r16/traffic/ramp_check.py --plan core
```

The first extension registers each earlier rung direction against both curb edges. It recovers 121 earlier ends and the previously deferred Dixon and Princess Anne end on 354429s. The last pass examines 33 earlier and two new ends within C1. Its 31 successful cuts include both Hanover and Sophia approaches. C1 uses a regional copy of the terrain. The original WilliamPilot package and handmade streets stay intact. Both removed and added triangles in the five C1 packages must be at least 80 m from the protected Blocks01 rectangle, x = −107 to 7 and y = −128 to 7. The closest measured distance is 118.877 m.

The final plan in `extended/core/output` uses original input face indices throughout. It preserves the original 52 cuts, including their dropped indices and exact binary prefix of added faces. Each new cut must be disjoint from all earlier ones. The last pass preserves all 70 intermediate asset deltas byte for byte. Across the 75 final assets, 27 of the 45 original deltas are unchanged, 18 receive additional cuts and 30 new assets receive their first cuts. Rerun the clearance check whenever poles move.

### Verification and remaining issues

The combined plan replaces 14,282 faces with 69,381 across five terrain meshes, 28 [streamed sections](../../rollout/R8i.md) and 42 CityBlocks finish meshes. R2 terrain supplies collision. Streamed visuals must exactly mirror affected hidden C314 and C320 triangles. The finish follows the base at a nominal 8 mm separation. A cut runs from 26.5 cm beyond the pavement to 1.625 m out on the walk. Preserve the toe, back of walk and collision boundary. Interpolate UVs within each parent face. After registering the crossing, selected cuts move up to 24 cm along the curb while keeping 1.60 m within the paint.

Check 3,425 points per opening and every intersecting plane in the usable center strip. Across 205 openings, 702,125 probes and the face checks give maximum grades of 9.66% across and 9.68% along the curb. Include edge intersections when measuring the separation between the two surfaces. Reloaded values span 5.019 to 10.946 mm. The offline checks measure geometry. The [traffic review](README.md) covers integration.

| Combined outcome | New | Earlier | Total |
| --- | ---: | ---: | ---: |
| Raised ends lowered | 55 | 150 | 205 |
| Raised ends deferred | 12 | 39 | 51 |
| Crossings with both ends near flush or regraded | 73 | 113 | 186 |
| Crossings with one such end | 26 | 40 | 66 |
| Crossings with neither end | 12 | 10 | 22 |

The 51 remaining raised ends include 18 with steep grades, eight with interrupted curbs or walks, seven near existing fixtures at survey time, four near traffic poles, four with excessive skew and three with inconsistent finish clearance. Two share faces with another cut, two lack a unique supporting finish, two fail the boundary check and one meets a driveway. The [landing record](landings.json) preserves each side, including the one where a lamp moved after the survey. Other unresolved transitions include the Washington trail verges, the Blue Gray median and the narrow north approach at Amaret.

### Walking checks

The packaged walker caught two obstructions outside the lowered strips. At Canal and Princess Anne (`353347s`) and William at Liberty and Winchester (`353374s`), a lamp on the left landing blocked the route. Each lamp and its collision moved 1.90 m along the walk. The latter landing still has a raised edge. The live light follows the moved instance.

At Willis and Young, the aerial shows a small traffic circle. The road mesh approximates it as a T. The old `FMW_Willis` paint crossed the middle of the junction. Removing its 58 faces left the actual Young crossing and three yield signs, with 17,810 faces retained on X97Y105. The deleted stripe carried no player collision. Revisit the circle when editing the road shape. At Caroline and George, the nearer line follows a dip in the road. Straightening the stripe alone would make it float.

After the core curb pass, leave `FRED_CURB_KEYS` unset. Use separate PythonScript commandlets with rendering enabled for each action.

1. With `FRED_CURB_PLAN=core`, run [willis.py](willis.py) with `FRED_CURB=willis_apply`, then `willis_verify`.
2. Run [canal.py](canal.py) with `FRED_CANAL=probe`, then `apply`, then `verify`.
3. Rerun [ue_curb.py](ue_curb.py) with `FRED_CURB_PLAN=core` and `FRED_CURB=verify`. It checks the corrected mesh and both actor changes against their original receipts.

### Skewed intersection and median corrections

At Prince Edward and Kenmore (`J353082s`), the endpoints of the visible stop bar on the [2025 aerial](README.md#sources-and-decisions) project to 21.9 and 22.3 m from the network node along Prince Edward. Using that observation puts the stop bar at 22 m and the sign and its collision on the right shoulder at 21 m. The default 7.2 m line left the post on the opposite side. Ten other controls use an estimated left-side placement. Hanover has a one-way approach with a crossing close to the bar. At Powhatan, short connecting lanes and ambiguous paint limit the fit.

The same imagery at US 1 and Fall Hill shows paved median tips. [median.py](median.py) clips two concrete pads to the exposed terrain, about 47 m² in total. The 8 mm offset matches the existing pavement treatment. The soil beneath the finish still carries the player. Slab material and depth are estimates. The 15 new stripes continue the painted walks across the outgoing lanes. Both halves use a ladder pattern for consistency. The northern aerial markings look more like parallel lines. The four [additional displays](signals.md) share the existing crossing phase.

| Surveyed approach | Continuation | Original left end | After the work |
| --- | --- | --- | --- |
| 626135e | 353778e | Ground | Paved median and walk to the opposite sidewalk |
| 626133s | 353552s | Ground | Paved median and walk to the opposite sidewalk |

The 205 cuts and 51 raised ends above are unchanged. Two of the original 19 unconfirmed sidewalks now have a paved refuge. Of the 274 original legs, 188 have two low or improved ends, 64 have one and 22 still have neither. The [landing record](landings.json) lists these two separately. The two full-width checks in [walks.json](walks.json) are additional tests of the same routes.

The final [traffic update](ue_patch.py) kept the original mesh paths. It updated four existing meshes and added the eight bracket and display instances to one existing actor. Its apply mode is specific to the earlier installed pack. The installed project uses the revised mesh signatures and requires no old build or saved authoring files at runtime.

### Amaret and Rocky Lane

The [site evidence](pictometry.md#road-connections) changes five nodes. At Race and Amaret, keep the southeast Race STOP and the opposing DO NOT ENTER for wrong-way entry to Amaret. At US 1 and Wellford, the Amaret arm is an exit from the intersection. The former Race junction on US 1 and the two Rocky Lane junctions no longer attract vehicle signs. The 235 selected crossing legs, 210 bars and all controllers stay in place.

[Race](race.py) covers the former road and curb returns on X95Y94. Of the 138 m² touched, about 76 m² is lawn, 46 m² is jointed walk and 15 m² is curb and gutter. The lawn uses the same material as the surrounding ground. The finish sits 14–41 mm above existing collision.

The old junction also left a 21.41 m break in the double yellow on US 1. [The paint correction](race_paint.py) joins both yellow stripes and adds two 3.05 m white dashes per side. The new gaps of roughly 7.35 m blend into the two existing dash patterns. [The test](race_paint_test.py) checks the paint against both through lanes and the original StreetFinish X95Y95 paint. The 76 added triangles have no collision.

[Rocky Lane](rocky.py) follows the old grade. It has a stone track between retaining walls, a short rail at Caroline and grass meeting an uninterrupted curb at Sophia. The rail leaves roughly 1.26 m and 1.57 m to the walls. Both side paths to the buildings stay open. The regional C315 mesh carries collision for the path, walls and rail. X101Y103 and X102Y103 replace the two sloping concrete strips. The original shared road packages remain unchanged.

[The surface installer](ue_connections.py) and [traffic checks](connections.py) describe the transition from the previous build. Their input fingerprints are specific to that revision. For a later local edit, take fresh readings from the installed game assets. A previous curb or surface receipt has no record of later work on the same mesh.
