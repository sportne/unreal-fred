"""Check the four UE 5.9 horizon meshes without opening a map.

Run python -B tools/regional/trees/distant.py adopted to check the shipped
packages and dependencies. For both rendered LODs, set FRED_DISTANT_MODE=verify
and run a fresh -AllowCommandletRendering -RenderOffscreen -run=PythonScript
commandlet. Neither check requires trial files.

Trial on original R8b packages only: with the editor closed, run baseline,
then backup before applying. Set FRED_DISTANT_MODE to pilot (no save), apply
or verify for each rendering commandlet. Verify in a fresh process. Run
restore with the editor closed to undo a trial. The adopted set is read-only.
Backups and receipts live in Saved/R15/DistantTrees.
If interrupted between saving a mesh and writing its receipt, restore refuses
the unrecognized change and leaves the backups intact. Close Unreal, inspect
that package and manually recover it from its hash-verified original before
retrying restore.

The 21 original card vertices come from the verified LOD0 render buffer. When
available, also check meshes.json from intermediate.py --mature
Saved/regional-rollout/R5a/assets (original Phase 4A and R5a transfers).
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = "/Game/RegionalVegetation/Intermediate/"
PKG = ROOT / "Content/RegionalVegetation/Intermediate"
OUT = ROOT / "Saved/R15/DistantTrees"
ART = ROOT / "Saved/regional-rollout/R8a/art/meshes.json"
ART_SHA = "f542fb1ea0b3bcc6d5e43983a5b7f7115cb7e2d505b9566052ec63379eeb7e98"
SCREEN = 40 / 1024  # GPU instance LOD grid, nominally 42.19 px at 1080p and unit scale.
DEPS = {
    "M_Tree_Mid": "a50dbd2a0b33c90d1fdc7d805896a9816c14c65f62e2f008b15ed86af6c350f9",
    "atlas": "2f6a7e5fc4a1147e329ec82093df77f76fa8b161701db83323e18e63cf01bd51",
}
# Original package, then ordered render position/UV0/normal signatures at LOD0 and LOD1.
PINS = {
    "SM_Mid_BroadTree": (
        "8168cbbc06612ac8b88534c5f18db2cfd8c166a2d65fb33c389ccbe3eb526412",
        "d0b39938e603866e4caae206a50d669774ac3ded3554a659f60242e05bdea300",
        "432ca71eb90dbbbc660e2c29a4c3e222fa8f292b1048140951ea9500bee4ae52"),
    "SM_Mid_MatureShade": (
        "a95e3f05fd2f1ca2effdddd49f4b3bcc8db08b5563a0816bbb55c23ee32eea29",
        "765346e467137c21904d72a4774184607346a5aa8d1c50f1c918ae626eb6a334",
        "6303e7cffa4da556412b464ff94fdcb225ee93c6f728831f90f7ec48a1579b76"),
    "SM_Mid_StreetTree": (
        "3cda38c199203b2ac2471eceebdce6d24c022b2004e36b9dee3632cdfc66b891",
        "06d776b0722f5982bfa69c5241ab9b8dff636e93f89777cf459ecba1a58ba137",
        "8d2f99c1cfed415741182cb90d15a1c9224864d8820ee7711c1083c255e8b7b7"),
    "SM_Mid_TallWood": (
        "07deca5a4f86a21252814e31b8b9fa2c7a692fc8d19859b966736c9b2104f5d9",
        "a6228821b12ad8c791af77b47e74ed034babc029e347d4d76816a416db00c0f0",
        "d85195f75a05cf508c7ec762f7d5dab955d03a7db279b9d1833adf5e94b5235c"),
}

# Reviewed package hashes and the original LOD0 metadata captured before apply.
ADOPTED = {
    "SM_Mid_BroadTree": (
        "e884a8cae83009753fcc9702da49111f0e6a7f608c68ea65e80980d0cb42e19e",
        dict(physics=["<CollisionTraceFlag.CTF_USE_DEFAULT: 0>", False], collision=True,
             origin=[-4.287200927734375, 29.58824920654297, 401.7881360054016],
             extent=[340.985107421875, 268.00614166259766, 409.87293577194214], radius=533.987014311141)),
    "SM_Mid_MatureShade": (
        "7b06309354a1ecffb78e86b023b9d28343c853eba761e3bdeb2b6a54ae083c04",
        dict(physics=["<CollisionTraceFlag.CTF_USE_DEFAULT: 0>", False], collision=True,
             origin=[43.07684326171875, 22.5445556640625, 1195],
             extent=[875.0619506835938, 899.9999389648438, 1205], radius=1528.9461132543772)),
    "SM_Mid_StreetTree": (
        "843f1a178fb2cc2fef2cc300b776d68d7f9c65ee023a5123eed3f767deac6aea",
        dict(physics=["<CollisionTraceFlag.CTF_USE_DEFAULT: 0>", False], collision=True,
             origin=[7.2593536376953125, -8.396797180175781, 373.4521851539612],
             extent=[185.85354614257812, 175.16390228271484, 379.6521849632263], radius=424.390346044581)),
    "SM_Mid_TallWood": (
        "3c0b29c70e7492ab01d9e3bfa8b8a8e6cfdad679501a6bd15735854dcc6e3c6b",
        dict(physics=["<CollisionTraceFlag.CTF_USE_DEFAULT: 0>", False], collision=True,
             origin=[9.55584716796875, -3.06427001953125, 1495],
             extent=[614.0758666992188, 650, 1505], radius=1646.4382347318049)),
}


def digest(path):
    assert path.resolve() == path and path.is_file() and path.stat().st_nlink == 1, path
    return sha256(path.read_bytes()).hexdigest()


def preflight(mode):
    """Validate the entire set before changing any file. Permit partial trials only for restore."""
    if not __debug__:
        raise RuntimeError("Assertions required")
    assert mode in ("adopted", "baseline", "backup", "pilot", "apply", "verify", "restore")
    for name, expected in DEPS.items():
        assert digest(PKG / (name + ".uasset")) == expected, name
    rows = []
    for name, (original, _, _) in PINS.items():
        path = PKG / (name + ".uasset")
        rows.append((path, OUT / path.name, OUT / (name + ".json"), original, digest(path)))

    # Even one adopted package rules out a trial or restore, regardless of receipts.
    assert ADOPTED.keys() == PINS.keys()
    protected = {h for h, _ in ADOPTED.values()}
    if mode == "adopted" or any(current in protected for _, _, _, _, current in rows):
        assert mode in ("adopted", "verify"), "Adopted horizon trees are read-only"
        for path, _, _, _, current in rows:
            assert current == ADOPTED[path.stem][0], ("incomplete adopted set", path)
        return rows

    assert OUT.resolve() == OUT
    for path, backup, receipt, original, current in rows:
        assert backup.resolve() == backup and receipt.resolve() == receipt
        if mode in ("apply", "verify", "restore"):
            assert digest(backup) == original, backup
        if mode == "apply":
            assert not receipt.exists(), receipt
        if current != original or (mode == "restore" and receipt.exists()):
            assert mode in ("verify", "restore"), ("unexpected package", path)
            record = json.loads(receipt.read_bytes())
            assert record["original"] == original and current in (original, record["digest"]), path
        if mode == "verify":
            assert current != original, ("missing trial", path)
    return rows


def write(path, data):
    assert path.resolve() == path
    with path.open("xb") as stream:
        stream.write(data)


def offline(mode):
    assert mode in ("adopted", "baseline", "backup", "restore")
    rows = preflight(mode)
    if mode == "restore":
        for path, backup, _, original, current in rows:
            if current != original:
                stage = backup.with_suffix(".restore")
                write(stage, backup.read_bytes())
                assert digest(stage) == original and digest(path) == current
                stage.replace(path)
        preflight("baseline")
        for _, backup, receipt, _, _ in rows:
            receipt.unlink(missing_ok=True)
            backup.unlink()
        OUT.rmdir()
    else:
        if ART.exists():
            assert digest(ART) == ART_SHA
            for source in json.loads(ART.read_bytes()).values():
                cards(source["verts"], source["uv"])
        if mode == "backup":
            OUT.mkdir(parents=True)
            for path, backup, _, original, _ in rows:
                write(backup, path.read_bytes())
                assert digest(backup) == original
    print(f"Distant trees {mode} passed for {len(rows)} meshes")


def source_vertices(vertices):
    """Reverse intermediate.py's row-major card grid after render vertex splits."""
    by_uv = {}
    for x, y, z, u, v, *_ in vertices:
        point = [round(a, 4) for a in (x, y, z)]
        assert by_uv.setdefault((u, v), point) == point
    assert len(by_uv) == 21
    keys = sorted(by_uv, key=lambda t: (int(t[0] * 4), t[1], t[0]))
    return [by_uv[t] for t in keys], [list(t) for t in keys]


def cards(points, uv):
    """Keep the first upright. Fit an orthogonal one and flatten the original cap."""
    assert len(points) == len(uv) == 21
    lo, hi = [list(map(fn, zip(*points))) for fn in (min, max)]

    def mismatch(i):
        return abs(math.hypot(*points[i][:2]) + lo[1]) + abs(math.hypot(*points[i+1][:2]) - hi[1])

    side = min((4, 8), key=mismatch)
    top = (points[12][2] + points[16][2]) / 2
    verts = points[:4] + [[0, y, z] for z in (hi[2], lo[2]) for y in (lo[1], hi[1])]
    tex = uv[:4] + uv[side:side+4]
    for i in (12, 14, 18, 20):
        verts.append([*points[i][:2], top])
        tex.append(uv[i])
    faces = []
    for i in (0, 4, 8):
        faces.extend([[i, i+1, i+3], [i, i+3, i+2]])
    assert list(map(min, zip(*verts))) == lo and list(map(max, zip(*verts))) == hi
    center = [(a+b)/2 for a, b in zip(lo, hi)]
    assert max(math.dist(v, center) for v in verts) <= max(math.dist(v, center) for v in points) + 1e-4
    return verts, tex, faces


def render(sm, index):
    assert sm.get_num_triangles(index) == (14, 6)[index]
    assert sm.get_num_sections(index) == 1 and ED.get_lod_material_slot(sm, index, 0) == 0
    assert ED.is_section_cast_shadow_enabled(sm, index, 0)
    points, indices, normals, uv, _ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(sm, index, 0)
    vertices = [[*p.to_tuple(), *t.to_tuple(), *n.to_tuple()] for p, t, n in zip(points, uv, normals, strict=True)]
    ordered = [vertices[i] for i in indices]
    signature = sha256(json.dumps(ordered, allow_nan=False).encode()).hexdigest()
    assert signature == PINS[sm.get_name()][index+1], (sm.get_name(), index, signature)
    return ordered


def metadata(sm):
    assert len(sm.get_editor_property("static_materials")) == 1
    assert sm.get_material(0).get_path_name() == BASE + "M_Tree_Mid.M_Tree_Mid"
    assert sm.get_editor_property("lod_for_collision") == 0
    body = sm.get_editor_property("body_setup")
    physics = [str(body.get_editor_property("collision_trace_flag")),
               body.get_editor_property("double_sided_geometry")] if body else None
    b = sm.get_bounds()
    return dict(physics=physics, collision=ED.is_section_collision_enabled(sm, 0, 0),
                origin=list(b.origin.to_tuple()), extent=list(b.box_extent.to_tuple()), radius=b.sphere_radius)


def append(sm, verts, tex, faces):
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [ue.Vector(*p) for p in verts]
    buffers.uv0 = [ue.Vector2D(*t) for t in tex]
    buffers.triangles = [ue.IntVector(*f) for f in faces]
    dm = ue.DynamicMesh()
    dm.append_buffers_to_mesh(buffers)
    dm.set_per_face_normals()
    opts = ue.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = opts.enable_remove_degenerates = False
    opts.emit_transaction = opts.replace_materials = False
    opts.enable_recompute_tangents = opts.defer_mesh_post_edit_change = True
    target = ue.GeometryScriptMeshWriteLOD()
    target.set_editor_property("lod_index", 1)
    _, ok = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, opts, target)
    assert ok == ue.GeometryScriptOutcomePins.SUCCESS
    # UE otherwise seeds the second source model with a reduction of the first.
    reduction = ED.get_lod_reduction_settings(sm, 1)
    reduction.set_editor_property("base_lod_model", 1)
    reduction.set_editor_property("percent_triangles", 1.)
    ED.set_lod_reduction_settings(sm, 1, reduction)
    assert ED.set_lod_screen_sizes(sm, [2., SCREEN])


def check(sm, before):
    assert ED.get_lod_count(sm) == 2 and not sm.is_lod_screen_size_auto_computed()
    assert list(ED.get_lod_screen_sizes(sm)) == [2., SCREEN]
    reduction = ED.get_lod_reduction_settings(sm, 1)
    assert reduction.get_editor_property("base_lod_model") == 1
    assert reduction.get_editor_property("percent_triangles") == 1.
    current = metadata(sm)
    # Allow rounding to float32 in UE's saved bounds only.
    for key in ("origin", "extent"):
        assert math.dist(current[key], before[key]) <= .00025
    assert abs(current["radius"] - before["radius"]) <= .00025
    for key in ("physics", "collision"):
        assert current[key] == before[key]
    render(sm, 0)
    render(sm, 1)


def commandlet():
    args = ue.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in args and "-allowcommandletrendering" in args and "-nullrhi" not in args
    assert Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve() == ROOT
    mode = os.environ["FRED_DISTANT_MODE"]
    assert mode in ("pilot", "apply", "verify")
    rows = preflight(mode)
    art = None
    if ART.exists():
        assert digest(ART) == ART_SHA
        art = json.loads(ART.read_bytes())
    pending = []
    for path, _, receipt, original, current in rows:
        name = path.stem
        sm = ue.load_asset(BASE + name)
        assert sm and sm.get_path_name() == BASE + name + "." + name
        source = source_vertices(render(sm, 0))
        if art is not None:
            ref = art[name.replace("SM_Mid_", "SM_Fred_")]
            assert source == (ref["verts"], ref["uv"])
        if mode == "verify":
            if current == ADOPTED[name][0]:
                before = ADOPTED[name][1]
            else:
                record = json.loads(receipt.read_bytes())
                assert record["pid"] != os.getpid()
                before = record["before"]
            check(sm, before)
        else:
            assert ED.get_lod_count(sm) == 1
            before = metadata(sm)
            append(sm, *cards(*source))
            check(sm, before)
            pending.append((sm, path, receipt, dict(original=original, before=before, pid=os.getpid())))
        assert digest(path) == current
    if mode == "apply":
        preflight(mode)
        for sm, path, receipt, record in pending:
            assert digest(path) == record["original"]
            assert ue.EditorAssetLibrary.save_loaded_asset(sm, False)
            record["digest"] = digest(path)
            write(receipt, json.dumps(record, allow_nan=False).encode())
        preflight("verify")
    ue.log(f"Distant trees {mode} passed for {len(rows)} meshes at {SCREEN}")


if __name__ == "__main__":
    try:
        import unreal as ue
    except ModuleNotFoundError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("mode", choices=("adopted", "baseline", "backup", "restore"))
        offline(parser.parse_args().mode)
    else:
        ED = ue.get_default_object(ue.StaticMeshEditorSubsystem)
        commandlet()
