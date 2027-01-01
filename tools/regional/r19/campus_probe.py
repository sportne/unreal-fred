"""Trace the campus foreground in R19 and optionally test a private correction.

With the revised study intact, run python -B campus_probe.py once per mode
in this order: extract, report, before, proof, after, report. Only proof edits
assets in the disposable study. The report uses LOD0 of the candidate ground,
CityBlocks surfaces and StreetFinish paving, excluding vegetation instances.
"""
import json
import os
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial

TRACE = trial.OUT / "Trace"
VIEWS = ("UMWJefferson", "UMWSimpson", "UMWDouble")
CAPTURE = trial.ROOT / "Saved/R15/gtx/gc19v/set2/views.json"


def proof(u):
    """Use the study's existing shoulder parent, retaining the actual campus lawn tint."""
    import ue_transitions as t
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    original = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Privet"
    variant = "/Game/R19Pilot/MI_R19_UmwPrivet"
    for pkg in (*t.TILES, variant):
        filename = trial.SANDBOX / "Content" / (pkg[6:] + ".uasset")
        assert filename.resolve() == filename and (not filename.exists() or filename.stat().st_nlink == 1)
    stock = u.load_asset(original)
    parent = u.load_asset(t.SOD_PARENT)
    assert stock.get_editor_property("parent") == u.load_asset(t.FINISH)
    assert parent and e.get_metadata_tag(parent, t.TAG) == t.sha256(t.SOD_CODE.encode()).hexdigest()
    targets = []
    for path, slot in zip(t.TILES, (2, 3, 1), strict=True):
        mesh = u.load_asset(path)
        assert mesh.get_material(slot) == stock
        lod = u.GeometryScriptMeshReadLOD()
        lod.lod_type = u.GeometryScriptLODType.RENDER_DATA
        dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod)
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        count = 0
        min_up = 1.
        for face in range(dm.get_triangle_count()):
            index, ok = dm.get_triangle_material_id(face)
            assert ok
            if index == slot:
                ok, a, b, c = dm.get_triangle_positions(face)
                assert ok
                p, q = c - a, b - a
                nx, ny, nz = p.y*q.z - p.z*q.y, p.z*q.x - p.x*q.z, p.x*q.y - p.y*q.x
                up = nz / (nx*nx + ny*ny + nz*nz)**.5
                min_up = min(up, min_up)
                count += 1
        u.log(f"R19 {path} slot {slot} {count} triangles, minimum up {min_up}")
        assert count and min_up > .7
        targets.append((mesh, slot))
    assert not e.does_asset_exist(variant)
    mi = e.duplicate_asset(original, variant)
    m.set_material_instance_parent(mi, parent)
    m.update_material_instance(mi)
    for key in ("Field", "Relief"):
        texture = m.get_material_instance_texture_parameter_value(stock, key)
        assert texture and m.get_material_instance_texture_parameter_value(mi, key) == texture
    assert mi.get_editor_property("parent") == parent and e.save_loaded_asset(mi, False)
    for mesh, slot in targets:
        mesh.set_material(slot, mi)
        assert mesh.get_material(slot) == mi and e.save_loaded_asset(mesh, False)
    u.log("R19 proof complete")


def extract():
    import unreal as u

    flags = u.SystemLibrary.get_command_line().lower().split()
    assert __debug__ and "-run=pythonscript" in flags
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == trial.SANDBOX
    if os.environ["FRED_R19"] == "Trace/proof":
        return proof(u)
    w = u.WorldPartitionBlueprintLibrary
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(trial.CITY)
    poses = json.loads((TRACE / "poses.json").read_bytes())["poses"]
    cameras = [tuple(map(float, poses[k].split()[:3])) for k in VIEWS]

    def near(desc):
        b = desc.bounds
        return not str(desc.label).startswith("HLOD_Proxy/") and any(
            b.min.x <= x + 700 and b.max.x >= x - 700 and b.min.y <= y + 700 and b.max.y >= y - 700
            and b.min.z <= z + 10 and b.max.z >= z - 400 for x, y, z in cameras)

    def path(obj):
        return obj.get_path_name().split(".")[0] if obj else None

    descs = [d for d in w.get_actor_descs() if near(d)]
    w.load_actors([d.guid for d in descs])
    wanted = {str(d.actor_package) for d in descs}
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    rows = []
    components = []
    for a in actors:
        if a.get_package().get_name() not in wanted:
            continue
        for c in a.get_components_by_class(u.StaticMeshComponent):
            sm = c.static_mesh
            if not sm:
                continue
            row = dict(actor=a.get_actor_label(), asset=path(sm), component=c.get_name(),
                       instanced=isinstance(c, u.InstancedStaticMeshComponent),
                       visible=c.is_visible() and not c.get_editor_property("hidden_in_game"),
                       triangles=sm.get_num_triangles(0),
                       materials=[path(m) for m in c.get_materials()],
                       stock=[path(s.material_interface) for s in sm.get_editor_property("static_materials")])
            rows.append(row)
            components.append(c)
    dest = TRACE / "scene.json"
    dest.write_text(json.dumps(rows, indent=2))
    for i, (row, c) in enumerate(zip(rows, components)):
        if row["instanced"] or not row["visible"]:
            continue
        if not row["actor"].startswith(("R8gTerrain_", "StreetFinish_", "CityBlocks_")):
            continue
        sm = c.static_mesh
        lod = u.GeometryScriptMeshReadLOD()
        lod.lod_type = u.GeometryScriptLODType.RENDER_DATA
        dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod)
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        trans = c.get_world_transform()
        raw = bytearray()
        pack = struct.Struct("<II9d").pack
        for face in range(dm.get_triangle_count()):
            good, *vs = dm.get_triangle_positions(face)
            assert good
            points = [u.MathLibrary.transform_location(trans, v).to_tuple() for v in vs]
            xs, ys, zs = zip(*points)
            if not any(min(xs) <= x + 700 and max(xs) >= x - 700 and min(ys) <= y + 700 and max(ys) >= y - 700
                       and min(zs) <= z + 10 and max(zs) >= z - 400 for x, y, z in cameras):
                continue
            slot, good = dm.get_triangle_material_id(face)
            assert good and 0 <= slot < len(row["materials"])
            raw.extend(pack(face, slot, *(v for pt in points for v in pt)))
        row["file"] = f"{i}.bin"
        (TRACE / row["file"]).write_bytes(raw)
        u.log(f"R19 {i} {row['actor']} {len(raw)//80} faces")
    dest.write_text(json.dumps(rows, indent=2))
    u.log("R19 trace complete")


def launch(mode):
    TRACE.mkdir(exist_ok=True)
    assert TRACE.resolve() == TRACE
    if CAPTURE.exists():
        data = json.loads(CAPTURE.read_bytes())
    else:
        from compare import SURFACES
        data = dict(size=[1920, 1080], fov=78, poses={k: SURFACES[k] for k in VIEWS})
    (TRACE / "poses.json").write_text(json.dumps(data, indent=2))
    if mode in ("before", "after"):
        import views
        views.OUT = TRACE
        views.launch = lambda tag, flags: trial.launch("Trace/" + tag, flags)
        cameras = data["poses"]
        views.shoot(mode, {k: cameras[k] for k in VIEWS}, 1920)
        return
    assert mode in ("extract", "proof")
    flags = ["-nullrhi"] if mode == "extract" else ["-AllowCommandletRendering", "-RenderOffscreen", "-d3d11"]
    log = trial.launch("Trace/" + mode, ["-run=PythonScript", "-script=" + str(Path(__file__).resolve()), *flags])
    assert ("R19 trace complete" if mode == "extract" else "R19 proof complete") in log


def scan(np, pose, fov, size, y, xyz):
    """Nearest two-sided intersection along each pixel-center ray for one image row."""
    x0, y0, z0, pitch, yaw, roll = map(float, pose.split())
    # BugItGo gives the pawn origin. The camera is 64 cm above it.
    eye = np.array([x0, y0, z0 + 64])
    assert not roll
    cp, cy = np.cos(np.radians([pitch, yaw]))
    sp, sy = np.sin(np.radians([pitch, yaw]))
    front = np.array([cp * cy, cp * sy, sp])
    right = np.array([-sy, cy, 0])
    up = np.cross(front, right)
    width, height = size
    # FOV is horizontal at 4:3. The camera preserves its vertical field of
    # view at 16:9 (see regional/trees/experiment/README.md).
    focal = height * (4 / 3) / (2 * np.tan(np.radians(fov * .5)))
    rays = front + ((np.arange(width) + .5 - width / 2)[:, None] * right +
                    (height / 2 - y - .5) * up) / focal
    a, b, c = xyz.transpose(1, 0, 2)
    ab, ac, offset = b - a, c - a, eye - a
    n = np.cross(ab, ac)
    with np.errstate(divide="ignore", invalid="ignore"):
        det = rays @ (-n.T)
        u = (rays @ np.cross(ac, offset).T) / det
        v = (rays @ np.cross(offset, ab).T) / det
        t = (n * offset).sum(axis=1) / det
    valid = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 700)
    t[~valid] = np.inf
    ids = t.argmin(axis=1)
    d = t.min(axis=1)
    assert np.isfinite(d).all()
    return ids, eye + rays * d[:, None]


def sample(np, image, uv):
    """Bilinear mip 0 at texel centers. Selected points lie inside the clamped mask."""
    p = uv * image.shape[0] - .5
    base = np.floor(p).astype(int)
    fx, fy = (p - base).T[:, :, None]
    x, y = base.T % image.shape[0]
    i, j = (base + 1).T % image.shape[0]
    return ((1 - fy) * ((1 - fx) * image[y, x] + fx * image[y, i]) +
            fy * ((1 - fx) * image[j, x] + fx * image[j, i])) / 255


def signal(np, p, mask, field):
    """Approximate SOD_CODE using the uncompressed source PNGs."""
    import transitions as t

    def smooth(a, b, x):
        f = np.clip((x - a) / (b - a), 0, 1)
        return f * f * (3 - 2 * f)

    verge = sample(np, mask, (p - t.ORIGIN) / t.SPAN)
    r, g, blue = verge.T
    offset = abs(r * 2 - 1) * t.RANGE
    q = p @ np.array([[.8, -.6], [.6, .8]])
    a = sample(np, field, p / 4.096) * 2 - 1
    b = sample(np, field, q / 7.31 + [.31, .73])[:, 2] * 2 - 1
    width = (.095 + .265 * np.clip(blue + .30 * b, 0, 1)) * g
    distance = offset + .086 * a[:, 2] + .028 * a[:, 0]
    amount = 1 - smooth(width - .09, width + .145, distance)
    south = np.minimum(p - [-1500, 250], [-1000, 500] - p).min(axis=1)
    north = np.minimum(p - [-1500, -250], [-1250, 0] - p).min(axis=1)
    fade = smooth(10, 20, np.maximum(south, north))
    return verge, offset, amount * fade * (.40 + .23 * g) * np.clip(2 * g, 0, 1)


def report():
    sys.path.insert(0, str(trial.ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image
    import transitions
    import detail

    data = json.loads((TRACE / "poses.json").read_bytes())
    rows = json.loads((TRACE / "scene.json").read_bytes())
    records, triangles = [], []
    for row in rows:
        if "file" in row:
            for face, slot, *xyz in struct.iter_unpack("<II9d", (TRACE / row["file"]).read_bytes()):
                records.append(dict(actor=row["actor"], face=face, slot=slot, material=row["materials"][slot]))
                triangles.append(xyz)
    xyz = np.asarray(triangles).reshape(-1, 3, 3)
    mask = np.asarray(Image.open(transitions.SOURCE))
    field = np.asarray(Image.open(detail.SOURCE))
    samples = []
    for name in VIEWS:
        captures = [TRACE / folder / (name + ".png") for folder in ("before", "after")]
        paired = all(file.is_file() for file in captures)
        # Check the projection against visible color boundaries on both sides.
        # This simple test is specific to these three clear-noon views.
        controls = [captures[0], trial.OUT / "gc19" / (name + ".png")]
        controls = [np.asarray(Image.open(f).convert("RGB")) for f in controls if f.is_file()]
        if paired:
            before, after = [np.asarray(Image.open(file).convert("RGB"), dtype=float) for file in captures]
            delta = np.abs(before - after).max(axis=2)
            near, away, paved = [], [], []
        for y in (780, 820, 880, 980, 1060):
            ids, points = scan(np, data["poses"][name], data["fov"], data["size"], y, xyz)
            verge, offset, blend = signal(np, points[:, :2] / 100, mask, field)
            grass = np.array([records[i]["material"].endswith("_Privet") for i in ids])
            edges = np.where(grass[:-1] != grass[1:])[0]
            assert len(edges) == 2
            print(name, y, edges, grass.sum(), (grass & (blend > .2)).sum())
            if paired:
                near.extend(delta[y, grass & (blend > .2)])
                away.extend(delta[y, grass & (offset > .5)])
                paved.extend(delta[y, ~grass & (offset > .5)])
            for edge in edges:
                step = -1 if grass[edge] else 1
                x = int(edge + step * 12)
                if 0 <= x < len(ids) and grass[x]:
                    for rgb in controls:
                        walk = x - step * 24
                        assert rgb[y, x, 1] > rgb[y, x, 0] and rgb[y, walk, 0] >= rgb[y, walk, 1]
                    hit = dict(view=name, x=x, y=y, xyz_cm=points[x].round(4).tolist(),
                               **records[ids[x]], mask=verge[x].round(4).tolist(),
                               offset_m=round(float(offset[x]), 4), mix=round(float(blend[x]), 4),
                               paving=records[ids[edge + (step < 0)]])
                    if paired:
                        hit.update(before=before[y, x].tolist(), after=after[y, x].tolist())
                    samples.append(hit)
        if paired:
            for key, values in (("mix > .2", near), ("grass > .5m", away), ("walk > .5m", paved)):
                print(name, key, len(values), "median and p95 max-channel delta", np.percentile(values, [50, 95]))
    assert len(samples) == 30
    (TRACE / "samples.json").write_text(json.dumps(samples, indent=2))


if "unreal" in sys.modules:
    extract()
elif __name__ == "__main__":
    if sys.argv[1] == "report":
        report()
    else:
        launch(sys.argv[1])
