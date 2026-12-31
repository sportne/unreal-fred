# Building a Fredericksburg block

Aim for recognition at walking speed. The strongest cues around Market Square were the street slope, gaps between buildings, rooflines, storefront depth and rhythm of openings. Spend the first pass on those relationships.

Find the installed owner in the [city baseline](tools/regional/baseline/README.md#what-lives-in-the-level) and use the [practical guides](practices/README.md) for the relevant checks. The [Context workflow](tools/phase4b/README.md) covers the earlier Market Square surroundings.

## Building maturity

These four stages track each building independently of project phases such as 4C. Use the [streamed regional level](tools/regional/baseline/README.md) to review stage 2 exteriors and individual stage 3 corrections in context. A procedural finish alone says nothing about the observed appearance of a building.

1. **Editable mass.** Seed the footprint once with a LiDAR height estimate and a stable building ID.
2. **Procedural exterior.** Use an [existing assembly](tools/regional/buildings/README.md) for ordinary buildings. The [original procedural generator](tools/phase4b/procedural/README.md) explains the underlying estimates. [Weight styles and finishes](practices/houses.md) by local frequency and neighboring buildings. Save each choice. Infer roof form and pitch, match roofing to pitch and texture the walls. [Check street access and adjoining walls](practices/footprints.md) before cutting simple recessed doors and windows. Add chimneys or rooftop equipment only where evidence supports them.
3. **Image corrections.** Use [one Luna Low pass per building](practices/references.md#stage-3-image-trial) to compare the draft with permitted oblique views. Verify identity and roof profile before changing even a color. Preview supported changes, [recheck the entrance](practices/entrances.md) and flag conflicts for review. Preserve manual edits and reliable measurements.
4. **Detailed exterior.** Refine distinctive features in Blender, including decorative work and reusable library parts. Assemble in Unreal and review from the sidewalk.

Record each property's source, date, permitted use and confidence against the stable ID. Keep changes editable. Apply accepted revisions to affected parts in the owning scene or editable description. Never reseed a block to advance one building.

For a streamed building, identify the near mesh and distant proxy by stable ID. Verify the other members of the batch are unchanged. Review both distances and the handoff between them. Use a matched view of the previous version for comparison. Use a [packaged crossing test](practices/transfer.md#check-a-streamed-copy) before changing streaming settings in response to editor pauses.

Aim for roughly 80% fidelity in each recreation. Judge it qualitatively by how recognizable and attractive the views are at walking speed. Eventually detail most buildings in the playable area and within 200 m beyond it. Distant buildings can remain procedural.

### Choose the residential assembly

Check the footprint, neighboring structures and an independent view before assuming a building is a house. Mark uncertain uses as provisional. At 1707 Princess Anne a rectangular footprint and gable suggested a cottage, but the city views showed a brick structure beside a large stack.

**Regional batches.** For ordinary homes use the [supervised production pipeline](tools/regional/buildings/production/pipeline.md). Start from the saved site description, Light assembly and [Lafayette combinations](tools/regional/buildings/combinations/README.md). Change the description and recompile only affected geometry. For a block with a custom recipe, edit its [plan and attachments](tools/regional/blocks/expansion/exteriors.md) instead. Preserve authored buildings and previous exceptions.

**Individually authored buildings.** The [Germania](Art/World/GermaniaPilot/README.md) and [Elm](Art/World/ElmPilot/README.md) blocks use the [shared panel kit](tools/phase4b/residential/README.md) (D). Fit the walls, roof and openings to the individual house in Blender. Reuse parts in Unreal and vary the finish by wall. A different paint scheme or wall length can use the same mesh.

Use a **custom Blender shell with shared inserts** (B) when the kit would distort a characteristic footprint, roof junction, porch or façade. Check the street view and an oblique view before choosing. An extra wing alone is insufficient reason to switch. Preserve the actual outline and entrance side when neighboring houses look alike.

The assembly choice is independent of maturity. A convincing kit assembly can still be a stage 2 estimate. Check [image evidence](practices/references.md) for stage 3. Compare the proposed change in context before integration. Leave existing authored buildings and streamed batches in place until their replacements pass the checks below.

### Residential block process

1. **Map the whole block first.** Identify every source ID, including small attached parts, existing replacements and open sites. Assign each to an owner. Record the evidence and uncertainty for changes to that inventory. Compare dated views, ground levels and roof returns. Missing older returns on new construction leave the height uncertain.
2. **Test one representative house.** Check the plan, floor setbacks, ridge direction, entrances, party walls and grade before repeating a base. The [Elm example](Art/World/ElmPilot/README.md) shares a plan across 16 houses with seven frontage designs. Use a separate shell if the fit fails. Check both ends of an attached row and sightlines between rows.
3. **Edit the owning source.** For production batches preserve the complete set of active groups and their IDs. For a Blender assembly assign one writer per scene. Give each copy its own building and placement IDs, pivot and orientation. Keep shared parts reusable and fit openings, decks, thresholds, paint and roof variants per site. Save the evidence and variant in the block index or linked recipe. Keep manual Blender edits in that scene. Rebuild only affected outputs.
4. **Stage against the installed world.** Preserve other occupants of each streaming batch, including earlier blocks. Replace the relevant geometry at both distances. Instance matching visible parts. Group static solids in a hidden collision mesh per owning actor and assembly, loaded with the visuals. Keep interactive parts and parts requiring distinct hit or surface information separate. Rebuild collision for solid shape or placement changes. Paint alone leaves collision intact.
5. **Review and install together.** Compare matched street, side, rear and distant views. Check [approaches and sideways contact](practices/transfer.md), both sides of cell boundaries and departure and return. Have an independent reviewer check technical correctness, fidelity and artistic quality. Resolve findings with the author. Promote the approved sources, materials, actors, collision and distant proxies together. Reopen the installed level, repeat the checks including MS01–MS06, and confirm protected assets are unchanged. Keep review evidence local.

Record [effort per accepted building](practices/budget.md), distinct parts and reused placements separately. Repetition on a townhouse row can make an entire block cheaper per house. Measure mixed streets separately before projecting a regional cost.

## Establish the block

1. Start with the [source notes](data/README.md) and [local grid](README.md#coordinates-and-sources). Give each building a stable ID. One footprint can cover several addresses. Use roof breaks, party walls and entrances to decide where the assemblies divide.
2. Match street photos to individual façades, including ends and backs visible from public paths. Compare dates before combining references. When views disagree, record which condition is being modeled and why. Keep private images out of the assets and Git.
3. Use aerials for alignments and LiDAR profiles for broad grades. Cross-check abrupt changes near walls against photos from the ground. A retaining wall, stair or landing can explain a height change that a smooth terrain fit would turn into a bank. Repeated bricks or bays can give a rough scale. Mark assumed dimensions as estimates.

## Author a Phase 4C block in Blender

The [offline pipeline](tools/phase4c/PIPELINE.md) produces rough geography for the [Blender handoff](tools/phase4handoff/README.md). Use this process when creating an editable block. For an already installed site, follow the [owner's export method](tools/regional/baseline/README.md#what-lives-in-the-level).

Use the initial greybox to establish geography, rough building volumes and clear routes. Treat canopy patches as an estimate of cover. Check ordinary roads against the terrain and separate decks where crossings require it. Save individual tree locations, sidewalk finishes and architectural detail for the block pass.

Before seeding a row, [check whether one source outline covers several buildings](tools/phase4c/DIVISIONS.md). Use deduplicated Virginia parcels and distinct street numbers to flag possible divisions. Compare the front and rear LiDAR returns separately. Look for sustained roof steps, changes in setback and adjoining façades at the same height. Compare source dates and mark estimates. A tax lot, an address or a roof step alone cannot establish a building boundary. Keep Overture building comparisons separate from the production decisions.

Keep the source footprint ID as the parent. Give supported divisions stable local IDs and keep roof pieces associated with their building. Retain a single editable mass where the evidence is weak. Check the resulting street silhouette against the previous scene before accepting a replacement. When revising an installed area, stage the change on a saved copy and verify the ID mapping and unchanged neighbors before publication.

1. **Generate the greybox once.** Seed a new `.blend` for a block or a manageable group of nearby streets. Give each building its own collection and editable root. Store persistent IDs on building roots and part placements. Preserve them across renames and moves, and give duplicates fresh IDs. Keep streets and site features independently editable.
2. **Edit in Blender from then on.** Assign one writer per file. Make all corrections there, including changes to massing and grade. Generate any revised source comparison under `Saved/` and bring accepted changes into the authored scene by hand. Never regenerate over it.
3. **Review the whole greybox.** Check both street directions, paths from the square, entrance widths and the skyline together. Resolve major proportions before adding detail. Keep uncertain minor dimensions adjustable.
4. **Place [library parts](Art/Library/README.md) in Blender.** Link meshes and materials by relative path. Move and rotate local objects to fit each opening. For a one-off variation, make the mesh local and single-user, name it uniquely and keep shared finishes linked. For a reusable variant, add a distinct library asset and relink selected placements. Check all users before changing the original.

## Iterate on one building

- Cut real openings and return the wall into recessed frames. Check sills, thresholds, handles, door swing clearance and display cases from an angle. Follow each roof edge from ridge to eave and look under the corners.
- Start with scaled, tiling materials for masonry, paving and shingles. Add modeled relief where review shows a silhouette, depth or shadow problem. Check UV scale across seams and inspect broad painted surfaces at eye level.
- Compare triangle counts, material sections and texture memory separately. Measure the result in Unreal before applying a change across the block.

## Publish to Unreal

Start from the [integrated model](tools/regional/baseline/README.md#how-the-block-previews-fit-together) and confirm the full set of owners before replacing a mesh. Use the [neighborhood exporter](tools/regional/buildings/production/pipeline.md) for the residential batches. For the earlier [Elm-style streamed replacements](tools/phase4b/streaming/README.md#elm), register the reviewed geometry and group checks in [`CUSTOM`](tools/phase4b/streaming/regional.py) so that [stock generation](tools/phase4b/streaming/build.py) cannot overwrite them. Check recovery before publishing. The starter house exporter alone only writes a transfer file.

Batch compatible static sections within an assembly at export, keeping the Blender objects editable. Split by collision policy even where materials match. Test thin surfaces from both sides, especially barrier collision and visible deck undersides. Instance repeated meshes with matching materials and collision. Keep interactive parts such as swinging doors separate with their own pivots and IDs.

Track dependencies from each ID to its meshes, materials and output batches. A moved window changes its placement or containing batch. A shared mesh edit updates the mesh and any batches that embed it. Rebuild only affected outputs. Stop on conflicting manual edits. Repeat the import and verify that unchanged packages, hand-authored actors and Market Square Main stay intact.

## Integrate and review

Decide the surface and curb treatment separately at every entrance. Caroline carries asphalt through the sidewalk. The George side lane ends at a concrete sidewalk with a dropped curb. Check each against its own street view.

Have a colleague review the integrated result from three perspectives. Give them a matched reference, the earlier view and the current render. Ask what still looks wrong at the current stage.

| Perspective | What to check |
| --- | --- |
| Faithfulness | Count bays, windows and doors. Compare setbacks, roof profiles, paving limits and grade changes. Identify details inferred through occlusion. |
| Artistic quality | Inspect the street silhouette, material scale, flat patches, repetitive patterns and visible seams in sun and shade. |
| Technical correctness | Check collision against visible ground, wall contacts, overlapping faces, material bindings and repeat imports. Verify the sky cycles in Main after map changes. |

Revisit flagged views after corrections. Finish each block with matched views and a pedestrian route through its main approaches. At Market Square use the relevant MS01–MS06 cameras and both alleys. For performance comparisons, use a repeatable camera flight on the GTX machine with the same resolution, quality settings, time of day and weather. Warm up shaders first. Keep walking checks separate from timing runs.

Record remaining estimates and issues at handoff. Keep the recipe, original assets and adopted playable packages in Git. Use ignored `docs/` and `Saved/` for temporary reviews. Remove review outputs when the review ends unless the owner asks to retain them. Check that no source, active build or benchmark depends on a file before removing it.

## Reproduce Market Square (legacy Phase 3)

These commands read procedural definitions and omit manual Blender edits. For the original Market Square workflow, edit the [layout](tools/phase3k/layout.py) for massing and the street or building module under [phase3l](tools/phase3l) for details. From the repository root, use desktop Python to compare one shell with its detailed version.

```powershell
python tools/phase3k/block.py
python tools/phase3l/build.py --only Caroline_03 --plain
python tools/phase3l/build.py --only Caroline_03
```

The last two commands write separate JSON transfers and statistics under `Saved/phase3m1/detail/`. They leave the full block transfer and Unreal maps alone. Run `python tools/phase3l/build.py` without flags when the assemblies are ready to combine. Use the [street recipe](tools/phase3m/README.md) for the perimeter.

### Market Square rebuild order

- For a full recreation, generate the site with `python tools/phase3f/square.py` and `python tools/phase3k/block.py` before the [building](tools/phase3l/build.py) and [site detail](tools/phase3l/site_detail.py) transfers. They write local files under `Saved/`. The [Caroline Street pilot](Art/Phase3B/README.md) documents the earlier individual façade.
- The street importer uses the 3M1 template and builds the 3M4 level. Shared street meshes affect Main. Other 3M4 actor changes require explicit integration.
- After a street import, stop Play, save your work and run [import_main.py](tools/unreal/import_main.py) via **Execute Python Script**. On an existing Main it can migrate and save ground collision, then checks the shared meshes and sky sequences.
- When creating Main from 3M4, the importer binds new day and weather sequences to that level’s lights. If rebuilding sky assets from scratch, first run `python tools/phase3n/clouds.py` with NumPy and Pillow.
