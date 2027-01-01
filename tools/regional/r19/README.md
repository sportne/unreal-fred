# R19 surfaces

## Installed selection

On 1 January 2027 the [city](../baseline/README.md#reviewed-package) advanced
from R18 (`133dff10`, package `973d63f4536b3e6e`) to `b65895bc8ab13e2a`.
The 94 regional terrain meshes and C320 bank use smooth normals, with
fine relief and softened ground color on the shared ground pages. The
160 m canal reach has the revised soil profile and six-metre blends.
The shoulder texture covers only the three reviewed C320 towpath sections.
The shared Caroline common brick uses the new color and relief pair.

The installed seven materials and textures keep their `/Game/R19Pilot`
paths. The separate asphalt mask retains all 22,373 active texels from
the study's canal band. The campus band is neutral. No campus edits,
concrete, paint, glass, siding or stair trials went into the game.
The brick material lives in the shared library, outside Market Square's
487 unchanged packages. No actor placement changes were needed.

From the repository root run `python -B tools/regional/baseline/increment.py final check`
to check hydrated content. The [package audit](../baseline/package.py)
also compares the cooked R19 selection against the seven installed assets.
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
shoreline in four and tied the brick close-up. The west blend still
meets an angular patch of the original soil. Inspect that end before
extending the work. These were stills at noon.

### Campus pavement investigation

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

## Study scope

UE 5.9 experiment against the R18 city. The timings below are for study
builds containing additional materials. The narrower installed selection
has separate visual checks and no new performance result.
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
The installed selection retained the original concrete.

The weekly Codex meter moved from 31% to 34% used during this follow-up.
It is rounded and account-wide. The two Opus reviews reported
64,716 input tokens including 21,249 cache reads and 43,459 cache writes,
plus 5,034 output tokens.

## Running a fresh isolated comparison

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
