# Review roof divisions before seeding

Use the isolated geography command in this directory. The Blender handoff has a separate script of the same name. Nothing here opens Blender, changes a scene or automatically authorizes a split.

## New area

From the repository root run the synthetic example and safeguards first.

```powershell
python -B tools/phase4c/test_divisions.py -v
python -B tools/phase4c/divisions.py area --seed $Seed --current $Current --evidence $Evidence --out Saved/phase4c/my_area/screen
python -B tools/phase4c/divisions.py area --seed $Seed --current $Current --evidence $Evidence --review $Review --out Saved/phase4c/my_area/reviewed
```

1. For a new tile set both inputs to the same trusted pre-seed tile JSON. Raw 4C tile vertices must already be in world metres. For an existing area supply the original untouched transfer as seed and the current transfer in the same format. Translated tile batches are rebased by instance XY. Nonzero yaw, nonzero Z translation, divided, modified or missing parents, ambiguous IDs and reference-only sources are skipped individually. Use only authorized VGIN records. An unrelated edit never requires rebuilding a scene.
2. Prepare a local evidence JSON with a nonempty `sources` string documenting provider, dates, terms and confidence, `vgin_parcels` mapping parcel IDs to polygon geometries, `nad` rows of `[u,v,street,number]` from public US DOT NAD, and `usgs_xyz` rows of `[u,v,z]` from USGS 3DEP. Keep source rows private. Project all horizontal evidence into the same street frame as `uv = [east,north] @ ROT` in divisions.py, with metres from the project origin. Z is metres NAVD 88. Filter withheld and noise points, retain class 1 or 6. The command removes exact duplicate XYZ. Use empty arrays or an empty parcel mapping when unavailable and record limitations. The example in test_divisions.py constructs all inputs.
3. Read `review.json`. At least two distinct parcels each covering 25 m² and 5% of the footprint, two distinct interior street and number pairs, or a repeated roof jump queues inspection. The roof check uses the 60th percentile of elevated returns on 2 m cells, six observations per cell, a 0.55 m inset, and a minimum 2.5 m rise over the lowest mesh vertex. Two neighboring strips must rise or fall by at least 2 m in the same direction, with flanking changes within 0.9 m. Slopes, vegetation, a low base and missing sample windows can mislead. These project-axis tests are conservative on rotated rows. Look at street and deeper strips separately. A parcel or address alone cannot justify walls. A reviewed manual override can target a missed parent.
4. Copy `seed_sha256` and `evidence_sha256` from that report to a separate review JSON. Add an `approved` object keyed by selected source ID. For each ID copy its `pin` and supply a `reason`, `lines` as polylines of [u,v], and `regions` as [child number, group number, interior [u,v], roof elevation, role]. Optional `frontage` is [depth axis 0 or 1, inward sign, axis coordinate at street edge]. Roles are front, rear, setback or roof. Snap lines to other cuts or extend them beyond the boundary. Place exactly one anchor inside every intended region. Keep numbers stable. Give roof-only changes one shared group. Prefer a hold when coverage or interpretation remains ambiguous.
5. Run the second command in a fresh output directory. Only pinned and explicitly reviewed parents produce numeric JSON files. Check the roster, skips, geometry, retained IDs and any existing manual edits before the separate handoff. Shared edges weld at identical XYZ. Each upper roof owns the exposed vertical step. A child alone may be open. The welded parent must be closed. Source-level safeguards cannot see unpublished Blender edits, so the Blender migration must independently protect the working source and existing ID registry. Future handoff requires explicit acceptance of the new seed and reviewed target list.

## C1 replay

```powershell
python -B tools/phase4c/divisions.py c1
```

The C1 replay only checks the archived pre-revision transfer and local observations. It refuses different existing files. The source pin is specific to this fixture. Decisions are in `c1_divisions.py` and `caroline()`. Source hashes, per-parent review and unique return support are in `Saved/phase4c/c1/revision/geography/decisions.json`. Child records preserve the original pooled counts. Use the exact-XYZ counts in the review for confidence. The original queue and unique-XYZ roof flags must agree. The replay does not read the private outline comparison. No release or live scene is regenerated.
