# R19 surfaces

## Installed selection

On 1 January 2027 the [city](../baseline/README.md#reviewed-package) advanced
from R18 (`133dff10`, package `973d63f4536b3e6e`) to `b65895bc8ab13e2a`.
The 94 regional terrain meshes and C320 bank use smooth normals, with
fine relief and softened ground color on the shared ground pages. The
160 m canal reach has the revised soil profile and six-metre blends.
The shoulder texture covers only the three reviewed C320 towpath sections.
The shared Caroline common brick uses the new color and relief pair.

The second selection, package `2fe88e749a343d2d`, replaces 11 assets
in place. These are three mineral paint instances, six asphalt and concrete
textures, the residential palette with glass and step wear, and C320 with
the 22.5 m west bank repair. Three paint textures in `/Game/R19Pilot/Fronts`
join the original seven R19 assets. All six siding colors keep their original
parents. The separate asphalt mask retains all 22,373 active texels from
the study's canal band. The campus band is neutral.
The brick material lives in the shared library, outside Market Square's
487 unchanged packages. No actor placement changes were needed.

From the repository root run `python -B tools/regional/baseline/increment.py final check`
to check hydrated content. The [package audit](../baseline/package.py)
also compares the cooked R19 selection against the 21 installed assets.
These checks work without the study. The study and promotion commands
below describe the historical R18-to-R19 change. Do not replay the R18
study against already adjusted terrain. In the original checkout the
selection was applied after the revision using
`transitions.py --towpath-only` and `adopt.py promote`.
Unreal readback checked 35 direct game dependencies, 482,710 terrain
and 24,157 raised-bank faces, plus the 5,120 revised shoreline triangles.

Fifteen matched packaged views at 1280 × 720 covered the bank, path,
brick, concrete and campus controls and MS01–MS06. In the blind review
of five selected pairs, Opus 5.6 high favored the revised ground and
shoreline in four and tied the brick close-up. These were stills at noon
before the west bank repair.

## Regional rollout

The 1 January 2027 city package `425c284d9a2ed53e` extends the second selection.
The coverage comes from following dependencies from the regional map and
its external actors in the adopted city. Mesh counts include hidden collision
copies and objects that use a material on a single part. They cannot tell us
how many buildings look different.

| Treatment | Production coverage | Limits |
|---|---|---|
| [Walls](region_walls.py) | Both Regional02 brick colors, five trim and masonry finishes, four more painted wall colors. 577 distinct meshes reference at least one of the eleven materials. | Retains existing brick courses. The accent on returns assumes the Regional02 UV convention. Existing siding and step treatment stay. |
| [Retail](region_shop.py) | 536 modeled display panes including transoms, 109 owner records across the original square, A–G and 49 expansion areas. 132 matching material slots on 83 meshes. | Position, facing, elevation and width restrict the effect. Four illustrated backdrops suggest depth. They do not document actual businesses or create enterable rooms. |
| [Gravel](region_ground.py) | 86 yard plans intersect 61 surface meshes. The grain is 22% finer than the Sophia trial. Wear follows likely approaches and margins. | The existing mesh clips the plans. Retain the five custom colors, Summit’s own finish, the canal and the campus lawn edges. |

The [runtime code](../../../Plugins/FredLighting/Source/FredLighting/Private/FredSurfaces.h)
loads four replacement instances once per regional game world. It checks
existing levels and newly visible cells. Standalone Market Square keeps the
original appearance. The editor viewport alone does not run the replacements.
Use Play on `L_RegionalStream` or the packaged city. The two lookups rely on
their full-resolution first mip. Check them again before reducing texture
resolution in a device profile.

These dry finishes use existing project textures, generated illustrations and
geometry from the project’s own building and paving recipes. No new photographs
or third-party artwork were added. The [glass list](region_shop.csv) records
the final modeled panes in Unreal metres. Regenerate affected entries when
changing shop geometry. To inspect coverage, use `region.py inventory` in
an isolated study, then `bindings.py` against the generated graph. Use
`bindings.py --write` only when deliberately replacing the runtime list.
The study installation steps target the previous city. They are unnecessary
for playing the installed build.

### Packaged GTX comparison

[Regional schedules](region_compare.py), 1 January 2027. The GTX 1650 SUPER
ran UE 5.9 DX11, 1920 × 1080, TSR at 80% input. Each package had 4,400
scored stationary frames. The core includes MS01–06. Captures were separate.

| Views | 2fe88e74 fps | 425c284d fps | Previous / new p95 ms |
|---|---:|---:|---:|
| Core | 85.30 | 84.47 | 15.01 / 15.10 |
| MS01–06 | 94.80 | 93.65 | 11.98 / 12.18 |
| Outside | 111.00 | 109.59 | 11.10 / 11.32 |
| Surface details | 97.48 | 97.48 | 11.95 / 11.86 |

One frame at Glide-220 took 16.74 ms. All other scored frames and all
baseline frames met 16.67 ms. Sampled peak graphics memory rose from
1,927 to 1,935 MiB. Lafayette-410 fell from 75.56 to 73.62 fps.
No level loads or confirmed stalls appeared in the scored intervals.

The earlier rollout package `1d0dd6a5` averaged 84.18 fps in the core,
107.63 outside and 98.81 on details. It had 22 frames over 16.67 ms,
including 14 early at Lafayette-410, six at Chatham and one each at
Carter and the skyline. The slowest took 18.47 ms. The variation between
runs makes individual small changes hard to attribute to the materials.
These stationary tests do not measure travel or streaming hitches.

### Production art review

The 40 paired GTX views cover 14 storefronts, six gravel sites, six
architectural details, eight context checks and MS01–06. They compare
the installed second selection with the regional rollout. Camera poses,
shot times, GPU, resolution and field of view matched within each pair.

After the first blind review, we warmed the upper shop glass at dusk
and varied the wall pictures. Two fresh blind Opus 5.6 high sessions
judged 26 final pairs with mixed left and right assignments. The rollout
won all 12 shop comparisons, all six gravel views, three painted walls
and one brick view. Two brick views and the two context controls tied.
These were selected views of relevant finishes, not a random city sample.

Depth behind the shop windows and believable gravel scale made the
largest differences. The two adjacent displays at the regional shop
still share a print and layout. Upper glass at 920 Caroline still
looks dim at dusk. A few blind-covered returns meet open displays.
Some gravel edges remain hard, with coarse chips close to the camera.
Both builds show the same workshop grade error. See the
[open items](../../../ROADMAP.md) before changing the geometry.

## Final surface pass

The second selection was the control for this earlier study. The regional
rollout adapted the shops and gravel. All are dry finishes estimated from project artwork.
There is no new survey, geometry, collision, campus treatment or lighting.

- [Sophia Street and C320](dryland.py) share one 1024² stone tile.
  A lot mask on the X100Y100 limestone adds grit, wheel wear and two
  patches of residue. The canal uses elevation to vary sediment near the
  water. The material also reaches beyond the two joins on the same pool.
  The angular east outline is unchanged.
- [Caroline](shop.py) uses an original 2048 × 256 illustration projected
  behind six shop fronts. The shelves are fictional. The shader limits
  the projection to this row at street level, but all users of the shared
  display material inherit the additional texture dependency.
- [Lee](trim.py) tests six siding tints with 40% of the previous brush
  variation, the same 160 mm courses and relief, plus dry wear at sill
  lips and step ends. A few threshold profiles share the same coordinates.
  A permanent change would also need to update the Wolfe parent check and
  the R12 palette check.

For a comparison from the second selection, start with an empty study
location and use `trial.py prepare`. Run [bounded.py](bounded.py) with
`prepare`, `photos Adopt19`, `apply`, `photos Bounded19` and `readback`
in order. Use fresh capture names if either exists. These are 30 matched
Unreal game views per side at 1280 × 720, including MS01–06. They test
appearance only. The earlier GTX figures do not measure this pass.

### Independent review

Two blind Opus 5.6 high reviews compared 23 pairs with varied left and
right assignments. The reviewers preferred the trial 13 times, tied nine
and slightly preferred the installed boards at dusk. The six Market Square
views showed no appreciable change. A fresh process verified material
bindings and the six siding tints after texture compilation finished.

- All seven storefront views favored the trial, particularly at dusk.
  The back wall can read as a mural from below. Repeated lamps, abrupt
  ends and shelving that appears to turn a corner limit reuse elsewhere.
- All four lot views favored the gravel. The reviewer suggested reducing
  stone scale by about a quarter and softening a dark patch. The wear
  reads more as staining than distinct wheel paths.
- Both east bank views favored tan sediment. The other two bank views
  tied. The lighter band still emphasizes a continuous shelf, especially
  under cloud. Keep the existing bank for now. Consider the waterline
  with wet surfaces in R20 and irregular planting in R21.
- The other Lee views tied. Keep the original lap boards and the already
  installed step treatment. Additional edge dirt made little difference.

## Campus pavement investigation

The visible grass at Jefferson, Simpson and the double walk comes from
CityBlocks surface meshes. The study assigned the wear material to
`MI_3L_Sod`. All 30 lawn samples beside the paving instead hit
`MI_3L_Privet`. The distance mask followed the paving correctly.

[The probe](campus_probe.py) tested a copy of the visible material on
those three lawn slots in the study only. The median maximum channel
change at sampled pixels above 20% predicted wear was 24, 13 and 9
out of 255 respectively. Beyond 0.5 m the median and 95th percentile
were zero in all three 1080p views. The shared shrub material stayed
intact. This confirms the cause in a private game run.

The blind review preferred the clean edge in all three pairs and a
detail crop. The broad gray band reads as haze. If revisited, test
broken patches of exposed soil at a worn corner in sun and shade.

## Combined finish review against 5be9e528

This study used the first installed selection as its control. It included
the stronger siding that was left out of the second selection.
New appearance is estimated from existing project
artwork. No new imagery was imported. The 3M4 George Street concrete
reference informed the existing paving. March 26, 2026 obliques of
713 and 719 Lee informed the original houses and were visual references only.

1. **Architecture.** Three painted wall finishes use the quieter mineral
   treatment. Six tints share one neutral lap-board map with the existing
   160 mm grooves. The Germania instances need an instancing-capable parent.
   Reuse a dedicated copy for all six so the original Market Square master
   stays untouched. The three paint instances are referenced by 182
   CityBlocks building meshes and the siding by 102 R12 meshes.
2. **Paving.** Three color and normal pairs preserve existing UVs and joints.
   The road gains exposed aggregate, formed ramps gain short tooling marks
   and segmented walks gain panel variation and joint wear. No change to
   curb shape, campus lawn edges or the shoulder mask.
3. **Glass.** The R12 residential palette keeps its fictional reflected
   street and existing blinds. Increase daylight contrast and bring out
   the folds at close range. The isolated SM5 estimate rises from 81 to
   112 instructions at the same two texture samples.
4. **Wear and edges.** Replace 152 triangles at the west shoreline with
   360 across 22.5 m, preserving the water and the two ends. Change grain
   and roughness on painted trim and cast surfaces and polish the edge
   of step nosings without new stair geometry. Omit the contact shadow
   because unrelated sills, foundations and walks use the same cast color.

From a clean study of this revision, use `finish_views.py Start19` and
`finish_views.py ArcA19 arc`, then `complete.py prepare` and `complete.py`
with Python and `-B`. Use new output names for the second set of views.
The arc covers 4.4 m at 30 fps and includes a separate west endpoint check.
Compare both packages with the same `compare.py` schedules described below.

### Review decision

Opus 5.6 high judged 12 unlabeled, order-varied pairs in the corrected
build. Nine favored the revision and three tied. The earlier 22 pairs
were diagnostic. A missing instancing flag on two siding colors invalidated
that package. After correcting it, all 35 matched stills and the short
camera pass loaded without a material fallback. Camera and lighting commands
matched at the same frames. A separate review favored the new reflection at
each of nine sampled angles on one window. The reflections are still an
approximation, with some blocky shapes at grazing angles.

Adopted after review:

- Keep the west bank repair. The hard soil wedge disappears, with some
  repeated fringe texture and a faint crease still visible. The original
  east bank remains angular.
- Keep mineral paint, cast surfaces, step edges and glass. Watch for cloudy
  patches under overcast light. Keep the original siding. The stronger
  streaks competed with the lap lines even though the combined house
  views generally improved.
- Keep the paving adjustments for their close views. The improvement at
  normal street distance is slight. Check the joint chips for repetition.
  No new runoff decals, gravel treatment or citywide edge bevels.

The [R12 graph check](../buildings/runtime/ue_palette.py) follows the tagged
color and roughness outputs back to the original encoded inputs. In a fresh
process `complete.py check` verified that graph, the emissive code, siding
usage, pool triangle count and six paving textures. Retaining the original
siding preserves the stock parent check in [Wolfe](../buildings/wolfe/ue_assets.py).

### Combined GTX results · 1 January 2027

GTX 1650 SUPER, UE 5.9 DX11, 1080p TSR at 80% input. Fixed views, 4,400
scored frames per package. No movement or loading claims. Control
`b65895bc8ab13e2a` versus study `e7c54532cbb9667c` including experimental
siding. No level events in scored windows. The square subset is part of
the core. No separate timing of individual finishes.

| Views | Control fps | Study fps | Study p95 ms |
|---|---:|---:|---:|
| City core | 84.9 | 84.0 | 15.16 |
| MS01–06 | 94.2 | 93.3 | 12.19 |
| Outside | 111.0 | 109.7 | 11.36 |
| Surface details | 99.3 | 100.8 | 11.33 |

Seven frames exceeded 16.67 ms versus one in the control. Five were at
Glide-220, the slowest view at 66.6 fps with one 20.40 ms frame. Skyline
and Lafayette-410 had one each. Lafayette-300 went from 83.2 to 78.4 fps,
Lafayette-410 from 74.1 to 75.1. Peak sampled video memory was 1,934 MiB
versus 1,935. In seven matched GTX captures the two UMW brick approaches
looked unchanged. The concrete walk picked up the shared slab finish.
No campus wear band was applied.

## Study scope

UE 5.9 experiment against the R18 city. The timings below refer to the
earlier broader study, before the installed selection became the control.
See [R19](../../../ROADMAP.md#r19--materials-and-surface-detail).
All new signals and dimensions are artistic estimates generated locally
from project code and existing Germania, Elm, Market Square and regional
assets. No new survey, photography or third-party textures entered the build.

## Ground

- Probe visible regional terrain, excluding far replacements and separate
  constructed surfaces. In these 94 source meshes the first material is
  regional ground. Of 482,710 such triangles, 446,539 had three identical
  corner normals within 0.0001. This includes legitimately level ground.
- Angle-weight normals at coincident corners connected through a shared edge,
  in world space across batches. Skip faces steeper than 65°, turns over
  45°, ambiguous creases and isolated point contacts. After a fresh UE load,
  all surveyed ground positions and face IDs matched exactly, with 1,222,232
  updated normals. No elevation or collision edits in this pass.
- Separately add fine relief and roughness around 0.87, sampled twice from
  one new 1024² linear BC7 tile at 4.096 m and 7.31 m. Keep existing base
  color, then reuse the field for irregular green and straw patches. Cover
  is estimated from color, so mixed pixels near boundaries can be affected.
  Five shared instances can affect other consumers, including the bank.
- The R18 raised bank overlaps regional ground. All 24,157 earth triangles
  originally had flat normals. Changing 65,560 corner normals left coordinates
  unchanged and softened the apparent ledge under the path. The angular gravel
  and water edge survived.

UE logged near-zero tangents or binormals on some multi-material meshes.
The experimental ground shader uses world-space normals. Check dependent
materials on other slots before promotion. The source readback does not
establish runtime collision or motion stability.

## Building materials

The [R16 inventory](../r16/surface.md#next-surfaces) motivated a 1.60 m
paint tile with mineral grain and roughness around 0.87, then color and
roughness variation in six siding finishes. Preserve 160 mm courses,
2.40 × 1.92 m repeats, grooves and mean tint. The three paint and six
siding instances are shared. Check long walls and shadowed returns.
The glass trial changes reflection contrast on the R12 glass palette
with the existing R16 imagined opposite street. The stair trial adds
ten triangles per house on 713 and 719 Lee for a 7 mm chamfer and a
40 mm contact band. Complex collision can follow the chamfer.

## Independent art review

The first stills used UE 5.9 game mode, 1280 × 720, D3D11, 100% TSR,
78° field of view and fixed sun and weather per view. Opus 5.6 at high
effort judged unlabeled pairs with order varied per image.

- Five ground pairs produced three preferences for smooth normals, one
  for the original riverbank and one tie. Fine relief alone had little
  impact. Initial color variation won three and tied one, but large dry
  patches looked muddy. Reduce dry-ground variation by about 27% and
  warm the dark flecks.
- Initial paint won four but looked mottled in shade. Reduce variation
  20% for cream and one third for the other two tints. Siding gained little.
  Stronger glass won three daylight pairs. Check moving reflections and
  blind visibility. Both stair pairs tied. Favor tread texture and finished
  ends over repeating the chamfer across the city.
- The reviewer strongly preferred the smoothed bank in both isolated
  pairs and the combined treatment in both canal views. Quieter paint
  won two and tied two. Stronger ground variation was slightly preferred
  under trees and on the distant riverbank.

The first four reviews covered 34 pairs. The rounded Codex weekly meter
moved from 27% to 30% used. Opus reported 104,295 input tokens including
44,671 cache reads and 59,608 cache writes, plus 8,694 output.

## Packaged shoreline and streets trial

Combine revised ground and paint with stronger residential glass. Keep
original siding and steps. The following work uses the existing game
assets and project-authored finishes. Wear, soil color, mortar and
concrete grain are artistic estimates.

- **Canal.** Replace 1,024 visible soil triangles with 5,120 on both banks
  from stations 2021 to 2181 m in C320. Sample at 25 cm intervals and use
  the top of the existing ground and raised bank at the actual pool level.
  Round sharp returns without moving water, deck, path or collision. Check
  the combined surface because terrain can project through a smooth strip.
  The fit assumes a single wet-to-dry crossing and constant pool height.
  It does not cover islands, rapids or the rest of the canal.
- **Paths.** A 2048² signed distance texture follows three C320 asphalt
  stretches and the modeled R16 UMW walks. Modulate soil and grit on the
  ground side. Treat sod slots separately on three campus meshes. No street
  curb, planting mask or pavement geometry edits. The Ball Circle flare and
  older plazas are outside the mask. Filtering can round sharp corners.
- **Materials.** Edit color, roughness and relief together in the study
  copies of `M_BrickField`, `MI_3M_SiteSlab` and `MI_3M_Concrete`.
  Preserve common bond and the 1.50 × 1.75 m panel grid. Keep formed
  ramps joint-free. Shared instances can affect distant consumers.

## GTX comparison · 1 January 2027

### First pass

Two Development packages, installed `973d63f4536b3e6e` and study
`ebc642f89699a734`. Matched GTX 1650 SUPER, i7-10700F, driver 617.24,
UE 5.9 D3D11, 1080p TSR at 80% with the GTX launcher settings.
Stationary cuts with the existing R18.5 dwell windows, plus eight new
surface positions. The six Market Square views are a subset of the core.
The separate photographs use clear noon and the same lens and poses
on both builds. Timings use the default day profile.

| Views | Frames per build | Installed fps | Combined fps | Installed / combined p95 ms |
|---|---:|---:|---:|---:|
| City core | 1,600 | 85.13 | 83.85 | 15.11 / 15.32 |
| Market Square | 960 | 94.1 | 93.5 | 12.19 / 12.21 |
| Outward | 2,160 | 111.6 | 109.7 | 11.02 / 11.25 |
| Surface details | 640 | 99.7 | 100.8 | 11.77 / 11.49 |

Six of 4,400 frames exceeded 16.67 ms in the study, all at Lafayette-410
(75.8 → 69.7 fps, worst 18.88 ms). The baseline had none. The other Lafayette
pose gained 3.4%. City-384 lost 9%, WilliamWalk-354 lost 6% and Carter
varied between runs (−9% and −1.2%). These are fixed viewpoints. No movement test was run. Peak sampled local video
memory went from 1,918 to 1,936 MiB. No scored level loads, AddToWorld
completions or tracked flush stalls. These short holds measure the combined
change. They cannot isolate material costs or establish a regression in
travel. Check the slower city views when promoting a narrower selection.

### Revision

The first blind review favored all three main shoreline views but found
a cut at the ends. Blend to the old soil color, roughness and normals over
6 m, match incident UVs and measure bank contact after bending the edges.
Two campus views had unchanged foregrounds despite a correct mask. The
sod covers the terrain by 8 mm, so apply the mask there too. Reduce orange
and white flecks beside the asphalt. The reviewer preferred the original
concrete in all three views. Shorten the brush pattern from 283 to 68 mm
and lower its contribution to color. Brick split two views and stayed
unchanged in the revision.

The revised package `ca00ea24b162c566` used the same GTX settings and
baseline captures with fresh matching holds. All 32 offline tests passed.

| Views | Installed fps | Revised fps | Change | Revised p95 ms |
|---|---:|---:|---:|---:|
| City core | 85.13 | 84.16 | −1.1% | 15.19 |
| Market Square subset | 94.07 | 92.26 | −1.9% | 13.14 |
| Outward | 111.56 | 109.83 | −1.6% | 11.38 |
| Surface details | 99.70 | 99.25 | −0.5% | 12.42 |

Eight of 4,400 frames exceeded 16.67 ms against zero installed. Four
were skyline views, the others MS02, Glide-220, Lafayette-410 and the
canal. Worst was 19.63 ms at the skyline. The slowest average was
67.4 fps at Glide-220. Lafayette-410 recovered to 75.6 fps. The largest
drops were MS01 (−6.4%), MS02 (−5.8%) and Carter (−4.6%). No scored
level-loading, addition or flush events were recorded.

Peak sampled local video memory over all groups was 1,926 MiB, up
8 MiB. The brick and slab close-ups alone showed unusually high sampled
peaks (1,912 and 1,926 MiB against 659 and 690). Actor counts matched
and draw-call ranges were similar. The cause is unresolved. Avoid
inferring per-material memory cost from these short captures.

### Visual decision

Opus 5.6 high reviewed two sets of 12 unlabeled, order-varied comparisons.
In the final set it favored the revision seven times with five ties.
All three primary shoreline views won strongly. Keep the rounded profile.
The six-metre blend removes the abrupt color cut, but a stretched area
remains at the west end. Inspect UV continuity through the entire blend
before extending it. The towpath earned a slight preference, though
the edge still looks straight and the wear soft. Brick won narrowly
up close. Concrete and the three campus views were ties.

Two campus brick walks still showed effectively no change in the nearest
420 rows of the packaged images (maximum channel differences 3 and 1 of
255). Three successful sod assignments do not establish visible coverage.
The [later probe](#campus-pavement-investigation) resolved the cause.
The first selection retained the original concrete. The second adopted
the revised paving.

The weekly Codex meter moved from 31% to 34% used during this follow-up.
It is rounded and account-wide. The two Opus reviews reported
64,716 input tokens including 21,249 cache reads and 43,459 cache writes,
plus 5,034 output tokens.

## Original R18 comparison procedure

Use Python with NumPy, Shapely and Pillow, FFmpeg for review exports,
the project's editor binaries and existing source assets. From this
directory run each script with `python -B`. Start with an absent
`Saved/R19/Study` directory. Keep the commands sequential.

1. `trial.py prepare`, `trial.py probe`, `prepare.py`, `detail.py`, `walls.py`.
2. `views.py original terrain` and `views.py originalSquare square`.
3. `trial.py smooth`, `trial.py inspect`, `verify.py`, `views.py smoothView terrain`.
4. `trial.py detail`, `views.py detailView combined`, `trial.py margins`,
   `views.py marginView margins`. Restore via `trial.py restore terrain`.
5. `views.py originalSamples architecture`, `trial.py walls`, `views.py wallView architecture`,
   `trial.py facade`, `views.py facadeView facade`. Restore with `trial.py restore glass`,
   `trial.py restore edges` and `trial.py restore walls`.
6. `trial.py bank_probe`, `prepare.py bank`, `trial.py bank`, `verify.py bank`,
   `views.py bankView banks`. Use `python -B -m unittest discover` for offline checks.
7. Keep the bank. Run `walls.py --soft`, `trial.py soft` and `views.py softView soft`.
8. For the revised package, continue with `trial.py edge_probe`, `shore.py`,
   `transitions.py`, `finishes.py`, `trial.py banks_and_paths` and `trial.py masonry`.
9. With fresh labels, run `compare.py bench ga19` on an empty GTX test slot,
   then `compare.py photos ga19` and `compare.py joins ga19`. Use
   `compare.py cook gc19 --study`, `compare.py bench gc19 --study --previous ga19`,
   `compare.py paired gc19 --previous ga19` and both photo commands with
   the second label. Replace the prior remote label as appropriate.
10. Remove the study after review. Restore only resets selected pre-existing
    assets between comparisons. A fresh run needs empty capture folders.

The first pass used a longer baseline scout and supplemental views.
Streaming order and warmup can affect texture sharpness, foliage and
moving water. Exclude soft captures from fine-detail judgments.
