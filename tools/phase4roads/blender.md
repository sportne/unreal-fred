# Edit a trial street in Blender

The local pilot sources are in `Saved/roads/blender/pilot01/{Germania,William}/`. Keep the scene and `registry.json` together. Each object owns one stable `project_id`. The scene contains only the new street surfaces, in local east, north and NAVD 88 metres. The viewport colors are previews. The transfer uses material names and per-corner UVs.

Edit the saved scene in Edit Mode. Move interior vertices or adjust UVs. Object renaming is fine. Keep transforms, topology, IDs, assigned finishes and outside edges fixed. Move adjoining edges together. Exact seam comparison can reject tiny rounding differences between objects. Review any accepted edits for slopes, UV stretch, intersections and building contacts before use.

Run from the repository root with a fresh export name.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4roads/blender.py -- export pilot01 Germania revision02
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4roads/blender.py -- check pilot01 Germania
```

The first command writes `revision02.json` beside the scene. Check `source_sha256` against the full geographic transfer before replacing just `meshes.New` in the offline assembly. Keep the matching retained Road and Terrain. The second command rehearses a rename, a 2 mm curb edit and a UV change in a temporary copy, then tests repeat export, ID protection and refusal to reseed. It expects an unmodified pilot baseline.

To include an independently revised intersection, append `--onto Saved/roads/<comparison>/Germania.json` to export. Each patch with artist edits must still match its original generated geometry, IDs, materials and UVs exactly. A competing change stops export for manual reconciliation. The merged transfer preserves changes elsewhere. It leaves the original scene and registry intact. The optional check with `--onto` expects a changed T and unchanged Germania street.

For a new isolated trial only, generate the area transfer in `Saved/roads/geo/`, then run the same Blender command with `-- seed newTrial Germania` or `-- seed newTrial William`. An existing area folder blocks a second seed. Keep the artist source after handoff.

## Compare a William revision

Use `--work roads2` to read `Saved/roads2/geo/William.json` and keep the scene and exports in `Saved/roads2/blender/`. Use the same option on every command for that trial. Run the seed once in a fresh folder.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4roads/blender.py -- seed pilot02 William --work roads2
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4roads/blender.py -- export pilot02 William rebuilt --work roads2
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase4roads/blender.py -- check pilot02 William --work roads2
```

William has just one patch. Even a change confined to the frontage can conflict with a curb edit. To rehearse the refusal, put a copy of the unedited earlier scene and registry in `Saved/roads2/blender/pilot01/William/`. Run the check with `-- check pilot01 William --work roads2 --onto Saved/roads2/geo/William.json`. It verifies the clean transfer and rejects the simulated curb and UV edits on that changed patch. Reconcile real conflicts by hand in the owning scene before adoption.

The local revision with both concrete edges at the fixed approach is `Saved/roads2/blender/pilot02lip2/William/`. Its matching transfer is `Saved/roads2/geo/lip2/William.json`. Use `pilot02lip2` as the label for checks and exports. Pair it with the retained terrain from that same transfer, since two new parts now own faces previously classed as terrain.
