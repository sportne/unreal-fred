# Fredericksburg roadmap

**R17 is complete. R18 starts with the shoreline.** The [six landmarks](tools/regional/r17/README.md#visit-the-landmarks) are in the [reviewed city](tools/regional/baseline/README.md#reviewed-package). Start at the stepped banks and creased island before changing the water material.

The goal is a city residents recognize and enjoy exploring on foot. Aim for roughly 80% fidelity in the 6.31 km² playable area and first 200 m of scenery. Judge that by the view from the street, including distinctive buildings, street proportions, materials, planting and activity. Beyond that band, prioritize the skyline and views into the distance.

[Play the city](README.md#play-the-city) · [Installed model](tools/regional/baseline/README.md) · [Building production](#building-production) · [Open issues](#open-issues) · [Completed work](#regional-foundation)

## Next milestones

Continue [R12–R14 building work](#building-production) in parallel where practical. Establish the cost of the updated city at R18.5 before adding the more expensive effects in R19–R22.

### R17 · Landmarks

- [x] **Fredericksburg station structure.** Added the underside, piers, platform arches, open parapets, braced canopy posts and paired tracks through the station block.
- [x] **Station approaches.** Connected the parking stair and both elevator landings, cleared the Caroline sidewalk and removed invisible barriers across the platforms. Both elevators are closed exterior models.
- [x] **UMW Centennial Campanile.** Connected the [tower and garden court](tools/regional/r17/campanile/README.md) to the campus paths. Checked passage through both arch axes, around the basin and between the hedges.
- [x] **Chatham Manor.** Added the [house](tools/regional/r17/chatham/README.md) and [walled garden](tools/regional/r17/chatham/grounds.md) at the surveyed site. Checked the drive, paths, stepped roofs and four chimneys from both sides and the river. The manor remains scenery beyond the playable bank.
- [x] **Civic buildings.** Revised [City Hall, the courthouse and Fredericksburg United Methodist Church](tools/regional/r17/civic/README.md). Checked the porticoes, roof lantern, unequal towers and entrances from the surrounding streets and skyline.
- [x] **Details at walking height.** Recessed the openings, modeled the projecting trim and softened exposed edges. Kept the small bevels on City Hall’s stone treads out of collision so the player can climb them.

Use the [landmark review](tools/regional/r17/README.md#review) as a starting point. Compare matched approaches in the city. Walk through and around the landmark, including the joins between source records. Test recognition from unlabeled views separately from route checks. Recheck the relevant Market Square views.

### R18 · River, canal and rail corridor

- [ ] Resolve the stepped shoreline and creased island first. Check City Dock, launches, the [24 uncertain far-bank samples](tools/regional/r16/river.md#shoreline-evidence) and the canal edges. Keep depths labeled as estimates. Compare the [existing water and shore](tools/regional/r16/river.md) from the bank, bridges and above before adding shader cost.
- [ ] Continue ballast and track beyond the station. Check the ground 95 m north and 69 m south of the [Blue and Gray repair](tools/regional/r16/bridges/README.md), plus the bridge and embankment joins. Keep the lower rail bed at road crossings and check clearance beneath the decks.
- [ ] Once the banks fit, try flow-aligned ripples, depth tint and reflections separately. Limit foam to turbulent spots around rocks. Check moving views for shimmer and abrupt edges. Keep the canal calmer than the river.

Move on when the river, canal and track meet the terrain convincingly at the reviewed approaches and the [existing travel limits](tools/phase4c/PIPELINE.md#world-boundaries) still work, including access to both islands. Players can currently walk underwater. Swimming and boating are later possibilities.

### R18.5 · Matched performance baseline

- [ ] Repeat the [GTX comparison](tools/regional/r15/gtx/README.md) on the reviewed city. The last full run predates the new intersections. Run the GTX 1650 SUPER and an RTX 4090 reference system on the same packaged build with identical [GTX settings](tools/regional/r15/profile.md), DX11, 80% input and 1080p TSR output. Test native input separately. Compare whole systems, since CPU differences can affect the results. Use the owner's daily driver only on explicit request for this test.
- [ ] Repeat the uncapped core and separate outward tours with matched cameras, time, weather and warm-up. Include MS01–MS06, Skyline, Lafayette and Glide. Check real-time walks, flights and cold starts separately. Record build, CPU, GPU, drivers and settings. Report average FPS, p95 and p99 frame times, frames over 16.67 ms, CPU and GPU times, VRAM and streaming stalls by route.
- [ ] Outside timed runs, capture matched reference views in clear daylight, low sun, overcast conditions and at night. Add wet variants in R20.
- [ ] On the 4090 alone, measure the switch to DX12/SM6 with extra effects off. Establish a 1440p control, then isolate Lumen lighting, reflections, Virtual Shadow Maps and hardware ray tracing against compatible controls. Aim for 60 FPS at 1440p before trying optional 4K. Record any required cook changes. Keep these experiments separate from the GTX profile.

Use these **provisional GTX core averages in FPS** to plan for activity. Revise the estimates after R18.5 and each integrated pass. Judge the 60 FPS goal separately on each normal walking route with activity present.

| R17 | R18 | R19 | R20 | R21 | R22 | R23 |
| --- | --- | --- | --- | --- | --- | --- |
| 78–80 | 76–80 | 74–78 | 70–74 | 68–72 | 60–65 | 65–70+ |

### R19 · Materials and surface detail

- [ ] **R19A · Standards.** Use the [material inventory](tools/regional/r16/surface.md#next-surfaces) to set shared texture scales, base colors, roughness ranges and normal strength on a few contrasting blocks.
- [ ] **R19B · Architecture.** Compare brick bonds, painted stucco, siding and porch finishes against street references. Extend successful treatments to similar buildings.
- [ ] **R19C · Paving.** Match asphalt grain, concrete joints, brick courses and curb transitions to the width and use of each street.
- [ ] **R19D · Wear.** Generate surface maps offline with procedural stains along runoff paths and at ground contact. Reserve decals for local patches, cracks and scuffs.
- [ ] **R19E · Glass.** Balance reflections with recessed blinds, displays or simple room shapes that suggest depth from oblique views.
- [ ] **R19F · Edges.** Compare selective bevels and subtle cavity shading on trim, steps and masonry. Check for dark outlines in shade.

Compare close and distant views in sun, low light and overcast conditions. Look for readable material differences, seams and conspicuous repetition. Compare the GTX cost before wider application.

### R20 · Lighting and weather

- [ ] **R20A · Ambient light.** Use the [sky and lamp controls](tools/regional/r16/light.md#sky-and-street-lighting) to test an ambient cubemap as a low-cost approximation of bounced light in alleys and under porches.
- [ ] **R20B · Exposure and grading.** Use manual exposure as a control. Check façade colors and adaptation on walks from shade into sun.
- [ ] **R20C · Shadows.** Test ambient occlusion and contact shadows at steps and foundations and watch for moving shadow boundaries in long views.
- [ ] **R20D · Atmosphere.** Tune haze and cloud shadows at river crossings and on the skyline. Trial volumetric haze separately.
- [ ] **R20E · Night lighting.** Check the dark landing at the William stairs and the transition to dimmer blocks against fixture references.
- [ ] **R20F · Rain.** Test falling rain, gradual wetting and drying, puddles and shelter under canopies.
- [ ] **R20G · 4090 trials.** Revisit promising R18.5 options at dusk and in rain. Consider an optional preset only if the gains hold in motion at 1440p and 60 FPS.

Check a complete day and weather cycle, including sheltered surfaces, glass, lamp pools and street readability at night. Compare the same dry and wet routes on the GTX.

### R21 · Vegetation and wildlife

- [ ] **R21A · Planting.** Use the [placement research](tools/phase4roads/natural-features.md) and [block observations](tools/regional/blocks/expansion/README.md#furniture-and-foliage) to distinguish individual features from broader stands. Fill thin canopy and vary low planting, rocks and bank vegetation.
- [ ] **R21B · Shared wind.** Drive rain, banners, trees, shrubs and grasses with the same weather and gust direction. Vary sway by height and stiffness.
- [ ] **R21C · Distance.** Fade vertex animation with distance. Check crown motion through detail changes and measure shadow cost.
- [ ] **R21D · Transmission.** Test light through leaves against backlit references and correct distant crown brightness.
- [ ] **R21E · Particles.** Try sparse drifting leaves or insects near the camera. Check density, wind response and cost against bright sky.
- [ ] **R21F · Wildlife.** Try wildlife in a representative river view. Check movement, visibility at distance and return after streaming.

Compare a neighborhood, woodland edge and riverbank at walking height and from above. Keep walks and entrances clear. Measure the wildlife scene on its own before combining it with street activity.

### R22 · Pedestrians and traffic

- [ ] Start with one busy street. Introduce pedestrians and moving vehicles, including cars, vans and trucks. Use the [road directions and crossings](tools/regional/r16/traffic/network.md) and [existing signal phases](tools/regional/r16/traffic/signals.md) as inputs. Check turn paths, stopping, clearances and pedestrian conflicts before extending coverage.
- [ ] Vary character silhouettes and walking pace. Check foot placement, waiting and crossing animations alongside wheel rotation, steering and brake lights. Check headlamp reflections on wet streets. Simplify distant animation gradually.

Watch complete signal cycles from the sidewalk and follow traffic through a streamed boundary. Check for blocked paths and vehicles or people disappearing during normal travel. Measure the busy street alone and with wildlife and upgraded surfaces.

### R23 · Integrated performance and polish

- [ ] Tune scalability for shadows, foliage, reflections and crowd density on each tested profile. Watch for TSR ghosting, flicker and abrupt detail changes around wires, leaves, glass and moving people. Recheck with the walking camera during turns and on stairs.
- [ ] Compare the complete city with the R18.5 baseline using the [same routes](tools/regional/r15/gtx/README.md). Revisit Lafayette, Glide, the skyline and cold starts. Compare near and middle-distance shadow costs on matched flights. Check [streaming pauses](practices/transfer.md#streaming-and-frame-timing) at normal speeds and after instant travel. Test loading the destination before switching views.
- [ ] Review matched walks and flights in daylight, darkness and weather. Include MS01–MS06, both alleys, landmarks, the district transitions and perimeter. Verify the game loads from a clean Git LFS checkout. Resolve source permissions and credits before distribution.

Aim for **60 FPS with activity present** on the GTX 1650 SUPER using the GTX profile at 80% input and 1080p TSR output. Measure native input separately on the same build. Report each walk's average FPS, p95 and p99 frame times, frames over 16.67 ms and visible tradeoffs. Review the integrated city for recognition, artistic quality and technical correctness with the owner. Market Square remains the startup map unless the owner chooses otherwise.

## Building production

The first regional pass reached seven downtown blocks and [271 surrounding areas](tools/regional/blocks/expansion/README.md#find-a-block). A building appearing in that pass can still have estimated façades, a simplified roof or an earlier collision shape.

| Milestone | Current state | Remaining work |
| --- | --- | --- |
| R12 · Homes | R12A established the tools. R12B tested 100 addresses. By the end of R12C, 133 of the first 200 had replacements, plus 324 Wolfe. | Continue by block. Check [uncertain heights](tools/phase4c/PIPELINE.md#building-references), grade, porches, side wings, rows and roof junctions. |
| R13 · Shops, mixed uses and institutions | Partial. Downtown and surrounding blocks have a first pass. | Apply the [building toolkit](tools/regional/buildings/README.md) by building family. Improve shared designs where the same gap recurs. Reserve individual landmarks for R17. |
| R14 · Scenery | Partial. Distant buildings and trees provide a backdrop. | Finish outstanding sites in the first 200 m beyond the playable boundary. Review visible outer roads, including missing I-95 approaches, and horizon gaps from normal viewpoints. |

**[67 addresses retained earlier models](tools/regional/buildings/production/Core/recovery.md) at the R12C review.** This total includes 40 from the original R12B group (five retried, 35 awaiting a first retry), 17 from Ring and ten from Arc. Count each address once and check later block edits before retrying.

Use the [block workflow](BLOCK_WORKFLOW.md) and [production instructions](tools/regional/buildings/production/pipeline.md). Preserve existing edits and IDs. Compare new work against evidence and neighboring buildings. Keep the earlier model where the result is uncertain or obstructs access. Record effort per accepted addition separately from estimates and held sites.

## Open issues

These are known exceptions to the installed work. Recheck them when the related area or system changes.

| Area | What remains |
| --- | --- |
| Crossings and signs | [86 crossings](tools/regional/r16/traffic/landings.json) have 51 raised curb ends and 57 other landing concerns. Two lines remain ambiguous at William and Washington, and Caroline and Dixon. Check the Willis and Young circle and obscured Washington Avenue corners at Russell, Fauquier and Pierson. [Survey limits](tools/regional/r16/traffic/pictometry.md) matter for sign placement. |
| Streets and walks | [Road coverage](tools/regional/r16/roads.md#coverage) includes uncertain turn lanes, US 1 near Mary Washington Boulevard, Hanson and Cambridge, bridge lines and ramps. Revisit Washington Avenue, College at William, the Hanover lamp, the William bank at College, sidewalk gaps and garage approaches. Check the William signal mast if the player or landing changes. |
| Bridges and campus | Check the [US 1 fascia and Chatham pier spacing](tools/regional/r16/bridges/README.md#earlier-crossing-estimates), [Alvey canopy clearance](tools/regional/r16/campus.md#alvey-drive) for vehicles and the [UMW approaches](tools/regional/r16/campus.md) near the Link and the closed bridge tower. |
| Evidence and access | Match photo targets to current IDs. Prioritize uncertain foundations, merged façades, doors, signs and tree positions hidden in aerial views. Respect [source restrictions](tools/phase4c/PIPELINE.md#inputs-sources-and-recovery), including unresolved Overture and OSM reuse and the city's [sidewalk presence allowance](tools/phase4roads/regional.md#check-which-side-has-a-sidewalk). Keep municipal GIS geometry and private reference images out of the game package. |

## Regional foundation

| Completed work | Decision and reference |
| --- | --- |
| R1–R6 · Regional coverage | Protected Market Square and assembled streets, terrain, buildings, ground and trees. Every terrain sample gets a plausible finish. Planting has separate exclusions. [Coverage and limits](tools/regional/rollout/README.md#regional-coverage) |
| R7–R10 · Measurement and adoption | Measured the combined region, tested rendering and collision changes and adopted the [R8i foundation](tools/regional/rollout/R8i.md). The modular building trials informed later production. The current city supersedes the standalone experiments. |
| R11 · Building methods | Tested automated fitting, imagery and reusable components. The resulting [production tools](tools/regional/buildings/production/README.md) support supervised batches and individual corrections. The [F10 developer menu](Plugins/FredDevMenu/README.md) was added alongside R12A for development builds. |
| R15 · Performance | Adopted building and tree distance models. The [daytime comparison](tools/regional/r15/gtx/README.md) averaged 80.62 FPS using the [optional GTX profile](tools/regional/r15/profile.md), above the 70 FPS average goal before adding activity. Skyline, Lafayette and Glide each fell below 70. A later [woodland change](tools/regional/horizon/README.md#packaged-city-check) gained about 6% on two flights with slower 99th-percentile frames. |
| R16 · Environment | Integrated [street furniture, planting, paths, road markings, materials, bridges and lighting](tools/regional/r16/README.md). The sky cycles through clear, cloudy and overcast conditions. Rain and wet surfaces remain future work. |
| R16A–D · Street controls | [Screened 382 junction nodes](tools/regional/r16/traffic/README.md#what-the-coverage-means), added signs, markings and curb transitions, and animated 27 signal groups. Timings and many positions are estimates. The game has no driving simulation yet. |
