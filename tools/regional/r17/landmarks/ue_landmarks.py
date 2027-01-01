"""Scoped CityBlocks transfer. Use run.py, see README.md."""

import json
import os
import struct
import sys
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R17Landmarks"
MODE = os.environ["FRED_LANDMARKS"]
ASSIGN = MODE in ("rehearse", "install")
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "baseline")]
os.environ["FRED_BLOCKS_MODE"] = MODE
import skyline
import ue_blocks as blocks

dt, A, W, E, d = blocks.dt, blocks.A, blocks.W, blocks.E, blocks.d
blocks.OUT = d.OUT = OUT
CITY = "SM_Regional02_0199"
CHURCH = "SM_Keep_C2_building_block_0"
MANOR = "SM_Regional02_0202"
blocks.TAG = "R17Landmarks"
DONORS = {
    CITY: ["SM_Neighbors_0199_Building00_0662ca8a4638"],
    CHURCH: ["SM_Keep_C2_building_block_0_Building00_38a7165a82ca"],
}


def source(sm):
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), opts, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dm


def load(match):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    descs = [a for a in W.get_actor_descs() if match(a)]
    W.load_actors([a.guid for a in descs])
    wanted = {str(a.actor_package) for a in descs}
    return [a for a in A.get_all_level_actors() if a.get_package().get_name() in wanted]


def probe():
    """Export the original donors, including winding, projected UVs and the palette."""
    result = {}
    for label, names in DONORS.items():
        for name in names:
            sm = u.load_asset(d.DEST + "/" + name)
            assert sm
            dm = source(sm)
            count = dm.get_triangle_count()
            u.log(f"Landmarks reading {name}, {count} source triangles")
            slots, raw = [], bytearray()
            for i in range(count):
                valid, *v = dm.get_triangle_positions(i)
                slot, ok = dm.get_triangle_material_id(i)
                assert valid and ok
                if slot == len(slots):
                    slots.append([sm.get_material(slot).get_path_name().split(".")[0], 0])
                assert slot == len(slots) - 1
                slots[-1][1] += 1
                tri = [p.to_tuple() for p in v]
                for channel in range(3):
                    *uv, ok = dm.get_triangle_u_vs(channel, i)
                    assert ok
                    tri = [p + t.to_tuple() for p, t in zip(tri, uv)]
                for p in tri:
                    assert abs(p[8] - 0.84) < 0.000001
                    raw.extend(struct.pack("<8f", *p[:8]))
            row = {"slots": slots, "triangles": count, "sha": d.digest(raw), "hidden": False, "solid": False}
            sig = d.digest(json.dumps(["CityBlocks", row], sort_keys=True).encode())
            assert E.get_metadata_tag(sm, "CityBlocks") == sig and name.endswith(sig[:12]), (name, row)
            (OUT / (name + ".bin")).write_bytes(raw)
            result[name] = {"label": label, "row": row, "signature": sig}
            d.write(OUT / "probe.json", result)


def site():
    """Read-only survey. Find other meshes and instances in a 180 m square."""
    x, y, r = 34000, -54000, 9000

    def near(desc):
        b = desc.bounds
        return (
            not str(desc.label).startswith("HLOD_Proxy/")
            and b.min.x <= x + r
            and b.max.x >= x - r
            and b.min.y <= y + r
            and b.max.y >= y - r
        )

    rows = []
    for actor in load(near):
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            sm = c.static_mesh
            if not sm:
                continue
            row = {
                "actor": actor.get_actor_label(),
                "component": c.get_name(),
                "asset": sm.get_path_name(),
                "profile": str(c.get_collision_profile_name()),
                "pos": c.get_world_location().to_tuple(),
                "visible": c.is_visible() and not c.get_editor_property("hidden_in_game"),
            }
            if isinstance(c, dt.ISM):
                points = {}
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    p = t.translation
                    if abs(p.x - x) <= r and abs(p.y - y) <= r:
                        points[i] = p.to_tuple() + t.rotation.to_tuple() + t.scale3d.to_tuple()
                if not points:
                    continue
                row["instances"] = points
            else:
                b = sm.get_bounds()
                pos = c.get_world_location() + b.origin
                if abs(pos.x - x) > r + b.box_extent.x or abs(pos.y - y) > r + b.box_extent.y:
                    continue
                row["transform"] = str(c.get_world_transform())
                row["extent"] = b.box_extent.to_tuple()
                row["center"] = pos.to_tuple()
            rows.append(row)
    d.write(OUT / "site.json", rows)


def actor_record(actor):
    c = actor.root_component
    assert c == actor.static_mesh_component and not c.get_editor_property("override_materials")
    dt.check_transform(c.get_world_transform(), u.Transform(location=actor.get_actor_location()))
    return {
        "package": actor.get_package().get_name(),
        "others": blocks.retained(actor),
        "pivot": list(actor.get_actor_location().to_tuple()),
        "spatial": actor.get_editor_property("is_spatially_loaded"),
        "collision": actor.get_actor_enable_collision(),
        "profile": str(c.get_collision_profile_name()),
        "distance": c.get_editor_property("ld_max_draw_distance"),
        "shadow": c.get_editor_property("cast_shadow"),
        "visible": c.is_visible(),
        "hidden": c.get_editor_property("hidden_in_game"),
    }


def grade():
    owners = {MANOR, CHURCH, CITY}
    surfaces = {
        "SM_WP_" + tile + "_" + kind + "_block" for tile in ("C2", "C321") for kind in ("road", "terrain")
    }
    surfaces.add("SM_WP_C399_barrier_block_hidden")
    records, patches = {}, {}
    for actor in load(lambda desc: str(desc.label) in owners | surfaces):
        label = actor.get_actor_label()
        if label in owners:
            records[label] = actor_record(actor)
            continue
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh or isinstance(c, dt.ISM):
                continue
            loc = c.get_world_location()
            dt.check_transform(c.get_world_transform(), u.Transform(location=loc))
            dm = source(c.static_mesh)
            rows = []
            for i in range(dm.get_triangle_count()):
                ok, *pts = dm.get_triangle_positions(i)
                assert ok
                if (
                    max(p.x for p in pts) < 25000 - loc.x
                    or min(p.x for p in pts) > 43000 - loc.x
                    or max(p.y for p in pts) < -63000 - loc.y
                    or min(p.y for p in pts) > -45000 - loc.y
                ):
                    continue
                rows.append(
                    [[(p.x + loc.x) / 100, -(p.y + loc.y) / 100, 10 + (p.z + loc.z) / 100] for p in pts]
                )
            patches[c.static_mesh.get_name()] = rows
    assert records.keys() == owners
    d.write(OUT / "actors.json", records)
    d.write(OUT / "grade.json", patches)


DEST = "/Game/World/Regional/Landmarks/"
BASE = {
    CITY: "ba9843dfdb646e071b8b7ac0ecb2aa3f609a5bc2bc601ad1e765b5c1ba74f7b5",
    CHURCH: "a9144001c1f0edfeb5f89f96ec5c73be96694b7f5a41de41006b34408248e226",
    MANOR: "2b6075d019b2ef1571d07ce5869aa092c66c1eba41be26ab57d0f30895b92f1b",
}


def asset(key, row, stock, lod):
    signature = d.digest(json.dumps([blocks.TAG, row], sort_keys=True).encode())
    path = DEST + "SM_" + key + "_" + signature[:12]
    file = ROOT / d.filename(path)
    materials = [stock[m] for m, _ in row["slots"]]
    assert all(isinstance(m, u.MaterialInterface) for m in materials)
    data = dt.read_faces(key, row)
    if not E.does_asset_exist(path):
        assert MODE == "assets" and file.resolve() == file and not file.exists()
        sm = dt.make(path, data, materials, row["hidden"])
        E.set_metadata_tag(sm, blocks.TAG, signature)
        if row["levels"]:
            receipt = lod.apply(sm, "D")
            for variant in ("D2", "D3"):
                receipt = lod.promote(sm, receipt, variant)
            E.set_metadata_tag(sm, "LandmarkD3", json.dumps(receipt))
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, blocks.TAG) == signature, path
    assert sm.get_num_triangles(0) == row["triangles"], (path, sm.get_num_triangles(0), row["triangles"])
    assert sm.get_num_sections(0) == len(materials) == len(sm.get_editor_property("static_materials"))
    assert [sm.get_material(i) for i in range(len(materials))] == materials
    settings = dt.EDITOR.get_lod_build_settings(sm, 0)
    for name, expected in {
        "use_full_precision_u_vs": True,
        "generate_lightmap_u_vs": False,
        "remove_degenerates": False,
        "recompute_normals": False,
        "recompute_tangents": True,
    }.items():
        assert settings.get_editor_property(name) == expected, (path, name)
    if row["hidden"]:
        body = sm.get_editor_property("body_setup")
        assert body.get_editor_property("double_sided_geometry")
        assert body.get_editor_property("collision_trace_flag") == dt.CM
        assert sm.get_editor_property("lod_for_collision") == 0
    if row["levels"] and not ASSIGN:
        receipt = json.loads(E.get_metadata_tag(sm, "LandmarkD3"))
        lod.verify(sm, receipt, "D3")
        for i in range(dt.EDITOR.get_lod_count(sm)):
            lod._city_sections(sm, dt.EDITOR, i, len(materials))
    if MODE == "verify":
        dt.readback(sm, data)
    counts = [sm.get_num_triangles(i) for i in range(dt.EDITOR.get_lod_count(sm))]
    assert len(counts) == (3 if row["levels"] else 1)
    u.log(f"Landmarks {MODE} {key} triangles {counts}")
    return (
        sm,
        path + ".uasset",
        {"actor": row["label"], "hidden": row["hidden"], "triangles": counts, "sha256": d.sha(file)},
    )


def proxy_faces(sm):
    dm = source(sm)
    for i in range(dm.get_triangle_count()):
        ok, *points = dm.get_triangle_positions(i)
        _, *colors, valid = dm.get_triangle_vertex_colors(i)
        assert ok and valid and len(colors) == 3
        rgb = [(v.r, v.g, v.b) for v in colors]
        assert rgb[0] == rgb[1] == rgb[2]
        yield tuple(x for p in points for x in p.to_tuple()), rgb[0]


def distant(key, spec, row):
    """Keep every surviving position and vertex color. One local instance per batch."""
    original = spec["donor"]
    assert d.sha(ROOT / d.filename(original)) == spec["asset"]
    donor = u.load_asset(original)
    assert E.get_metadata_tag(donor, "ProxyInput") == spec["source"]
    mat = u.load_asset("/Game/World/Regional/M_Far")
    assert mat and donor.get_material(0) == mat
    old = list(proxy_faces(donor))
    assert len(old) == spec["count"]
    assert d.digest(b"".join(struct.pack("<9f", *v) for v, _ in old)) == spec["positions"]
    skip = {i for span in skyline.REMOVED.values() for i in span} if key == "0199" else set()
    faces = [face for i, face in enumerate(old) if i not in skip]
    retained = len(faces)
    raw = (OUT / ("Far_" + key + ".bin")).read_bytes()
    assert len(raw) == 48 * row["count"] and d.digest(raw) == row["sha"]
    faces.extend((t[:9], t[9:]) for t in struct.iter_unpack("<12f", raw))
    signature = d.digest(json.dumps([spec["source"], sorted(skip), row["sha"]]).encode())
    path = DEST + "SM_Distant_" + key + "_" + signature[:12]
    file = ROOT / d.filename(path)
    if not E.does_asset_exist(path):
        assert MODE == "assets" and file.resolve() == file and not file.exists()
        # Same single-section layout as phase4b/streaming/ue_far.py.
        b = u.GeometryScriptSimpleMeshBuffers()
        b.vertices = [u.Vector(*v[i : i + 3]) for v, _ in faces for i in (0, 3, 6)]
        b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, 3 * len(faces), 3)]
        b.vertex_colors = [u.LinearColor(*rgb, 1) for _, rgb in faces for _ in range(3)]
        b.uv0 = [u.Vector2D(0, 0), u.Vector2D(1, 0), u.Vector2D(0, 1)] * len(faces)
        dm = u.DynamicMesh()
        dm.append_buffers_to_mesh(b)
        dm.set_per_face_normals()
        opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision = opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        sm, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
        assert sm and status == u.GeometryScriptOutcomePins.SUCCESS
        sm.set_material(0, mat)
        E.set_metadata_tag(sm, "ProxyInput", signature)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, "ProxyInput") == signature
    assert sm.get_num_triangles(0) == len(faces) and sm.get_num_sections(0) == 1 and sm.get_material(0) == mat

    def srgb(values):
        return tuple(
            round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)) for x in values
        )

    for i, ((want, rgb), (actual, got)) in enumerate(zip(faces, proxy_faces(sm), strict=True)):
        assert want == actual, (key, i, want, actual)
        # Geometry Script's linear -> sRGB -> linear trip shifted .068211153
        # by one float32 ULP. Require identical displayed bytes for neighbors.
        if i < retained:
            assert srgb(rgb) == srgb(got), (key, i, rgb, got)
        tolerance = 0.000001 if i < retained else 0.01
        assert max(abs(v - w) for v, w in zip(rgb, got)) <= tolerance, (key, i, rgb, got)
    u.log(f"Landmarks distant {key} {retained} unchanged, {len(faces) - retained} new")
    return (
        sm,
        path + ".uasset",
        {"actor": spec["actor"], "hidden": False, "triangles": [len(faces)], "sha256": d.sha(file)},
    )


def bind_proxy(key, spec, target, previous, save):
    label = spec["actor"]
    (desc,) = [a for a in W.get_actor_descs() if str(a.label) == label]
    package = d.ACTORS + spec["package"]
    assert str(desc.actor_package) == package and desc.is_spatially_loaded
    file = ROOT / d.filename(package)
    assert file.resolve() == file and file.stat().st_nlink == 1
    package_hash = d.sha(file)
    revisions = [rev for rev in previous if rev["actors"].get(label, {}).get("sha256") == package_hash]
    assert package_hash == spec["pin"] or revisions, ("Unreviewed HLOD edit", label)
    pkg = u.load_package(package)
    actor = u.find_object(None, str(desc.actor_path))
    assert isinstance(actor, u.WorldPartitionHLOD) and actor.get_package() == pkg
    parts = actor.get_components_by_class(u.StaticMeshComponent)
    assert len(parts) == (2 if key == "0199" else 1)
    neighbors = u.load_asset("/Game/World/Regional/Far/SM_Far_0200")
    assert neighbors
    (component,) = [c for c in parts if c.static_mesh != neighbors]
    assert all(
        isinstance(c, dt.ISM)
        and c.get_instance_count() == 1
        and c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
        and list(c.get_materials()) == [target.get_material(0)]
        for c in parts
    )
    transform = u.Transform(location=u.Vector(*spec["pivot"]))
    dt.check_transform(component.get_instance_transform(0, True), transform)
    if key == "0199":
        (other,) = [c for c in parts if c.static_mesh == neighbors]
        dt.check_transform(
            other.get_instance_transform(0, True), u.Transform(location=u.Vector(35600, 45300, -100))
        )
    if component.static_mesh != target:
        assert ASSIGN
        old = component.static_mesh.get_path_name().split(".")[0]
        if package_hash == spec["pin"]:
            assert old == spec["donor"]
        else:
            assert old.startswith(DEST + "SM_Distant_" + key + "_")
            assert d.sha(ROOT / d.filename(old)) == revisions[0]["meshes"][old + ".uasset"]["sha256"]
        actor.modify()
        component.modify()
        assert component.set_static_mesh(target)
        save.append(pkg)
    assert component.static_mesh == target and component.get_instance_count() == 1
    assert component.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    assert list(component.get_materials()) == [target.get_material(0)]
    dt.check_transform(component.get_instance_transform(0, True), transform)
    return package


def bind(plan, meshes, receipt):
    """Replace only two donor roots and our own components on three checked actors."""
    actors = load(lambda desc: str(desc.label) in BASE)
    assert len(actors) == 3 and {a.get_actor_label() for a in actors} == BASE.keys()
    assert d.digest(json.dumps(plan["actors"], sort_keys=True).encode()) == (
        "65a201a05c866ed02df1f3fd655a4a0440d350a64e78fecd727d04b1b4b06c7e"
    )
    previous = [d.read(p) for p in (OUT / "install.json", HERE / "release.json") if p.exists()]
    save = []
    for actor in actors:
        label = actor.get_actor_label()
        info = plan["actors"][label]
        assert actor_record(actor) == info, (label, actor_record(actor))
        file = ROOT / d.filename(info["package"])
        assert file.resolve() == file and file.stat().st_nlink == 1
        pin = d.sha(file)
        revisions = [rev for rev in previous if rev["actors"][label]["sha256"] == pin]
        assert pin == BASE[label] or revisions, ("Unreviewed actor edit", label)
        original = pin == BASE[label]
        components = actor.get_components_by_class(u.StaticMeshComponent)
        parts = {k: r for k, r in plan["meshes"].items() if r["label"] == label}
        assert sum(r["hidden"] for r in parts.values()) == 1
        assert sum(bool(r["donor"]) for r in parts.values()) == int(label in DONORS)
        if label == MANOR:
            assert actor.root_component.static_mesh.get_name() == MANOR
        changed = False
        for key, row in parts.items():
            tag = blocks.TAG + "_" + key
            sm = meshes[key]
            if row["donor"]:
                component = actor.root_component
                assert not row["hidden"] and row["pivot"] == info["pivot"]
                if original:
                    assert component.static_mesh == u.load_asset(d.DEST + "/" + row["donor"])
            else:
                tagged = [c for c in components if c.component_has_tag(tag)]
                assert len(tagged) <= 1
                component = tagged[0] if tagged else None
            if component and component.static_mesh != sm:
                assert ASSIGN
                if not original:
                    old = component.static_mesh.get_path_name().split(".")[0]
                    assert old.startswith(DEST + "SM_" + key + "_")
                    assert d.sha(ROOT / d.filename(old)) == revisions[0]["meshes"][old + ".uasset"]["sha256"]
                actor.modify()
                component.modify()
                assert component.set_static_mesh(sm)
                changed = True
            if not row["donor"]:
                if not component:
                    assert ASSIGN
                    actor.modify()
                    changed = True
                site = {"xyz_cm": row["pivot"], "rotation": [0, 0, 0], "scale": [1, 1, 1]}
                group = {
                    "mesh": key,
                    "ids": ["site"],
                    "distance": info["distance"],
                    "shadow": not row["hidden"],
                }
                dt.component(
                    actor,
                    tag,
                    group,
                    sm,
                    {"meshes": parts, "placements": {"site": site}},
                    component is None,
                    {},
                )
            else:
                assert (
                    component.static_mesh == sm
                    and component.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
                )
                assert all(
                    component.get_material(i) == sm.get_material(i)
                    for i in range(component.get_num_materials())
                )
        assert actor_record(actor) == info, label
        expected = 1 + info["others"]["count"] + sum(not r["donor"] for r in parts.values())
        assert len(actor.get_components_by_class(u.StaticMeshComponent)) == expected
        if changed:
            save.append(actor.get_package())
    packages = {label: info["package"] for label, info in plan["actors"].items()}
    for key, spec in skyline.FAR.items():
        packages[spec["actor"]] = bind_proxy(key, spec, meshes[key], previous, save)
    if MODE == "rehearse":
        u.log(f"Landmarks checked {len(packages)} actors, would save {len(save)}")
        return
    if save:
        assert MODE == "install" and u.EditorLoadingAndSavingUtils.save_packages(save, False)
    for label, path in packages.items():
        receipt["actors"][label] = {"path": path + ".uasset", "sha256": d.sha(ROOT / d.filename(path))}
    if MODE == "install":
        d.write(OUT / "install.json", receipt)
    else:
        assert receipt in previous, "Fresh readback differs from installation"
        d.write(OUT / "release.json", receipt)


def transfer():
    plan = d.read(OUT / "inputs.json")
    assert plan["actors"].keys() == BASE.keys()
    expected = {CITY: {"CityHall", "Courthouse"}, CHURCH: {"Church"}, MANOR: {"Chatham"}}
    for label, keys in expected.items():
        stem = label.removeprefix("SM_")
        keys.add("Solid_" + stem)
        if label in DONORS:
            keys.add("Retained_" + stem)
        if label == MANOR and ("Grounds" in plan["meshes"] or MODE in ("install", "verify")):
            keys.add("Grounds")
        assert keys == {key for key, row in plan["meshes"].items() if row["label"] == label}
    assert sum(map(len, expected.values())) == len(plan["meshes"])
    stock, lod = blocks.checked_stock(plan), blocks.city_lod()
    meshes, receipt = {}, {"retired": [], "distant_retired": [], "actors": {}, "meshes": {}}
    for key, spec in skyline.FAR.items():
        sm, path, details = distant(key, spec, plan["distant"][key])
        meshes[key] = sm
        receipt["meshes"][path] = details
        receipt["distant_retired"].append(spec["donor"] + ".uasset")
    for key, row in plan["meshes"].items():
        sm, path, details = asset(key, row, stock, lod)
        receipt["meshes"][path] = details
        meshes[key] = sm
        if row["donor"]:
            assert DONORS[row["label"]] == [row["donor"]]
            receipt["retired"].append(d.DEST + "/" + row["donor"] + ".uasset")
    assert len(receipt["retired"]) == 2
    if MODE == "assets":
        d.write(OUT / "assets.json", receipt["meshes"])
        return
    if ASSIGN:
        assert receipt["meshes"] == d.read(OUT / "assets.json")
    bind(plan, meshes, receipt)


def main():
    assert __debug__ and "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    assert OUT.resolve() == OUT
    {
        "probe": probe,
        "site": site,
        "grade": grade,
        "assets": transfer,
        "rehearse": transfer,
        "install": transfer,
        "verify": transfer,
    }[MODE]()
    u.log(f"Landmarks {MODE} complete")


main()
