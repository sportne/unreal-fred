"""UE 5.9 PythonScript commandlet with -AllowCommandletRendering.

Set FRED_CURB to read (pilot), read_more (all), inspect (freeze original
owners), apply (back up, validate and save) or verify (fresh readback).
FRED_CURB_PLAN selects output (pilot), expanded, full, extended or core. FRED_CURB_KEYS optionally
limits a run to comma-separated keys. A saved receipt identifies one immutable
delta. Never apply a pilot and an expanded delta to the same source package.

With full already verified, select extended, clear FRED_CURB_KEYS and run
read_more once. Run the offline fitter, then apply and verify. Extended mode
uses a combined plan on the original inputs and preserves all prior receipts.
For the combined plan including C1, run core/read_c1 and the C1 fitter before
any extension install. Run core/apply then core/verify instead of extended.
"""
from hashlib import sha256
from pathlib import Path
from struct import Struct
from collections import Counter, defaultdict
import json
import math
import os
import re

import unreal as u

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Saved/R16Traffic/ramp"
EXT = OUT / "extended"
CORE = EXT / "core"
PLAN = os.environ.get("FRED_CURB_PLAN", "output")
E = u.EditorAssetLibrary
EDITOR = u.get_default_object(u.StaticMeshEditorSubsystem)
LEVEL = "/Game/World/Regional/L_RegionalStream"
SHARED = ("C1", "C2", "C314", "C315", "C320")
C1_ACTOR = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/2/9X/TEY171H8MG43Z8NYCI5BPN"
C1_HASH = "f56654064d7dc93fc78f72edf3ceee733788e3e91674381e894ebf3c19089d2d"


def digest(data):
    return sha256(data).hexdigest()


def plan_root(plan=None):
    return {"core": CORE, "extended": EXT}.get(plan or PLAN, OUT)


def package(asset):
    assert re.fullmatch(r"/Game/[A-Za-z0-9_/]+", asset)
    path = ROOT / "Content" / (asset[6:] + ".uasset")
    assert path == path.resolve()
    return path


def row(uv_count):
    return Struct("<i" + "f" * (18 + 6 * uv_count))


def read(sm, render=False):
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.RENDER_DATA if render else u.GeometryScriptLODType.SOURCE_MODEL
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), opts, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dm


def triangles(dm, uv_count):
    fmt = row(uv_count)
    raw = bytearray()
    for i in range(dm.get_triangle_count()):
        ok, *points = dm.get_triangle_positions(i)
        slot, mapped = dm.get_triangle_material_id(i)
        _, *normals, valid = dm.get_triangle_normals(i)
        assert ok and mapped and valid, i
        attrs = [*points, *normals]
        for channel in range(uv_count):
            *uv, mapped = dm.get_triangle_u_vs(channel, i)
            assert mapped, (channel, i)
            attrs.extend(uv)
        raw.extend(fmt.pack(slot, *(x for v in attrs for x in v.to_tuple())))
    return raw


def labels(sm):
    return [sm.get_material(i).get_path_name().split(".")[0]
            for i in range(len(sm.get_editor_property("static_materials")))]


def export(key, spec, sm, root=OUT):
    folder = root / "input"
    folder.mkdir(exist_ok=True, parents=True)
    assert not EDITOR.has_vertex_colors(sm), spec
    count = EDITOR.get_num_uv_channels(sm, 0)
    dm = read(sm)
    assert dm.get_num_uv_sets() == count
    data = triangles(dm, count)
    info = dict(asset=spec["asset"], origin_cm=spec["origin_cm"], labels=labels(sm),
                sha256=digest(data), uv_count=count, count=dm.get_triangle_count(),
                rendered=sm.get_num_triangles(0), package_sha256=digest(package(spec["asset"]).read_bytes()))
    (folder / (key + ".bin")).write_bytes(data)
    (folder / (key + ".json")).write_text(json.dumps(info, indent=2), encoding="utf8")
    u.log(f"R16 curb read {key}: {info}")


def paths(key, spec):
    src = spec["asset"]
    if key in SHARED:
        prefix = {"C1": "WilliamPilot", "C2": "C2"}.get(key, f"C3/{key}")
        assert re.fullmatch(f"/Game/World/{prefix}/Meshes/SM_WP_{key}_terrain_block_[0-9a-f]+", src)
        return f"SM_WP_{key}_terrain_block", f"/Game/World/Regional/Traffic/SM_Curb_{key}"
    if re.fullmatch(r"C3(14|20)_\d\d", key):
        block, part = key.split("_")
        assert src == f"/Game/RegionalBatches/R8e/SM_WP_{block}_terrain_block_{part}"
        return f"R8gTerrain_{key}", src
    assert re.fullmatch(r"X\d+Y\d+", key)
    assert re.fullmatch(f"/Game/World/Regional/CityBlocks/SM_{key}_Surface00_[0-9a-f]+", src)
    return f"CityBlocks_{key}", src


def scene(specs):
    labels = {paths(k, v)[0]: k for k, v in specs.items()}
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().split(".")[0] == LEVEL
    wp = u.WorldPartitionBlueprintLibrary
    desc = [d for d in wp.get_actor_descs() if str(d.label) in labels]
    assert len(desc) == len(labels), labels.keys() - {str(d.label) for d in desc}
    wp.load_actors([d.guid for d in desc])
    live = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    found = {}
    for d in desc:
        label = str(d.label)
        key = labels[label]
        spec = specs[key]
        a, = [a for a in live if a.get_actor_label() == label]
        assert str(d.actor_package) == a.get_package().get_name()
        assert str(d.actor_package).startswith(LEVEL.replace("/Game/", "/Game/__ExternalActors__/") + "/")
        expected = (spec["asset"], paths(key, spec)[1])
        c, = [c for c in a.get_components_by_class(u.StaticMeshComponent)
              if c.static_mesh and c.static_mesh.get_path_name().split(".")[0] in expected]
        assert list(c.get_world_location().to_tuple()) == spec["origin_cm"], (key, c.get_world_location())
        assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        found[key] = (a, c)
    assert found.keys() == specs.keys()
    return found


def identity(a, c):
    return dict(actor=a.get_package().get_name(), label=a.get_actor_label(), component=c.get_name(),
                collision=a.get_actor_enable_collision(), profile=str(c.get_collision_profile_name()),
                visible=c.is_visible(), hidden=c.get_editor_property("hidden_in_game"),
                shadow=c.get_editor_property("cast_shadow"), tags=[str(t) for t in a.get_editor_property("tags")],
                overrides=[m.get_path_name() if m else None for m in c.get_editor_property("override_materials")])


def settings(sm):
    build = EDITOR.get_lod_build_settings(sm, 0)
    body = sm.get_editor_property("body_setup")
    return dict(build={p: build.get_editor_property(p) for p in (
                    "recompute_normals", "recompute_tangents", "remove_degenerates", "use_full_precision_u_vs",
                    "generate_lightmap_u_vs")},
                simple=EDITOR.get_simple_collision_count(sm), convex=EDITOR.get_convex_collision_count(sm),
                trace=str(body.get_editor_property("collision_trace_flag")),
                double=body.get_editor_property("double_sided_geometry"),
                collision_lod=sm.get_editor_property("lod_for_collision"), materials=labels(sm),
                channels=EDITOR.get_num_uv_channels(sm, 0))


def inventory(specs, owners, root=OUT):
    result = {}
    for k, (a, c) in owners.items():
        path = c.static_mesh.get_path_name().split(".")[0]
        result[k] = dict(owner=identity(a, c), mesh=path, settings=settings(c.static_mesh),
                         package_sha256=digest(package(path).read_bytes()),
                         actor_sha256=digest(package(a.get_package().get_name()).read_bytes()),
                         refs=sorted(str(r) for r in E.find_package_referencers_for_asset(path, False)))
    path = root / "inventory.json"
    if root in (EXT, CORE) and path.exists():
        assert result == json.loads(path.read_bytes()), "Changed extension baseline"
    else:
        path.write_text(json.dumps(result, indent=2), encoding="utf8")
    u.log(f"R16 curb inventory {len(result)}")


def read_core():
    assert not (CORE / "applied").exists() and not (EXT / "applied").exists()
    earlier = json.loads((EXT / "all_inputs.json").read_bytes())
    specs = json.loads((CORE / "additional.json").read_bytes())
    assert specs.keys() == {"C1", "X99Y99", "X99Y100", "X100Y99", "X100Y100"}
    assert json.loads((CORE / "all_inputs.json").read_bytes()) == earlier | specs
    assert digest(package(specs["C1"]["asset"]).read_bytes()) == C1_HASH
    owners = scene(specs)
    assert owners["C1"][0].get_package().get_name() == C1_ACTOR
    for key, spec in specs.items():
        a, c = owners[key]
        sm = c.static_mesh
        assert sm.get_path_name().split(".")[0] == spec["asset"]
        assert c.is_visible() and not c.get_editor_property("hidden_in_game")
        assert str(c.get_collision_profile_name()) == ("BlockAll" if key == "C1" else "NoCollision")
        path = CORE / "input" / (key + ".json")
        if not path.exists():
            export(key, spec, sm, CORE)
        data = json.loads(path.read_bytes())
        assert data["asset"] == spec["asset"] and data["origin_cm"] == spec["origin_cm"]
        assert digest(path.with_suffix(".bin").read_bytes()) == data["sha256"]
        assert digest(package(spec["asset"]).read_bytes()) == data["package_sha256"]
    inventory(specs, owners, CORE)


def read_extension():
    assert not (EXT / "applied").exists(), "Preserve the extension baseline"
    original = json.loads((OUT / "all_inputs.json").read_bytes())
    additional = json.loads((EXT / "additional.json").read_bytes())
    specs = json.loads((EXT / "all_inputs.json").read_bytes())
    assert not original.keys() & additional.keys() and specs == original | additional
    owners = scene(specs)
    pins = json.loads((OUT / "inventory.json").read_bytes())
    applied = set(json.loads((OUT / "full/results.json").read_bytes())["assets"])
    assert applied == {p.stem for p in (OUT / "applied").glob("*.json")}
    for k, spec in specs.items():
        a, c = owners[k]
        sm = c.static_mesh
        root = OUT if k in original else EXT
        path = root / "input" / (k + ".json")
        if k in additional:
            assert sm.get_path_name().split(".")[0] == spec["asset"]
            if not path.exists():
                export(k, spec, sm, EXT)
        data = json.loads(path.read_bytes())
        assert data["asset"] == spec["asset"] and data["origin_cm"] == spec["origin_cm"]
        assert digest(path.with_suffix(".bin").read_bytes()) == data["sha256"]
        if k in original:
            validate_owner(k, spec, pins[k], a, c)
            assert data["package_sha256"] == pins[k]["package_sha256"]
        if k in applied:
            saved = json.loads((OUT / "applied" / (k + ".json")).read_bytes())
            assert sm.get_path_name().split(".")[0] == saved["mesh"] == paths(k, spec)[1]
            assert digest(package(saved["mesh"]).read_bytes()) == saved["mesh_sha256"]
            assert digest(package(a.get_package().get_name()).read_bytes()) == saved["actor_sha256"]
            assert str(E.get_metadata_tag(sm, "R16_Curb")) == saved["stamp"]
        else:
            assert digest(package(spec["asset"]).read_bytes()) == data["package_sha256"]
            assert not E.get_metadata_tag(sm, "R16_Curb")
    inventory(specs, owners, EXT)
    u.log(f"R16 curb extension {len(applied)} installed, {len(original)-len(applied)} frozen, {len(additional)} new")


def accepted():
    assert PLAN in ("output", "expanded", "full", "extended", "core")
    root = plan_root()
    folder = root / "output" if root != OUT else OUT / PLAN
    report = json.loads((folder / "results.json").read_bytes())
    approved = {k for site in report["completed"].values() for k in site["assets"]}
    assert sorted(approved) == sorted(report["assets"])
    if root != OUT:
        baseline = (OUT / "full/results.json").read_bytes()
        assert digest(baseline) == report["full_sha256"]
        full = json.loads(baseline)
        assert set(full["assets"]) == {p.stem for p in (OUT / "applied").glob("*.json")} <= approved
        for site, data in full["completed"].items():
            assert data == report["completed"][site], site
    if root == CORE:
        assert not (EXT / "applied").exists(), "Only one extension may be installed"
        previous = (EXT / "output/results.json").read_bytes()
        assert digest(previous) == report["extended_sha256"]
        prior = json.loads(previous)
        for site, data in prior["completed"].items():
            assert data == report["completed"][site], site
        for k in prior["assets"]:
            assert k in approved
            old = EXT / "output" / k
            new = CORE / "output" / k
            assert new.with_suffix(".bin").read_bytes().startswith(old.with_suffix(".bin").read_bytes()), k
            index = Struct("<i")
            assert set(index.iter_unpack(old.with_suffix(".drop").read_bytes())) <= set(
                index.iter_unpack(new.with_suffix(".drop").read_bytes())), k
    return approved


def core_distance(face, origin):
    # Conservative lower bound from each face's bounding box in Blocks01
    # coordinates to the hand-built square. Reject both old and new intrusions.
    points = []
    for offset in (1, 4, 7):
        east = (face[offset] + origin[0]) / 100
        north = -(face[offset+1] + origin[1]) / 100
        points.append(((2*east + north)/math.sqrt(5), (-east + 2*north)/math.sqrt(5)))
    x, y = zip(*points)
    return math.hypot(max(0., -107-max(x), min(x)-7), max(0., -128-max(y), min(y)-7))


def changes(key, spec, plan=None):
    """The offline fitter owns all decisions about which faces to replace."""
    plan = plan or PLAN
    src = OUT / "input" / key
    root = plan_root(plan)
    if root != OUT and not src.with_suffix(".json").exists():
        src = EXT / "input" / key
    if root == CORE and not src.with_suffix(".json").exists():
        src = CORE / "input" / key
    dst = (root / "output" if root != OUT else OUT / plan) / key
    before, after = (json.loads(p.with_suffix(".json").read_bytes()) for p in (src, dst))
    for p in ("asset", "origin_cm", "labels", "uv_count", "package_sha256"):
        assert before[p] == after[p] and spec.get(p, before[p]) == before[p], (key, p)
    base, added = (p.with_suffix(".bin").read_bytes() for p in (src, dst))
    indexes = dst.with_suffix(".drop").read_bytes()
    fmt = row(before["uv_count"])
    assert 1 <= before["uv_count"] <= 8
    assert len(base) == before["count"] * fmt.size and before["count"] == after["input_count"]
    assert len(added) == after["count"] * fmt.size and after["count"] > 0
    assert digest(base) == before["sha256"] == after["input_sha256"]
    assert digest(added) == after["sha256"] and digest(indexes) == after["drop_sha256"]
    drop = {i for i, in Struct("<i").iter_unpack(indexes)}
    assert len(drop) == after["drop_count"] == len(indexes) // 4 and drop
    assert min(drop) >= 0 and max(drop) < before["count"]
    if src.parent == CORE / "input":
        origin = before["origin_cm"]
        old_margin = min(core_distance(fmt.unpack_from(base, i*fmt.size), origin) for i in drop)
        new_margin = min(core_distance(face, origin) for face in fmt.iter_unpack(added))
        assert min(old_margin, new_margin) >= 80., (key, old_margin, new_margin)
    additions = defaultdict(list)
    for slot, *values in fmt.iter_unpack(added):
        assert 0 <= slot < len(before["labels"]) and all(map(math.isfinite, values))
        assert len({tuple(values[i:i+3]) for i in (0, 3, 6)}) == 3
        additions[slot].append(values)
    kept = [base[i:i+fmt.size] for i in range(0, len(base), fmt.size) if i // fmt.size not in drop]
    kept.extend(added[i:i+fmt.size] for i in range(0, len(added), fmt.size))
    return before, drop, additions, kept


def revise(dm, drop, additions, channels):
    if len(drop):
        _, selection = dm.convert_index_array_to_mesh_selection(sorted(drop), u.GeometryScriptMeshSelectionType.TRIANGLES)
        _, removed = dm.delete_selected_triangles_from_mesh(selection, True)
        assert removed == len(drop)
        dm.compact_mesh()
    for slot, rows in additions.items():
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [u.Vector(*r[i:i+3]) for r in rows for i in (0, 3, 6)]
        buf.normals = [u.Vector(*r[i:i+3]) for r in rows for i in (9, 12, 15)]
        buf.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(rows)*3, 3)]
        for channel in range(channels):
            start = 18 + 6*channel
            uv = [u.Vector2D(*r[i:i+2]) for r in rows for i in range(start, start+6, 2)]
            setattr(buf, f"uv{channel}", uv)
        dm.append_buffers_to_mesh(buf, slot, False)
    assert dm.get_num_uv_sets() == channels


def write(sm, dm, build):
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = build["recompute_normals"]
    opts.enable_recompute_tangents = build["recompute_tangents"]
    opts.enable_remove_degenerates = build["remove_degenerates"]
    opts.emit_transaction = False
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, opts, u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS


def check_uv_welds(sm, wanted, fmt, channels, missing, extras):
    # UE 5.9 StaticMeshBuilder.cpp AreVerticesEqual and MeshBuild.h UVsEqual /
    # NormalsEqual weld duplicated corners. These meshes have RemoveDegenerates
    # off, so the positions still have to match exactly. Never accept an
    # invented UV, even within tolerance, or combine values from two donors.
    stride = 3 + 2*channels
    shape = Struct("<i" + "f" * (3*stride))

    def split(key):
        slot, *values = shape.unpack(key)
        xyz = tuple(tuple(values[i:i+3]) for i in range(0, len(values), stride))
        uv = tuple(tuple(values[i+3:i+stride]) for i in range(0, len(values), stride))
        return (slot, xyz), uv

    needed = defaultdict(list)
    for key, count in missing.items():
        if count:
            geom, uv = split(key)
            needed[geom].extend([uv] * count)
    affected = {(slot, p) for slot, xyz in needed for p in xyz}
    normals = defaultdict(list)
    for raw in wanted:
        slot, *values = fmt.unpack(raw)
        for k in range(3):
            p = tuple(values[3*k:3*k+3])
            if (slot, p) in affected:
                uv = tuple(v for i in range(18+2*k, len(values), 6) for v in values[i:i+2])
                normals[slot, p, uv].append(values[9+3*k:12+3*k])

    def matches(geom, src, dst):
        slot, xyz = geom
        for p, a, b in zip(xyz, src, dst):
            if a == b:
                continue
            if any(abs(x-y) > 1/1024 for x, y in zip(a, b)):
                return False
            if not any(all(abs(x-y) <= 0.00002 for x, y in zip(n, m))
                       for n in normals[slot, p, a] for m in normals[slot, p, b]):
                return False
        return True

    peak = 0.
    for key in extras:
        geom, uv = split(key)
        candidates = [src for src in needed[geom] if matches(geom, src, uv)]
        assert candidates, (sm.get_name(), "render mismatch", geom, uv, needed[geom])
        src = candidates[0]
        needed[geom].remove(src)
        peak = max(peak, max(abs(x-y) for a, b in zip(src, uv) for x, y in zip(a, b)))
    assert not any(needed.values())
    u.log(f"R16 curb {sm.get_name()} verified UV welds faces={len(extras)} max_delta={peak:.9g}")


def repeated_indices(sm, fmt, wanted, actual):
    # StaticMeshLODResourcesToDynamicMesh.cpp skips DuplicateTriangleID. A
    # render-only shortage is legitimate only where LOD0 explicitly submits
    # the identical three vertex indices again in the same winding. Those
    # indices address the same complete vertex attributes on every UV layer.
    def cycle(tri):
        return min(tri, tri[1:]+tri[:1], tri[2:]+tri[:2])

    def projection(raw):
        slot, *v = fmt.unpack(raw)
        return slot, cycle(tuple(tuple(v[3*k:3*k+3] + v[18+2*k:20+2*k]) for k in range(3)))

    expected_repeats = Counter()
    for face, count in Counter(wanted).items():
        if count > 1:
            expected_repeats[projection(face)] += count - 1
    assert expected_repeats, (sm.get_name(), len(wanted), len(actual)//fmt.size)
    assert sm.get_num_sections(0) == len(labels(sm))
    submitted, repeats = Counter(), Counter()
    for slot in range(sm.get_num_sections(0)):
        points, indices, _, uv, _ = u.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, slot)
        corners = [p.to_tuple() + t.to_tuple() for p, t in zip(points, uv)]
        seen = set()
        for i in range(0, len(indices), 3):
            ids = cycle(tuple(indices[i+j] for j in range(3)))
            key = slot, cycle(tuple(corners[j] for j in ids))
            submitted[key] += 1
            if ids in seen:
                repeats[key] += 1
            seen.add(ids)
    assert sum(submitted.values()) == len(wanted)
    observed = defaultdict(set)
    for i in range(0, len(actual), fmt.size):
        face = actual[i:i+fmt.size]
        key = projection(face)
        assert submitted[key] > 0, (sm.get_name(), key)
        submitted[key] -= 1
        if key in repeats:
            observed[key].add(face)
    copies = []
    for key, missing in submitted.items():
        if missing:
            assert missing <= min(expected_repeats[key], repeats[key]), (sm.get_name(), key, missing)
            # Only recover a row if its complete rendered attributes are unique.
            representative, = observed[key]
            copies.extend([representative] * missing)
    assert len(actual)//fmt.size + len(copies) == len(wanted)
    u.log(f"R16 curb {sm.get_name()} verified repeated LOD0 index triples={len(copies)}")
    return b"".join(copies)


def check_faces(sm, wanted, channels, render=False):
    # MeshDescription can group triangles by material. The renderer can also
    # rotate the starting corner, pack normals and weld matching UVs. Preserve
    # winding and exact coordinates in both cases, all source UVs and normals.
    dm = read(sm, render)
    assert dm.get_num_uv_sets() == channels, (sm.get_name(), render, dm.get_num_uv_sets(), channels)
    actual = bytes(triangles(dm, channels))
    fmt = row(channels)
    if render and dm.get_triangle_count() < len(wanted):
        actual += repeated_indices(sm, fmt, wanted, actual)
    assert len(actual) == len(wanted)*fmt.size, (sm.get_name(), render, dm.get_triangle_count(), len(wanted))
    def faces():
        for i in range(0, len(actual), fmt.size):
            yield actual[i:i+fmt.size]
    if not render and sorted(wanted) == sorted(faces()):
        return

    def canonical(raw):
        slot, *vec = fmt.unpack(raw)
        corners = []
        for k in range(3):
            xyz = vec[3*k:3*k+3]
            normal = [] if render else vec[9+3*k:12+3*k]
            uv = [v for j in range(18+2*k, len(vec), 6) for v in vec[j:j+2]]
            corners.append(tuple(xyz + normal + uv))
        start = corners.index(min(corners))
        cycle = corners[start:] + corners[:start]
        return Struct("<i" + "f" * (3*len(cycle[0]))).pack(slot, *(x or 0. for v in cycle for x in v))

    counts = Counter(map(canonical, wanted))
    extras = []
    for raw in faces():
        f = canonical(raw)
        if counts[f] > 0:
            counts[f] -= 1
        else:
            assert render, (sm.get_name(), render, fmt.unpack(raw))
            extras.append(f)
    if extras:
        check_uv_welds(sm, wanted, fmt, channels, counts, extras)


def snapshot(path, expected):
    assert path.stat().st_nlink == 1 and digest(path.read_bytes()) == expected, path
    copy = plan_root() / "before" / path.relative_to(ROOT / "Content")
    assert copy == copy.resolve()
    copy.parent.mkdir(parents=True, exist_ok=True)
    if not copy.exists():
        with copy.open("xb") as f:
            f.write(path.read_bytes())
    assert digest(copy.read_bytes()) == expected


def validate_owner(key, spec, pin, a, c):
    assert identity(a, c) == pin["owner"], key
    src, dst = spec["asset"], paths(key, spec)[1]
    assert pin["mesh"] == (dst if plan_root() != OUT and key != "C1" else src)
    assert pin["settings"] == settings(c.static_mesh), key
    shared = key in SHARED
    assert pin["owner"]["profile"] == ("BlockAll" if shared else "NoCollision")
    actor = pin["owner"]["actor"]
    if shared:
        initial = json.loads(((CORE if key == "C1" else OUT) / "input" / (key + ".json")).read_bytes())
        assert digest(package(src).read_bytes()) == initial["package_sha256"], src
        assert "CTF_USE_COMPLEX_AS_SIMPLE" in pin["settings"]["trace"]
        if key == "C1":
            assert initial["package_sha256"] == C1_HASH and actor == C1_ACTOR
    else:
        assert pin["refs"] == [actor], (key, pin["refs"])
    if not shared or package(dst).exists():
        refs = [str(r) for r in E.find_package_referencers_for_asset(dst, False)]
        assert refs == [actor], (key, refs)
    assert not EDITOR.has_vertex_colors(c.static_mesh)


def section_info(sm):
    assert sm.get_num_lods() == 1
    return dict(collision=[EDITOR.is_section_collision_enabled(sm, 0, i) for i in range(sm.get_num_sections(0))],
                slots=[str(s.get_editor_property("material_slot_name")) for s in sm.get_editor_property("static_materials")],
                nanite=sm.get_editor_property("nanite_settings").export_text())


def extension_delta(key, spec, prior, drop, additions):
    """Return only the new replacements, proven against both *original* plans."""
    before, old_drop, old_add, previous = changes(key, spec, "full")
    assert digest(b"".join(previous)) == prior["stamp"] and len(previous) == prior["count"], key
    assert old_drop <= drop, (key, "removed existing cut")
    old = (OUT / "full" / (key + ".bin")).read_bytes()
    assert (plan_root() / "output" / (key + ".bin")).read_bytes().startswith(old), (key, "changed existing cut")
    extra = {s: rows[len(old_add[s]):] for s, rows in additions.items() if len(rows) > len(old_add[s])}
    stride = row(before["uv_count"]).size
    base = (OUT / "input" / (key + ".bin")).read_bytes()
    removed = Counter(base[i*stride:(i+1)*stride] for i in drop - old_drop)
    assert bool(removed) == bool(extra)
    assert all(old[i:i+stride] not in removed for i in range(0, len(old), stride)), key
    return removed, extra


def check_actor_digest(key, path, expected):
    actual = digest(path.read_bytes())
    if actual == expected:
        return
    # Two lantern moves supersede the actor pins only. The surface meshes,
    # their owner settings and all source/render checks remain frozen.
    assert PLAN == "core" and os.environ.get("FRED_CURB") == "verify", key
    assert key in ("X98Y97", "X98Y100"), key
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import canal
    assert canal.approved_owner(key, expected, actual), (key, expected, actual)


def extension_preflight(key, spec, pin, sm, data):
    """Check the entire installed set before the first write, also on a retry."""
    before, drop, additions, wanted = data
    initial = OUT / "applied" / (key + ".json")
    receipt = plan_root() / "applied" / (key + ".json")
    prior = json.loads(initial.read_bytes()) if initial.exists() else None
    saved = json.loads(receipt.read_bytes()) if receipt.exists() else prior
    dst = paths(key, spec)[1]
    if key == "C1":
        assert plan_root() == CORE and not prior and C1_ACTOR in pin["refs"]
        assert receipt.exists() == package(dst).exists()
    else:
        assert pin["refs"] == [pin["owner"]["actor"]] and pin["mesh"] == dst
    live = dst if saved else pin["mesh"]
    assert live == sm.get_path_name().split(".")[0], key
    actor_hash = saved["actor_sha256"] if saved and key == "C1" else pin["actor_sha256"]
    check_actor_digest(key, package(pin["owner"]["actor"]), actor_hash)
    if prior:
        assert prior["mesh"] == pin["mesh"] and prior["mesh_sha256"] == pin["package_sha256"]
        assert prior["actor_sha256"] == pin["actor_sha256"] and prior["sections"] == section_info(sm)
        removed, extra = extension_delta(key, spec, prior, drop, additions)
    else:
        assert key == "C1" or key not in SHARED
        assert before["package_sha256"] == pin["package_sha256"]
        removed, extra = None, None
    stamp = digest(b"".join(wanted))
    if receipt.exists():
        assert saved["stamp"] == stamp and saved["mesh"] == dst
    assert str(E.get_metadata_tag(sm, "R16_Curb") or "") == (saved["stamp"] if saved else ""), key
    expected = saved["mesh_sha256"] if saved else pin["package_sha256"]
    assert digest(package(live).read_bytes()) == expected, key
    return stamp, removed, extra


def live_indices(raw, stride, removed):
    # MeshDescription groups triangles by section. Original indices are no
    # longer reliable, so match the entire row including normals and all UVs.
    found = set()
    counts = Counter()
    for i in range(0, len(raw), stride):
        face = raw[i:i+stride]
        if face in removed:
            found.add(i // stride)
            counts[face] += 1
    assert counts == removed, "Missing or ambiguous original face"
    return found


def process(key, spec, pin, a, c, apply, extension=None):
    before, drop, additions, wanted = changes(key, spec)
    src, dst = spec["asset"], paths(key, spec)[1]
    channels = before["uv_count"]
    count = len(wanted)
    tag = "R16_Curb"
    stamp = digest(b"".join(wanted))
    actor = package(pin["owner"]["actor"])
    sm = c.static_mesh
    receipt = plan_root() / "applied" / (key + ".json")
    removed = None
    if extension:
        src = pin["mesh"]  # C1 alone still needs its Regional-only copy.
        checked, removed, extra = extension
        assert stamp == checked, "Plan changed after preflight"
    else:
        assert before["package_sha256"] == pin["package_sha256"]
    new = apply and not receipt.exists()
    write_asset = new and (removed is None or bool(removed))
    if write_asset:
        assert sm.get_path_name().split(".")[0] == src
        if removed is None:
            assert not E.get_metadata_tag(sm, tag)
        assert digest(actor.read_bytes()) == pin["actor_sha256"]
        if src != dst:
            assert not package(dst).exists() and not E.does_asset_exist(dst)
            snapshot(actor, pin["actor_sha256"])
        else:
            snapshot(package(src), pin["package_sha256"])
        sections = section_info(sm)
        dm = read(sm)
        raw = bytes(triangles(dm, channels))
        if removed is None:
            assert digest(raw) == before["sha256"]
        else:
            drop = live_indices(raw, row(channels).size, removed)
            additions = extra
        revise(dm, drop, additions, channels)
        assert dm.get_triangle_count() == count
        if src != dst:
            sm = E.duplicate_asset(src, dst)
            assert isinstance(sm, u.StaticMesh) and sm.get_path_name().split(".")[0] == dst
            E.remove_metadata_tag(sm, "WP_Fingerprint")
        write(sm, dm, pin["settings"]["build"])
        E.set_metadata_tag(sm, tag, stamp)
    else:
        previous = OUT / "applied" / (key + ".json") if new else receipt
        saved = json.loads(previous.read_bytes())
        assert saved["mesh"] == dst and saved["stamp"] == stamp, key
        assert digest(package(dst).read_bytes()) == saved["mesh_sha256"]
        check_actor_digest(key, actor, saved["actor_sha256"])
        sections = saved["sections"]
    assert sm.get_path_name().split(".")[0] == dst and str(E.get_metadata_tag(sm, tag)) == stamp
    assert sm.get_num_triangles(0) == count, (key, sm.get_num_triangles(0), count)
    assert settings(sm) == pin["settings"] and section_info(sm) == sections and not EDITOR.has_vertex_colors(sm)
    check_faces(sm, wanted, channels)
    if not apply:
        check_faces(sm, wanted, channels, True)
    if write_asset:
        if src != dst:
            a.modify()
            c.modify()
            assert c.set_static_mesh(sm) and identity(a, c) == pin["owner"]
        assert E.save_loaded_asset(sm, False)
        if src != dst:
            assert u.EditorLoadingAndSavingUtils.save_packages([a.get_package()], False)
        else:
            assert digest(actor.read_bytes()) == pin["actor_sha256"]
    if new:
        result = dict(mesh=dst, stamp=stamp, count=count, sections=sections,
                      mesh_sha256=digest(package(dst).read_bytes()), actor_sha256=digest(actor.read_bytes()))
        receipt.parent.mkdir(parents=True, exist_ok=True)
        with receipt.open("x", encoding="utf8") as stream:
            json.dump(result, stream, indent=2)
    u.log(f"R16 curb {'applied' if write_asset else 'checked'} {key} {count} faces {stamp}")


def run():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    mode = os.environ.get("FRED_CURB", "read")
    keys = os.environ.get("FRED_CURB_KEYS", "").split(",")
    if mode == "read_c1":
        assert PLAN == "core" and keys == [""]
        return read_core()
    root = plan_root()
    if root != OUT:
        assert mode == "verify" or keys == [""], "Preflight the entire extension"
        if mode == "read_more" and root == EXT:
            return read_extension()
        assert mode in ("apply", "verify")
    specs = json.loads((root / ("inputs.json" if mode == "read" else "all_inputs.json")).read_bytes())
    if keys != [""]:
        specs = {k: specs[k] for k in keys}
    if mode == "inspect":
        assert not (OUT / "applied").exists(), "Preserve the original inventory"
        return inventory(specs, scene(specs))
    if mode in ("apply", "verify"):
        pins = json.loads((root / "inventory.json").read_bytes())
        if root == CORE:
            pins.update(json.loads((EXT / "inventory.json").read_bytes()))
        approved = accepted()
        if keys == [""]:
            specs = {k: specs[k] for k in sorted(approved)}
        assert specs and specs.keys() <= approved
        owners = scene(specs)
        extensions = {}
        checked = set()
        for k, spec in specs.items():
            if root == CORE and mode == "verify" and k == "X97Y105" and (OUT.parent / "triage/willis.json").is_file():
                import sys
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                import willis
                willis.correct(spec, pins[k], owners[k])
                checked.add(k)
                continue
            validate_owner(k, spec, pins[k], *owners[k])
            data = changes(k, spec)
            if root != OUT:
                extensions[k] = extension_preflight(k, spec, pins[k], owners[k][1].static_mesh, data)
            del data
        if extensions:
            updated = sum(bool(v[1]) for v in extensions.values())
            new = sum(v[1] is None for v in extensions.values())
            u.log(f"R16 curb extension preflight {updated} updated {new} new {len(specs)-updated-new} unchanged")
        for k, spec in specs.items():
            if k in checked:
                continue
            process(k, spec, pins[k], *owners[k], mode == "apply", extensions.get(k))
        u.log(f"R16 curb {mode} passed {len(specs)} meshes")
        return
    for key in specs:
        assert re.fullmatch(r"[A-Za-z0-9_]+", key)
        spec = specs[key]
        sm = u.load_asset(spec["asset"])
        assert isinstance(sm, u.StaticMesh) and sm.get_path_name().split(".")[0] == spec["asset"]
        assert mode in ("read", "read_more")
        path = OUT / "input" / (key + ".json")
        if mode == "read_more" and path.exists():
            receipt = json.loads(path.read_bytes())
            assert receipt["asset"] == spec["asset"] and receipt["origin_cm"] == spec["origin_cm"]
            assert digest(package(spec["asset"]).read_bytes()) == receipt["package_sha256"]
            assert digest(path.with_suffix(".bin").read_bytes()) == receipt["sha256"]
            assert not EDITOR.has_vertex_colors(sm)
            continue
        export(key, spec, sm)


if __name__ == "__main__":
    run()
