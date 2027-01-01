"""R19F study only. Recut the two outer nosings at 719 and 713 Lee Avenue.

All lengths are cm. The house-local frames and stair extents come from the
R12C Arc transfer. The chamfer and contact gradient are visual estimates.
The existing palette reads linear RGB and roughness from UV1 and UV2.
"""
from collections import Counter
import math
from pathlib import Path
import struct


STUDY = Path(__file__).resolve().parents[3] / "Saved/R19/Study"
# Source triangles, UE right axis, left/right jamb-side stair limits, landing depth.
HOUSES = {
    "/Game/R12/SM_Arc_2311775_864bafed15f8eac2":
        (1514, (.47116438474469, .88204541977619), 475.75, 613.75, 87.0),
    "/Game/R12/SM_Arc_2311747_da174f1ce0b81a5f":
        (2524, (.47218348672741, .88150028636521), 51.95, 199.95, 165.3),
}
CHAMFER, FADE, CONTACT = .7, 4., .88


def targets():
    return list(HOUSES)


def nosing(left, right, front, top):
    """Clockwise UE faces. Only the outside upper edge loses material."""
    profile = ((front, top-4.6), (front, top-CHAMFER), (front-CHAMFER, top),
               (front-5.3, top), (front-5.3, top-4.6))
    a, b = [[(x, y, z) for y, z in profile] for x in (left, right)]
    for i in range(5):
        yield a[i-1], b[i-1], b[i]
        yield a[i-1], b[i], a[i]
    for i in range(1, 4):
        yield a[0], a[i], a[i+1]
        yield b[0], b[i+1], b[i]


def flat(tri):
    """Use clockwise face normals only for newly cut triangles."""
    a, b, c = tri
    x, y, z = (c[i]-a[i] for i in range(3))
    u, v, w = (b[i]-a[i] for i in range(3))
    n = y*w-z*v, z*u-x*w, x*v-y*u
    length = math.hypot(*n)
    normal = struct.unpack("<3f", struct.pack("<3f", *(k/length for k in n)))
    return tuple(p+normal for p in tri)


def recut(rows, house):
    count, (a, b), left, right, depth = house
    assert len(rows) == count
    # Round only the selection coordinates. The untouched corners pass through.
    def local(p):
        x, y, z = p[:3]
        return round(a*x+b*y, 2), round(-b*x+a*y, 2), z

    def corner(x, y, z, gain=1.):
        r, g, blue, rough = pigment
        data = (a*x-b*y, b*x+a*y, z, x/100, y/100, r*gain, g*gain, blue*gain, rough)
        return struct.unpack("<9f", struct.pack("<9f", *data))

    coords = {i: [local(p) for p in tri] for i, (slot, tri) in enumerate(rows) if slot == 0}
    removed, new = set(), []

    def select(xs, ys, test_z, n):
        indices = [i for i, tri in coords.items()
                   if all(x in xs and y in ys and test_z(z) for x, y, z in tri)]
        assert len(indices) == n and removed.isdisjoint(indices), (xs, ys, indices)
        removed.update(indices)
        color, = {v[5:9] for i in indices for v in rows[i][1]}
        return color, {v[2] for i in indices for v in coords[i]}

    for offset in (0, 29):
        xs = round(left-1.2, 2), round(right+1.2, 2)
        ys = round(depth+offset-2.5, 2), round(depth+offset+2.8, 2)
        pigment, heights = select(xs, ys, lambda z: -30 < z < 0, 12)
        bottom, top = sorted(heights)
        assert abs(top-bottom-4.6) < .001
        for tri in nosing(*xs, ys[1], top):
            new.append((0, tuple(corner(*p) for p in tri)))

    # Lower tread butts into the upper riser. Darken just that contact in
    # linear light, fading to original color without changing roughness.
    pigment, heights = select((left, right), (depth, depth+29),
                              lambda z: abs(z-top+.2) < .001, 2)
    z, = heights
    for rear, front, gain in ((0, FADE, CONTACT), (FADE, 29, 1.)):
        l, r = (corner(x, depth+front, z) for x in (left, right))
        back_l, back_r = (corner(x, depth+rear, z, gain) for x in (left, right))
        new.extend([(0, (l, r, back_r)), (0, (l, back_r, back_l))])
    return removed, [(slot, flat(tri)) for slot, tri in new]


def read(dm):
    assert dm.get_num_uv_sets() == 3
    for i in range(dm.get_triangle_count()):
        slot, mapped = dm.get_triangle_material_id(i)
        ok, *xyz = dm.get_triangle_positions(i)
        assert mapped and ok
        points = [p.to_tuple() for p in xyz]
        for channel in range(3):
            *uv, valid = dm.get_triangle_u_vs(channel, i)
            assert valid
            points = [p + t.to_tuple() for p, t in zip(points, uv)]
        _, *normals, valid = dm.get_triangle_normals(i)
        assert valid
        yield slot, tuple(p + n.to_tuple() for p, n in zip(points, normals))


def write(u, sm, dm, removed, new):
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    build = editor.get_lod_build_settings(sm, 0)
    assert build.get_editor_property("use_full_precision_u_vs")
    assert not build.get_editor_property("recompute_normals")
    buf = u.GeometryScriptSimpleMeshBuffers()
    points = [v for slot, tri in new for v in tri]
    buf.vertices = [u.Vector(*p[:3]) for p in points]
    buf.uv0 = [u.Vector2D(*p[3:5]) for p in points]
    buf.uv1 = [u.Vector2D(*p[5:7]) for p in points]
    buf.uv2 = [u.Vector2D(*p[7:9]) for p in points]
    buf.normals = [u.Vector(*p[9:]) for p in points]
    buf.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(points), 3)]
    dm.delete_triangles_from_mesh(u.GeometryScript_List.convert_array_to_index_list(sorted(removed)))
    dm.compact_mesh()
    dm.append_buffers_to_mesh(buf, 0, False)
    opt = u.GeometryScriptCopyMeshToAssetOptions()
    opt.enable_recompute_normals = False
    opt.enable_recompute_tangents = True
    opt.enable_remove_degenerates = build.get_editor_property("remove_degenerates")
    opt.emit_transaction = opt.replace_materials = False
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dm, sm, opt, u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    editor.set_lod_build_settings(sm, 0, build)


def canonical(rows):
    return Counter((slot, min(t, t[1:]+t[:1], t[2:]+t[:2])) for slot, t in rows)


def apply():
    import unreal as u
    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Edges require the isolated rendering commandlet")
    from ue_corridors import source
    for path, house in HOUSES.items():
        file = STUDY / "Content" / (path[6:] + ".uasset")
        assert file.resolve() == file and file.stat().st_nlink == 1
        sm = u.load_asset(path)
        assert sm.get_path_name().split(".")[0] == path
        assert sm.get_material(0).get_name() == "M_Palette_f89342a41022"
        mats = [s.material_interface for s in sm.get_editor_property("static_materials")]
        counts = [sm.get_num_triangles(i) for i in range(sm.get_num_lods())]
        dm = source(sm)
        rows = list(read(dm))
        removed, new = recut(rows, house)
        expected = [row for i, row in enumerate(rows) if i not in removed] + new
        write(u, sm, dm, removed, new)
        counts[0] += 10
        assert counts == [sm.get_num_triangles(i) for i in range(sm.get_num_lods())]
        assert mats == [s.material_interface for s in sm.get_editor_property("static_materials")]
        assert canonical(expected) == canonical(read(source(sm)))
        assert u.EditorAssetLibrary.save_loaded_asset(sm, False)
        u.log(f"R19 edges {path} checked {counts} triangles")
