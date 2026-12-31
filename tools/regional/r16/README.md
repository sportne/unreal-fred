# R16 · Streets, materials and lighting

Open [the saved city](../baseline/README.md) to play. The smaller Market Square startup map shares the square’s street details and materials. Regional roads, campus, Lee Avenue, the river and the wider city stay in `L_RegionalStream`. Playing either map requires no Python or review images.

## Where to make changes

| Area | What to edit | What remains approximate |
|---|---|---|
| [Market Square](square.md) | One Crown inventory on the existing junction per map, with new hanging art on the six standards. | The hardware and artwork reflect different dates. The signals stay static. |
| [River crossings](bridges/README.md) | Open rails and paths, structural spans, rail viaduct and repaired access at the deck joins. | Pier spacing, rail profiles, lamp positions and walkway widths are approximate. |
| [Tree and lantern detail](prop_lod.md) | The two stock trees and curb lantern keep their original close geometry and add two distance levels. | Transitions depend on the lens and instance scale. |
| [Road markings](roads.md) | Lane count, direction, widths and exceptions feed the white and yellow strips. [Bridge and highway surfacing](deck.md) matches the asphalt between road generations. | Local streets may be unmarked. The Adams–Stafford crossing, tapered island, turn pockets and ambiguous merges need separate layouts. |
| [US 1 at Cambridge Street](bridge.md) | Separate the bridge rails from the through lanes and bring the painted divider up to the median. | The taper and dash spacing are estimates. The far end still limits play. |
| [Hanover Street](hanover.md) | The south walk uphill from Sunken follows the first fitted curb. The bank below it exposes the original ground. | The endpoint is estimated beneath trees. |
| [UMW](campus.md) | The connected Campus Walk, plaza links, approaches and narrower branch walks follow the existing grade. | The northern route reaches the closed bridge tower. Some local slopes remain steep, especially near the Link. |
| [Lee Avenue](lee.md) | A planted verge narrows the visible sidewalk. Two trees and six low beds fit around the existing approaches. | The four existing lamps stay in place. Tree positions are estimated. |
| [Visitor Center passage](passage.md) | The brick approach follows the wall. [218 William](passage.md#sill-at-218-william) has a continuous ivory sill. | The edge of the brick apron is estimated. |
| [Paving and walls](surface.md) | Match relief, aggregate and roughness to joints and wear in the shared textures. | Surface wear is an art decision. |
| [Glass and lamps](light.md) | Building glass, shop reflections, lit rooms and lamp lenses follow the sky. The [lighting module](../../../Plugins/FredLighting/README.md) handles nearby pools and haze. | Rooms are suggested behind opaque glass. Distant façades simplify and unshadowed pools may leak through walls. |
| [River and terrain](river.md) | Projected ripples, shallows, bank tint and wider variation on lawns. | The river is opaque and the shoreline mesh is unchanged. |

Each guide lists its sources, reuse terms and estimates. Public maps and oblique photos were consulted as references. No aerial or street photos are shipped.

## What the game checks covered

The [crossing revision](bridges/README.md) in `38a1a3851fe77d73` passed eleven open routes and eleven intended stops at 4.5 m/s. The same open routes passed the slower checks before the final visual edits. Inspect the arch profiles from the water, rail joins at walking height and both approaches to the inland underpass.

The R16.1 Windows game (`9e296f1e73698bc6`) and the R16.4 bridge revision (`7f9ef02e695e97a5`) passed the same 30 movement checks with the real player capsule. Eleven routes covered downtown, Lee and campus, including the alley turn, square steps and a slope. All eleven also passed at 4.5 m/s. Eight shorter campus walks included the narrow side of the Ball Circle tree well. Four Lee Avenue approaches and seven earlier block checks covered doors, clear passages and expected stops at posts. R16.4 also passed 17 bridge checks, including the four lane tests repeated at running speed and five stops. The William arrival cleared the nearby signal by only about 8 mm. These are selected paths with separate starts. They do not establish access everywhere.

R16.6 repeated the 11 downtown, Lee and campus walks and checked travel on both maps. The final street revision R16.7 (`035f481074ccce2b`) checked 89 packaged views including all six Market Square cameras by day and night. In the 71 views outside the intended changes, the largest mean channel difference was 0.20 on a 0–255 scale. The sky, haze and lamp settings agreed at every matched stop. Three new player walks covered 55 m at the revised Hanover curb and bank.

On both maps the [lighting and travel run](travel.py) checked the sky presets, departure and return, and passage through the four alley lights. The night foot of the William stairs remains darker than the plaza. The [timing report](../r15/gtx/README.md) separates the day circuit and the shorter lamp comparison.

Independent review used the same cameras and randomly swapped sides. Of 50 pairs the reviewer preferred the first R16 in 48, tied one plaza view and favored the earlier alley asphalt in one. The added content often made the later view obvious. After refining the asphalt, light, passage, stripes and Ball Circle, 13 of 16 pairs favored the revision. All three exceptions showed the same lane shift at Sunken. A fresh check of the aerial resolved the shift into two sides of an island and a separate turn arrow. The next review preferred that correction in all three views. It also spotted the unmarked opposite carriageway at Hanson and Cambridge. Both directions now carry lane dividers. That comparison also exposed a pair of transverse walls on the existing [Cambridge Street bridge](bridge.md). After the repair the player crossed the join in all four lanes and stopped at all five intended barriers.

A separate review preferred the local road paint in all 11 comparisons and the [218 William](passage.md) repairs in seven of ten, with three ties. It flagged an abrupt end at College and William, an angular bend on Washington and a steep bank paved as a sidewalk on Hanover. These observations prompted a check against the aerial imagery, the road alignment and the terrain.

In the follow-up, the reviewer preferred all 11 views of the revised College stop and Washington bend. Four of seven Hanover views favored the exposed bank. The paved version read better from high above and in two views of the uphill endpoint. The revised sidewalk has an angular end beside the lamp. The far bank at College and William has a separate steep sidewalk in both versions.

Fifteen blind comparisons and three full-size crops found no material difference from the lighter shared trees and curb lanterns. Six motion checks covered both changes of detail on William, Princess Anne and Caroline. This is a sample at the stock field of view. Check a wider lens separately.

## Rechecking a saved build

The [baseline package check](../baseline/package.py) and the pinned bridge checks can run after the review captures have been removed. For the offline surface, glass, river and Lee tests, run the corresponding generator first. Those tests compare the local authoring outputs, including textures and meshes before Unreal imports them. Running the game does not require those files.

## Integration order

This is a record of the initial installation. Existing maps and assets are the working copy. A review, ordinary cook or material adjustment does not require another installation.

1. Prepare the offline inputs in the individual guides. Finish the [building distance changes](../r15/README.md) before measuring the environment. Check the two maps with the same exposures, skies and lenses.
2. With the editor closed, run [square_run.py](square_run.py), [surface_run.py](surface_run.py), [light_run.py](light_run.py) and [river_run.py](river_run.py) in that order. Each uses its own `FRED_R16_SQUARE_MODE`, `FRED_R16_SURFACE_MODE`, `FRED_R16_LIGHT_MODE` or `FRED_R16_RIVER_MODE`. Use separate UE 5.9 PythonScript commandlets for `apply` and `verify`. The [lighting example](light.md#install-or-verify) shows the invocation. Use `-AllowCommandletRendering -RenderOffscreen -d3d11` for shader and rendered mesh checks.
3. When rebuilding from the 4A originals, verify the [shared prop meshes](prop_lod.md) before refreshing dependencies. Immediately after the lighting check, run `python -B tools/regional/r16/light_pins.py --refresh` and repeat the square verification. This checks the exact successor packages against the earlier 4A release.
4. If upgrading from the earlier city, apply and verify [the passage paving](passage.md) and the [night ambient adjustment](light.md#sky-and-street-lighting) in separate commandlets. Run `python -B tools/regional/r16/pack.py` after all material changes. It hashes the installed dependencies. Run [ue_finish.py](ue_finish.py) with `FRED_R16_MODE` set successively to `assets`, `install` and `verify`. The new meshes reside in `/Game/World/Regional/StreetFinish`. Native World Partition actors carry the ground finishes. The campus overlays and road paint use the existing terrain and road collision. Finish with [deck_run.py](deck_run.py) using `FRED_R16_DECK_MODE` to apply and verify the legacy road overrides.
5. Verify the [Cambridge Street bridge](bridge.md) in a separate commandlet with `FRED_BRIDGE=verify`. Check the later [river crossings and bridge access](bridges/README.md) against the same installed city. Use `FRED_HANOVER=verify` on the two installed [Hanover surfaces](hanover.md). Build the plugin for Win64, [cook both maps](../baseline/README.md#one-local-game-two-maps) and check [package.py](../baseline/package.py). Compare MS01–MS06, William and Caroline, a divided road, a bridge, the campus, Lee and the river. Check both directions of the alley. Include street height, dawn or dusk, night and a second weather state.
6. Use [travel.py](travel.py) for lamp tracking and sky changes, [walk.py](../r15/walk.py) for the pawn and the [GTX routes](../r15/gtx/README.md) for frame times. Keep timed runs separate from screenshots. The travel and walk tests check different things. Free flight can hide an obstruction at a crossing.

The packer groups 101,856 triangles in 84 streamed meshes using 300 m tiles. The 50 additional placements include two hidden tree colliders. Keep the original geographic inputs, source scripts and installed packages. Local screenshots and cook logs are temporary.

For an edit to existing paint, start with the verified pack and copy `inputs.json` to `previous_inputs.json` beside the matched `install.json` and `verify.json`. If the temporary pack has expired, reproduce the existing version before editing. Keep the old mesh assets through installation. Repack and run the three finish passes. This replacement path keeps the same cells, actors, materials and props. The extension below can add paint to a new cell. Changes to object placement still require a layout update. The William dividers and the correction at Sunken Road changed three meshes. The Ball Circle adjustment touched a fourth cell. The final turn pocket and left arrow on William changed only `Finish_X96Y101` in the original group. Three more cells carry both directions of US 1 at Hanson and Cambridge. The paint connection at the bridge changed only `Finish_X97Y93` within this group. Reopen the map after swapping meshes and check for any old references before retiring superseded packages.

### Extending road paint

To add lines while keeping previous paint and pedestrian surfaces, save the same receipts and copy the matched `Finish_*.bin` files to `pack/previous_faces/` before repacking. While testing the change, keep a local fallback for the affected assets and their external actors. Set `FRED_R16_ADD_PAINT=1` for `assets` and `install`. Clear it before the fresh `verify` run. The [extension check](ue_finish.py) matches the packed triangle data by material, preserves the existing pivots and model placements, and admits only new paint. Check the projected geometry separately with [roads_check.py](roads_check.py). A revised triangle can cover an old stripe without matching its bytes.

The [seven local streets](roads.md#local-centerlines) added 11,026 triangles in total. The first pass changed 23 tiles, seven of which needed a new material slot. Four more tiles have paint only. The stop bar and gentler bend revised only two of those 27 tiles, using the existing slots. Compare the partition log before and after cooking, including the package name and cell of every existing actor. Run [the package check](../baseline/package.py) after confirming the new assignments.
