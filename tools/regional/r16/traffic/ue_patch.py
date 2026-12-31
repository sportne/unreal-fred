"""In-place correction of the Prince Edward sign, pin and stripe and the median.

Keep the previously verified pack as Saved/R16Traffic/pack_before, refresh
pack/inputs.json and its geometry, then run FRED_TRAFFIC_PATCH=apply and
verify in separate UE PythonScript commandlets with -AllowCommandletRendering.
The four installed package names stay fixed. Append two opposing pairs
of walk indications to existing components in Traffic_X95Y96 only.
"""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R16Traffic/pack"
BEFORE = OUT.parent / "pack_before"
PRIOR = "cbc6fa8253cf924edc8eac84025fb15fdc0a2de5608b0d38dbb6de701814913f"
MEDIAN = "Stripes_X95Y96"
CELL = "X95Y96"
OWNER = "Traffic_" + CELL
PAVING = "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab"
SLAB_SHA = "229b6c978daa5943c3e1922725b4fca7cb2069d9ec641993c144a41ea31281df"
FIXED = {
    MEDIAN: ("b50e73d319d1", "8b7013c60de2c10f1d6cb4a1bb4f2b15914b78b018e65b214be3ee806e3af5f2"),
    "Signs_X99Y102": ("33bd28b92d26", "5744b681fe922357f5321cbeac32c57e0300f0b60138822d5e8c8b04c15ff6da"),
    "Pins_X99Y102": ("8c95dd62154b", "2c2fa5ee4cd20610a97126cb2d7f80f8f2cbfc9604e3cd1e9a1975b8520449bf"),
    "Stripes_X99Y102": ("3415f195e5ec", "ef11e51bfd4f357a1e45f2d8745a06df4c4fdf26e59ed0c32ae3891feec43258"),
}
ACTORS = {
    "Traffic_X95Y96": "c41fa3b8dd7ac9d2a2412a9ec7cb4b448af1389464f59ec3e3d15724514339fc",
    "Traffic_X99Y102": "454790c0a9b180f9cba87f335c1443a78f466720a9b83b9b9fb8e3ae1c330c66",
}


def path(key):
    return f"/Game/World/Regional/Traffic/SM_{key}_{FIXED[key][0]}"


def digest(raw):
    return sha256(raw).hexdigest()


def signature(row):
    return digest(json.dumps(["Traffic", row], sort_keys=True).encode())


def read(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def geometry(folder, key, row):
    raw = (folder / (key + ".bin")).read_bytes()
    assert digest(raw) == row["sha"] and len(raw) == 96 * row["triangles"], key
    ids = [i for i, (_, n) in enumerate(row["slots"]) for _ in range(n)]
    assert len(ids) == row["triangles"] and all(n > 0 for _, n in row["slots"])
    return list(struct.iter_unpack("<8f", raw)), ids


def additions(old, new):
    """No movement of existing seats, instances, pivots or collision pins."""
    import short_post
    before, after = old["placements"], new["placements"]
    assert all(after[k] == v for k, v in before.items())
    groups = {
        "WalkBracket_" + CELL: sorted(k + "_Bracket" for k in short_post.US1),
        "WalkHead_" + CELL: sorted(k + "_Walk" for k in short_post.US1),
    }
    assert after.keys() - before.keys() == {k for ids in groups.values() for k in ids}
    assert old["cells"].keys() == new["cells"].keys()
    for cell, spec in old["cells"].items():
        if cell != CELL:
            assert new["cells"][cell] == spec
            continue
        expected = dict(spec["groups"])
        for tag, ids in groups.items():
            group = expected[tag]
            assert all(after[k]["mesh"] == group["mesh"] and after[k]["id"] == k for k in ids)
            expected[tag] = dict(group, ids=group["ids"] + ids)
        assert new["cells"][cell] == dict(spec, groups=expected)
    layout = read(OUT.parent, "layout")
    short_post.targets(new, layout)
    for name, host in short_post.US1.items():
        bracket, head = (after[name + s] for s in ("_Bracket", "_Walk"))
        assert layout["assigned"][head["id"]] == dict(
            arm=name.split("_")[1], phase=1, controller="J353552s")
        assert head["scale"] == [1, 1, 1] and head["rotation"] == bracket["rotation"]
        pitch, yaw, roll = bracket["rotation"]
        assert pitch == roll == 0 and bracket["scale"][2] == 1
        x, y, z = before[host]["xyz_cm"]
        angle = math.radians(yaw)
        scale = (12.5-.006*344)/(12.5-.006*272)
        assert math.dist(bracket["scale"], [scale, scale, 1]) < 1.e-6
        assert math.dist(head["xyz_cm"], [x+40*scale*math.cos(angle), y+40*scale*math.sin(angle), z+344]) < .001
        # Each upper display points at the opposite landing of its new half.
        other = name[:-1] + ("0" if name[-1] == "1" else "1")
        far = before[short_post.US1[other]]["xyz_cm"]
        dx, dy = far[0]-x, far[1]-y
        assert (-math.sin(angle)*dx + math.cos(angle)*dy) / math.hypot(dx, dy) > .94
    return groups


def plans():
    assert digest((BEFORE / "inputs.json").read_bytes()) == PRIOR
    old, new = read(BEFORE, "inputs"), read(OUT, "inputs")
    assert old.keys() == new.keys() and old["meshes"].keys() == new["meshes"].keys()
    assert all(old[k] == new[k] for k in old if k not in ("meshes", "stock", "cells", "placements"))
    additions(old, new)
    assert new["stock"] == old["stock"] | {PAVING: new["stock"][PAVING]}
    assert {k for k, row in old["meshes"].items() if new["meshes"][k] != row} == FIXED.keys()
    for key in FIXED:
        a, b = old["meshes"][key], new["meshes"][key]
        assert signature(a).startswith(FIXED[key][0])
        assert a.keys() == b.keys() and a["hidden"] == b["hidden"]
        assert [s for s, _ in b["slots"]] == [s for s, _ in a["slots"]] + ([PAVING] if key == MEDIAN else [])
        geometry(BEFORE, key, a)
        geometry(OUT, key, b)
        if key == MEDIAN:
            # Keep every original marking and the fitted two median tips.
            # Additional white crossing faces belong between those spans.
            prior = (BEFORE / (key + ".bin")).read_bytes()
            after = (OUT / (key + ".bin")).read_bytes()
            white, slab = (count for _, count in b["slots"])
            assert len(prior) == 242 * 96 and after.startswith(prior)
            assert white == 332 and slab == 30 and digest(after[white*96:]) == SLAB_SHA
            for tri in struct.iter_unpack("<24f", after[len(prior):white*96]):
                x, y, u, v, s, t = (tri[i] for i in (0, 1, 8, 9, 16, 17))
                assert (u-x)*(t-y) - (v-y)*(s-x) < 0, "Invalid crossing winding"
    return old, new


def installed_path(receipt, key):
    """In-place corrections retain the asset suffix from the original import."""
    assert re.fullmatch(r"(Signs|Pins|Stripes)_X\d+Y\d+", key)
    actor = receipt["actors"]["Traffic_" + key.split("_")[1]]
    package, name = actor["groups"][key]["mesh"].split(".")
    assert re.fullmatch(rf"/Game/World/Regional/Traffic/SM_{key}_[0-9a-f]{{12}}", package)
    assert package.endswith("/" + name)
    return package


def checked(b, key, row, stock, report, package=None):
    """Equivalent of ue_blocks.mesh for retained path suffixes."""
    import unreal as u
    package = package or path(key)
    sm = u.load_asset(package)
    stamp = signature(row)
    assert sm and sm.get_path_name().split(".")[0] == package
    assert b.E.get_metadata_tag(sm, "Traffic") == stamp, key
    assert sm.get_num_triangles(0) == row["triangles"] and sm.get_num_sections(0) == len(row["slots"])
    assert len(sm.get_editor_property("static_materials")) == len(row["slots"])
    assert all(sm.get_material(i) == stock[name] for i, (name, _) in enumerate(row["slots"]))
    build = b.dt.EDITOR.get_lod_build_settings(sm, 0)
    assert build.get_editor_property("use_full_precision_u_vs")
    assert not any(build.get_editor_property(p) for p in ("generate_lightmap_u_vs", "remove_degenerates"))
    if row["hidden"]:
        body = sm.get_editor_property("body_setup")
        assert body.get_editor_property("double_sided_geometry")
        assert body.get_editor_property("collision_trace_flag") == b.dt.CM
    report[package] = stamp
    return sm


def update(t, sm, data, materials):
    """Same packed vertex layout, splits and per-face normals as ue_downtown.make."""
    import unreal as u
    import ue_curb
    vertices, ids = data
    before = ue_curb.settings(sm)
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.vertices = [u.Vector(*v[:3]) for v in vertices]
    buf.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(vertices), 3)]
    buf.uv0 = [u.Vector2D(*v[3:5]) for v in vertices]
    buf.uv1 = [u.Vector2D(*v[5:7]) for v in vertices]
    buf.uv2 = [u.Vector2D(v[7], .84) for v in vertices]
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(buf)
    dm.enable_material_i_ds()
    dm.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(ids))
    dm.set_per_face_normals()
    assert dm.get_triangle_count() == len(ids)
    slots = list(sm.get_editor_property("static_materials"))
    if len(slots) != len(materials):
        assert len(slots) == 1 and len(materials) == 2
        m = materials[-1]
        assert m.get_path_name().split(".")[0] == PAVING
        slot = u.StaticMaterial()
        slot.set_editor_property("material_interface", m)
        slot.set_editor_property("material_slot_name", u.Name("S1_" + m.get_name()))
        sm.set_editor_property("static_materials", slots + [slot])
        before["materials"].append(PAVING)
    ue_curb.write(sm, dm, before["build"])
    assert ue_curb.settings(sm) == before
    t.dt.readback(sm, data)


def owner(t, recorded):
    assert t.u.get_editor_subsystem(t.u.LevelEditorSubsystem).load_level(t.d.LEVEL)
    desc, = [d for d in t.W.get_actor_descs() if str(d.label) == OWNER]
    assert desc.is_spatially_loaded and str(desc.actor_package) == recorded["package"]
    t.W.load_actors([desc.guid])
    actor, = [a for a in t.A.get_all_level_actors() if a.get_actor_label() == OWNER]
    assert actor.get_package().get_name() == recorded["package"]
    return actor, desc.guid.export_text()


def check_cell(t, actor, plan, installed):
    # Compare the full verified cell, including all old transforms, ISM material
    # overrides, draw distances and collision profiles. Only the site finish
    # and the two named instance lists can differ from the saved receipt.
    spec = plan["cells"][CELL]
    expected = dict(installed["groups"])
    meshes = {}
    for tag, group in spec["groups"].items():
        info = expected[tag]
        sm = t.u.load_asset(info["mesh"])
        meshes[group["mesh"]] = sm
        if tag == MEDIAN:
            assert sm.get_path_name().split(".")[0] == path(MEDIAN)
            expected[tag] = dict(info, materials=[sm.get_material(i).get_path_name()
                                                   for i in range(sm.get_num_sections(0))])
        elif tag in ("WalkHead_" + CELL, "WalkBracket_" + CELL):
            expected[tag] = dict(info, placements=group["ids"])
    _, observed = t.b.cell(actor, OWNER, spec, plan, meshes, {"assets": {}}, [])
    assert observed["groups"] == expected


def append_walks(t, actor, old, new):
    actor.modify()
    for tag, ids in additions(old, new).items():
        c, = [c for c in actor.get_components_by_class(t.u.InstancedStaticMeshComponent)
              if c.component_has_tag(tag)]
        first = c.get_instance_count()
        assert first == len(old["cells"][CELL]["groups"][tag]["ids"])
        c.modify()
        poses = [t.dt.transform(new["placements"][key]) for key in ids]
        indices = c.add_instances(poses, True, True, False)
        assert list(indices) == list(range(first, first+4)), (tag, indices)


def backup(file, expected):
    copy = BEFORE / file.name
    assert copy.resolve() == copy and file.stat().st_nlink == 1
    if not copy.exists():
        assert digest(file.read_bytes()) == expected
        with copy.open("xb") as stream:
            stream.write(file.read_bytes())
    assert digest(copy.read_bytes()) == expected


def apply(t):
    import ue_curb
    old, new = plans()
    assets, installed = (read(BEFORE, f) for f in ("assets", "install"))
    assert assets["input_sha"] == installed["input_sha"] == PRIOR
    stock = t.b.checked_stock(new)
    stock[t.signs_ue.MATERIAL] = t.signs_ue.prepare(False)
    assert t.d.sha(t.signs_ue.PNG) == assets["atlas"] == installed["atlas"]
    approved = {}
    owners = {}
    recorded = read(BEFORE, "verify")["actors"][OWNER]
    actor, guid = owner(t, recorded)
    pending = not (OUT / "patch.json").exists()
    hashes = dict(ACTORS)
    if not pending:
        saved = read(OUT, "patch")
        assert saved["guid"] == guid and saved["input_sha"] == t.d.sha(OUT / "inputs.json")
        hashes[OWNER] = saved["actor_sha"]
    for key in FIXED:
        name = "Traffic_" + key.split("_")[1]
        record = installed["actors"][name]
        owners[name] = ue_curb.package(record["package"])
        assert t.d.sha(owners[name]) == hashes[name]
        package = path(key)
        group = record["groups"][key]
        assert group["mesh"].split(".")[0] == package
        assert [str(r) for r in t.E.find_package_referencers_for_asset(package, False)] == [record["package"]]
        file = ue_curb.package(package)
        orig = t.d.sha(file) == FIXED[key][1]
        backup(file, FIXED[key][1])
        row = old["meshes"][key] if orig else new["meshes"][key]
        sm = checked(t.b, key, row, stock, {})
        t.dt.readback(sm, geometry(BEFORE if orig else OUT, key, row))
        approved[key] = sm, orig, group
    backup(owners[OWNER], ACTORS[OWNER])
    check_cell(t, actor, old if pending else new, recorded)
    save = []
    for key, (sm, orig, group) in approved.items():
        row = new["meshes"][key]
        materials = [stock[name] for name, _ in row["slots"]]
        if orig:
            sm.modify()
            update(t, sm, geometry(OUT, key, row), materials)
            t.E.set_metadata_tag(sm, "Traffic", signature(row))
            save.append(sm)
        checked(t.b, key, row, stock, {})
        group["materials"] = [m.get_path_name() for m in materials]
        for report in (assets, installed):
            assert report["assets"][path(key)] == signature(old["meshes"][key])
            report["assets"][path(key)] = signature(row)
    if pending:
        append_walks(t, actor, old, new)
    check_cell(t, actor, new, recorded)
    for tag in additions(old, new):
        installed["actors"][OWNER]["groups"][tag]["placements"] = new["cells"][CELL]["groups"][tag]["ids"]
    for sm in save:
        assert t.E.save_loaded_asset(sm, False)
    assert all(t.d.sha(file) == hashes[name] for name, file in owners.items())
    if pending:
        assert actor.get_package().get_name() == recorded["package"]
        assert t.u.EditorLoadingAndSavingUtils.save_packages([actor.get_package()], False)
        assert t.d.sha(owners[OWNER]) != ACTORS[OWNER]
        t.d.write(OUT / "patch.json", dict(input_sha=t.d.sha(OUT / "inputs.json"), guid=guid,
                                          actor_sha=t.d.sha(owners[OWNER])))
    for name, report in (("assets", assets), ("install", installed)):
        report["input_sha"] = t.d.sha(OUT / "inputs.json")
        t.d.write(OUT / (name + ".json"), report)
    t.u.log(f"R16 Traffic patch verified four meshes, saved {len(save)}, updated actors={int(pending)}")


def run():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    os.environ["FRED_TRAFFIC"] = "verify"
    import ue_traffic as t
    assert __debug__ and "-run=pythonscript" in t.u.SystemLibrary.get_command_line().lower().split()
    assert Path(t.u.Paths.convert_relative_path_to_full(t.u.Paths.project_dir())).resolve() == ROOT
    mode = os.environ["FRED_TRAFFIC_PATCH"]
    assert mode in ("apply", "verify")
    if mode == "apply":
        apply(t)
    else:
        t.main()
        stamp = read(OUT, "patch")
        assert stamp["input_sha"] == t.d.sha(OUT / "inputs.json")
        desc, = [d for d in t.W.get_actor_descs() if str(d.label) == OWNER]
        assert desc.guid.export_text() == stamp["guid"]
        for name, expected in ACTORS.items():
            record = read(OUT, "verify")["actors"][name]
            package = ROOT / t.d.filename(record["package"])
            assert t.d.sha(package) == (stamp["actor_sha"] if name == OWNER else expected)


if __name__ == "__main__":
    run()
