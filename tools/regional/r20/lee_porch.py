"""703 Lee. Run with ordinary Python to check the BN recipe and prepare the 12
changed faces. Then run as a UE Python commandlet, FRED_LEE703=check (default)
or apply (only on the original package). No level load or external actors.
"""

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PLAN = ROOT / "Saved/R20/lee703.json"
ASSET = "/Game/World/Regional/CityBlocks/SM_Near_0168_6867552a183d92ba_Building01_2a58f444b17c"
ORIGINAL = "924996ae2cd3a1cf978012ead2fcc384f9aef9c8cf38cfc696d0715806a67bbe"
PATCH = "7ef3f61a89833fb0f7c9b2ec4936dee8df3b928fa1121189a9333d6565b29f23"
TAG = "R20_Lee703"
# The source writer rounds NAVD 88 positions in cm to float before subtracting
# the pivot. Its z includes the 1000 cm regional datum offset.
PIVOT = (-43900, 76200, 1900)


def local(point):
    rounded = struct.unpack("<3f", struct.pack("<3f", *point))
    return tuple(a - b for a, b in zip(rounded, PIVOT))


def prepare():
    sys.path.insert(0, str(ROOT))
    from tools.regional.blocks.expansion import bnfronts as bn
    import shapely as sh

    group = bn.group
    roof = group.site(2311676)
    wall = bn.walls(group.site(2311685))[0]
    edge = sh.LineString([wall.origin[:2], wall.pt(wall.w, 0, 0)[:2]])
    before, _ = group.piece(roof, None, bn.PORCHES[2311676])
    after, _ = group.build("VGIN:2311676")
    assert 3.66 < edge.difference(roof.buffer(0.0001)).length < 3.67
    changes = {}
    for material, faces in after.items():
        zinc = material.endswith("_Zinc")
        if zinc:
            panels = [sh.Polygon([(x / 100, -y / 100) for x, y, _ in tri]) for tri, _, _ in faces]
            top = sh.union_all(panels)
            assert top.buffer(0.0001).covers(edge) and top.buffer(0.0001).covers(roof)
            assert 0.559 < top.area - roof.area < 0.561
        for i, (old, new) in enumerate(zip(before[material], faces, strict=True)):
            if old != new:
                assert old[2] == new[2]
                face = (96538 if zinc else 57574) + i
                changes[face] = [material, [local(v) for v in old[0]], [local(v) for v in new[0]], new[1]]
    assert len(changes) == 12
    data = json.dumps(changes, sort_keys=True).encode()
    assert sha256(data).hexdigest() == PATCH
    PLAN.parent.mkdir(exist_ok=True, parents=True)
    PLAN.write_bytes(data)
    print("703 Lee covers the complete 7.33 m front. Changed 12 of 164 porch faces.")


def signature(mesh, dm):
    """Compare all source positions, normals, three UV sets and slot IDs."""
    ed = u.get_default_object(u.StaticMeshEditorSubsystem)
    body = mesh.get_editor_property("body_setup")
    assert mesh.get_num_lods() == 3 and dm.get_triangle_count() == 110000
    sizes = list(ed.get_lod_screen_sizes(mesh))
    assert not mesh.is_lod_screen_size_auto_computed()
    assert [mesh.get_num_triangles(i) for i in range(3)] == [110000, 39600, 15399]
    radius = mesh.get_bounds().sphere_radius
    assert abs(radius - 24834.22) < 5 and 1.33333 * radius / sizes[1] - radius >= 7500
    # UE recomputes UV densities for the two materials on the extended roof.
    settings = [sizes,
                str(body.get_editor_property("collision_trace_flag")),
                body.get_editor_property("double_sided_geometry"),
                ed.get_simple_collision_count(mesh), ed.get_convex_collision_count(mesh),
                [m.export_text().split(",UVChannelData=")[0] for m in mesh.get_editor_property("static_materials")]]
    for i in range(3):
        settings.append([ed.get_lod_build_settings(mesh, i).export_text(),
                         ed.get_lod_reduction_settings(mesh, i).export_text(),
                         [ed.is_section_collision_enabled(mesh, i, s) for s in range(mesh.get_num_sections(i))]])
    h = sha256(json.dumps(settings).encode())
    print("Lee settings", h.hexdigest(), [mesh.get_num_triangles(i) for i in range(3)])
    pack = struct.Struct("<I36f").pack
    for i in range(dm.get_triangle_count()):
        slot, valid = dm.get_triangle_material_id(i)
        ok, *values = dm.get_triangle_positions(i)
        _, *normals, present = dm.get_triangle_normals(i)
        assert ok and valid and present
        values.extend(normals)
        for channel in range(3):
            *uv, mapped = dm.get_triangle_u_vs(channel, i)
            assert mapped
            values.extend(uv)
        h.update(pack(slot, *(v for vector in values for v in vector.to_tuple())))
    print("Lee source", h.hexdigest())
    return h.hexdigest()


def corners(mesh, dm, apply):
    data = PLAN.read_bytes()
    assert sha256(data).hexdigest() == PATCH
    rows = json.loads(data)
    assert len(rows) == 12
    for index, (material, old, new, uv) in rows.items():
        i = int(index)
        slot, valid = dm.get_triangle_material_id(i)
        assert valid and mesh.get_material(slot) == u.load_asset(material)
        ok, *points = dm.get_triangle_positions(i)
        assert ok and all(math.dist(p.to_tuple(), v) < 0.001 for p, v in zip(points, old if apply else new))
        if apply:
            indices, valid = dm.get_triangle_indices(i)
            assert valid and indices.to_tuple() == tuple(range(3*i, 3*i+3))
            for idx, a, b in zip(indices.to_tuple(), old, new):
                if a != b:
                    _, ok = dm.set_vertex_position(idx, u.Vector(*b), True)
                    assert ok
            _, ok = dm.set_mesh_triangle_u_vs(0, i, u.GeometryScriptUVTriangle(*(u.Vector2D(*p) for p in uv)), True)
            assert ok
            normal, valid = dm.get_triangle_face_normal(i)
            _, ok = dm.set_mesh_triangle_normals(i, u.GeometryScriptTriangle(normal, normal, normal), True)
            assert valid and ok
        *actual, mapped = dm.get_triangle_u_vs(0, i)
        assert mapped and all(math.dist(p.to_tuple(), v) < 0.0001 for p, v in zip(actual, uv))


def run():
    sys.path.insert(0, str(HERE.parent / "r15"))
    from sections import _read

    mode = os.getenv("FRED_LEE703", "check")
    if mode not in ("apply", "check") or not __debug__:
        raise ValueError("Use apply or check with Python assertions enabled")
    mesh = u.load_asset(ASSET)
    assets = u.EditorAssetLibrary
    dm = _read(mesh)
    if mode == "apply":
        path = ROOT / "Content" / (ASSET[6:] + ".uasset")
        assert path.stat().st_nlink == 1 and sha256(path.read_bytes()).hexdigest() == ORIGINAL
        assert not assets.get_metadata_tag(mesh, TAG)
        corners(mesh, dm, True)
        expected = signature(mesh, dm)
        opts = u.GeometryScriptCopyMeshToAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        opts.emit_transaction = False
        editor = u.get_default_object(u.StaticMeshEditorSubsystem)
        sizes = list(editor.get_lod_screen_sizes(mesh))
        build = editor.get_lod_build_settings(mesh, 0)
        opts.enable_remove_degenerates = build.get_editor_property("remove_degenerates")
        _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, mesh, opts, u.GeometryScriptMeshWriteLOD())
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        editor.set_lod_build_settings(mesh, 0, build)
        # UE 5.9 can clear all three screen sizes even with the same LOD counts.
        # Wait for the reduced mesh before restoring the original D3 thresholds.
        assert mesh.get_num_triangles(2) > 0
        assert editor.set_lod_screen_sizes(mesh, sizes)
        dm = _read(mesh)
        assets.set_metadata_tag(mesh, TAG, expected)
    corners(mesh, dm, False)
    assert signature(mesh, dm) == assets.get_metadata_tag(mesh, TAG)
    if mode == "apply":
        assert assets.save_loaded_asset(mesh, False)
    u.log(f"703 Lee {mode} passed")


if "unreal" in sys.modules:
    import unreal as u
    run()
elif __name__ == "__main__":
    prepare()
