"""Software-rendered previews of the offline greybox (no Unreal).

python tools/phase4c/preview.py [greybox_dir]
Writes docs/phase4c/review/greybox_*.png and Saved/phase4c/preview/views.json.
The authored Market Square block (2B transfer + 3M4 streets, read-only) is drawn at its existing transform for fit checks.
"""
import json
import sys
import time
from pathlib import Path

import common  # noqa: F401
from PIL import Image, ImageDraw, ImageFont

from common import DOCS, OUT, ROOT, np, read_json, to_local, write_json

RV = DOCS / "review"
DIAG_COL = {"building_provisional": (0.95, 0.25, 0.2), "building": (0.75, 0.75, 0.75), "trees": (0.3, 0.6, 0.3),
            "road_bridge": (1.0, 0.6, 0.0), "barrier": (1.0, 0.0, 1.0), "authored": (0.2, 0.4, 1.0)}


def lin_to_local(v):
    v = np.asarray(v, float)
    xy = to_local(v[:, :2] / common.SCALE + common.ORIGIN)
    return np.column_stack([xy, v[:, 2]])


def load(gdir, include_barriers=False, selected=None):
    V, F, C, K = [], [], [], []
    off = 0
    for p in sorted((gdir / "tiles").glob("T_*.json")) + ([gdir / "tiles" / "T_barriers.json"] if include_barriers else []):
        if selected is not None and p.stem[2:] not in selected:
            continue
        if not p.exists():
            continue
        d = json.loads(p.read_bytes())
        for m in d["meshes"]:
            if not m["visible"] and not include_barriers:
                continue
            v = np.asarray(m["vertices"], np.float64)
            f = np.asarray(m["faces"], np.int64)
            if not len(f):
                continue
            kind = m["kind"]
            col = np.tile(m["color"], (len(f), 1))
            kinds = np.full(len(f), kind, dtype=object)
            if kind == "road":
                for o in m["objects"]:
                    if o.get("bridge"):
                        kinds[o["face_start"]:o["face_start"] + o["face_count"]] = "road_bridge"
            V.append(v); F.append(f + off); C.append(col); K.append(kinds)
            off += len(v)
    # authored reference (read-only)
    b2 = read_json(ROOT / "Art/MarketSquare-2B.json")
    site = read_json(ROOT / "Saved/phase3m4/site/site.json")
    hidden = set(site["hide"])
    inst = {i["mesh"]: np.array(i["position"]) for i in site["instances"]}
    # Owner D4: authored block + streets and the legacy SM_RoadExtension stay fixed (shown); SM_Apron is replaced by
    # generated terrain and every 2B context silhouette by generated buildings (both omitted here)
    srcs = [(m["vertices"], m["faces"], (0.70, 0.66, 0.60) if m["kind"] not in ("ground", "road", "sidewalk", "alley", "square", "RoadExtension")
             else (0.55, 0.53, 0.50))
            for m in b2["meshes"] if m["visible"] and m["name"] not in hidden and m["kind"] not in ("context", "Apron")]
    srcs += [(np.asarray(m["vertices"]) + inst.get(m["name"], 0), m["faces"], (0.5, 0.5, 0.52)) for m in site["meshes"]]
    for v, faces, col in srcs:
        v = lin_to_local(v)
        tris = []
        for f in faces:
            for k in range(1, len(f) - 1):
                tris.append((f[0], f[k], f[k + 1]))
        f = np.asarray(tris, np.int64)
        V.append(v); F.append(f + off); C.append(np.tile(col, (len(f), 1))); K.append(np.full(len(f), "authored", dtype=object))
        off += len(v)
    return np.vstack(V), np.vstack(F), np.vstack(C), np.concatenate(K)


def shade(V, F, C, light=(-0.4, 0.5, 0.75)):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    L = np.asarray(light) / np.linalg.norm(light)
    lam = np.abs(n @ L) * 0.75 + 0.3
    return np.clip(C * lam[:, None], 0, 1)


def depth_render(tx, ty, z, color, size, sky):
    """Perspective-correct triangle depth for near-field bridge and street comparisons."""
    w, h = size
    lo = np.maximum(0, np.floor(np.c_[tx.min(1), ty.min(1)])).astype(int)
    hi = np.minimum([w, h], np.ceil(np.c_[tx.max(1), ty.max(1)])).astype(int)
    dim = np.maximum(hi - lo, 0)
    count = dim[:, 0] * dim[:, 1]
    end = count.cumsum()
    depth = np.zeros(w * h)
    owner = np.zeros(w * h, int)
    # Bound temporary arrays for close-up, near-plane-clipped faces.
    for start in range(0, int(end[-1]), 150_000):
        k = np.arange(start, min(end[-1], start + 150_000))
        i = np.searchsorted(end, k, side="right")
        k = k + count[i] - end[i]
        x = k % dim[i, 0] + lo[i, 0]
        y = k // dim[i, 0] + lo[i, 1]
        ax, bx, cx = tx[i].T
        ay, by, cy = ty[i].T
        det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        nonzero = np.abs(det) > 1e-9
        det[~nonzero] = 1
        a = ((by - cy) * (x + .5 - cx) + (cx - bx) * (y + .5 - cy)) / det
        b = ((cy - ay) * (x + .5 - cx) + (ax - cx) * (y + .5 - cy)) / det
        c = 1 - a - b
        good = nonzero & (a >= 0) & (b >= 0) & (c >= 0)
        inv = (a / z[i, 0] + b / z[i, 1] + c / z[i, 2])[good]
        pixel = (x + y * w)[good]
        np.maximum.at(depth, pixel, inv)
        front = depth[pixel] == inv
        owner[pixel[front]] = i[good][front]
    fog = np.exp(-1 / (1200 * np.maximum(depth[:, None], 1e-9)))
    rgb = np.clip(255 * color[owner] * fog + np.array(sky) * (1 - fog), 0, 255)
    return Image.fromarray(rgb.astype(np.uint8).reshape(h, w, 3))


def render(V, F, col, eye, target, fov=55, size=(1600, 900), ortho=None, sky=(200, 215, 235), title="", bias=None, zbuffer=False):
    bias = np.zeros(len(F)) if bias is None else bias
    W, H = size
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    fwd = target - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    upv = np.cross(right, fwd)
    P = V - eye
    x, y, z = P @ right, P @ upv, P @ fwd
    if ortho:
        sx = W / 2 + x / ortho * W / 2; sy = H / 2 - y / ortho * W / 2; depth = z
        vis_v = np.ones(len(V), bool)
    else:
        f = (W / 2) / np.tan(np.radians(fov / 2))
        NEAR = 0.5
        # near-plane clipping (Sutherland-Hodgman) for triangles straddling the camera plane
        part = (z[F] > NEAR).any(1) & ~(z[F] > NEAR).all(1)
        extra_xyz, extra_f, extra_c = [], [], []
        cam = np.column_stack([x, y, z])
        for t in np.where(part)[0]:
            poly = cam[F[t]]
            out_pts = []
            for k in range(3):
                a, b = poly[k], poly[(k + 1) % 3]
                ina, inb = a[2] > NEAR, b[2] > NEAR
                if ina:
                    out_pts.append(a)
                if ina != inb:
                    s = (NEAR - a[2]) / (b[2] - a[2])
                    out_pts.append(a + s * (b - a))
            for k in range(1, len(out_pts) - 1):
                base = len(cam) + len(extra_xyz)
                extra_xyz += [out_pts[0], out_pts[k], out_pts[k + 1]]
                extra_f.append([base, base + 1, base + 2]); extra_c.append((col[t], bias[t]))
        if extra_xyz:
            cam = np.vstack([cam, np.array(extra_xyz)])
            F = np.vstack([F, np.array(extra_f)]); col = np.vstack([col, np.array([c for c, _ in extra_c])])
            bias = np.concatenate([bias, [b for _, b in extra_c]])
        x, y, z = cam.T
        zz = np.maximum(z, 1e-3)
        sx = W / 2 + f * x / zz; sy = H / 2 - f * y / zz; depth = z
        vis_v = z > NEAR * 0.999
    tri_ok = vis_v[F].all(1)
    tx, ty = sx[F], sy[F]
    tri_ok &= (tx.max(1) >= 0) & (tx.min(1) < W) & (ty.max(1) >= 0) & (ty.min(1) < H)
    area = np.abs((tx[:, 1] - tx[:, 0]) * (ty[:, 2] - ty[:, 0]) - (tx[:, 2] - tx[:, 0]) * (ty[:, 1] - ty[:, 0]))
    tri_ok &= np.isfinite(area)
    idx = np.where(tri_ok)[0]
    if zbuffer and not ortho and len(idx):
        return depth_render(tx[idx], ty[idx], depth[F[idx]], col[idx], size, sky), len(idx)
    d = depth[F[idx]].mean(1) - bias[idx] * np.maximum(1.0, depth[F[idx]].mean(1) / 200.0)
    order = idx[np.argsort(-d)]
    im = Image.new("RGB", (W, H), sky)
    dr = ImageDraw.Draw(im)
    if not ortho:  # fog for distance cue
        far = np.percentile(d, 99) if len(d) else 1
    cols = (col * 255).astype(np.uint8)
    for i in order:
        c = cols[i]
        if not ortho:
            t = min(1.0, max(0.0, (depth[F[i]].mean() - 800) / 9000))
            c = (c * (1 - t * 0.6) + np.array(sky) * t * 0.6).astype(np.uint8)
        pts = list(zip(tx[i], ty[i]))
        dr.polygon(pts, fill=tuple(int(v) for v in c))
    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    dr.rectangle([0, 0, W, 28], fill=(30, 30, 30))
    dr.text((8, 4), title, fill=(255, 255, 255), font=font)
    return im, int(len(order))


def main():
    gdir = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "greybox"
    RV.mkdir(parents=True, exist_ok=True)
    (OUT / "preview").mkdir(exist_ok=True)
    t0 = time.time()
    V, F, C, K = load(gdir)
    col = shade(V, F, C)
    dcol = col.copy()
    for k, c in DIAG_COL.items():
        sel = K == k
        dcol[sel] = shade(V, F[sel], np.tile(c, (sel.sum(), 1))) if sel.any() else dcol[sel]
    other = ~np.isin(K, list(DIAG_COL))
    dcol[other] = 0.35 + 0.4 * (col[other] - col[other].min()) / max(1e-6, np.ptp(col[other]))
    # painter's-sort bias: thin ground overlays (roads, rail, water) draw after the terrain they lie on
    bias = np.where(np.isin(K, ["road", "road_bridge", "rail", "water"]), 15.0, 0.0)
    ms = lin_to_local(np.array([[-50.0, -60.0, 14.0]]))[0]
    views = [
        dict(id="plan", title="Plan - whole world (DRAFT greybox, true north up)", eye=[-600, 300, 9000], target=[-600, 300.1, 0], ortho=5600, size=(1600, 1600)),
        dict(id="oblique_se", title="Oblique from SE over the river - whole playable area", eye=[3200, -3800, 1500], target=[-700, 200, 20], fov=50),
        dict(id="opposite_bank", title="Elevated (+25 m) from the Stafford bank toward downtown", eye=[520, 60, 0], target=[-300, -150, 18], fov=60, ground_eye=25.0),
        dict(id="riverfront_east", title="Chatham Bridge deck at the near bank (eye 1.7 m above deck) looking east across the river", eye=[262, 129, 0], target=[900, 440, 25], fov=65, deck_eye=True),
        dict(id="wading_chatham", title="Walking on the ESTIMATED bed 40 m south of the Chatham Bridge (D3): eye 1.7 m above a ~2.5 m-deep bed is UNDERWATER; dark blue = water surface seen from below (no fog/post-process offline)", eye=[300, 95, 0], target=[330, 175, 8], fov=70, bed_eye=True),
        dict(id="ms_approach_w", title="Approach to Market Square down William St from the west (eye 1.7 m)", eye=[-359, -177, 0], target=[-30, -12, 12], fov=60, ground_eye=True),
        dict(id="ms_aerial", title="Market Square fit: authored block (existing transform) within generated context", eye=[-260, -420, 140], target=list(ms), fov=50),
        dict(id="us1_river", title="US 1 river join (north corner)", eye=[-700, 1300, 80], target=[-1050, 1750, 10], fov=60),
        dict(id="chatham_far_end", title="Chatham Bridge deck 10 m short of the FAR ABUTMENT (D1), looking back to downtown (eye 1.7 m above deck)",
             eye=[385.0, 184.5, 0], target=[-250, -60, 12], fov=65, deck_eye=True),
        dict(id="us1_far_abutment", title="US 1 approach deck 20 m short of the FAR ABUTMENT (D1), looking back over the river (eye 1.7 m above deck)",
             eye=[-857.0, 2069.0, 0], target=[-1020, 1720, 8], fov=65, deck_eye=True),
        dict(id="va3_far_abutment", title="VA 3 eastbound deck 10 m short of the FAR ABUTMENT (D1), looking back west (eye 1.7 m above deck)",
             eye=[937.5, -1548.0, 0], target=[300, -1500, 10], fov=65, deck_eye=True),
        dict(id="river_bed_estimate", title="River bed ESTIMATE (D3) with the water surface hidden - oblique over the Chatham reach (diagnostic, not a game view)",
             eye=[620, -420, 120], target=[150, 150, 0], fov=55, hide=("water",)),
    ]
    # far-shore viewpoint: mid-point of the playable far-shore edge, eye 3 m above ground, looking at Market Square
    import shapely as sh
    from shapely.geometry import shape as _shape
    bdf = {f["properties"]["name"]: _shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    fs = max(sh.get_parts(bdf["far_shore_edge"]), key=lambda g: g.length)
    p = fs.interpolate(0.5, normalized=True)
    views.append(dict(id="far_shore_edge", title=f"From the far-shore playable edge ({p.x:.0f}, {p.y:.0f}) across the reach to downtown (eye 15 m, above canopy)",
                      eye=[p.x, p.y, 0], target=[float(ms[0]), float(ms[1]), 12], fov=70, ground_eye=15.0))
    out = []
    for v in views:
        if v.get("ground_eye"):
            import dem
            v["eye"][2] = float(dem.best(np.array([v["eye"][:2]]))[0]) + (1.7 if v["ground_eye"] is True else v["ground_eye"])
        if v.get("deck_eye"):
            # highest modelled road-bridge surface under the eye (from the greybox itself)
            sel = K == "road_bridge"
            tri = V[F[sel]]
            c = tri[:, :, :2].mean(1)
            d = np.hypot(c[:, 0] - v["eye"][0], c[:, 1] - v["eye"][1])
            near_t = d < 4.0
            v["eye"][2] = float(tri[near_t][:, :, 2].max()) + 1.7 if near_t.any() else 20.0
        if v.get("bed_eye"):
            sel = K == "riverbed"
            tri = V[F[sel]]
            c = tri[:, :, :2].mean(1)
            d = np.hypot(c[:, 0] - v["eye"][0], c[:, 1] - v["eye"][1])
            v["eye"][2] = float(tri[d < 8][:, :, 2].mean()) + 1.7 if (d < 8).any() else 2.0
        keep = ~np.isin(K, list(v.get("hide", ())))
        for mode, cc in (("", col), ("_diag", dcol)):
            if mode and v["id"] not in ("plan", "oblique_se", "ms_aerial"):
                continue
            im, n = render(V, F[keep], cc[keep], v["eye"], v["target"], fov=v.get("fov", 55), size=v.get("size", (1600, 900)), ortho=v.get("ortho"), bias=bias[keep],
                           title=v["title"] + (" - DIAGNOSTIC: red provisional heights, orange estimated bridge decks, blue authored, green canopy" if mode else ""))
            p = RV / f"greybox_{v['id']}{mode}.png"
            im.save(p)
            out.append(dict(view=v["id"] + mode, file=str(p.relative_to(ROOT)).replace("\\", "/"), drawn_triangles=n, eye=v["eye"], target=v["target"]))
            print(p.name, n, round(time.time() - t0, 1), flush=True)
    write_json(OUT / "preview/views.json", dict(greybox=str(gdir), triangles_loaded=int(len(F)), views=out, seconds=round(time.time() - t0, 1)))


if __name__ == "__main__":
    main()
