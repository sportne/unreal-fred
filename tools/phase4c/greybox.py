"""Phase 4C coarse whole-world OFFLINE greybox (no Unreal writes).

python tools/phase4c/greybox.py [--out Saved/phase4c/greybox]

Output: <out>/tiles/T_<i>_<j>.json (mesh contract: name, kind, vertices [m, local tmerc, z NAVD 88],
faces, color, visible, collision, objects[] with stable source IDs and face ranges), manifest.json (sha256),
report.json, diagnostics.json. UE conversion stays (100x, -100y, 100(z-10)).
Deterministic: identical inputs -> identical bytes. Overrides: Saved/phase4c/greybox_overrides.json.
"""
import argparse
import json
import time
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

import dem
import layers
from common import OUT, ROOT, SAMPLES, np, read_json, sha256, write_json

TILE = 500.0
COL = dict(terrain=(0.32, 0.36, 0.26), terrain_far=(0.36, 0.38, 0.30), road=(0.18, 0.18, 0.19), road_bridge=(0.30, 0.28, 0.27),
           rail=(0.30, 0.24, 0.20), rail_bridge=(0.35, 0.22, 0.18), water=(0.12, 0.22, 0.30), building=(0.62, 0.58, 0.52),
           building_provisional=(0.75, 0.45, 0.40), trees=(0.13, 0.25, 0.12), barrier=(1.0, 0.0, 1.0), backdrop=(0.40, 0.45, 0.52),
           riverbed=(0.36, 0.31, 0.22), bridge_structure=(0.48, 0.46, 0.43))
MATERIALS = sorted(COL)


def load_regions():
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/scenery_local.geojson")["features"]}
    own = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "protect/ownership_local.geojson")["features"]}
    return bd, sc, own


def tri_poly(poly):
    """Triangles (list of 3x2 arrays) of a polygon via constrained Delaunay."""
    out = []
    for p in sh.get_parts(poly):
        if p.geom_type != "Polygon" or p.area < 0.05:
            continue
        for t in sh.get_parts(sh.constrained_delaunay_triangles(p)):
            c = np.asarray(t.exterior.coords)[:3]
            out.append(c)
    return out


class MeshBuf:
    def __init__(self, name, kind, visible=True, collision=False):
        self.name, self.kind, self.visible, self.collision = name, kind, visible, collision
        self.v, self.f, self.objects = [], [], []
        self._vi = {}

    def vid(self, x, y, z):
        k = (round(x, 3), round(y, 3), round(z, 3))
        i = self._vi.get(k)
        if i is None:
            i = self._vi[k] = len(self.v)
            self.v.append(k)
        return i

    def tri(self, a, b, c):
        # enforce upward-facing (CCW from above) for surface tris
        ia, ib, ic = self.vid(*a), self.vid(*b), self.vid(*c)
        if len({ia, ib, ic}) == 3:
            self.f.append((ia, ib, ic))

    def begin(self, oid, **meta):
        self.objects.append(dict(id=oid, face_start=len(self.f), **meta))

    def end(self):
        o = self.objects[-1]
        o["face_count"] = len(self.f) - o["face_start"]

    def out(self):
        return dict(name=self.name, kind=self.kind, color=list(COL[self.kind]), visible=self.visible, collision=self.collision,
                    vertices=[list(v) for v in self.v], faces=[list(f) for f in self.f], objects=self.objects)


def up(tri):
    a, b, c = tri
    cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (a, b, c) if cross >= 0 else (a, c, b)


# ---------------------------------------------------------------- river bed (owner D3: walkable, ESTIMATED depth)
BED = {}
BED_RULE = dict(cell_m=4.0, depth_at_shore_m=0.25, gradient_m_per_m=0.06, max_rapids_m=1.0, max_channel_m=2.5,
                status="ESTIMATE - no public bathymetry used; 3DEP is hydro-flattened (water surface, 27 Dec 2022 flight).",
                rule="depth = min(max, 0.25 + 0.06 x distance to shoreline); max 1.0 m in NHD rapids (FTYPE 431), 2.5 m elsewhere; "
                     "bilinear on a 4 m raster, applied only inside the water polygon (land beside the shore is not lowered); "
                     "terrain under water also kept >= 0.1 m below the visible water level")


def river_water(bd):
    """(river_full, rapids). Playable reach uses the DEM-refined shoreline (boundary.py); NHD elsewhere.
    Small seams closed with +/-1 m. Rapids = NHD FTYPE 431."""
    nhd = [w for w in layers.water_nhd() if "area" in w["layer"]]
    river_nhd = sh.union_all([w["geom"] for w in nhd if w["props"].get("FTYPE") in (460, 431)]).buffer(0)
    river_full = sh.union_all([river_nhd.difference(bd["river_reach_nhd"]), bd["river_reach"]]).buffer(1.0).buffer(-1.0)
    rapids = sh.union_all([w["geom"] for w in nhd if w["props"].get("FTYPE") == 431]).buffer(0)
    return river_full, rapids


def build_bed(water, rapids, extent):
    """Depth raster (m below the hydro-flattened surface) over the river within `extent`."""
    from scipy import ndimage as ndi
    c = BED_RULE["cell_m"]
    x0, y0, x1, y1 = water.intersection(extent).bounds
    x0, y0, x1, y1 = x0 - 4 * c, y0 - 4 * c, x1 + 4 * c, y1 + 4 * c
    xs = np.arange(x0, x1 + c, c); ys = np.arange(y0, y1 + c, c)
    X, Y = np.meshgrid(xs, ys)
    wet = sh.contains_xy(water, X, Y)
    rap = sh.contains_xy(rapids, X, Y) if not rapids.is_empty else np.zeros_like(wet)
    dist = ndi.distance_transform_edt(wet) * c
    dmax = np.where(rap, BED_RULE["max_rapids_m"], BED_RULE["max_channel_m"])
    depth = np.where(wet, np.minimum(dmax, BED_RULE["depth_at_shore_m"] + BED_RULE["gradient_m_per_m"] * dist), 0.0)
    BED.update(x0=x0, y0=y0, c=c, depth=depth, water=water)
    sh.prepare(water)
    return dict(raster_cells=int(depth.size), wet_cells=int(wet.sum()), max_depth_m=round(float(depth.max()), 2),
                mean_wet_depth_m=round(float(depth[wet].mean()), 2) if wet.any() else 0.0)


def bed_depth(xy):
    xy = np.asarray(xy, float)
    if not BED:
        return np.zeros(len(xy))
    D, c = BED["depth"], BED["c"]
    fx = (xy[:, 0] - BED["x0"]) / c; fy = (xy[:, 1] - BED["y0"]) / c
    i = np.floor(fx).astype(int); j = np.floor(fy).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < D.shape[1] - 1) & (j < D.shape[0] - 1)
    i = np.clip(i, 0, D.shape[1] - 2); j = np.clip(j, 0, D.shape[0] - 2)
    u, v = fx - i, fy - j
    d = (D[j, i] * (1 - u) * (1 - v) + D[j, i + 1] * u * (1 - v) + D[j + 1, i] * (1 - u) * v + D[j + 1, i + 1] * u * v)
    return np.where(ok, d, 0.0)


def ground_z(xy):
    """Generated walkable surface: 3DEP bare earth, lowered to the ESTIMATED river bed under water."""
    xy = np.asarray(xy, float)
    d = bed_depth(xy)
    if BED and len(xy):
        d = np.where(sh.contains_xy(BED["water"], xy[:, 0], xy[:, 1]), d, 0.0)   # never lower land beside the shore
    return dem.best(xy) - d


# ---------------------------------------------------------------- water surface (shared by water mesh + terrain)
WATER = {}


def set_water(w):
    WATER.clear()
    WATER.update(poly=w, edge=w.boundary)
    sh.prepare(w); sh.prepare(WATER["edge"])
    # Per-point distance to the entire 4C river dominates subset rebuilds. Index exact
    # edge segments, keeping the same strict 1 cm / 50 cm comparisons at the shore.
    segments = [np.stack((c[:-1], c[1:]), axis=1) for r in sh.get_parts(WATER["edge"])
                if len(c := np.asarray(r.coords)) > 1]
    WATER["index"] = sh.STRtree(sh.linestrings(np.concatenate(segments)) if segments else [])


def water_level(xy):
    """Visible water level: the hydro-flattened 3DEP surface at the vertex; within 0.5 m of the shoreline the
    minimum over +/-4 m (the 2 m DEM edge cell can be bank). NaN outside the water polygon."""
    xy = np.asarray(xy, float)
    out = np.full(len(xy), np.nan)
    if not WATER or not len(xy):
        return out
    pts = sh.points(xy[:, 0], xy[:, 1])
    tree = WATER["index"]
    ip, seg = tree.query(pts, predicate="dwithin", distance=0.5)
    dist = np.full(len(pts), np.inf)
    np.minimum.at(dist, ip, sh.distance(tree.geometries[seg], pts[ip]))
    inside = sh.contains(WATER["poly"], pts) | (dist < 0.01)
    if not inside.any():
        return out
    q = xy[inside]
    z = dem.best(q)
    near_edge = dist[inside] < 0.5
    if near_edge.any():
        off = np.array([[0, 0], [4, 0], [-4, 0], [0, 4], [0, -4]])
        zm = np.nanmin(np.stack([dem.best(q[near_edge] + o) for o in off]), axis=0)
        z[near_edge] = zm
    out[inside] = z
    return out


def surface_z(xy):
    """Walkable terrain z: ground_z, kept >= 0.1 m below the visible water level wherever the vertex is wet
    (so no terrain pokes through the water between shared lattice vertices)."""
    z = ground_z(xy)
    wl = water_level(xy)
    return np.where(np.isfinite(wl), np.minimum(z, wl - 0.1), z)


# ---------------------------------------------------------------- terrain
class StreetTie:
    """Preserve the complete 2B continuation and interpolate its long outer edges."""
    def __init__(self):
        from protect import mesh_polys, lin_to_local
        ext = next(m for m in read_json(ROOT / "Art/MarketSquare-2B.json")["meshes"] if m["name"] == "SM_RoadExtension")
        v = np.array(ext["vertices"], float)
        self.mask = mesh_polys(v, ext["faces"])
        f = np.array(ext["faces"])
        idx = np.stack([f, np.roll(f, 1, axis=1)], axis=2).reshape(-1, 2)
        self.edges = np.c_[lin_to_local(v), v[:, 2]][idx]
        self.index = sh.STRtree(sh.linestrings(self.edges[:, :, :2]))
        self.extent = self.mask.buffer(11).envelope

    def fit(self, xy, z):
        # Estimate a 10 m blend outside the preserved continuation. Use the same
        # interpolation at road ends and terrain vertices, across all four origin tiles.
        (ip, ie), d = self.index.query_nearest(sh.points(xy), max_distance=10, return_distance=True, all_matches=False)
        a, b = self.edges[ie, 0], self.edges[ie, 1]
        vec = b[:, :2] - a[:, :2]
        u = np.clip(((xy[ip] - a[:, :2]) * vec).sum(1) / np.maximum((vec ** 2).sum(1), 1e-12), 0, 1)
        target = a[:, 2] + u * (b[:, 2] - a[:, 2])
        out = z.copy()
        out[ip] = target + (d / 10) * (z[ip] - target)
        return out


def terrain(tiles, play, near, far, protect_mask, seam, diag, tie=None):
    """Shared lattice: 10 m (playable/near), 20 m (far). Tile edges share exact lattice samples; far/near
    transitions get 3 m skirts. Cells under authored ground are clipped to the authored edge (seam).
    Cells crossing the river shoreline are split at the shoreline (no terrain stripes through the water)."""
    seam_xy = np.array([[p["x"], p["y"]] for p in seam]) if seam else np.zeros((0, 2))
    seam_z = np.array([p["z"] for p in seam]) if seam else np.zeros(0)
    stats = defaultdict(int)
    for key, box in sorted(tiles.items()):
        fine = box.intersects(play) or box.intersects(near)
        step = tile_step(box, play, near, far)
        x0, y0, x1, y1 = box.bounds
        xs = np.arange(x0, x1 + 0.01, step); ys = np.arange(y0, y1 + 0.01, step)
        X, Y = np.meshgrid(xs, ys)
        grid = np.stack([X, Y], -1).reshape(-1, 2)
        Z = surface_z(grid)
        if tie and box.intersects(tie.extent):
            Z = tie.fit(grid, Z)
        Z = Z.reshape(X.shape)
        wet_tile = bool(WATER) and WATER["poly"].intersects(box)
        if np.isnan(Z).any():
            stats["nan_samples"] += int(np.isnan(Z).sum())
            if fine:
                stats["nan_samples_fine"] += int(np.isnan(Z).sum())
            Z = np.where(np.isnan(Z), np.nanmedian(Z) if np.isfinite(Z).any() else 0.0, Z)
        mb = MeshBuf(f"GB_Terrain_{key}", "terrain" if fine else "terrain_far", collision=True)
        mb.begin(f"terrain:{key}", source="USGS 3DEP 2m/4m export", lattice_m=step)
        bed = MeshBuf(f"GB_RiverBed_{key}", "riverbed", collision=True)
        bed.begin(f"riverbed:{key}", source="ESTIMATED river bed (owner D3): depth below the 3DEP hydro-flattened surface = "
                  "min(max, 0.25 + 0.06 x distance to shore), max 1.0 m rapids / 2.5 m; NOT bathymetry", lattice_m=step)
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                cell = sh.box(xs[i], ys[j], xs[i + 1], ys[j + 1])
                corners = [(xs[i], ys[j], Z[j, i]), (xs[i + 1], ys[j], Z[j, i + 1]), (xs[i + 1], ys[j + 1], Z[j + 1, i + 1]), (xs[i], ys[j + 1], Z[j + 1, i])]
                if protect_mask.intersects(cell):
                    rest = cell.difference(protect_mask)
                    stats["seam_cells"] += 1
                    if rest.is_empty:
                        stats["cells_under_authored"] += 1
                        continue
                    for t in tri_poly(rest):
                        pts = []
                        for (x, y) in t:
                            q = np.array([[x, y]])
                            z = float(tie.fit(q, surface_z(q))[0]) if tie else float(surface_z(q)[0])
                            if len(seam_xy):
                                d = np.hypot(seam_xy[:, 0] - x, seam_xy[:, 1] - y)
                                k = int(d.argmin())
                                if d[k] < 0.6:
                                    z = float(seam_z[k]); stats["seam_vertices_shared"] += 1
                            pts.append((x, y, z))
                        mb.tri(*up(pts))
                    continue
                if wet_tile and WATER["edge"].intersects(cell):
                    # shore cell: split at the shoreline; every vertex uses the same surface rule as the lattice
                    parts = [(bed, cell.intersection(WATER["poly"])), (mb, cell.difference(WATER["poly"]))]
                    tw = [(dst, t) for dst, p in parts if not p.is_empty for g in sh.get_parts(p)
                          if g.geom_type == "Polygon" and g.area > 1e-6 for t in tri_poly(g)]
                    if tw:
                        xy = np.array([v for _, t in tw for v in t], float)
                        zz = surface_z(xy)
                        for k, (dst, t) in enumerate(tw):
                            dst.tri(*up([(t[q][0], t[q][1], float(zz[3 * k + q])) for q in range(3)]))
                        stats["shore_cells_split"] += 1
                        continue
                a, b, c, d = corners
                dst = bed if (wet_tile and WATER["poly"].contains(cell)) else mb
                dst.tri(a, b, c); dst.tri(a, c, d)
                stats["cells"] += 1
        # skirts where a fine tile borders a coarse one (and on all coarse tile edges, cheap)
        if not fine:
            for (ax, ay, az), (bx, by, bz) in edge_pairs(xs, ys, Z):
                mb.tri((ax, ay, az), (bx, by, bz - 3), (bx, by, bz)); mb.tri((ax, ay, az), (ax, ay, az - 3), (bx, by, bz - 3))
                stats["skirt_quads"] += 1
        mb.end(); bed.end()
        if mb.f:
            yield key, mb
        if bed.f:
            stats["riverbed_tiles"] += 1
            yield key, bed
    diag["terrain"] = dict(stats)


def tile_step(box, play, near, far):
    return 10.0 if (box.intersects(play) or box.intersects(near)) else 20.0 if box.intersects(far) else 50.0


def edge_pairs(xs, ys, Z):
    n, m = len(ys), len(xs)
    for i in range(m - 1):
        yield (xs[i], ys[0], Z[0, i]), (xs[i + 1], ys[0], Z[0, i + 1])
        yield (xs[i + 1], ys[-1], Z[-1, i + 1]), (xs[i], ys[-1], Z[-1, i])
    for j in range(n - 1):
        yield (xs[0], ys[j + 1], Z[j + 1, 0]), (xs[0], ys[j], Z[j, 0])
        yield (xs[-1], ys[j], Z[j, -1]), (xs[-1], ys[j + 1], Z[j + 1, -1])


def lattice_z(xy, step=10.0):
    """Height of the generated terrain surface itself (same lattice + same diagonal split as terrain())."""
    xy = np.asarray(xy, float)
    i = np.floor(xy[:, 0] / step); j = np.floor(xy[:, 1] / step)
    x0, y0 = i * step, j * step
    corners = np.stack([np.column_stack([x0, y0]), np.column_stack([x0 + step, y0]),
                        np.column_stack([x0 + step, y0 + step]), np.column_stack([x0, y0 + step])])
    za, zb, zc, zd = (surface_z(c) for c in corners)
    u = (xy[:, 0] - x0) / step; v = (xy[:, 1] - y0) / step
    # triangles (a,b,c) where u >= v and (a,c,d) where v > u
    z1 = za + u * (zb - za) + v * (zc - zb)
    z2 = za + u * (zc - zd) + v * (zd - za)
    return np.where(u >= v, z1, z2)


# ---------------------------------------------------------------- linear features
def width_of(r):
    pw = r.get("pw")
    lanes = r.get("lanes") or 2
    if pw and 12 <= pw <= 100:
        # cap pavement width at lanes x 3.6 m + 3 m (parking/shoulder); VDOT_PWM can include medians
        return min(pw * 0.3048, max(lanes, 2) * 3.6 + 3.0), "VDOT_PWM ft, capped by lanes (estimate)"
    return max(5.0, lanes * 3.3), "lanes x 3.3 m (estimate)"


DECKS = []   # (line, ss, zz) of every bridge profile, for exit blockers
DECK_POLYS = []   # deck ribbons (for parapets / width checks)


def deck_surface_z(rec, xy):
    """Modelled deck height at xy for a recorded deck ribbon (same rule as drape_ribbon)."""
    xy = np.asarray(xy, float)
    s = sh.line_locate_point(rec["line"], sh.points(xy[:, 0], xy[:, 1]))
    g = np.maximum(lattice_z(xy, rec["step"]), dem.best(xy)) + rec["offset"]
    ss = rec["ss"]
    return np.where((s >= ss[0]) & (s <= ss[-1]), np.maximum(np.interp(s, ss, rec["zz"]), g), g)


def parapet_edge(decks, xy, profile, seen):
    """Only one profile can claim a section, at the emitted deck vertices.

    A road/rail may have a river profile and several grade-separated runs. Outside
    its run, a profile returns bare ground, which can still stand above the bed.
    """
    key = tuple((round(x, 3), round(y, 3)) for x, y in xy)
    edge = tuple(sorted(key))
    if edge in seen:
        return None
    actual = np.array([decks.get(p, np.nan) for p in key])
    if not np.all(np.abs(actual - profile) <= .002):
        return None
    seen.add(edge)
    return actual


@lru_cache(maxsize=1)
def deck_margin(river):
    # The same source polygon is used by all bridge and approach segments.
    return river.buffer(5)


def deck_profile(line, river, offset, step):
    """Deck height profile along a centreline that crosses water.

    Preferred: 3DEP 2022 LiDAR returns over the structure (class 17 bridge deck if present, else non-ground,
    non-vegetation returns > 3 m above bare earth) within 4 m of the centreline, upper-cluster median per 10 m bin.
    Land ends of the segment are tied to the terrain lattice so the ribbon meets the approaches.
    Fallback: linear between DEM heights 40 m landward of each water edge (ESTIMATE)."""
    L = line.length
    anchors = []
    for s in (0.0, L):
        p = line.interpolate(s)
        if not deck_margin(river).contains(p):
            xy = np.array([[p.x, p.y]])
            anchors.append((s, float(max(lattice_z(xy, step)[0], dem.best(xy)[0])) + offset))
    lid = []
    a, _ = load_ept()
    if a is not None:
        x0, y0, x1, y1 = line.buffer(4).bounds
        bb = a[(a[:, 0] > x0) & (a[:, 0] < x1) & (a[:, 1] > y0) & (a[:, 1] < y1)]
        cand = bb[sh.contains_xy(line.buffer(4), bb[:, 0], bb[:, 1])] if len(bb) else bb
        if len(cand):
            cand = cand[~np.isin(cand[:, 3], [2, 3, 4, 5, 7, 9, 18])]
        if len(cand):
            g = dem.best(cand[:, :2])
            cand = cand[np.isfinite(g) & (cand[:, 2] > g + 3)]
            use17 = (cand[:, 3] == 17).sum() >= 5
            if use17:
                cand = cand[cand[:, 3] == 17]   # classified bridge deck: plain median
        if len(cand):
            s = sh.line_locate_point(line, sh.points(cand[:, 0], cand[:, 1]))
            for b0 in np.arange(0, L, 10.0):
                m = (s >= b0) & (s < b0 + 10)
                if m.sum() >= 2:
                    zb = cand[m, 2]
                    if not use17:
                        zb = zb[zb >= np.percentile(zb, 40)]   # unclassified: upper cluster
                    lid.append([min(L, b0 + 5), float(np.median(zb)) + 0.05])
    if len(lid) >= 2:
        z = np.array([v for _, v in lid])
        med = np.array([np.median(z[max(0, k - 2):k + 3]) for k in range(len(z))])
        keep = np.abs(z - med) < 2.0
        lid = [p for p, k in zip(lid, keep) if k]
    if len(lid) >= 2:
        # Keep only the run of deck bins that belongs to THIS structure: contiguous bins (gaps <= 20 m) overlapping
        # the wet span (+/-10 m), or - for approach segments with no water - touching a segment end (the joint shared
        # with the river deck). Other class-17 returns along long lines are overpasses crossing above (e.g. a road
        # over the CSX track 680-800 m from the river) and must not lift the ribbon.
        ls = np.array([p[0] for p in lid])
        runs, cur = [], [0]
        for k in range(1, len(ls)):
            if ls[k] - ls[k - 1] <= 20.0:
                cur.append(k)
            else:
                runs.append(cur); cur = [k]
        runs.append(cur)
        wet = line.intersection(river)
        ws = [line.project(sh.Point(c)) for w in sh.get_parts(wet) if w.geom_type == "LineString" and not w.is_empty
              for c in (w.coords[0], w.coords[-1])]
        if ws:
            w0, w1 = min(ws) - 10.0, max(ws) + 10.0
            runs = [r for r in runs if ls[r[-1]] >= w0 and ls[r[0]] <= w1]
        else:
            runs = [r for r in runs if ls[r[0]] <= 10.0 or ls[r[-1]] >= L - 10.0]
        lid = [lid[k] for r in runs for k in r]
    if len(lid) >= 2:
        # tie an end to the ground only where the deck has come down (no elevated deck bin within 10 m of that end);
        # where the deck continues into the next segment (approach spans) the profile stays on the LiDAR deck.
        # Beyond the deck run the ribbon follows the ground (profile range = run +/- 10 m, ground anchors there).
        ls = [p[0] for p in lid]
        lo, hi = max(0.0, min(ls) - 10.0), min(L, max(ls) + 10.0)
        # an end anchor is also kept where the nearest deck bin is within 1.5 m of it (the deck has come down to an
        # at-grade joint): the ribbon then meets the street instead of leaving a ~1 m step
        anchors = [(s, z) for s, z in anchors if lo <= s <= hi and
                   (min(abs(s - v) for v in ls) > 10.0 or abs(lid[int(np.argmin([abs(s - v) for v in ls]))][1] - z) < 1.5)]
        # bins within 5 m of a kept ground anchor are dropped (no duplicate-s discontinuity; ramp to the joint)
        lid = [p for p in lid if all(abs(p[0] - s) >= 5.0 for s, _ in anchors)] or lid
        for sb in (lo, hi):
            if 0.0 < sb < L and min(abs(sb - s) for s, _ in anchors + [tuple(p) for p in lid]) > 1e-6:
                p = line.interpolate(sb)
                xy = np.array([[p.x, p.y]])
                anchors.append((sb, float(max(lattice_z(xy, step)[0], dem.best(xy)[0])) + offset))
        pts = sorted(anchors + [tuple(p) for p in lid])
        # deck continues through a segment end (approach / next span): hold the end bin level to the end
        if pts[0][0] > 0.0 and lo == 0.0:
            pts.insert(0, (0.0, pts[0][1]))
        if pts[-1][0] < L and hi == L:
            pts.append((L, pts[-1][1]))
        src = f"3DEP LiDAR deck returns ({len(lid)} x 10 m bins)"
    else:
        pts = []
        for piece in sh.get_parts(line.difference(deck_margin(river))):
            if piece.length < 3:
                continue
            for c in (piece.coords[0], piece.coords[-1]):
                sc = line.project(sh.Point(c))
                landward = 1.0 if line.interpolate(min(L, sc + 1)).distance(river) > line.interpolate(max(0, sc - 1)).distance(river) else -1.0
                sa = float(np.clip(sc + 40.0 * landward, 0, L))
                p = line.interpolate(sa)
                pts.append((sc, float(dem.best(np.array([[p.x, p.y]]))[0]) + 0.6))
        pts = sorted(set(pts))
        src = "linear between DEM 40 m landward of each water edge (ESTIMATE)" if len(pts) >= 2 else "UNRESOLVED (no LiDAR, no abutments)"
    if not pts:
        return None, src, 0
    ss, zz = zip(*pts)
    DECKS.append((line, np.array(ss), np.array(zz)))
    return (np.array(ss), np.array(zz)), src, len(lid)


def deck_z_at(pt, tol=30.0):
    best = None
    for line, ss, zz in DECKS:
        d = line.distance(pt)
        sp = line.project(pt)
        if d < tol and ss[0] - 5.0 <= sp <= ss[-1] + 5.0 and (best is None or d < best[0]):
            best = (d, float(np.interp(sp, ss, zz)))
    return None if best is None else best[1]


def approach_decks(roads, river):
    """Bridge approach segments (no water underneath) that continue a river-bridge deck: share an endpoint with
    a deck segment, carry class-17 returns (within 4 m) in every 10 m bin of the first 20 m from the shared end,
    and the LiDAR deck at the shared end lies > 2 m above bare earth. A segment may run on past the abutment onto
    ground; deck_profile then follows LiDAR bins and falls back to ground where the returns stop. Roads passing
    UNDER a bridge do not share its endpoints and fail the run test."""
    import bridges as brm
    deck = {r["id"] for r in roads if river.intersects(r["geom"])}
    ends = {}
    for r in roads:
        for c in (r["geom"].coords[0], r["geom"].coords[-1]):
            ends.setdefault((round(c[0], 0), round(c[1], 0)), []).append(r["id"])
    by_id = {r["id"]: r for r in roads}
    added = {}
    for _ in range(3):
        new = set()
        for rid in sorted(deck | set(added)):
            g = by_id[rid]["geom"]
            for c in (g.coords[0], g.coords[-1]):
                for nid in ends.get((round(c[0], 0), round(c[1], 0)), []):
                    if nid in deck or nid in added or nid in new:
                        continue
                    ng = by_id[nid]["geom"]
                    a, s, _ = brm.near_line(ng, 4.0)
                    nb = max(1, int(np.ceil(ng.length / 10)))
                    cov = len(set((s // 10).astype(int))) / nb if len(s) else 0.0
                    pe = sh.Point(c)
                    s0 = ng.project(pe)
                    run = set((np.abs(s - s0) // 10).astype(int)) if len(s) else set()
                    if not {0, 1} <= run or ng.length < 20:
                        continue
                    close = a[np.hypot(a[:, 0] - pe.x, a[:, 1] - pe.y) < 10] if len(a) else a
                    if not len(close) or float(np.median(close[:, 2]) - dem.best(np.array([[pe.x, pe.y]]))[0]) < 2.0:
                        continue
                    new.add(nid)
                    added[nid] = dict(id=nid, name=by_id[nid]["name"], class17_bin_coverage=round(cov, 2), continues=rid)
        if not new:
            break
    return added


GRADE = {}   # stream B2: grade-separation deck profiles per segment oid (bridges.grade_profiles)
UNDER = set()


def drape_ribbon(mb, oid, poly, line, river, offset, meta, bridges_out, step=10.0, force_deck=False, tie=None):
    start = len(DECK_POLYS)
    if oid in UNDER and mb.kind == "road" and not (force_deck or river.intersects(line) or oid in GRADE):
        # A single triangle spanning both banks can float over the bottom of a cut.
        # Constrain the lower road surface along its centreline without widening it.
        left = line.buffer(2 * meta["width_m"], single_sided=True)
        tris = [t for side in (poly.intersection(left), poly.difference(left))
                for t in tri_poly(sh.segmentize(side, 1.0))]
    else:
        tris = tri_poly(sh.segmentize(poly, 5.0))
    if not tris:
        return
    on_water = river.intersects(line) or force_deck
    deck = None
    if on_water:
        deck, src, nbins = deck_profile(line, river, offset, step)
        bridges_out.append(dict(id=oid, name=meta.get("name"), deck=src, lidar_bins=nbins,
                                deck_max_m=round(float(max(deck[1])), 2) if deck else None,
                                span_m=round(line.intersection(river).length, 1)))
    grade = GRADE.get(oid, [])
    gmeta = {"grade_deck": [p["src"] for p in grade]} if grade else {}
    mb.begin(oid, **meta, bridge=bool(on_water), **({"deck_src": src} if on_water else {}), **gmeta)
    allxy = np.vstack(tris)
    ground = np.maximum(lattice_z(allxy, step), dem.best(allxy)) + offset
    if tie and tie.extent.intersects(poly):
        ground = tie.fit(allxy, ground)
    s = sh.line_locate_point(line, sh.points(allxy[:, 0], allxy[:, 1])) if (deck or grade) else None
    covered = np.zeros(len(allxy), bool)
    zs = ground
    if deck:
        ss, zz = deck
        inr = (s >= ss[0]) & (s <= ss[-1])   # deck profile applies over its own run only; ground elsewhere
        zs = np.where(inr, np.maximum(np.interp(s, ss, zz), ground), ground)
        covered = inr
        DECK_POLYS.append(dict(id=oid, poly=poly, line=line, ss=ss, zz=zz, offset=offset, step=step, kind=mb.kind))
    for gp in grade:
        # grade-separation deck (overpass / rail viaduct) outside any river-deck run; river decks take precedence
        ing = (s >= gp["ss"][0]) & (s <= gp["ss"][-1]) & ~covered
        if not ing.any():
            continue
        zs = np.where(ing, np.maximum(np.interp(s, gp["ss"], gp["zz"]), ground), zs)
        covered = covered | ing
        # the record used for fascia/parapets/piers/blockers keeps only the parts outside the river-deck run, split into
        # contiguous pieces (no duplicate structure where both profiles overlap)
        keep = np.ones(len(gp["ss"]), bool) if not deck else (gp["ss"] < deck[0][0]) | (gp["ss"] > deck[0][-1])
        idx = np.where(keep)[0]
        for grp in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1) if len(idx) else []:
            if len(grp) >= 2:
                DECK_POLYS.append(dict(id=oid, poly=poly, line=line, ss=gp["ss"][grp], zz=gp["zz"][grp], offset=offset, step=step,
                                       kind=mb.kind, grade=True))
    for k, t in enumerate(tris):
        mb.tri(*up([(t[q][0], t[q][1], float(zs[3 * k + q])) for q in range(3)]))
    mb.end()
    if len(DECK_POLYS) > start:
        # Keep exactly the rounded emitted triangles, including for off-tile owners.
        faces = mb.f[mb.objects[-1]["face_start"]:]
        deck_tri = np.array([[mb.v[i] for i in f] for f in faces])
        for rec in DECK_POLYS[start:]:
            rec["tri"] = deck_tri


def tile_key(x, y):
    return f"{int(np.floor(x / TILE)):+03d}_{int(np.floor(y / TILE)):+03d}"


# ---------------------------------------------------------------- buildings
_EPT = {}


def load_ept():
    """Merge sparse samples: denser playable-only sample inside the playable draft, wider sample elsewhere."""
    if "a" in _EPT:
        return _EPT["a"], _EPT["src"]
    wide = SAMPLES / "ept_d8_7.npy"
    dense = SAMPLES / "ept_d9_0_play.npy"
    if not wide.exists():
        _EPT["a"], _EPT["src"] = None, []
        return None, []
    a = np.load(wide); src = [wide.name]
    # dense playable samples per survey (column 4 = survey tag 2/3): d9_0 is dense for survey 2, d0_9 for survey 3.
    # Inside the playable area each survey's points come from its dense file when present, else from the wide file.
    if dense.exists():
        play = shape(next(f for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]
                          if f["properties"]["name"] == "playable_draft")["geometry"]).buffer(20)
        parts = [a[~sh.contains_xy(play, a[:, 0], a[:, 1])]]
        for tag, f in ((2, dense), (3, SAMPLES / "ept_d0_9_play.npy")):
            if f.exists():
                d = np.load(f); d = d[d[:, 4] == tag]; src.append(f.name)
            else:
                d = a[a[:, 4] == tag]
            parts.append(d[sh.contains_xy(play, d[:, 0], d[:, 1])])
        a = np.vstack(parts)
    # dense sample around the I-95 river bridges (scenery): replaces the wide sample inside its region
    i95 = SAMPLES / "ept_d10_10_i95.npy"
    if i95.exists():
        import ept
        reg = ept.region("i95")
        d = np.load(i95)
        a = np.vstack([a[~sh.contains_xy(reg, a[:, 0], a[:, 1])], d[sh.contains_xy(reg, d[:, 0], d[:, 1])]])
        src.append(i95.name)
    _EPT["a"], _EPT["src"] = a, src
    return a, src


def roof_heights(blds, diag, subset=None):
    """EPT sparse-level roof estimates (context.py rule adapted) where available."""
    a, src = load_ept()
    if a is None:
        diag["lidar"] = "no sparse EPT sample - lidar heights unavailable"
        return {}
    diag["lidar"] = dict(files=src, points=int(len(a)))
    ids = [i for i, b in enumerate(blds)
           if subset is None or (not b["geom"].is_empty and tile_key(*b["geom"].centroid.coords[0]) in subset)]
    tree = sh.STRtree([blds[i]["geom"] for i in ids])
    if subset is not None:
        if not ids:
            return {}
        x, y, u, v = sh.total_bounds(tree.geometries)
    res = {}
    groups = defaultdict(list)
    # Avoid allocating tens of millions of GEOS Point objects simultaneously.
    # Retain original EPT order within each building.
    for base in range(0, len(a), 200_000):
        xy = a[base:base + 200_000, :2]
        src = np.arange(len(xy))
        if subset is not None:
            keep = (xy[:, 0] >= x) & (xy[:, 0] <= u) & (xy[:, 1] >= y) & (xy[:, 1] <= v)
            src = src[keep]
        idx_pt, idx_b = tree.query(sh.points(xy[src]), predicate="within")
        for ip, ib in zip(src[idx_pt] + base, idx_b):
            groups[ids[ib]].append(ip)
    for ib, ips in groups.items():
        sel = a[ips]
        res[ib] = sel
    return res


def building_height(b, base, pts, ovt, i):
    area = b["geom"].area
    if pts is not None and len(pts):
        z, cls = pts[:, 2], pts[:, 3]
        roof = (cls != 2) & (cls != 9) & (z > base + 2.5)
        n = int(roof.sum())
        need = max(6, 0.03 * area)
        if n >= need:
            zr = z[roof]
            spread = float(np.percentile(zr, 90) - np.percentile(zr, 30))
            isveg = np.isin(cls[roof], [3, 4, 5])
            veg = int(isveg.sum())
            top = float(np.percentile(zr, 60))
            flag = "lidar_sparse"
            if veg > 0.5 * n:
                # stream B2: canopy over the roof. The vegetation returns measure the tree, not the building; use the
                # non-vegetation roof returns when there are enough, else fall through to Overture / the 4/8 m fallback.
                nv = zr[~isveg]
                if len(nv) >= max(3, 0.5 * need):
                    return float(np.percentile(nv, 60)) - base, "lidar_mixed_check", n
            else:
                if spread > 8:
                    flag = "lidar_mixed_check"   # mixed roofs: provisional
                return top - base, flag, n
    if ovt is not None:
        h, nf = ovt
        if h:
            return float(h), "overture_osm_height (ODbL ref)", 0
        if nf:
            return float(nf) * 3.2 + 1.0, "overture_osm_floors (ODbL ref)", 0
    return (4.0 if area < 100 else 8.0), "fallback_4_8m (provisional)", 0


def overture_heights(blds):
    try:
        import overture
        from shapely import wkb
        t = overture.table("building", ["height", "num_floors", "geometry"])
    except Exception:
        return {}
    gs, hs = [], []
    for g, h, nf in zip(t.column("geometry"), t.column("height").to_pylist(), t.column("num_floors").to_pylist()):
        if h is None and nf is None:
            continue
        gg = sh.transform(wkb.loads(g.as_py()), lambda a: common.to_local(a))
        gs.append(gg if gg.is_valid else sh.make_valid(gg)); hs.append((h, nf))
    tree = sh.STRtree(gs)
    out = {}
    cents = np.array([b["geom"].representative_point() for b in blds], dtype=object)
    ib, io = tree.query(cents, predicate="within")
    for i, j in zip(ib, io):
        out[int(i)] = hs[j]
    return out


def mass_parts(geom, simplify):
    """Preserve existing >=4 m² simplified parts and rescue qualifying raw parts."""
    for part in sh.get_parts(geom):
        if part.geom_type != "Polygon":
            continue
        poly = part.simplify(simplify, preserve_topology=True)
        if poly.area >= 4:
            yield poly
        elif part.area >= 4:
            yield part


def extrude(mb, parts, base, top):
    for poly in parts:
        poly = sh.orient_polygons(poly) if hasattr(sh, "orient_polygons") else sh.geometry.polygon.orient(poly)
        for ring in [poly.exterior, *poly.interiors]:
            c = np.asarray(ring.coords)
            for k in range(len(c) - 1):
                (ax, ay), (bx, by) = c[k], c[k + 1]
                mb.tri((ax, ay, base), (bx, by, base), (bx, by, top)); mb.tri((ax, ay, base), (bx, by, top), (ax, ay, top))
        for t in tri_poly(poly):
            mb.tri(*up([(x, y, top) for x, y in t]))


def building_batch(batches, key, kind, zone):
    collision = zone == "play"
    mk = key, kind, collision
    if mk not in batches:
        suffix = ("_Prov" if kind == "building_provisional" else "") + ("" if collision else "_Scenery")
        batches[mk] = MeshBuf(f"GB_Buildings{suffix}_{key}", kind, collision=collision)
    return batches[mk]


def wall(mb, pts, lo, hi):
    for a, b in zip(pts, pts[1:]):
        mb.tri((*a, lo), (*b, lo), (*b, hi))
        mb.tri((*a, lo), (*b, hi), (*a, hi))


def exit_lines(edge, point, source_ids, corridors):
    """Follow the playable perimeter, including grouped carriageways and oblique ribbons."""
    masks = [p.buffer(1) for oid, (_, p, _) in corridors.items() if oid.split(":")[1] in source_ids]
    cut = edge.intersection(sh.union_all([point.buffer(12), *masks]))
    return [g for g in sh.get_parts(cut) if g.geom_type == "LineString" and g.length > .001 and g.distance(point) < 35]


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT / "greybox"), help="output folder (pipeline.py passes a staging folder)")
    ap.add_argument("--only-tiles", default="", help="comma list of tile keys (debug)")
    ap.add_argument("--overrides", default=str(OUT / "greybox_overrides.json"))
    args = ap.parse_args()
    out = Path(args.out)
    if out.resolve() == (common.BASE / "greybox").resolve():
        # the accepted world is only replaced through `pipeline.py build --baseline` (staging folder + swap)
        raise SystemExit("refusing to write the accepted Saved/phase4c/greybox directly; use pipeline.py build --out NAME")
    prev = out / "manifest.json"
    if args.only_tiles and prev.exists() and not read_json(prev).get("partial"):
        # a subset run removes every other tile from its folder; never let it overwrite a full build.
        # Use `python tools/phase4c/pipeline.py tiles ...` to rebuild tiles inside a full build.
        raise SystemExit(f"refusing --only-tiles into {out}: it holds a full build (use pipeline.py tiles)")
    (out / "tiles").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    diag = {}
    bd, sc, own = load_regions()
    play, near, far = bd["playable_draft"], sc["scenery_near"], sc["scenery_far"]
    river = bd["river_nhd"]
    river_full, rapids = river_water(bd)
    world = sh.union_all([play, near, far])
    # Owner D4 (13 Dec 2026): Market Square block AND streets stay fixed, incl. the legacy 2B street continuation
    # (SM_RoadExtension). Generated content never overlaps these; the old provisional 60 m reserve is retired and
    # generated buildings replace the 2B placeholder silhouettes.
    tie = StreetTie()
    # The legacy ownership inventory subtracts a half-metre overlap allowance for
    # reporting. The retained geometry extends all the way to each street junction.
    protect_ground = sh.union_all([own["visible_ground_authored"], tie.mask]).buffer(0)
    authored_bld = own["visible_buildings_authored"].buffer(0)
    fixed = sh.union_all([protect_ground, authored_bld]).buffer(0)
    sh.prepare(protect_ground)
    sh.prepare(fixed)
    ring = own["pilot_ring"]
    seam_j = read_json(OUT / "protect/seam.json")
    seam = seam_j["vertices"] + seam_j.get("legacy_street_vertices", [])
    diag["river_bed"] = dict(BED_RULE, **build_bed(river_full, rapids, world.buffer(300)))
    overrides = read_json(args.overrides) if Path(args.overrides).exists() else {}
    from grid import WORLD
    x0, y0, x1, y1 = WORLD   # whole modelled DEM: tiles outside the scenery get 50 m backdrop terrain (no holes)
    tiles = {}
    for i in range(int(np.floor(x0 / TILE)), int(np.ceil(x1 / TILE))):
        for j in range(int(np.floor(y0 / TILE)), int(np.ceil(y1 / TILE))):
            tiles[f"{i:+03d}_{j:+03d}"] = sh.box(i * TILE, j * TILE, (i + 1) * TILE, (j + 1) * TILE)
    all_keys = set(tiles)
    if args.only_tiles:
        tiles = {k: v for k, v in tiles.items() if k in args.only_tiles.split(",")}
    meshes = defaultdict(list)
    water_all = river_full.intersection(world.buffer(200))
    set_water(water_all)
    for key, mb in terrain(tiles, play, near, far, protect_ground, seam, diag, tie):
        meshes[key].append(mb)

    # Water (river) per tile on the terrain lattice: level = hydro-flattened 3DEP surface at each vertex (water_level),
    # +0.05 m; terrain below it is >= 0.15 m lower at every shared vertex.
    for key, box in sorted(tiles.items()):
        w = water_all.intersection(box)
        if w.is_empty:
            continue
        step = tile_step(box, play, near, far)
        mb = MeshBuf(f"GB_Water_{key}", "water", collision=False)
        mb.begin(f"water:{key}", source="USGS NHD Area FTYPE 460/431 (playable reach refined to 3DEP shoreline); level = 3DEP hydro-flattened surface",
                 visual_only=True, note="surface only: no collision; players walk on the ESTIMATED bed below (owner D3)")
        x0, y0, x1, y1 = box.bounds
        tw = []
        for gx in np.arange(x0, x1 - 0.01, step):
            for gy in np.arange(y0, y1 - 0.01, step):
                cell = sh.box(gx, gy, gx + step, gy + step)
                if not w.intersects(cell):
                    continue
                part = cell.intersection(w)
                for g in sh.get_parts(part):
                    if g.geom_type == "Polygon" and g.area > 1e-6:
                        if abs(g.area - step * step) < 1e-6:
                            a, b, c, d = (gx, gy), (gx + step, gy), (gx + step, gy + step), (gx, gy + step)
                            tw += [(a, b, c), (a, c, d)]
                        else:
                            tw += tri_poly(g)
        if tw:
            xy = np.array([v for t in tw for v in t], float)
            zz = water_level(xy)
            zz = np.where(np.isfinite(zz), zz, np.nanmin(np.stack([dem.best(xy + o) for o in ([0, 0], [4, 0], [-4, 0], [0, 4], [0, -4])]), axis=0))
            zz = np.where(np.isfinite(zz), zz, 0.0)
            for k, t in enumerate(tw):
                mb.tri(*up([(t[q][0], t[q][1], float(zz[3 * k + q]) + 0.05) for q in range(3)]))
        mb.end()
        if mb.f:
            meshes[key].append(mb)

    # Roads
    bridges_out = []
    roads = sorted(layers.roads(), key=lambda r: r["id"])
    rb = {}
    nroads = defaultdict(int)
    # roads never overlap the fixed Market Square streets (incl. legacy continuation) or authored buildings
    no_road = fixed.buffer(0.05)
    sh.prepare(no_road)
    import bridges as brm
    approach = approach_decks(roads, river_full)
    diag["bridge_approach_decks"] = sorted(approach.values(), key=lambda v: v["id"])
    # stream B2 (14 Dec 2026): overpasses, underpasses and rail viaducts from class-17 deck runs (bridges.GRADE_RULE)
    gprof, gcross, gstats = brm.grade_profiles(play, near, far, river_full)
    GRADE.clear(); GRADE.update(gprof)
    UNDER.clear(); UNDER.update(c["lower"] for c in gcross if c["decision"].startswith("over") and c["zone"] != "far")
    diag["grade_separations"] = dict(
        rule=brm.GRADE_RULE["rule"], stats=gstats, crossings=gcross,
        segment_decks={k: [dict(s0=round(float(p["ss"][0]), 1), s1=round(float(p["ss"][-1]), 1), z_max=round(float(max(p["zz"])), 2),
                                src=p["src"]) for p in v] for k, v in sorted(gprof.items())})
    bridge_lines = [r["geom"] for r in roads if river_full.intersects(r["geom"]) or r["id"] in approach]
    widths_out, corridors = [], {}
    for r in roads:
        g = r["geom"]
        mid = g.interpolate(0.5, normalized=True)
        zone = "play" if play.contains(mid) else "near" if near.contains(mid) else "far" if far.contains(mid) else None
        if zone is None and r["mtfcc"] in ("S1100", "S1100HOV", "S1200PRI") and g.intersects(far):
            zone = "far"   # long highway segments (e.g. I-95 NB / HOV over the river) whose midpoint lies beyond the scenery
        if zone is None or (zone == "far" and r["mtfcc"] not in ("S1100", "S1100HOV", "S1200PRI", "S1200LOC", "S1630")):
            continue
        w, wsrc = width_of(r)
        poly = g.buffer(w / 2, cap_style="flat")
        if river_full.intersects(g) or r["id"] in approach:
            # bridge: deck footprint from class-17 LiDAR offsets (twin carriageways split by nearest centreline)
            sd = brm.deck_sides(g, [o for o in bridge_lines if not o.equals(g)])
            if sd:
                poly = sh.union_all([g.buffer(sd["left_m"], cap_style="flat", single_sided=True),
                                     g.buffer(-sd["right_m"], cap_style="flat", single_sided=True)]).buffer(0)
                w, wsrc = sd["left_m"] + sd["right_m"], f"3DEP class-17 deck extent (left {sd['left_m']} m / right {sd['right_m']} m, {sd['returns']} returns)"
            widths_out.append(dict(id=f"VGIN_RCL:{r['id']}", name=r["name"], width_m=round(w, 2), src=wsrc, vgin_width_m=round(width_of(r)[0], 2)))
        if no_road.intersects(poly):
            poly = poly.difference(no_road)
            nroads["clipped_at_fixed_market_square"] += 1
        key = tile_key(mid.x, mid.y)
        oid = f"VGIN_RCL:{r['id']}"
        if key in all_keys:
            corridors[oid] = (g, poly, w / 2)
        if key not in tiles:
            if args.only_tiles and key in all_keys and (oid in GRADE or river_full.intersects(g) or r["id"] in approach):
                # subset builds: still profile every bridge/approach deck the full build has (mesh discarded) so
                # deck-dependent content in the selected tiles (fascia, trees kept off decks, blockers, parapets)
                # matches the full build
                drape_ribbon(MeshBuf("_deck_state_only", "road"), f"VGIN_RCL:{r['id']}", poly, g, river_full, 0.15,
                             dict(name=r["name"], width_m=round(w, 1), width_src=wsrc, zone=zone), bridges_out,
                             step=10.0 if zone in ("play", "near") else 20.0, force_deck=r["id"] in approach, tie=tie)
            continue
        if key not in rb:
            rb[key] = MeshBuf(f"GB_Roads_{key}", "road", collision=True)
        drape_ribbon(rb[key], f"VGIN_RCL:{r['id']}", poly, g, river_full, 0.15,
                     dict(name=r["name"], width_m=round(w, 1), width_src=wsrc, zone=zone), bridges_out,
                     step=10.0 if zone in ("play", "near") else 20.0, force_deck=r["id"] in approach, tie=tie)
        nroads[zone] += 1
    for key, mb in rb.items():
        meshes[key].append(mb)
    # Rail
    rlb = {}
    for r in sorted(layers.rail(), key=lambda r: r["id"]):
        g = r["geom"].intersection(world)
        if g.is_empty:
            continue
        parts = [p for p in sh.get_parts(g) if p.geom_type == "LineString" and p.length >= 5]
        for k_part, part in enumerate(parts):
            # stable unique ID: a line split by the world clip gets one ID per part (<id>:<k>, in clip order)
            oid = f"NTAD_NARN:{r['id']}" + (f":{k_part}" if len(parts) > 1 else "")
            mid = part.interpolate(0.5, normalized=True)
            key = tile_key(mid.x, mid.y)
            tr = max(1, int(r["props"].get("TRACKS") or 1))
            half = 2.5 + 2.0 * tr
            ribbon = part.buffer(half, cap_style="flat")
            if key in all_keys:
                corridors[oid] = (part, ribbon, half)
            if key not in tiles:
                if args.only_tiles and key in all_keys and (oid in GRADE or river_full.intersects(part)):
                    drape_ribbon(MeshBuf("_deck_state_only", "rail"), oid, ribbon,
                                 part, river_full, 0.35, dict(name=f"{r['props'].get('RROWNER1')} {tr} track(s)", tracks=tr), bridges_out,
                                 step=10.0 if (play.contains(mid) or near.contains(mid)) else 20.0)
                continue
            if key not in rlb:
                rlb[key] = MeshBuf(f"GB_Rail_{key}", "rail", collision=True)
            drape_ribbon(rlb[key], oid, ribbon, part, river_full, 0.35,
                         dict(name=f"{r['props'].get('RROWNER1')} {tr} track(s)", tracks=tr), bridges_out,
                         step=10.0 if (play.contains(mid) or near.contains(mid)) else 20.0)
    for key, mb in rlb.items():
        meshes[key].append(mb)

    # Buildings
    blds = sorted(layers.buildings(), key=lambda b: b["id"])
    fm = read_json(OUT / "protect/feature_map.json")
    fmap = {f["source_id"]: f["rule"] for f in fm}
    fmatch = {f["source_id"]: f.get("matches", []) for f in fm}
    gen_fp = {}
    lidar = roof_heights(blds, diag, tiles if args.only_tiles else None)
    ovt = overture_heights(blds)
    bstats = defaultdict(int)
    hsrc = defaultdict(lambda: defaultdict(int))
    bb = {}
    diag["excluded_small_footprints"] = []
    prov_list = []
    for i, b in enumerate(blds):
        c = b["geom"].centroid
        zone = "play" if play.contains(c) else "near" if near.contains(c) else "far" if far.contains(c) else None
        if zone is None:
            continue
        rule = fmap.get(b["id"], "")
        oid = f"VGIN:{b['id']}"
        ov = overrides.get(oid, {})
        if rule.startswith("SUPPRESS") or ov.get("suppress"):
            bstats["suppressed_authored"] += 1; continue
        if fixed.intersects(b["geom"]):
            # never over the fixed Market Square streets/buildings: clip; drop if most of the footprint is covered
            g2 = b["geom"].difference(fixed.buffer(0.2))
            if g2.area < 0.5 * b["geom"].area:
                bstats["skipped_over_fixed_market_square"] += 1; continue
            g2 = max(sh.get_parts(g2), key=lambda p: p.area) if g2.geom_type != "Polygon" else g2
            b = dict(b, geom=g2)
            bstats["clipped_at_fixed_market_square"] += 1
        key = tile_key(c.x, c.y)
        if key not in tiles:
            continue
        parts = list(mass_parts(b["geom"], 0.3 if zone == "play" else 1.0))
        if not parts:
            diag["excluded_small_footprints"].append(dict(id=oid, zone=zone, tile=key, area_m2=round(b["geom"].area, 6),
                                                         reason="no part >= 4 m2 before or after simplification"))
            bstats["excluded_small_" + zone] += 1
            continue
        coords = np.asarray(b["geom"].exterior.coords if b["geom"].geom_type == "Polygon" else sh.get_parts(b["geom"])[0].exterior.coords)
        zb = dem.best(np.vstack([coords[:-1], [[c.x, c.y]]]))
        base = float(np.nanmin(zb)) if np.isfinite(zb).any() else 0.0
        h, src, n = building_height(b, base, lidar.get(i), ovt.get(i), i)
        if "height" in ov:
            h, src = float(ov["height"]), "override"
        h = float(np.clip(h, 2.5, 120))
        hsrc[zone][src] += 1
        prov = src.startswith("fallback") or src == "lidar_mixed_check"
        kind = "building_provisional" if prov else "building"
        mb = building_batch(bb, key, kind, zone)
        mb.begin(oid, source=b["src"], height_m=round(h, 1), height_src=src, base_m=round(base - 0.3, 2), lidar_returns=n, zone=zone)
        extrude(mb, parts, base - 0.3, base + h)
        mb.end()
        gen_fp[oid] = b["geom"]
        bstats[zone] += 1
        if prov and zone == "play":
            prov_list.append(oid)
        if not mb.objects[-1]["face_count"]:
            raise ValueError(f"Building {oid} has no geometry")
    for (key, _, _), mb in sorted(bb.items()):
        meshes[key].append(mb)

    # Tree cover from sparse EPT vegetation returns (major cover only), 20 m cells.
    tstats = trees(meshes, tiles, play, near, far, fixed, blds, diag)

    # Barriers (collision only, invisible in game; magenta in diagnostics)
    exits = read_json(OUT / "boundary/exits.json")
    bar = MeshBuf("GB_Barriers", "barrier", visible=False, collision=True)
    edge = play.exterior
    segs = 0
    # Invisible perimeter. Use one continuous vertical range that encloses all DEM samples,
    # bed depths and deck profiles. This also seals oblique crossings between exit centres.
    from shapely.ops import substring
    grids = [dem.mosaic(c)["grid"] for c in (2, 4)]
    bottom = min(float(np.nanmin(g)) for g in grids) - BED_RULE["max_channel_m"] - 3
    top_z = max([float(np.nanmax(g)) for g in grids] + [float(max(r["zz"])) for r in DECK_POLYS]) + 5
    # outer edge + interior rings (opposite-bank land enclosed by the reach and a bridge approach, owner D1)
    for ri, ring_e in enumerate([play.exterior, *play.interiors]):
        ring_e = sh.LineString(ring_e.coords)
        step_e = 25.0 if ri == 0 else 10.0
        for s in np.arange(0, ring_e.length, step_e):
            seg = substring(ring_e, s, min(ring_e.length, s + step_e))
            bar.begin(f"edge:{int(s)}" if ri == 0 else f"edge_hole{ri}:{int(s)}", kind="edge_wall", height_m=round(top_z - bottom, 3))
            wall(bar, list(seg.coords), bottom, top_z)
            bar.end(); segs += 1
    blockers = []
    for e in exits:
        x, y = e["local_xy"]
        zg = float(dem.best(np.array([[x, y]]))[0])
        zd = deck_z_at(sh.Point(x, y)) if "bridge" in e["kind"] else None
        if zd is None:
            # stream B2: an exit on a grade-separation deck (overpass, ramp or mainline structure) blocks on the deck
            zg_dk = [float(deck_surface_z(r, np.array([[x, y]]))[0]) for r in DECK_POLYS
                     if r.get("grade") and r["poly"].distance(sh.Point(x, y)) < 3.0]
            zg_dk = [v for v in zg_dk if v - zg > 1.0]
            zd = max(zg_dk) if zg_dk else None
        z = zd if zd is not None else zg
        p = edge.interpolate(edge.project(sh.Point(x, y)))
        bar.begin(e["id"], kind="exit_blocker", exit_kind=e["kind"], height_m=round(top_z - bottom, 3), status="PROPOSED first pass",
                  z_ref="bridge deck profile" if zd is not None else "3DEP ground")
        for part in exit_lines(edge, p, e["source_ids"], corridors):
            wall(bar, list(part.coords), bottom, top_z)
        bar.end()
        blockers.append(dict(id=e["id"], kind=e["kind"], z_ground=round(zg, 2), z_blocker_base=round(z, 2),
                             z_ref="deck" if zd is not None else "ground"))
    # Under-deck walls: the ground beneath bridge approach decks beyond the far shore is scenery (owner D1);
    # a wall on the far water edge from below the bed up to 1.5 m under the deck (or ground + 3 m).
    ud = 0
    for part in sh.get_parts(bd.get("under_deck_walls", sh.GeometryCollection())):
        if part.geom_type != "LineString" or part.length < 1:
            continue
        pts = [part.interpolate(t) for t in np.append(np.arange(0, part.length, 10.0), part.length)]
        for a, b2 in zip(pts[:-1], pts[1:]):
            pa = np.array([[a.x, a.y], [b2.x, b2.y]])
            zg = dem.best(pa); lo = np.minimum(zg, surface_z(pa)) - 2.0
            top = []
            for p, z in zip((a, b2), zg):
                zd = deck_z_at(p, tol=15.0)
                top.append(min(zd - 1.5, z + 3.0) if zd is not None else z + 3.0)
            bar.begin(f"under_deck:{ud}", kind="under_deck_wall", status="PROPOSED (owner D1: only the deck is playable beyond the far shore)")
            bar.tri((a.x, a.y, lo[0]), (b2.x, b2.y, lo[1]), (b2.x, b2.y, top[1])); bar.tri((a.x, a.y, lo[0]), (b2.x, b2.y, top[1]), (a.x, a.y, top[0]))
            bar.end(); ud += 1
    # Deck parapets: invisible 1.1 m rails along the long edges of road-bridge decks where the deck is > 2 m above
    # the ground/bed (real bridges have parapets; prevents stepping off the deck).
    npar, rail_blk = 0, []
    # visual deck fascia (1.5 m edge beam, no collision) wherever a deck stands > 2 m above ground/bed, so bridges read
    # as structures from the bank and from the river. Supports are separately estimated and clearance tested.
    fas = {}
    claimed = defaultdict(set)
    npar_vis = 0
    for rec in DECK_POLYS:
        line = rec["line"]
        deck_vertices = {(x, y): z for x, y, z in rec["tri"].reshape(-1, 3)}
        ends = [sh.Point(line.coords[0]), sh.Point(line.coords[-1])]
        fkey = tile_key(*rec["poly"].representative_point().coords[0])
        for ri, ring_ in enumerate(p.exterior for p in sh.get_parts(rec["poly"]) if p.geom_type == "Polygon"):
            c = np.asarray(sh.segmentize(ring_, 5.0).coords)
            profile = deck_surface_z(rec, c)
            ground = surface_z(c)
            for k in range(len(c) - 1):
                m = (c[k] + c[k + 1]) / 2
                if min(e.distance(sh.Point(m)) for e in ends) < 3.0 or np.hypot(*(c[k + 1] - c[k])) < 0.3:
                    continue   # cap edges where consecutive segments join
                zd = profile[k:k + 2]
                if (zd - ground[k:k + 2]).min() < 2.0:
                    continue
                zd = parapet_edge(deck_vertices, c[k:k + 2], zd, claimed[rec["id"]])
                if zd is None:
                    continue
                if fkey in tiles:
                    if fkey not in fas:
                        fas[fkey] = MeshBuf(f"GB_BridgeFascia_{fkey}", "bridge_structure", collision=False)
                        fas[fkey].begin(f"fascia:{fkey}", source="visual deck edge beam and parapet (estimates, 1.5 and 1.0 m)")
                    fb = fas[fkey]
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1] - 1.5), (c[k + 1][0], c[k + 1][1], zd[1]))
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k][0], c[k][1], zd[0] - 1.5), (c[k + 1][0], c[k + 1][1], zd[1] - 1.5))
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1]), (c[k + 1][0], c[k + 1][1], zd[1] - 1.5))
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1] - 1.5), (c[k][0], c[k][1], zd[0] - 1.5))
                    # stream B2: visible parapet (estimate 1.0 m, both faces) on the deck edge; collision stays on the
                    # invisible 1.1 m barrier. River rail decks get taller guards to discourage side access.
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1]), (c[k + 1][0], c[k + 1][1], zd[1] + 1.0))
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1] + 1.0), (c[k][0], c[k][1], zd[0] + 1.0))
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1] + 1.0), (c[k + 1][0], c[k + 1][1], zd[1]))
                    fb.tri((c[k][0], c[k][1], zd[0]), (c[k][0], c[k][1], zd[0] + 1.0), (c[k + 1][0], c[k + 1][1], zd[1] + 1.0))
                    npar_vis += 1
                height = 3.0 if rec["kind"] == "rail" and not rec.get("grade") else 1.1
                pid = f"parapet:{rec['id']}:{k}" + (f":g{rec['ss'][0]:.3f}" if rec.get("grade") else "")
                bar.begin(pid + (f":part{ri}" if ri else ""), kind="deck_parapet", deck=rec["id"],
                          height_m=height, status="PROPOSED")
                bar.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1]), (c[k + 1][0], c[k + 1][1], zd[1] + height))
                bar.tri((c[k][0], c[k][1], zd[0]), (c[k + 1][0], c[k + 1][1], zd[1] + height), (c[k][0], c[k][1], zd[0] + height))
                bar.end(); npar += 1
    for fkey, fb in sorted(fas.items()):
        fb.end()
        meshes[fkey].append(fb)
    diag["bridge_fascia_tiles"] = len(fas)
    diag["visible_parapet_segments"] = npar_vis
    trails = trail_reserve()
    diag["piers"] = piers(meshes, tiles, diag["grade_separations"]["crossings"], corridors, fixed.union(trails))
    diag["piers"]["paths"] = "Overture local ODbL reference only. 2 m estimated half-width plus 1 m clearance."
    # Rail bridges: deck not walkable -> blockers across the track at both abutments (inside the playable area)
    for rec in [r for r in DECK_POLYS if r["kind"] == "rail" and not r.get("grade")]:
        line = rec["line"]
        wet = line.intersection(river_full)
        if wet.is_empty:
            continue
        s_w = sorted(line.project(sh.Point(c)) for w in sh.get_parts(wet) if w.geom_type == "LineString" for c in (w.coords[0], w.coords[-1]))
        for s_edge, d in ((s_w[0], -1), (s_w[-1], 1)):
            ab = brm.abutment(line, s_edge, d)
            p = line.interpolate(ab["s"])
            if not play.buffer(1).contains(p):
                continue
            if any(p.distance(sh.Point(*b["xy"])) < .2 for b in rail_blk):
                continue  # shared end of two rail segments
            t = np.subtract(line.interpolate(min(line.length, ab["s"] + 1)).coords[0], line.interpolate(max(0, ab["s"] - 1)).coords[0])
            nv = np.array([-t[1], t[0]]) / (np.linalg.norm(t) + 1e-9) * (corridors[rec["id"]][2] + 1.5)
            z = float(deck_surface_z(rec, np.array([[p.x, p.y]]))[0])
            q0, q1 = (p.x + nv[0], p.y + nv[1]), (p.x - nv[0], p.y - nv[1])
            bar.begin(f"rail_abutment:{rec['id']}:{'far' if d > 0 else 'near'}", kind="rail_bridge_blocker", status="PROPOSED (rail deck not walkable)")
            bar.tri((*q0, z - 2), (*q1, z - 2), (*q1, z + 3)); bar.tri((*q0, z - 2), (*q1, z + 3), (*q0, z + 3))
            bar.end()
            rail_blk.append(dict(id=rec["id"], end="far" if d > 0 else "near", xy=[round(p.x, 1), round(p.y, 1)], z=round(z, 2), evidence=ab["evidence"]))
    meshes["barriers"].append(bar)
    diag["exit_blockers"] = blockers
    diag["under_deck_walls"] = ud
    diag["deck_parapets"] = npar
    diag["rail_bridge_blockers"] = rail_blk
    diag["bridge_widths"] = widths_out
    diag["water"] = "No shore collars and no water collision (owner D3, 13 Dec 2026): players may walk into the river on the ESTIMATED bed. Outer limits unchanged."
    # Actor plan (owner D4): every 2B placeholder context silhouette is replaced by generated VGIN buildings;
    # coverage measured geometrically (share of the silhouette footprint covered by generated footprints).
    from protect import mesh_polys
    b2 = read_json(ROOT / "Art/MarketSquare-2B.json")
    gtree_ids = sorted(gen_fp)
    gtree = sh.STRtree([gen_fp[k] for k in gtree_ids])
    rows, uncovered = [], []
    for m in b2["meshes"]:
        if m["kind"] != "context":
            continue
        poly = mesh_polys(np.asarray(m["vertices"], float), m["faces"])
        hits = [gtree_ids[i] for i in gtree.query(poly, predicate="intersects")]
        cov = sh.union_all([gen_fp[h] for h in hits]).intersection(poly).area / poly.area if hits and poly.area > 0 else 0.0
        r = dict(asset=m["name"], footprint_m2=round(poly.area, 1), generated=sorted(hits), covered_share=round(cov, 2))
        rows.append(r)
        if cov < 0.5:
            uncovered.append(r)
    plan = dict(status="PROPOSED world-map actor plan (no UE writes; Main untouched)",
                rule="Owner D4 (13 Dec 2026): Market Square block and streets stay fixed (authored 2B/3M4 + legacy SM_RoadExtension). "
                     "All 2B placeholder context silhouettes are replaced by generated VGIN buildings; SM_Apron terrain plate is replaced "
                     "by generated terrain. Pilot assets (SUPPRESS rule) are never touched.",
                keep_fixed=["authored 2B/3M4 block and street meshes (unchanged)", "SM_RoadExtension (legacy street continuation)"],
                replace_with_generated_terrain=["SM_Apron"],
                replace_2B_context_with_generated=rows,
                context_without_adequate_generated_cover=uncovered)
    write_json(out / "world_map_actor_plan.json", plan)

    # Distant backdrop ring (placeholder horizon card beyond the modelled DEM)
    bdmb = MeshBuf("GB_Backdrop", "backdrop")
    cx, cy = ring.centroid.x, ring.centroid.y
    R = 7500.0
    bdmb.begin("backdrop:ring", source="PLACEHOLDER horizon card; heights are estimates (50-75 m NAVD)")
    for k in range(180):
        a0, a1 = np.radians(k * 2), np.radians((k + 1) * 2)
        h0 = 55 + 15 * np.sin(3 * a0) + 5 * np.sin(7 * a0); h1 = 55 + 15 * np.sin(3 * a1) + 5 * np.sin(7 * a1)
        p0 = (cx + R * np.sin(a0), cy + R * np.cos(a0)); p1 = (cx + R * np.sin(a1), cy + R * np.cos(a1))
        bdmb.tri((p0[0], p0[1], 0), (p1[0], p1[1], h1), (p1[0], p1[1], 0)); bdmb.tri((p0[0], p0[1], 0), (p0[0], p0[1], h0), (p1[0], p1[1], h1))
    bdmb.end()
    meshes["backdrop"].append(bdmb)

    # Write tiles deterministically
    manifest, tri_total, vert_total, mats = {}, 0, 0, set()
    per_kind = defaultdict(int)
    for key in sorted(meshes):
        objs = [m.out() for m in sorted(meshes[key], key=lambda m: m.name)]
        for o in objs:
            tri_total += len(o["faces"]); vert_total += len(o["vertices"]); mats.add(o["kind"]); per_kind[o["kind"]] += len(o["faces"])
        p = out / "tiles" / f"T_{key}.json"
        p.write_text(json.dumps(dict(tile=key, frame="local tmerc m, z NAVD88; UE=(100x,-100y,100(z-10))", meshes=objs), separators=(",", ":")) + "\n")
        manifest[p.name] = dict(sha256=sha256(p), bytes=p.stat().st_size, meshes=[o["name"] for o in objs])
    # Remove stale tiles from an earlier run (only in our own output folder)
    for p in (out / "tiles").glob("T_*.json"):
        if p.name not in manifest:
            p.unlink()
    size = sum(v["bytes"] for v in manifest.values())
    # schema 1 keys were "Saved/phase4c/<rel>" and always hashed the baseline copies; now each build hashes its own
    # upstream outputs (keys relative to the build root) plus the pinned EPT samples and the overrides file.
    inputs = {k: sha256(OUT / k) for k in ("boundary/boundary_local.geojson", "boundary/scenery_local.geojson",
                                           "protect/ownership_local.geojson", "protect/seam.json",
                                           "boundary/exits.json", "protect/feature_map.json")}
    inputs.update({f"pinned:{p.name}": sha256(p) for p in sorted(SAMPLES.glob("ept_d*.npy"))})
    if Path(args.overrides).exists():
        inputs["overrides"] = sha256(Path(args.overrides))
    man = dict(generator="phase4c.greybox", schema=1, inputs=inputs, tiles=manifest)
    if args.only_tiles:
        man["partial"] = sorted(tiles)   # subset build (debug/tests); absent on full builds
    write_json(out / "manifest.json", man)
    prov_play = sum(v for k, v in hsrc["play"].items() if k.startswith("fallback"))
    diag.update(bridges=bridges_out, provisional_buildings_playable=prov_list[:5000],
                grade_separated="Stream B2: overpasses and rail viaducts follow class-17 deck runs that land on their own line; lines "
                                "passing under stay on bare earth. Crossings without LiDAR decks use a rim-to-rim DEM chord (ESTIMATE) "
                                "only when the upper line dips > 2.5 m and the lower < 1 m; see grade_separations.",
                seam="Clip to the complete authored ground and street extensions; reuse heights within 0.6 m of seam vertices. Interpolate retained extension edges and blend new ground/roads over 10 m (estimate).",
                market_square="Owner D4: authored block + streets + legacy SM_RoadExtension fixed; generated roads/buildings/trees clipped at them; "
                              "terrain clipped at authored ground and the legacy street (seam z reused within 0.6 m). Provisional 60 m reserve retired.",
                water_surface="River surface is visual-only (no collision). Walkable ESTIMATED bed below; no shore collars; islands as-is (owner D2/D3).",
                nan_samples_note="Lattice samples outside the downloaded 3DEP export (world-bbox corners, backdrop tiles only) are filled with the tile median; none fall in the playable or near-scenery zones (fine tiles use the 2 m/4 m exports).",
                legacy_frame_note="Legacy 2B/3M4 pieces are retained only within ~250 m of the anchor, where linear vs tmerc differs by < 1 cm.")
    write_json(out / "diagnostics.json", diag)
    rep = dict(
        status="OFFLINE coarse greybox - not imported; no UE packages written",
        summary=dict(tiles=len(manifest), triangles=tri_total, vertices=vert_total, material_sections=len(mats),
                     transfer_MB=round(size / 1e6, 1), build_s=round(time.time() - t0, 1),
                     est_gpu_MB=round((vert_total * 32 + tri_total * 12) / 1e6, 1)),
        triangles_by_kind=dict(per_kind), roads=dict(nroads), buildings=dict(bstats),
        height_sources={z: dict(v) for z, v in hsrc.items()},
        fallback_share_playable=round(prov_play / max(1, sum(hsrc["play"].values())), 3),
        bridges=len(bridges_out), bridge_deck_sources=dict(sorted(defaultdict(int, {k: sum(b["deck"].split(" (")[0] == k for b in bridges_out)
                                                                              for k in {b["deck"].split(" (")[0] for b in bridges_out}}).items())),
        river_bed=diag["river_bed"], barriers=dict(edge_walls=segs, under_deck_walls=ud, deck_parapets=npar, rail_bridge_blockers=len(rail_blk), shore_collars=0),
        world_map_actor_plan=dict(context_replaced=len(rows), context_without_adequate_generated_cover=len(uncovered)),
        trees=tstats,
        world_extent=[round(v) for v in world.bounds], playable_km2=round(play.area / 1e6, 3),
        omissions=["individual street furniture, openings, interiors (deferred by plan)", "sidewalks/curbs outside the pilot (roads are single ribbons)",
                   "grade separations without class-17 returns or a DEM dip (draped; see diagnostics grade_separations UNRESOLVED)",
                   "estimated river and grade supports only where clear of other ribbons; no abutment walls",
                   "building parts/roof shapes (flat tops)", "27 VGIN outside-city records missing from retrieval",
                   "tree cover outside sparse EPT coverage"],
    )
    write_json(out / "report.json", rep)
    print(json.dumps(rep, indent=1)[:3000])


def trail_reserve():
    import overture
    table = overture.table("segment", ["class", "geometry"])
    paths = [sh.from_wkb(table.column("geometry")[i].as_py()) for i, c in enumerate(table.column("class").to_pylist())
             if c in ("footway", "path", "cycleway", "steps", "track")]
    return sh.union_all(sh.buffer(sh.transform(paths, common.to_local), 2.0))


PIER_RULE = dict(thickness_m=1.5, width_share=0.7, min_clearance_m=2.5, nbi_match_m=40.0, margin_m=1.0,
                 rule="Coarse piers (stream B2, ESTIMATE). River decks: with an NBI record within 40 m whose feature names the "
                      "Rappahannock (and whose length is >= half the elevated deck), mean span = structure length / (main + approach "
                      "spans); at most spans-1 piers, spaced equally along each part of the deck > 2.5 m above ground or bed. "
                      "Grade separations (LiDAR decisions only): flank crossings using the lower width and skew. "
                      "Omit supports within 1 m of any other ribbon or fixed area. Positions are not surveyed. "
                      "1.5 m thick, 70 % of the deck width, from 0.5 m below ground/bed to the deck surface. Collision on.")


def flank_offset(lower, upper, half_lower, half_upper):
    """Station offset to clear a straight lower ribbon, including the pier's skewed corners."""
    if min(np.linalg.norm(lower), np.linalg.norm(upper)) < 1e-6:
        return np.inf
    a, b = lower / np.linalg.norm(lower), upper / np.linalg.norm(upper)
    sine = abs(a[0] * b[1] - a[1] * b[0])
    if sine < 1e-6:
        return np.inf
    side = abs(a @ b) * half_upper * PIER_RULE["width_share"]
    return (half_lower + PIER_RULE["margin_m"] + .25 + side) / sine + PIER_RULE["thickness_m"] / 2


class SupportSites:
    def __init__(self, corridors, fixed):
        self.ids = list(corridors) + ["fixed"]
        self.tree = sh.STRtree([p for _, p, _ in corridors.values()] + [fixed])
        self.used, self.rejected = [], defaultdict(int)

    def reserve(self, oid, footprint):
        for i in self.tree.query(footprint, predicate="dwithin", distance=PIER_RULE["margin_m"] + .005):
            if self.ids[i] != oid:
                self.rejected["near_other_ribbon_or_fixed"] += 1
                return False
        if any(p.distance(footprint) < .25 for p in self.used):
            self.rejected["duplicate_or_adjacent"] += 1
            return False
        self.used.append(footprint)
        return True


def pier_head(rec, corners):
    """Intersect the four upright sides with the actual piecewise planar deck."""
    tri = rec["tri"]
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    good = np.abs(normals[:, 2]) > 1e-9
    tri, normals = tri[good], normals[good]
    tree = sh.STRtree(sh.polygons(tri[:, :, :2]))
    ring = []
    for a, b in zip(corners, np.roll(corners, -1, axis=0)):
        edge = sh.LineString([a, b])
        hits = tree.query(edge, predicate="intersects")
        xy = sh.get_coordinates(sh.intersection(tree.geometries[hits], edge))
        if not len(xy):
            return None
        # Include every deck triangle break in side order. Dedupe at transfer precision.
        xy = np.vstack([a, xy, b])
        xy = np.unique(np.round(xy, 3), axis=0)
        ring.extend(xy[np.argsort((xy - a) @ (b - a))][:-1])
    ring = np.array(ring)
    i, d = tree.query_nearest(sh.points(ring), return_distance=True, all_matches=False)
    if d.max() > .002:
        return None
    z = np.empty(len(ring))
    n, v = normals[i[1]], tri[i[1], 0]
    z[i[0]] = v[:, 2] - ((ring[i[0]] - v[:, :2]) * n[:, :2]).sum(1) / n[:, 2]
    return np.c_[ring, z]


def _pier(pb, tiles, sites, rec, line, sp, src, extra):
    """Reserve globally (even for an omitted tile) before emitting an estimated support."""
    p = line.interpolate(sp)
    t = np.subtract(line.interpolate(min(line.length, sp + 1)).coords[0], line.interpolate(max(0.0, sp - 1)).coords[0])
    t = t / (np.linalg.norm(t) + 1e-9); nv = np.array([-t[1], t[0]])
    chord = sh.LineString([(p.x - 60 * nv[0], p.y - 60 * nv[1]), (p.x + 60 * nv[0], p.y + 60 * nv[1])]).intersection(rec["poly"])
    chord = next((g for g in sh.get_parts(chord) if g.geom_type == "LineString" and g.distance(p) < .01), None)
    if chord is None or chord.length < 1:
        return False
    w = chord.length
    hw, ht = PIER_RULE["width_share"] * w / 2, PIER_RULE["thickness_m"] / 2
    ctr = np.array([chord.centroid.x, chord.centroid.y])
    corners = np.round([ctr + sx * hw * nv + st * ht * t for sx, st in ((-1, -1), (-1, 1), (1, 1), (1, -1))], 3)
    foot = sh.Polygon(corners)
    if not rec["poly"].covers(foot):
        return False
    head = pier_head(rec, corners)
    if head is None:
        return False
    ztop = float(head[:, 2].min())
    zbot = float(np.min(surface_z(np.array(corners)))) - 0.5
    key = tile_key(*ctr)
    if not np.isfinite([ztop, zbot]).all() or ztop - zbot < 2.5 or not sites.reserve(rec["id"], foot):
        return False
    if key not in tiles:
        return True
    if key not in pb:
        pb[key] = MeshBuf(f"GB_BridgePiers_{key}", "bridge_structure", collision=True)
    mb = pb[key]
    mb.begin(f"pier:{rec['id']}:{sp:.3f}", deck=rec["id"], source=src, height_m=round(ztop - zbot, 1), **extra)
    for a, b in zip(head, np.roll(head, -1, axis=0)):
        mb.tri((*a[:2], zbot), (*b[:2], zbot), b)
        mb.tri((*a[:2], zbot), b, a)
    mb.end()
    return True


def piers(meshes, tiles, crossings, corridors, fixed):
    import bridges as brm
    nbi = brm.nbi_structures()
    pb, rows, n = {}, [], 0
    sites = SupportSites(corridors, fixed)
    by_nbi = defaultdict(int)
    for rec in DECK_POLYS:
        line = rec["line"]
        river_deck = not rec.get("grade")
        if not river_deck:
            # grade separations: one support each side of every line passing below (clear of its roadway), ESTIMATE
            placed = 0
            for c in crossings:
                if c.get("upper") != rec["id"] or "DEM dip only" in c["why"]:
                    continue
                if c["lower"] not in corridors:
                    continue
                low, _, low_half = corridors[c["lower"]]
                P = sh.Point(*c["xy"]); sp = line.project(P)
                if not (rec["ss"][0] <= sp <= rec["ss"][-1]):
                    continue
                sl = low.project(P)
                tl = np.subtract(low.interpolate(min(low.length, sl + 3)).coords[0], low.interpolate(max(0.0, sl - 3)).coords[0])
                tu = np.subtract(line.interpolate(min(line.length, sp + 3)).coords[0], line.interpolate(max(0.0, sp - 3)).coords[0])
                half = flank_offset(tl, tu, low_half, corridors[rec["id"]][2])
                for d in (-1, 1):
                    s2 = sp + d * half
                    if rec["ss"][0] <= s2 <= rec["ss"][-1]:
                        xy = np.array([line.interpolate(s2).coords[0]])
                        if float(deck_surface_z(rec, xy)[0] - surface_z(xy)[0]) > PIER_RULE["min_clearance_m"]:
                            placed += _pier(pb, tiles, sites, rec, line, s2, f"ESTIMATE: support beside {c['lower']} (crossing {c['xy']})",
                                            dict(lower=c["lower"]))
            if placed:
                n += placed
                rows.append(dict(id=rec["id"], grade=True, piers=placed, rule="flanking the line(s) below"))
            continue
        cand = [b for b in nbi if b["geom"].distance(line) < PIER_RULE["nbi_match_m"] and b.get("length_m", 0) > 0
                and (b.get("main", 0) + b.get("appr", 0)) >= 2]
        cand = [b for b in cand if "RAPPAHANNOCK" in b["feature"].upper()]
        if not cand:
            continue
        b = min(cand, key=lambda b: b["geom"].distance(line))
        span = b["length_m"] / (b["main"] + b["appr"])
        s0, s1 = float(rec["ss"][0]), float(rec["ss"][-1])
        ss = np.arange(s0, s1 + 0.01, 2.0)
        if len(ss) < 3:
            continue
        xy = np.array([line.interpolate(v).coords[0] for v in ss])
        clear = deck_surface_z(rec, xy) - surface_z(xy) > PIER_RULE["min_clearance_m"]
        k, remaining = 0, b["main"] + b["appr"] - 1 - by_nbi[b["id"]]
        while k < len(ss):
            if not clear[k]:
                k += 1; continue
            j = k
            while j + 1 < len(ss) and clear[j + 1]:
                j += 1
            a0, a1 = ss[k], ss[j]
            # an NBI record much shorter than the elevated deck is another structure (culvert, side bridge): no piers
            if b["length_m"] < 0.5 * (a1 - a0):
                k = j + 1
                continue
            npier = min(remaining, max(0, int(round((a1 - a0) / span)) - 1))
            placed = 0
            for q in range(npier):
                sp = a0 + (a1 - a0) * (q + 1) / (npier + 1)
                placed += _pier(pb, tiles, sites, rec, line, sp, f"ESTIMATE: equal spacing from NBI {b['id']} ({b['main']}+{b['appr']} spans, "
                                                     f"{b['length_m']} m)", dict(nbi=b["id"]))
            n += placed
            remaining -= placed
            by_nbi[b["id"]] += placed
            rows.append(dict(id=rec["id"], nbi=b["id"], facility=b["facility"], feature=b["feature"], spans=b["main"] + b["appr"],
                             structure_m=b["length_m"], mean_span_m=round(span, 1), elevated_part_m=round(float(a1 - a0), 1),
                             piers=placed, grade=False))
            k = j + 1
    for key, mb in sorted(pb.items()):
        meshes[key].append(mb)
    return dict(rule=PIER_RULE["rule"], piers=n, decks=rows, rejected=dict(sites.rejected))


def trees(meshes, tiles, play, near, far, reserve, blds, diag):
    # `reserve` = area where no trees are generated (now: fixed Market Square streets/buildings, owner D4)
    a, _ = load_ept()
    if a is None:
        diag["trees"] = "MISSING: no sparse EPT sample"
        return dict(status="missing")
    region = sh.union_all([play, near])
    bt = sh.STRtree([b["geom"].buffer(1.5) for b in blds])
    C = 20.0
    cells = defaultdict(list)
    lo_cell = np.floor(a[:, :2].min(0) / C).astype(int)
    hi_cell = np.floor(a[:, :2].max(0) / C).astype(int)
    allc = np.zeros(hi_cell - lo_cell + 1, np.int64)
    for start in range(0, len(a), 200_000):
        part = a[start:start + 200_000]
        ij = np.floor(part[:, :2] / C).astype(int) - lo_cell
        np.add.at(allc, tuple(ij.T), 1)
        veg = part[np.isin(part[:, 3], [1, 3, 4, 5])]
        hag = veg[:, 2] - dem.best(veg[:, :2])
        keep = (hag > 4) & (hag < 45)
        veg, hag = veg[keep], hag[keep]
        # Exclude returns on buildings, keeping original EPT sample order.
        ip, _ = bt.query(sh.points(veg[:, :2]), predicate="within")
        keep = np.ones(len(veg), bool)
        keep[ip] = False
        for (i, j), h in zip(np.floor(veg[keep, :2] / C).astype(int), hag[keep]):
            cells[(int(i), int(j))].append(h)
    tb = {}
    n = 0
    # no crown over a bridge / approach deck (bridge hardware returns read as canopy there) and none standing in
    # the river more than 5 m from the shore (island trees kept: islands are holes in the water polygon)
    decks = sh.union_all([r["poly"] for r in DECK_POLYS]) if DECK_POLYS else sh.GeometryCollection()
    wet_core = WATER["poly"].buffer(-5.0) if WATER else sh.GeometryCollection()
    sh.prepare(decks); sh.prepare(wet_core)
    skipped = defaultdict(int)
    for (i, j), hs in sorted(cells.items()):
        if len(hs) < 4 or len(hs) < 0.35 * allc[i - lo_cell[0], j - lo_cell[1]]:
            continue
        cx, cy = (i + 0.5) * C, (j + 0.5) * C
        pt = sh.Point(cx, cy)
        if not region.contains(pt) or reserve.distance(pt) < C * 0.5 + 3.5:   # whole crown clear of fixed areas
            continue
        jx0, jy0 = ((i * 7919 + j * 104729) % 7 - 3) * 0.8, ((i * 104729 + j * 7919) % 7 - 3) * 0.8
        crown = sh.Point(cx + jx0, cy + jy0)
        if not decks.is_empty and sh.dwithin(decks, crown, C * 0.5) and decks.distance(crown) < C * 0.5:
            skipped["over_bridge_deck"] += 1
            continue
        if not wet_core.is_empty and wet_core.contains(crown):
            skipped["in_river"] += 1
            continue
        h = float(np.percentile(hs, 75))
        g = float(dem.best(np.array([[cx, cy]]))[0])
        key = tile_key(cx, cy)
        if key not in tiles:
            continue
        if key not in tb:
            tb[key] = MeshBuf(f"GB_Trees_{key}", "trees")
        mb = tb[key]
        # rounded deciduous-style crown: lower ring (wide), upper ring (narrower), flat-ish cap; jitter by cell id
        r = C * 0.5
        jx, jy = ((i * 7919 + j * 104729) % 7 - 3) * 0.8, ((i * 104729 + j * 7919) % 7 - 3) * 0.8
        x_, y_ = cx + jx, cy + jy
        z0, z1, z2 = g + h * 0.35, g + h * 0.7, g + h
        ang = np.radians(np.arange(0, 360, 60) + (i + j) % 2 * 30)
        lo = [(x_ + r * np.cos(t), y_ + r * np.sin(t), z1 - h * 0.12) for t in ang]
        hi = [(x_ + 0.6 * r * np.cos(t), y_ + 0.6 * r * np.sin(t), z1 + h * 0.12) for t in ang]
        mb.begin(f"canopy:{i}:{j}", height_m=round(h, 1), returns=len(hs), source="USGS EPT sparse levels (canopy estimate)")
        for k in range(6):
            k2 = (k + 1) % 6
            mb.tri(lo[k], lo[k2], hi[k2]); mb.tri(lo[k], hi[k2], hi[k])
            mb.tri(hi[k], hi[k2], (x_, y_, z2))
            mb.tri(lo[k2], lo[k], (x_, y_, z0))
        mb.end(); n += 1
    for key, mb in tb.items():
        meshes[key].append(mb)
    diag["trees"] = dict(cells=n, cell_m=C, skipped=dict(skipped),
                         rule="EPT returns 4-45 m above DEM, outside building footprints, >=35% of cell returns; "
                              "no crown within 10 m of a bridge/approach deck or > 5 m inside the river (islands kept)")
    return dict(canopy_cells=n, cell_m=C)


if __name__ == "__main__":
    main()
