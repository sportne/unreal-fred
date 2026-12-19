"""Build independent, editable Phase 2 preview chunks from a saved plan. Blender only."""

import argparse
import itertools
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3] / "Saved/phase4b/procedural"
mats = {}


def color(h):
    return tuple((int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def mat(name, h, kind=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color(h), 1)
    t = m.node_tree
    p = t.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Roughness"].default_value = 0.22 if name == "Glass" else 0.78
    if kind:
        N = 1024
        rng = np.random.default_rng(123)
        y, x = np.indices((N, N)) / N

        def cells(a, b, stagger=False):
            r = y * b
            c = x * a + (np.floor(r) % 2 * 0.5 if stagger else 0)
            return (
                c % 1,
                r % 1,
                rng.normal(size=(b, a))[
                    np.floor(r).astype(int), np.floor(c).astype(int) % a
                ],
            )

        noise = sum(
            cells(k, k)[2] * s for k, s in [(32, 0.016), (128, 0.034), (1024, 0.055)]
        )
        if kind == "Brick":
            u, v, n = cells(8, 20, True)
            mortar = np.clip(np.minimum(u * 22, v * 8), 0, 1)
            rgb = (1 + 0.13 * n + noise)[:, :, None] * color(h) * mortar[:, :, None] + (
                1 - mortar
            )[:, :, None] * color("bfaa93")
        elif kind == "Boards":
            u, v, n = cells(1, 10)
            rgb = (1 + 0.028 * n + 0.3 * noise - 0.52 * np.exp(-v * 22))[
                :, :, None
            ] * color(h)
        elif kind == "Roll":
            u, v, n = cells(1, 1)
            rgb = (
                1
                + 0.7 * noise
                - 0.23 * np.exp(-u * 130)
                + 0.13 * np.exp(-(1 - u) * 190)
            )[:, :, None] * color(h)
        elif kind == "Rib":
            u, v, n = cells(4, 1)
            rgb = (
                1
                + 0.04 * n
                + 0.32 * noise
                - 0.6 * np.exp(-u * 14)
                + 0.95 * np.exp(-(1 - u) * 30)
            )[:, :, None] * color(h)
        else:
            u, v, n = cells(6, 12, True)
            rgb = (
                1 + 0.105 * n + noise - 0.44 * np.exp(-v * 28) - 0.23 * np.exp(-u * 60)
            )[:, :, None] * color(h)
        im = bpy.data.images.new(name, N, N)
        im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(
            np.dstack((np.clip(rgb, 0, 1), np.ones_like(x))).astype("f").ravel()
        )
        im.pack()
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.location = (-420, 340)
        tex.image = im
        t.links.new(tex.outputs[0], p.inputs["Base Color"])
    mats[name] = m


# Original two-panel map with a guard band. Y increases up the image.
def make_atlas(style):
    N = 1024
    y, x = (np.indices((N, N)) + 0.5) / N
    u = np.clip(((x * 2) % 1 - 0.04) / 0.92, 0, 1)
    v = np.clip((y - 0.02) / 0.96, 0, 1)
    door = x > 0.5
    rgb = np.zeros((N, N, 3))

    def paint(mask, h, k=1):
        rgb[mask] = (
            (np.asarray(color(h)) * np.asarray(k)[..., None])
            if np.isscalar(k)
            else (np.asarray(color(h)) * k[mask, None])
        )

    def relief(dist, mask, h):
        paint(mask, h)
        rgb[mask] *= (1 - 0.3 * np.exp(-dist[mask].clip(0) * 110))[:, None]

    # reflected sky
    paint(x >= 0, "31506a", 0.42 + 1.1 * v + 0.07 * np.sin(9 * u + 2 * v))
    sash = style == "sash"
    works = style == "workshop"
    trim = "fff1d8" if sash else "27353b" if works else "fdf6e6"
    sill = np.minimum(u, 1 - u)
    frame = (sill < (0.035 if works else 0.069)) | (v > 0.955) | (~door & (v < 0.043))

    def bars(c, r, w=0.009):
        return (abs(((u * c + 0.5) % 1) - 0.5) < w * c) | (
            abs(((v * r + 0.5) % 1) - 0.5) < w * r
        )

    if sash:
        paint(~door & (bars(3, 6, 0.007) | (abs(v - 0.5) < 0.019)), trim)
        paint(door & (v < 0.818), "19504b")
        for a in [0.14, 0.532]:
            for b, t in [(0.061, 0.339), (0.386, 0.763)]:
                dist = np.minimum(
                    np.minimum(u - a, a + 0.328 - u), np.minimum(v - b, t - v)
                )
                paint(door & (dist >= 0), "0d302e")
                paint(
                    door & (dist > 0.006),
                    "225e58",
                    np.where(v > (b + t) / 2, 1.24, 0.8),
                )
                relief(dist - 0.023, door & (dist > 0.023), "194943")
        paint(
            door
            & (
                (abs(v - 0.81) < 0.013)
                | ((v > 0.81) & (abs((u * 4 + 0.5) % 1 - 0.5) < 0.045))
            ),
            trim,
        )
    elif works:
        paint(
            ~door,
            "6d878c",
            0.45 + 0.68 * v + 0.16 * np.cos(np.floor(u * 6) + np.floor(v * 4) * 5),
        )
        paint(~door & (bars(6, 4, 0.008) | (abs(v - 0.5) < 0.016)), trim)
        paint(
            door & ((sill < 0.15) | (v < 0.41) | (v > 0.9) | bars(3, 5, 0.012)),
            "b55128",
        )
        paint(
            door & (v < 0.39) & (sill > 0.15),
            "973b21",
            1 - 0.34 * np.exp(-(u * 6 % 1) * 12),
        )
    else:
        paint(
            ~door & ((abs(v - 0.51) < 0.025) | ((v > 0.51) & (abs(u - 0.5) < 0.013))),
            trim,
        )
        paint(
            door
            & (
                (v < 0.48)
                | (sill < 0.16)
                | (v > 0.87)
                | ((v > 0.47) & (abs(u - 0.5) < 0.016))
                | (abs(v - 0.675) < 0.007)
            ),
            "a23527",
        )
        for a in [0.16, 0.53]:
            dist = np.minimum(
                np.minimum(u - a, a + 0.31 - u), np.minimum(v - 0.075, 0.415 - v)
            )
            relief(dist, door & (dist >= 0), "892819")
    paint(door & (u > 0.867) & (u < 0.918) & (v > 0.355) & (v < 0.43), "e5ac53")
    paint(door & (((u - 0.89) ** 2 + ((v - 0.4) * 2.23) ** 2) < 0.021**2), "ffdf86")
    paint(door & (v < 0.014), "bcaa94")
    relief(np.minimum(sill, 1 - v), frame, trim)
    im = bpy.data.images.new(style + " and leaf", N, N)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(
        np.dstack((np.clip(rgb, 0, 1), np.ones_like(x))).astype("f").ravel()
    )
    im.pack()
    mat("Atlas" + style, "eeeeee")
    tree = mats["Atlas" + style].node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.location = (-420, 340)
    tree.links.new(tex.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])


def materials():
    for name, h in {
        "Trim": "fff1d8",
        "Stone": "bcaa94",
        "Iron": "374449",
        "Ivory": "fcf1da",
        "Teal": "294c50",
    }.items():
        mat(name, h)
    mat("Clay", "a85740", "Brick")
    mat("Slate", "424959", "Slate")
    mat("Zinc", "688183", "Rib")
    mat("Steel", "414952", "Rib")
    mat("Membrane", "777776", "Roll")
    for style in ["sash", "cottage", "workshop"]:
        make_atlas(style)
    mat("Plum", "88463f", "Brick")
    mat("Blue", "8096ac", "Boards")


Z = V((0, 0, 1))


class Mesh:
    def __init__(self):
        self.layout = []
        self.rays = []
        self.names = []
        self.pts = []
        self.faces = []
        self.uv = []
        self.mi = []

    def face(self, m, ps, uv=None):
        self.faces.append(list(range(len(self.pts), len(self.pts) + len(ps))))
        self.pts.extend(ps)
        if m not in self.names:
            self.names.append(m)
        self.mi.append(self.names.index(m))
        self.uv.extend(uv or [(0, 0)] * len(ps))

    def build(self, case, offset):
        name = case["id"]
        atlas = "Atlas" + case["style"]
        doors = [o for o in self.layout if o[-1] == "door"]
        tier = case.get("tier", "full")
        if tier != "minimum" and (
            len(doors) != 1
            or doors[0][0] != case["front"]
            or any(o[0] in case["suppress"] for o in self.layout)
        ):
            raise ValueError("missing entrance or opening on blocked wall")
        if self.rays:
            bvh = BVHTree.FromPolygons(self.pts, self.faces)
        for origin, n in self.rays:
            _, normal, index, dist = bvh.ray_cast(origin + 0.01 * n, -n, 1)
            if (
                index is None
                or abs(dist - 0.20) > 0.0001
                or normal.dot(n) < 0.999
                or self.names[self.mi[index]] != atlas
            ):
                raise ValueError("obstructed or misaligned opening")
        me = bpy.data.meshes.new(name)
        try:
            me.from_pydata(self.pts, [], self.faces)
            for m in self.names:
                me.materials.append(mats[m])
            me.polygons.foreach_set("material_index", self.mi)
            uv = np.array(self.uv, "f")
            me.uv_layers.new().data.foreach_set("uv", uv.ravel())
            me.update()
            if me.validate() or not np.isfinite(uv).all():
                raise ValueError("invalid Blender mesh")
            me.calc_loop_triangles()
            textured = {
                self.names.index(m)
                for m in (case["finish"], case["roof_finish"], atlas) if m in self.names
            }
            for tri in me.loop_triangles:
                if not tri.area > 0:
                    raise ValueError("degenerate face")
                if tri.material_index in textured:
                    a, b, c = map(uv.__getitem__, tri.loops)
                    x, y = b - a
                    u, v = c - a
                    if abs(x * v - y * u) < 1e-12:
                        raise ValueError("degenerate UV")
        except Exception:
            bpy.data.meshes.remove(me)
            raise
        ob = bpy.data.objects.new(name, me)
        ob.location = offset
        for key in ["style", "finish", "roof_finish", "front"]:
            if key in case:
                ob[key] = case[key]
        ob["tier"] = tier
        ob["source_id"] = name
        bpy.context.scene.collection.objects.link(ob)
        return {
            "object": ob.name,
            "triangles": len(me.loop_triangles),
            "tier": tier,
            "windows": len(self.layout) - len(doors),
            "doors": len(doors),
            "layout": self.layout,
        }


def wall(mesh, a, b, edge, case, side):
    m = case["finish"]
    style = case["style"]
    front = side == case["front"]
    d = (b - a).normalized()
    n = d.cross(Z)
    w = (b - a).length
    h = min(p.z for p in edge)

    def point(x, z, y):
        return a + d * x + Z * z + n * y

    def plane(m, x, r, z, t, y=0):
        if min(r - x, t - z) < 0.0001:
            return
        coords = [(x, z), (r, z), (r, t), (x, t)]
        mesh.face(
            m,
            [point(u, v, y) for u, v in coords],
            [(u / 1.68, v / (1.7 if m == "Blue" else 1.4)) for u, v in coords],
        )

    def depth(m, x, r, z, t, y, q):
        coords = [(x, z), (r, z), (r, t), (x, t)]
        for i, l in enumerate(coords):
            k = coords[i - 1]
            mesh.face(m, [point(*k, q), point(*l, q), point(*l, y), point(*k, y)])

    def box(m, x, r, z, t, y, q):
        plane(m, x, r, z, t, y)
        depth(m, x, r, z, t, y, q)

    for p, f in itertools.pairwise(edge):
        u, v = (p - a).dot(d), (f - a).dot(d)
        coords = [(u, h), (v, h)]
        if f.z > h + 0.00001:
            coords.append((v, f.z))
        if p.z > h + 0.00001:
            coords.append((u, p.z))
        if len(coords) > 2:
            mesh.face(
                m,
                [point(x, z, 0) for x, z in coords],
                [(x / 1.68, z / (1.7 if m == "Blue" else 1.4)) for x, z in coords],
            )
    if side in case["suppress"] or w < 2 or h < 2.85:
        plane(m, 0, w, -0.1, h)
        return
    floors = max(1, min(int(h / 2.85), round(h / 3.45)))
    cottage = style == "cottage"
    shop = style == "workshop"
    bays = max(
        1, round(w / (2.85 if front else 3.5 if cottage else 5.6 if shop else 4.25))
    )
    trim = "Iron" if shop else "Ivory" if cottage else "Trim"
    stone = "Teal" if cottage else "Stone"
    box(trim, 0, w, h - (0.11 if shop else 0.18), h, 0.135 if cottage else 0.08, 0)
    if not shop:
        box(stone, 0, w, h - 0.24, h - 0.18, 0.038, 0)
    if cottage:
        for x in [0, w - 0.13]:
            box(trim, x, x + 0.13, -0.08, h - 0.24, 0.033, 0)

    last = 0
    for j in range(bays):
        center = w * (j + 0.5) / bays
        hasdoor = front and j == bays // 2
        radius = 0.57 if hasdoor else 0.99 if shop else 0.64 if cottage else 0.51
        radius = min(radius, w / (2 * bays) - 0.31)
        l, r = center - radius, center + radius
        if min(l - last, w - r) < 0.3:
            raise ValueError("insufficient bay width")
        plane(m, last, l, -0.1, h)
        last = r
        below = -0.1
        for k in range(floors):
            door = hasdoor and k == 0
            bot = h * k / floors
            z = 0 if door else bot + (0.94 if shop else 0.82 if cottage else 0.71)
            t = min(h * (k + 1) / floors - 0.58, bot + (2.36 if cottage else 2.54))
            L, R = l, r
            plane(m, L, R, below, z)
            below = t
            mesh.layout.append([side, j, k, "door" if door else "window"])
            mesh.rays.append((point(center, (z + t) / 2, 0), n))
            depth(
                "Ivory" if cottage else "Iron" if shop else "Stone",
                L,
                R,
                z,
                t,
                -0.19,
                0,
            )
            coords = [(L, z), (R, z), (R, t), (L, t)]
            mesh.face(
                "Atlas" + style,
                [point(u, v, -0.19) for u, v in coords],
                [
                    (0.5 * door + 0.02 + 0.46 * (u == R), 0.02 + 0.96 * (v == t))
                    for u, v in coords
                ],
            )
            if not shop or door:
                box(
                    trim,
                    L - 0.105,
                    R + 0.105,
                    t,
                    t + (0.10 if cottage else 0.145),
                    0.105 if door else 0.046,
                    0,
                )
            if cottage:
                for x in [L - 0.075, R]:
                    box(trim, x, x + 0.075, z, t, 0.037, 0)
            if not door:
                box(
                    "Ivory" if cottage else "Stone",
                    L - 0.09,
                    R + 0.09,
                    z - (0.065 if shop else 0.095),
                    z,
                    0.075,
                    0,
                )
        plane(m, L, R, below, h)
    plane(m, last, w, -0.1, h)


def minimum(case):
    triangles = np.asarray(case["seed_triangles"], dtype=float)
    if (triangles.ndim != 3 or triangles.shape[1:] != (3, 3)
            or not len(triangles) or not np.isfinite(triangles).all()):
        raise ValueError("invalid seed triangles")
    offset = triangles.mean(axis=(0, 1))
    offset[2] = triangles[:, :, 2].min()
    mesh = Mesh()
    for tri in triangles - offset:
        a, b, c = map(V, tri)
        normal = (b - a).cross(c - a).normalized()
        if abs(normal.z) > 0.5:
            finish = case["roof_finish"]
            uv = [(p.x / 3, p.y / 3) for p in (a, b, c)]
        else:
            finish = case["finish"]
            tangent = Z.cross(normal).normalized()
            height = 1.7 if finish == "Blue" else 1.4
            uv = [(p.dot(tangent) / 1.68, p.z / height) for p in (a, b, c)]
        mesh.face(finish, [a, b, c], uv)
    return mesh.build(dict(case, tier="minimum"), offset)


def generate(case):
    tier = case.get("tier", "full")
    if tier == "minimum":
        return minimum(case)
    if tier == "full":
        return openings(case)
    if tier != "simplified":
        raise ValueError("unknown generation tier")
    try:
        return openings(case)
    except (ValueError, KeyError, TypeError, IndexError, ArithmeticError) as error:
        return dict(minimum(case), fallback_reason=str(error))


def openings(case):
    xy = np.asarray(case["footprint"], dtype=float)
    offset = np.array([*xy.mean(axis=0), case["ground"]])
    pts = [V((*p, 0)) for p in xy - offset[:2]]
    i = case["front"]
    if (
        len(pts) < 3
        or not 0 <= i < len(pts)
        or len(case["eaves"]) != len(pts)
        or sum(a.cross(b).z for a, b in zip(pts, pts[1:] + pts[:1])) <= 0
    ):
        raise ValueError("expected CCW footprint, front and matching eaves")
    mesh = Mesh()

    def local(ps):
        arr = np.asarray(ps, dtype=float) - offset
        if arr.ndim != 2 or arr.shape[1] != 3 or not np.isfinite(arr).all():
            raise ValueError("invalid coordinates")
        return list(map(V, arr))

    for j, a in enumerate(pts):
        b = pts[(j + 1) % len(pts)]
        edge = local(case["eaves"][j])
        d = (b - a).normalized()
        if (
            len(edge) < 2
            or (a - edge[0]).xy.length > 0.003
            or (b - edge[-1]).xy.length > 0.003
            or any(p.z <= 0 or abs((p - a).dot(d.cross(Z))) > 0.003 for p in edge)
            or any((q - p).dot(d) <= 0 for p, q in itertools.pairwise(edge))
        ):
            raise ValueError(f"invalid wall profile {j}")
        wall(mesh, a, b, edge, case, j)
    roofmat = case["roof_finish"]
    for tri in case["roof"]:
        a, b, c = local(tri)
        norm = (b - a).cross(c - a).normalized()
        if norm.z < 0:
            b, c = c, b
            norm = -norm
        if norm.z <= 0:
            raise ValueError("vertical or degenerate roof")
        slope = norm.xy.length / norm.z
        if (
            slope + 1e-6
            < {"Membrane": 0, "Zinc": 0.08, "Steel": 0.08, "Slate": 0.33}[roofmat]
            or slope > 1.000001
            or (roofmat == "Membrane" and slope > 0.080001)
        ):
            raise ValueError("unsupported finish for roof slope")
        if roofmat == "Membrane":
            u = (pts[(i + 1) % len(pts)] - pts[i]).normalized()
            v = Z.cross(u)
            scale = 3
        else:
            u = Z.cross(norm).normalized()
            v = norm.cross(u)
            scale = 1.8
        mesh.face(
            roofmat,
            [a, b, c],
            [(p.dot(u) / scale, p.dot(v) / scale) for p in (a, b, c)],
        )
    if not case["roof"]:
        raise ValueError("missing roof")
    return mesh.build(case, offset)


def run(path, chunk_size):
    if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
        raise RuntimeError("use Blender background mode with --factory-startup")
    path = path.resolve(strict=True)
    if not path.parent.is_relative_to(ROOT.resolve()) or chunk_size < 1:
        raise ValueError(
            "expected plan under Saved/phase4b/procedural and positive chunk size"
        )
    cases = json.loads(path.read_text(encoding="utf-8"))["buildings"]
    ids = [case["id"] for case in cases]
    if not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("missing or duplicate stable ID")
    out = path.parent / "preview"
    out.mkdir()
    stats = {"buildings": {}, "skipped": {}, "tiers": dict(full=0, simplified=0, minimum=0)}
    for start in range(0, len(cases), chunk_size):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats.clear()
        materials()
        name = f"part-{start // chunk_size + 1:04}.blend"
        for case in cases[start : start + chunk_size]:
            try:
                item = generate(case)
            except (
                ValueError,
                KeyError,
                TypeError,
                IndexError,
                OverflowError,
            ) as error:
                stats["skipped"][case["id"]] = str(error)
                continue
            stats["tiers"][item["tier"]] += 1
            stats["buildings"][case["id"]] = dict(file=name, **item)
        if bpy.data.objects:
            # Center the initial viewport on this chunk even far from the grid origin.
            points = np.array([ob.location for ob in bpy.data.objects])
            for area in bpy.context.screen.areas:
                if area.type == "VIEW_3D":
                    view = area.spaces.active
                    view.clip_end = 10000
                    view.region_3d.view_location = (
                        points.max(axis=0) + points.min(axis=0)
                    ) / 2
                    view.region_3d.view_distance = (
                        float(np.ptp(points, axis=0).max()) + 40
                    )
            if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(out / name)):
                raise RuntimeError(f"could not save {name}")
    (out / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(f"{len(stats['buildings'])} generated, {len(stats['skipped'])} skipped")
    print(stats["tiers"])
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("--chunk-size", type=int, default=250)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.plan, args.chunk_size)
