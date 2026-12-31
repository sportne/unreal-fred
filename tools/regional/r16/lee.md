# R16 · Lee Avenue

The east side from 707 through 717 has a narrow grass verge and a 1.74 m concrete walk. Keep the original curb, walking surfaces, street lights and paths from the [BN block](../blocks/expansion/bnstreet.json) and [Arc houses](../buildings/production/Arc/README.md). The finish covers part of the wide concrete and carries lawn up to the existing approaches. The doors, thresholds and collision under the walk are unchanged.

## Evidence and fit

The [March 17 and 26, 2026 street observations](../streetscene/street.md) show a planting strip and two east-side lamps. The [January 20 BN observations](../blocks/expansion/station.md) describe the porches and gardens. Fredericksburg Parcel Viewer and EagleView images were private visual references only. The [VGIN](../../../data/README.md) Q3 2026 road alignment and Q4 building outlines are CC0. The December 27, 2022 USGS 3DEP returns are public domain. They inform modeled grades and [two possible crowns](../streetscene/foliage.md). No images or municipal tree records enter these assets.

The earlier trial used the 1.77 m R2 slab. The integrated BN block already extends the concrete to 2.83 m, adds lawns and preserves the four Arc approaches. The regional instance check found the two east-side timber lamps at stations 86.02 and 123.03 m and two across the road. Keep all four. No new light sources or poles are needed.

The [recipe](lee.py) measures station north from the south end of VGIN road 353652 and offset toward the houses. Between stations 81.70 and 134.00 m, the proposed verge runs from offset 4.901 to 5.54 m. The walk continues to 7.28 m. A 45 cm extension of each lawn meets it around the angled house paths. Openings through the verge follow existing entries and drives. Only the visible finish moves. The ground, R4 scatter holds and original house meshes stay in place.

| Front | Proposed planting |
| --- | --- |
| 711 | Small flowering group along the porch. Leave the yard open. |
| 713 | Tree at station 110.81 m, offset 8.52 m. Keep the clipped hedge and two uneven groups of tufts on the opposite side from the steps. |
| 715 | Tree at 122.92 m, offset 8.94 m, about 2.05 m from the trial site. The old stem landed on a BN driveway. Turn the low branch away from the drive and narrow both shrub groups between the drive and the right approach. |
| 717 | Leave a break between the hedge and the taller flowering group near the approach. |

These are estimates of summer habit, species, size, widths and placement. The 715 drive ends at the modeled porch. Its actual use and location need confirmation. Preserve it as paving for now. The [trial planting](../streetscene/understory.md) supplied the group names, habits and variation. Eight rounded soil patches follow the ground triangles under the two trees and six groups. The two StreetTree meshes and the [project's low plants](../streetscene/lowplants.md) reuse existing assets. The adapted planting totals four hedge sections, nine shrubs and 33 grass clumps.

## Rebuild and check

Use the regional road plan, C314 R2 and R3 readbacks, R8i trunk cache and Phase 4A StreetTree transfer. The house check uses the verified R12C export under `Saved/regional-rollout/R12C/Hverify` or the [cumulative Arc transfer](../buildings/production/Arc/README.md#continue-the-neighborhood) in `R12C/live`. To refresh the stock instance inventory, run [lee_probe.py](lee_probe.py) in a UE 5.9 Python commandlet on this project. It reads CityBlocks_X98Y102 and writes `Saved/R16/lee/actors.json`. The initial offline checks used the broader `Saved/R15/city_actors.json` inventory of the same city.

```powershell
python -B tools/regional/r16/lee.py
python -B tools/regional/r16/lee_test.py -v
```

[Packing](pack.py) reads `surfaces.npz`, `materials.json` and `placements.json` under `Saved/R16/lee`. The Lee portion fits one tile with 384 sod and 213 soil triangles, four visible instance groups and two hidden trunk cylinders of radius 12 cm and height 2.2 m. The new surfaces use the same sod repeat and central loam texture region as BN.

The [offline checks](lee_check.py) and [reload tests](lee_test.py) found 6 mm of cover above the old concrete and 9 mm above the lawn. Low plants clear paving by at least 16 cm and the exported house and entry geometry by 16.4 cm. The lowest branches clear pavement in plan by 38.4 cm. The nearest crown-to-porch gap is 20.3 cm at 713. Controls reject a duplicated pole, lifted shrubs, an obstructed approach and the old 715 branch orientation.

The [Lee walking leg](../r15/walk.py) passes 39.3 cm from the nearer post edge with a 34 cm player radius. Four additional round trips in `routes.json` start at this leg and release movement 85 cm short of the nominal porch end of each approach. The offline checks trace a 1 m strip toward each step. Recheck in the game, including Lee, LeeWalk, LeeLength, LeeClose and LeePorches, door visibility, crown clearance and roots on the slope. The packaged walker and visual review remain separate from these geometry tests.
