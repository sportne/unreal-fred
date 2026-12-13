# Building a Fredericksburg block

Aim for recognition at walking speed. The strongest cues around Market Square were the street slope, gaps between buildings, rooflines, storefront depth and rhythm of openings. Spend the first pass on those relationships.

## Establish the block

1. Start with the [source notes](data/README.md) and [local grid](README.md#coordinates-and-sources). Give each building a stable ID. One footprint can cover several addresses. Use roof breaks, party walls and entrances to decide where the assemblies divide.
2. Match street photos to individual façades, including ends and backs visible from public paths. Compare dates before combining references. When views disagree, record which condition is being modeled and why. Keep private images out of the assets and Git.
3. Use aerials for alignments and LiDAR profiles for broad grades. Cross-check abrupt changes near walls against photos from the ground. A retaining wall, stair or landing can explain a height change that a smooth terrain fit would turn into a bank. Repeated bricks or bays can give a rough scale. Mark assumed dimensions as estimates.
4. Make a fast greybox of the entire block. Review both street directions, paths from the square, entrance widths and the skyline together. Resolve major proportions before adding detail. Keep uncertain minor dimensions adjustable.

## Iterate on one building

For Market Square, edit the [layout](tools/phase3k/layout.py) for massing and the street or building module under [phase3l](tools/phase3l) for details. From the repository root, use desktop Python to compare one shell with its detailed version.

```powershell
python tools/phase3k/block.py
python tools/phase3l/build.py --only Caroline_03 --plain
python tools/phase3l/build.py --only Caroline_03
```

The last two commands write separate JSON transfers and statistics under `Saved/phase3m1/detail/`. They leave the full block transfer and Unreal maps alone. Run `python tools/phase3l/build.py` without flags when the assemblies are ready to combine.

- Keep buildings, site features and streets independently editable. Reuse [library parts](Art/Library/README.md) for repeated elements. Check all users before changing a shared part.
- Cut real openings and return the wall into recessed frames. Check sills, thresholds, handles, door swing clearance and display cases from an angle. Follow each roof edge from ridge to eave and look under the corners.
- Start with scaled, tiling materials for masonry, paving and shingles. Add modeled relief where review shows a silhouette, depth or shadow problem. Check UV scale across seams and inspect broad painted surfaces at eye level.
- Compare triangle counts, material sections and texture memory separately. Consolidate compatible sections within an assembly while retaining independent placement. Measure the result in Unreal before applying the change across the block.

## Integrate and review

Use the [street recipe](tools/phase3m/README.md) for the perimeter. Decide the surface and curb treatment separately at every entrance. Caroline carries asphalt through the sidewalk. The George side lane ends at a concrete sidewalk with a dropped curb. Check each against its own street view.

Have a colleague review the integrated result from three perspectives. Give them a matched reference, the earlier view and the current render. Ask what still looks wrong at the current stage.

| Perspective | What to check |
| --- | --- |
| Faithfulness | Count bays, windows and doors. Compare setbacks, roof profiles, paving limits and grade changes. Identify details inferred through occlusion. |
| Artistic quality | Inspect the street silhouette, material scale, flat patches, repetitive patterns and visible seams in sun and shade. |
| Technical correctness | Check collision against visible ground, wall contacts, overlapping faces, material bindings and repeat imports. Verify the sky cycles in Main after map changes. |

Revisit flagged views after corrections. Finish with a whole-block pass from the relevant MS01–MS06 cameras and a pedestrian route through both alleys. For performance comparisons, use a repeatable camera flight on the GTX machine with the same resolution, quality settings, time of day and weather. Warm up shaders first. Keep walking checks separate from timing runs.

Record remaining estimates and issues at handoff. Keep the recipe, original assets and playable packages in Git. Keep review pages under ignored `docs/` and temporary transfers, captures and measurements under `Saved/`.
