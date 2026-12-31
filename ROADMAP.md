# Fredericksburg roadmap

**Next up is R17, starting at Fredericksburg station.** The city is playable. The [R16 build reviewed on 31 December 2026](tools/regional/baseline/README.md#reviewed-package) includes street controls and the Amaret, Race and Rocky Lane corrections. The shortlist is ready. The station has reference research, and Chatham Manor and the civic buildings have initial views.

The goal is a city residents recognize and enjoy exploring on foot. Aim for roughly 80% fidelity in the 6.31 km² playable area and first 200 m of scenery. Judge that by the view from the street, including distinctive buildings, street proportions, materials, planting and activity. Beyond that band, prioritize the skyline and views into the distance.

[Play the city](README.md#play-the-city) · [Installed model](tools/regional/baseline/README.md) · [Building production](#building-production) · [Open issues](#open-issues) · [Completed work](#regional-foundation)

## Next milestones

Continue [R12–R14 building work](#building-production) in parallel where practical. Before adding the more expensive effects in R19–R22, repeat the [GTX comparison](tools/regional/r15/gtx/README.md) on the reviewed city. The last full run predates the new intersections.

### R17 · Landmarks

- [ ] **Fredericksburg station.** The railway looks suspended when seen from the parking lot. Fit the underside, supports, parapets, platform and canopy ends around the existing depot. Continue the visible rails through the station block. Check the apparent gap in the right sidewalk when approaching the Caroline crossing from the south.
- [ ] **Chatham Manor.** Compare the roof and chimney silhouette, the entrance from the drive and the way trees frame the house. Preserve the long views across the grounds.
- [ ] **Civic buildings.** Check the roof lantern, towers, columns and corner entrances from the surrounding streets and skyline. Spend detail where it changes recognition.

Start with the [19-view assessment and station references](tools/regional/r17/README.md) and [station block notes](tools/regional/blocks/expansion/station.md). Compare matched approaches and the drop-off, walk under the deck and along both sides, and check steps, headroom and collision. Preserve the traffic lanes and existing bridge work. Check recognition without directions separately from the route test. Recheck the relevant Market Square views.

### R18 · River, canal and rail corridor

- [ ] Resolve the stepped shoreline and creased island first. Check City Dock, launches, the [24 uncertain far-bank samples](tools/regional/r16/river.md#shoreline-evidence) and the canal edges. Keep depths labeled as estimates. Compare the [existing water and shore](tools/regional/r16/river.md) from the bank, bridges and above before adding shader cost.
- [ ] Continue ballast and track beyond the station. Check the ground 95 m north and 69 m south of the [Blue and Gray repair](tools/regional/r16/bridges/README.md), plus the bridge and embankment joins. Keep the lower rail bed at road crossings and check clearance beneath the decks.

Move on when the river, canal and track meet the terrain convincingly at the reviewed approaches and the [existing travel limits](tools/phase4c/PIPELINE.md#world-boundaries) still work, including access to both islands. Players can currently walk underwater. Swimming and boating are later possibilities.

### R19 · Materials and surface detail

- [ ] Use the [material inventory](tools/regional/r16/surface.md#next-surfaces) to try painted stucco, siding and porch finishes on a few contrasting blocks. Vary roughness, wear and relief at believable scales. Extend the useful shared treatments to similar surfaces.

Compare close and distant views in sun, low light and overcast conditions. Look for readable material differences, seams and conspicuous repetition. Compare the GTX cost before wider application.

### R20 · Lighting and weather

- [ ] Build on the [sky and lamp controls](tools/regional/r16/light.md#sky-and-street-lighting). Check the dark landing at the William stairs and the transition to dimmer blocks against fixture references. Add falling rain, wet surfaces and transitions into and out of wet weather.

Check a complete day and weather cycle, including sheltered surfaces, glass, lamp pools and street readability at night. Compare the same dry and wet routes on the GTX.

### R21 · Vegetation and wildlife

- [ ] Improve thin canopy, distant crown brightness, low planting variety, rocks and bank vegetation. Use the [placement research](tools/phase4roads/natural-features.md) and [block observations](tools/regional/blocks/expansion/README.md#furniture-and-foliage) to distinguish individual features from broader stands.
- [ ] Try wildlife in a representative river view. Check movement, visibility at distance and return after streaming.

Compare a neighborhood, woodland edge and riverbank at walking height and from above. Keep walks and entrances clear. Measure the wildlife scene on its own before combining it with street activity.

### R22 · Pedestrians and traffic

- [ ] Start with one busy street. Introduce pedestrians and moving vehicles, including cars, vans and trucks. Use the [road directions and crossings](tools/regional/r16/traffic/network.md) and [existing signal phases](tools/regional/r16/traffic/signals.md) as inputs. Check turn paths, stopping, clearances and pedestrian conflicts before extending coverage.

Watch complete signal cycles from the sidewalk and follow traffic through a streamed boundary. Check for blocked paths and vehicles or people disappearing during normal travel. Measure the busy street alone and with wildlife and upgraded surfaces.

### R23 · Integrated performance and polish

- [ ] Compare the complete city with the [GTX baseline](tools/regional/r15/gtx/README.md). Revisit Lafayette, Glide, the skyline and cold starts. Compare near and middle-distance shadow costs on matched flights. Check [streaming pauses](practices/transfer.md#streaming-and-frame-timing) at normal speeds and after instant travel. Test loading the destination before switching views.
- [ ] Review matched walks and flights in daylight, darkness and weather. Include MS01–MS06, both alleys, landmarks, the district transitions and perimeter. Verify the game loads from a clean Git LFS checkout. Resolve source permissions and credits before distribution.

Aim for **60 FPS with activity present** on the GTX 1650 SUPER using the GTX profile at 80% input and 1080p TSR output. Measure native input separately on the same build. Report slow frames and visible tradeoffs alongside averages. Review the integrated city for recognition, artistic quality and technical correctness with the owner. Market Square remains the startup map unless the owner chooses otherwise.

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
