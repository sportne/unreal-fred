"""Install or audit one isolated M7 treatment and a 144-house visibility grid.

Use a clean copy of the two R8i actor packages at installation. No persistent
project writes. The pad is attached to a second spatial actor ~3.9 km away.
"""
import json
import math
import struct
import sys
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ue_templates as templates
from ue_templates import M7, PROFILE, assets, layout, old

E = assets.E
INSTALL = old.INSTALL
OUT = old.ROOT / PROFILE


def actor(label, baseline):
    (desc,) = [d for d in old.W.get_actor_descs() if str(d.label) == label]
    assert desc.is_spatially_loaded and str(desc.actor_package) == baseline["near"]
    old.W.load_actors([desc.guid])
    (a,) = [i for i in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
            if i.get_actor_label() == label]
    assert a.get_package().get_name() == baseline["near"]
    assert math.dist(a.get_actor_location().to_tuple(), baseline["pivot"]) < 0.01
    assert a.root_component.get_world_rotation().is_near_equal(u.Rotator(), 0.0001)
    assert a.root_component.get_world_scale() == u.Vector(1, 1, 1)
    name = baseline["near"].removeprefix("/Game/") + ".uasset"
    file = old.ROOT / "region/Content" / name
    assert file.resolve() == file and file.stat().st_nlink == 1
    if INSTALL:
        pins = old.read(M7.parent/"R8i/packaged.json")
        assert assets.sha(file.read_bytes()) == pins["Content/"+name], name
    return a


def attach(a, tag, mesh, position, yaw=0):
    if INSTALL:
        c = old.attach(a, tag)
        c.modify()
        assert c.set_static_mesh(mesh)
        delta = u.Vector(*position) - a.get_actor_location()
        c.set_relative_transform(
            u.Transform(location=delta, rotation=u.Rotator(yaw=yaw)), False, True)
    else:
        (c,) = [c for c in a.get_components_by_class(u.StaticMeshComponent)
                if c.component_has_tag(old.tag(tag))]
    assert c.static_mesh == mesh and c.get_attach_parent() == a.root_component
    assert c.is_visible() and not c.get_editor_property("hidden_in_game")
    assert math.dist(c.get_world_location().to_tuple(), position) < 0.01
    assert c.get_world_rotation().is_near_equal(u.Rotator(yaw=yaw), 0.001)
    assert c.get_world_scale() == u.Vector(1, 1, 1)
    assert c.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    return c


def duplicate(index, source):
    # Separate render resources stop auto-instancing four recurring templates
    # from making a city of unique meshes look artificially inexpensive.
    name = "M7_%03d_%s" % (index, source.get_name())
    path = assets.DEST + "/" + name
    sig = E.get_metadata_tag(source, assets.TAG)
    if INSTALL and not E.does_asset_exist(path):
        sm = E.duplicate_asset(source.get_path_name().split(".")[0], path)
        assert sm
        E.set_metadata_tag(sm, assets.TAG, sig)
        assert E.save_loaded_asset(sm, False)
    else:
        sm = u.load_asset(path)
    assert sm and sm != source and E.get_metadata_tag(sm, assets.TAG) == sig and sig
    assert assets.EDITOR.get_lod_count(sm) == assets.EDITOR.get_lod_count(source)
    for n in range(assets.EDITOR.get_lod_count(sm)):
        assert sm.get_num_triangles(n) == source.get_num_triangles(n)
        assert sm.get_num_sections(n) == source.get_num_sections(n)
    assert all(sm.get_material(i) == source.get_material(i)
               for i in range(len(source.get_editor_property("static_materials"))))
    return sm


def mat_ground():
    names = ("/Game/Germania/MI_moss", "/Game/MarketSquare/Streets/MI_3M_Asphalt",
             "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab")
    material = {p.rsplit("/", 1)[1]: u.load_asset(p) for p in names}
    assert all(material.values())
    data = layout.ground()
    # Use the same float32 UV precision as the imported houses.
    uv = [struct.unpack("<2f", struct.pack("<2f", *p)) for p in data[1]]
    return assets.mesh("Grid", (data[0], uv, data[2]), assets.digest(data),
                       INSTALL, materials=material)


def grid(a, rows, shapes, baseline):
    root = a.root_component
    assert root.static_mesh.get_path_name() == baseline["near_check"]["mesh"]
    if INSTALL:
        a.modify()
    items = []
    placements = () if PROFILE == "empty" else layout.grid(rows)
    for i, (key, pos, yaw) in enumerate(placements):
        mesh = duplicate(i, shapes[key])
        c = attach(a, "Pad_%03d" % i, mesh, pos, yaw)
        assert all(c.get_material(k) == mesh.get_material(k)
                   for k in range(c.get_num_materials()))
        items.append({"name": mesh.get_name(), "house": key, "at": pos, "yaw": yaw})
        if i % 24 == 0:
            u.log("M7 pad " + str(i))
    assert len(set(i["name"] for i in items)) == len(items)
    assert sum(len(i["house"].split("_")) for i in items) == (0 if PROFILE == "empty" else layout.COUNT)
    attach(a, "Field", mat_ground(), layout.CENTER)
    assert root.static_mesh.get_path_name() == baseline["near_check"]["mesh"]
    return {"count": len(items), "layout": assets.digest(items), "items": items}


def main():
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(old.LEVEL)
    prior = old.read(M7.parent / "R3a/verify.json")
    w = prior["batches"]["0196"]
    p = prior["batches"][layout.PAD[-4:]]
    a = actor(old.LABEL, w)
    pad = actor(layout.PAD, p)
    groups = {g["label"]: g for g in prior["groups"] if g["batch"] == old.LABEL}
    assert len(groups) == 12 and len(w["removed"]) == 5
    target, rows, meshes = templates.build()
    if INSTALL:
        assert a.root_component.static_mesh.get_path_name() == w["near_check"]["mesh"]
        before = old.retained(a, groups, w)
        a.modify()
        a.root_component.modify()
        assert a.root_component.set_static_mesh(target)
    assert a.root_component.static_mesh == target
    sites = {}
    for key, row in rows.items():
        row["render_vertices"] = [assets.EDITOR.get_number_verts(meshes[key], i)
                                  for i in range(assets.EDITOR.get_lod_count(meshes[key]))]
        comp = attach(a, key, meshes[key], row["pivot"])
        record = old.checked_site(a, key, comp, meshes[key], row)
        for n in key.split("_"):
            sites[n] = record
    assert sorted(sites) == list(old.SITES)
    after = old.retained(a, groups, w, added_components=len(rows))
    if INSTALL:
        assert before == after
    field = grid(pad, rows, meshes, p)
    report = {"profile": PROFILE, "prior_components_sha": after, "sites": sites,
              "templates": rows, "field": field, "near_triangles":target.get_num_triangles(0)}
    if INSTALL:
        assert u.EditorLoadingAndSavingUtils.save_packages([a.get_package(), pad.get_package()], False)
    else:
        assert old.read(OUT/"install.json") == json.loads(json.dumps(report))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/(old.MODE+".json")).write_text(json.dumps(report, indent=2, sort_keys=True))
    u.log(f"M7 {PROFILE} {old.MODE} verified {field['count']} copies, preserved {after[:16]}")


if __name__ == "__main__":
    main()
