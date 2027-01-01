"""R19E residential glass and R19D west bank. Apply to the R19 sandbox only."""

import json
import math
import struct
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

if __package__:
    from . import ue_glass, ue_shore
    from .ue_edges import STUDY, canonical, read
else:
    import ue_glass
    import ue_shore
    from ue_edges import STUDY, canonical, read

OUT = STUDY.parent / "last"
POOL_SHA = "c13e398a3c9f60aa868e8b184c626ddfa3d4b479b8f990765284564cde776151"
FIRST, JOIN, LAST = 2004.75, 2021.0, 2027.25
WATER = 1514.0  # C320 mesh-local cm
# Use the R16 fictitious street. Trim its blue gain at grazing angles where
# Fresnel already dominates. Increase the contrast of well-resolved folds,
# tapering out before a slat reaches the pixel scale. Leave dusk lights alone.
DAYLIGHT = """
float sunlight = smoothstep(.08, .56, Solar.z) * (1. - .45 * storm);
float street = clamp(image.r - .095, 0., .40);
float3 tint = lerp(skyHue, float3(.54,.53,.52), .24);
outside += tint * (sunlight * street * (.51 + .22 * edge * edge));
float closeCloth = (1. - smoothstep(.20, 2.1, lod)) * smoothstep(.18, .50, cosine);
float detail = max(-.14, fabric.x - .46);
inside += float3(.063,.055,.044) * (sunlight * closeCloth * detail);
"""


def shader():
    return ue_glass.shader().replace(ue_glass.GAIN, DAYLIGHT)


def check(u, package, digest):
    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (
        __debug__
        and project == STUDY
        and "-run=pythonscript" in flags
        and "-allowcommandletrendering" in flags
        and "-nullrhi" not in flags
    ):
        raise RuntimeError("Requires the isolated R19 rendering commandlet")
    path = project / "Content" / (package[6:] + ".uasset")
    assert path.resolve() == path and path.stat().st_nlink == 1
    assert sha256(path.read_bytes()).hexdigest() == digest, package
    asset = u.load_asset(package)
    assert asset.get_path_name().split(".")[0] == package
    return asset


def glass(u):
    (package,) = ue_glass.targets()
    mat = check(u, package, ue_glass.POST[package])
    m = u.MaterialEditingLibrary
    prop = u.MaterialProperty.MP_EMISSIVE_COLOR
    node = m.get_material_property_input_node(mat, prop)
    assert isinstance(node, u.MaterialExpressionCustom)
    assert node.get_editor_property("description") == "R16Lighting_palette"
    assert node.get_editor_property("code").replace("\r\n", "\n") == ue_glass.r16.glass("palette")
    node.set_editor_property("code", shader())
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert m.get_material_property_input_node(mat, prop) == node
    assert node.get_editor_property("code").replace("\r\n", "\n") == shader()
    assert u.EditorAssetLibrary.save_loaded_asset(mat, False)
    u.log("R19 residential glass " + package)


def prepare():
    """Station guide from the R18 canal recipe. No previous UE probes needed."""
    from shore import CM, ORIGIN, channel, np

    stations = np.arange(FIRST, LAST + 0.1, 0.25)
    p, r, _, h = channel(stations)
    assert (h == WATER / 100).all()
    guide = np.column_stack(((p - ORIGIN[:2]) * CM[:2], r * [1, -1])).tolist()
    assert OUT.resolve() == OUT
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stations.json").write_text(json.dumps(guide))
    return guide


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def unit(v):
    mag = math.hypot(*v)
    return tuple(x / mag for x in v)


def f32(v):
    return struct.unpack("<12f", struct.pack("<12f", *v))


def sections(rows, guide):
    """Recover the original three rails at 1.25 m and the installed 25 cm blend."""
    stop = round((JOIN - FIRST) * 4)
    ids = [*range(0, stop, 5), *range(stop, len(guide))]
    rails = {i: set() for i in ids}
    for slot, tri in rows:
        if slot not in (1, 3):
            continue
        for x, y, z, *_ in tri:
            if not (-32700 < x < -29000 and 35500 < y < 39000):
                continue
            for i in ids:
                a, b, c, d = guide[i]
                if abs((x - a) * d - (y - b) * c) < 2 and 200 < (x - a) * c + (y - b) * d < 900:
                    rails[i].add((x, y, z))
    assert all(len(v) == 3 for v in rails.values()), [len(v) for v in rails.values()]
    per_row = {}
    for i, points in rails.items():
        a, b, c, d = guide[i]
        per_row[i] = sorted(points, key=lambda v: (v[0] - a) * c + (v[1] - b) * d)
    chosen = {p for line in per_row.values() for p in line}
    remove = {i for i, (slot, t) in enumerate(rows) if slot in (1, 3) and all(v[:3] in chosen for v in t)}
    assert len(remove) == 4 * (len(ids) - 1) and sum(rows[i][0] == 1 for i in remove) == 52
    # Retain the incident normal and UV, separately for both sides of the crest.
    matching = {}
    for i, (slot, t) in enumerate(rows):
        if i in remove or slot not in (1, 3):
            continue
        edge = [p for p in t if p[:3] in chosen]
        if len(edge) == 2:
            side = 0 if slot == 1 else len(guide) - 1
            band = int(min(p[2] for p in t) > WATER)
            matching[side, band] = tuple(
                next(p for p in edge if p[:3] == v) for v in per_row[side][band : band + 2]
            )
    assert len(matching) == 4
    return remove, per_row, matching


def patch(rows, guide):
    remove, raw, ends = sections(rows, guide)
    n = len(guide) - 1
    stop = round((JOIN - FIRST) * 4)
    # Densify the coarse soil and ease the corners with a short binomial
    # filter. Hold the perimeter exactly. Do not move the water mesh.
    rails = []
    for i in range(n + 1):
        j = i - i % 5
        rails.append(raw[i] if i in raw else [mix(a, b, (i - j) / 5) for a, b in zip(raw[j], raw[j + 5])])
    for _ in range(6):
        rails = (
            [rails[0]]
            + [
                [mix(b, mix(a, c, 0.5), 0.5) for a, b, c in zip(rails[i - 1], rails[i], rails[i + 1])]
                if i < stop + 10
                else rails[i]
                for i in range(1, n)
            ]
            + [rails[n]]
        )
    normals = defaultdict(list)
    faces = []
    for i in range(n):
        for k in (0, 1):
            a, b, c, d = (i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)
            for tri in ((c, b, a), (d, c, a)):
                x, y, z = (rails[j][r] for j, r in tri)
                u, v, w = (j - l for j, l in zip(z, x))
                e, f, g = (j - l for j, l in zip(y, x))
                normal = unit((v * g - w * f, w * e - u * g, u * f - v * e))
                assert normal[2] > 0.5
                for p in tri:
                    normals[p].append(normal)
                faces.append((k, tri))

    def point(i, r, k):
        if i == n:
            return ends[i, k][r - k]
        start = ends[0, k][r - k]
        xyz = rails[i][r]
        toe, lip, _ = rails[i]
        water = mix(toe, lip, (WATER - toe[2]) / (lip[2] - toe[2]))
        dist = sum((x - y) * a for x, y, a in zip(xyz, water, guide[i][2:])) / 100
        width = 0.17 + 0.08 * math.sin(0.22 * i) + 0.06 * math.cos(0.45 * i)
        width += (ends[n, 0][0][6] - width) * max(0.0, 1 - (n - i) / 8)
        normal = unit(tuple(map(sum, zip(*normals[i, r]))))
        normal = unit(mix(start[9:], normal, min(i / 7, 1.0)))
        # Walk back and forth within the loam part of the stock tree-pit
        # image, reversing only on section boundaries. Each band starts at
        # both exact incident UVs. No per-triangle recentering in the blend.
        shift = min(i % 6, 6 - i % 6) / 3
        uv = start[3] - 0.30 * shift, start[4] - 0.18 * shift
        assert all(0.17 < x < 0.83 for x in uv), uv
        return f32(xyz + uv + (dist, width, min(i / 24, 1.0), 0.0) + normal)

    new = [(3, tuple(point(i, r, k) for i, r in tri)) for k, tri in faces]
    return remove, new


def bank(u):
    import os
    import sys

    os.environ.setdefault("FRED_CORRIDORS", "probe")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r18"))
    try:
        from ue_corridors import source
    finally:
        sys.path.pop(0)
    sm = check(u, ue_shore.POOL, POOL_SHA)
    assert sm.get_num_lods() == 1 and sm.get_num_triangles(0) == 29182
    mats = [s.material_interface for s in sm.get_editor_property("static_materials")]
    assert mats[3].get_path_name().split(".")[0] == ue_shore.INSTANCE
    dm = source(sm)
    rows = list(read(dm))
    remove, new = patch(rows, json.loads((OUT / "stations.json").read_bytes()))
    expected = [t for i, t in enumerate(rows) if i not in remove] + new
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    build = editor.get_lod_build_settings(sm, 0)
    assert not build.get_editor_property("recompute_normals")
    buf = u.GeometryScriptSimpleMeshBuffers()
    points = [p for _, tri in new for p in tri]
    buf.vertices = [u.Vector(*p[:3]) for p in points]
    buf.uv0 = [u.Vector2D(*p[3:5]) for p in points]
    buf.uv1 = [u.Vector2D(*p[5:7]) for p in points]
    buf.uv2 = [u.Vector2D(*p[7:9]) for p in points]
    buf.normals = [u.Vector(*p[9:]) for p in points]
    buf.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(points), 3)]
    dm.delete_triangles_from_mesh(u.GeometryScript_List.convert_array_to_index_list(sorted(remove)))
    dm.compact_mesh()
    dm.append_buffers_to_mesh(buf, 3, False)
    opt = u.GeometryScriptCopyMeshToAssetOptions()
    opt.enable_recompute_normals = False
    opt.enable_recompute_tangents = True
    opt.enable_remove_degenerates = build.get_editor_property("remove_degenerates")
    opt.emit_transaction = opt.replace_materials = False
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dm, sm, opt, u.GeometryScriptMeshWriteLOD()
    )
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    editor.set_lod_build_settings(sm, 0, build)
    assert mats == [s.material_interface for s in sm.get_editor_property("static_materials")]
    assert sm.get_num_triangles(0) == len(expected)
    assert canonical(expected) == canonical(read(source(sm)))
    assert u.EditorAssetLibrary.save_loaded_asset(sm, False)
    u.log(f"R19 west bank checked {len(expected)} faces, replacing {len(remove)} with {len(new)}")
