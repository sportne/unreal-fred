"""Dress the former Race Street stub without replacing road collision.

Run after ue_connections.py read. The July 2026 VDOT notice confirms
one-way Amaret. The August 2022 overview shows the grass break to US 1.
The curb and sidewalk dimensions are estimates matched to adjoining R2
corners. All coordinates below are metres, east/north and NAVD88.
"""
from hashlib import sha256
import json

from network import ROOT, np, roads, sh, unit
from network_ground import Surface
from ramp import CM, load
from ramp_build import world
from ramp_cut import rim, save


WORK = ROOT / "Saved/R16Connections"
INPUT = WORK / "install/input"
OUTPUT = WORK / "race/output"
KEY = "X95Y94"
SLAB, LAWN, KERB, DRAIN = 4, 6, 7, 8
MATERIALS = ["/Game/RegionalGround/MI_Ground_C320", "/Game/MarketSquare/Streets/MI_3M_Curb",
             "/Game/MarketSquare/Streets/MI_3M_Gutter"]
LINK = 353710


def pavement():
    links, _, mesh, ext = roads.sources()
    link = links[LINK]
    owner, = link["owners"]
    assert (owner["mesh"], owner["start"], owner["count"]) == ("SM_WP_C320_road_block", 27856, 49)
    index = json.loads(roads.checked("Saved/regional-rollout/R2-test/mesh_map.json", roads.INDEX))
    pin = index[owner["mesh"]]
    assert sha256((ROOT / pin["package"]).read_bytes()).hexdigest() == pin["installed_sha256"]
    a, b = np.array(link["xy"])
    u, v = unit(b-a)
    axes = np.array([[u, v], [-v, u]])
    xyz = roads.support(LINK, link, mesh, ext) + [0, 0, 10]
    return a, axes, xyz


def support():
    # C320 carries both the old raised curb returns and the bare banks.
    # The C3 road fills the opening between the two. Work on the visible
    # finish only. Neither of these collision surfaces is replaced.
    origin, axes, road = pavement()
    spec, data = load("C320", INPUT)
    assert spec["sha256"] == "b3e597ddc1e314ab6604cd53b67b596dee524571a75e916f66adb52e7e9e1362"
    terrain = world(data, spec)
    xy = terrain[:, :, :2] - origin
    near = ((xy.min(1) < 24) & (xy.max(1) > -24)).all(1)
    xyz = np.concatenate((road, terrain[near]))
    st = (xyz[:, :, :2] - origin) @ axes.T
    keep = ((st.min(1) < [18, 8]) & (st.max(1) > [3, -9])).all(1)
    return origin, axes, xyz[keep], st[keep]


def strips():
    # s along the old stub toward US 1, t positive southwest. Continue
    # Amaret's .30 m gutter and .18 m curb. Open the walk from 1.77 m
    # on the narrow southern wedge to the wider walk on the north side.
    t = np.array([-8.85, -7.28, -5.03, 3.92, 5.91, 7.38])
    ax = np.interp(t, [-9, -5.1, 5.1, 8], [7.001, 6.225, 4.240, 3.696])
    hx = 13.530 - .438*t
    walk = np.interp(t, [-7.28, 3.92], [3.31, 2.25])
    # US 1 joins the walk to the north. Taper its new curb to the edge
    # of the original grass on the south rather than ending in a square.
    wide = np.array([3.31, 3.31, .48, .48, .31, .025])
    flare = np.minimum(wide/.48, 1.)
    bands = [ax + w*np.hypot(1., .1946) for w in (0., .30, .34, .48, walk)]
    bands += [hx - w*np.hypot(1., .438) for w in (wide, .34*flare, .30*flare, -.008)]
    edges = [np.column_stack([band, t]) for band in bands]
    for i in range(len(t)-1):
        slots = [DRAIN, KERB, KERB, SLAB, LAWN, SLAB if i < 2 else KERB, KERB, DRAIN]
        for j, slot in enumerate(slots):
            poly = sh.Polygon(np.vstack([edges[j][i:i+2], edges[j+1][i:i+2][::-1]]))
            yield slot, j, poly, edges


def rise(st, band, edges, ground):
    # The reference covers the ground plan only. Estimate a shallow
    # 27 mm reveal over the asphalt and fade to the original returns.
    s, t = st.transpose(2, 0, 1)
    ramp = np.clip(np.minimum(t+8.85, 7.38-t)/1.5, 0., 1.)
    lip = np.full_like(s, float(band not in (0, 7)))
    if band in (1, 6):
        low, high = (1, 2) if band == 1 else (7, 6)
        x0, x1 = [np.interp(t, edges[k][:, 1], edges[k][:, 0]) for k in (low, high)]
        lip = np.clip((s-x0)/(x1-x0), 0., 1.)
    # Ease the old return crown without lowering the collision floor.
    # At each vertex measure the actual rise in the old 35 mm bevel.
    ease = np.zeros_like(s)
    d = abs(t)
    active = (d > 5.399) & (d < 6.3)
    if active.any():
        toe, crown = [ground.probe(np.column_stack((s[active], np.sign(t[active])*y)))[0]
                      for y in (5.393, 5.44)]
        valid = np.isfinite(toe) & np.isfinite(crown)
        delta = np.subtract(crown, toe, out=np.zeros_like(crown), where=valid)
        weight = np.interp(d[active], [5.399, 5.435, 6.3], [0, 1, 0])
        ease[active] = np.clip(.85*delta, 0, .026)*weight
    return .014 + (.027-ease)*lip*ramp


def seal(faces, spec, origin, axes):
    # Weld the two independently rounded source meshes only at their
    # shared boundaries. Do not coalesce nearby vertices inside a strip.
    points, indices = np.unique(faces["xyz"].reshape(-1, 3), axis=0, return_inverse=True)
    xy = (points[:, :2] + spec["origin_cm"][:2]) / CM[:2]
    seam = np.flatnonzero(abs(abs((xy-origin) @ axes[1])-5.1) < .002)
    delta = points[seam, None].astype(float)-points[seam]
    a, b = np.where(np.triu(np.linalg.norm(delta, axis=2) < .005, 1))
    points[seam[b]] = points[seam[a]]
    faces["xyz"] = points[indices].reshape(-1, 3, 3)

    # Hide the underside of the 14 mm finish at each exposed edge.
    border = rim(faces["xyz"])
    sides = np.zeros(2*len(border), dtype=faces.dtype)
    count = 0
    for row in faces:
        for a, b in zip(row["xyz"], row["xyz"][[1, 2, 0]]):
            if tuple(sorted((tuple(a), tuple(b)))) not in border:
                continue
            pair = sides[count:count+2]
            count += 2
            pair["slot"] = row["slot"]
            ring = np.array([b, a, a-[0, 0, 2.], b-[0, 0, 2.]])
            ids = [[0, 1, 2], [0, 2, 3]]
            pair["xyz"] = ring[ids]
            width = np.linalg.norm(b-a)/150
            pair["uv"][:, 0] = np.array([[0, 0], [width, 0], [width, .013], [0, .013]])[ids]
            pair["uv"][:, 1:] = row["uv"][1:]
    assert count == len(sides)
    out = np.concatenate([faces, sides])
    a, b, c = out["xyz"].astype(float).transpose(1, 0, 2)
    normal = np.cross(c-a, b-a)
    length = np.linalg.norm(normal, axis=1)
    assert normal[:len(faces), 2].min() > .002 and length.min() > .002, length.min()
    out["normal"] = (normal/length[:, None])[:, None]
    return out


def build():
    origin, axes, xyz, st = support()
    spec, old = load(KEY, INPUT)
    assert spec["sha256"] == "ff2720b7e2158bc445bd00671a2341fd8abedd01a1bb805384b89e96bcf1076c"
    assert len(spec["labels"]) == LAWN and spec["labels"][SLAB].endswith("/MI_3M_SiteSlab")
    spec = dict(spec, labels=spec["labels"] + MATERIALS)
    for path in MATERIALS:
        assert (ROOT / "Content" / (path[6:]+".uasset")).is_file()
    sources = sh.polygons(st)
    local = np.dstack((st, xyz[:, :, 2]))
    ground = Surface([("ground", local)], np.array([[10., 0.]]))
    pieces = []
    for slot, band, strip, edges in strips():
        for k in np.flatnonzero(sh.intersects(sources, strip)):
            cut = sources[k].intersection(strip)
            if cut.area < 1.e-9:
                continue
            tris = sh.get_parts(sh.constrained_delaunay_triangles(cut))
            q = sh.get_coordinates(sh.orient_polygons(tris)).reshape(-1, 4, 2)[:, :3]
            ab = (q - st[k, 0]) @ np.linalg.inv(st[k, 1:] - st[k, 0])
            z = xyz[k, 0, 2] + ab @ (xyz[k, 1:, 2] - xyz[k, 0, 2])
            height = z + rise(q, band, edges, ground)
            # Align joints to each through street. GroundPage samples the
            # same world coordinates as the two adjacent lawns.
            slope = .438 if band >= 5 else .1946
            uv = q @ np.array([[1., -slope], [slope, 1.]]) / np.hypot(1., slope)
            uv /= [4.5, 3.5] if slot == SLAB else [1.5, 1.5]
            rows = np.zeros(len(q), dtype=old.dtype)
            rows["slot"] = slot
            rows["xyz"] = np.dstack((q @ axes + origin, height - 10)) * CM - spec["origin_cm"]
            rows["uv"][:, 0] = uv - np.rint(uv.mean(1, keepdims=True))
            rows["uv"][:, 1] = (1., 1.)
            rows["uv"][:, 2] = (1., .84)
            pieces.append(rows)
    return spec, seal(np.concatenate(pieces), spec, origin, axes)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if OUTPUT.exists() and any(OUTPUT.iterdir()):
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    spec, faces = build()
    save(OUTPUT, KEY, spec, np.empty(0, "<i4"), faces)
    print(f"{KEY} Race finish: {len(faces)} faces added")


if __name__ == "__main__":
    main()
