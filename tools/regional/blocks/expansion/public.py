"""Downtown public finishes. Plans in Blocks01 metres, surfaces in EN/NAVD88."""

import json
import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from blocks import street as kit
from blocks import street_ground as central
from blocks.district import loops

ROOT, ROLL = central.ROOT, central.ROLL
SCRATCH = ROLL / "Blocks04/public"
if not central.SITE.exists():
    central.SITE = SCRATCH / "3m4/site.json"

from automatic.survey import _indexes
from blocks.hanover import public as hanover

REPEAT, actor, GRAVEL = dict(hanover.REPEAT), hanover.actor, hanover.GRAVEL
SLAB = "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab"
FORMED = "/Game/MarketSquare/Streets/3M4/MI_3M_Concrete"
# Phase 3M frontage scoring. Long dimension follows the curb.
REPEAT[SLAB] = (4.5, 3.5)
REPEAT[FORMED] = 2.4

np, sh, GRID = kit.np, kit.sh, kit.GRID
WALK = ("SiteSidewalk", "SiteGround", "SiteSlab", "SiteBrick", "ground")
REGION = json.loads((HERE / "street.json").read_bytes())
STREETS = REGION["streets"]


class Ground:
    def __init__(self, streets):
        self.streets = streets
        self.district = cache(self.district)
        self.layers = cache(self.layers)
        self.footprints = cache(self.footprints)
        self.index = cache(self.index)

    def district(self):
        return sh.union_all([sh.Polygon(points) for _, points in loops(self.streets)])

    def layers(self):
        """Gather full source faces for a 20 m margin across all intersecting tiles."""
        extent = self.district().buffer(20)
        lo, hi = np.asarray(extent.bounds).reshape(2, 2)
        result = {}
        # The C3 quadrant bounds include the empty inner hole. Some have
        # no terrain readback at all. Stop at the first enclosing city tile.
        tiles = sorted(_indexes()[0].values(), key=lambda t: sh.box(*t["xy"]).area)
        for tile in tiles:
            if tile["far"] or not extent.intersects(sh.box(*tile["xy"])):
                continue
            area = tile["area"]
            if area == "C1":
                source = central.layers()
            else:
                source = {k: v[0] for k, v in central._tile(area).items()}
            for label, world in source.items():
                xy = world[:, :, :2]
                keep = ((xy.min(1) <= hi) & (xy.max(1) >= lo)).all(1)
                if keep.any():
                    result.setdefault(label, []).append(world[keep])
            if area in ("C1", "C2") and sh.box(*tile["xy"]).covers(extent):
                break
        return {k: np.concatenate(parts) for k, parts in result.items()}

    def footprints(self, label):
        world = self.layers().get(label, np.empty((0, 3, 3)))
        return sh.polygons(world[:, :, :2] @ GRID.T)

    def index(self, label):
        return sh.STRtree(self.footprints(label))

    def patch(self, xy, radius=0):
        uv = np.asarray(xy) @ GRID.T
        region = sh.box(*(uv - radius), *(uv + radius)) if radius else sh.Point(uv)
        for label, world in self.layers().items():
            ids = self.index(label).query(region)
            if len(ids):
                yield label, world[ids]

    def surface(self, xy):
        hits = [
            (float(z), label)
            for label, tri in self.patch(xy)
            if np.isfinite(z := central._heights(tri, [xy])[0])
        ]
        if not hits:
            raise ValueError(f"No local grade at {xy}")
        return max(hits)


GROUND = Ground(STREETS)
district, layers, footprints = GROUND.district, GROUND.layers, GROUND.footprints
index, patch, surface = GROUND.index, GROUND.patch, GROUND.surface


def placements():
    from . import street, yards

    return street.placements() + yards.placements()


def geometry():
    from . import street, yards

    return street.geometry() | yards.geometry()


def _pieces(ground, area, labels):
    """Clip the walk finish in source order, keeping the parent plane."""
    for label in labels:
        if area.is_empty:
            break
        ids = np.sort(ground.index(label).query(area, predicate="intersects"))
        if not len(ids):
            continue
        cuts = sh.intersection(ground.footprints(label)[ids], area)
        if label != labels[-1]:
            area -= sh.union_all(cuts)
        pieces, parents = sh.get_parts(
            sh.constrained_delaunay_triangles(cuts), return_index=True
        )
        keep = sh.area(pieces) > 1e-6
        if not keep.any():
            continue
        uv = sh.get_coordinates(sh.orient_polygons(pieces[keep])).reshape(-1, 4, 2)[
            :, :3
        ]
        xy = uv @ GRID
        a, b, c = ground.layers()[label][ids[parents[keep]]].transpose(1, 0, 2)
        normal = np.cross(b - a, c - a)
        delta = ((xy - a[:, None, :2]) * normal[:, None, :2]).sum(2)
        z = a[:, None, 2] - delta / normal[:, 2:3]
        yield uv, xy, z


class Surface:
    """Use one actor origin across tile, UV direction and material changes."""

    def __init__(self, key, role, evidence, ground=GROUND):
        self.ground = ground
        self.key, self.role, self.evidence = key, role, evidence
        self.origin = None
        self.slots = {}

    def add(self, material, xyz, uv, turn=False):
        if self.origin is None:
            self.origin = xyz.mean((0, 1))
        p = ((xyz - self.origin) * [100, -100, 100]).astype("<f4")
        # Reject tile-edge slivers that collapse or invert in the packed mesh.
        keep = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] < -0.001
        axes = np.array([[0, 1], [1, 0]]) if turn else np.diag([-1.0, 1.0])
        tex = uv[keep] @ axes / REPEAT[material]
        tex -= np.rint(tex.mean(axis=1, keepdims=True))
        self.slots.setdefault(material, []).extend(
            (v, t, [(1.0, 1.0, 1.0)] * 3)
            for v, t in zip(p[keep].tolist(), tex.tolist(), strict=True)
        )
        return keep.sum()

    def lay(
        self, area, labels, material, turn=False, lift=kit.LIFT, relief=None, texture_angle=0
    ):
        count = 0
        if texture_angle:
            c, s = np.cos(np.deg2rad(texture_angle)), np.sin(np.deg2rad(texture_angle))
            basis = np.array([[c, -s], [s, c]])
        for uv, xy, z in _pieces(self.ground, area, labels):
            z += lift
            if relief is not None:
                z += relief(uv)
            if texture_angle:
                uv = uv @ basis
            count += self.add(material, np.dstack((xy, z)), uv, turn)
        if not count:
            raise ValueError(f"No supported {material} at {self.key}")

    def emit(self, rows, shapes):
        mesh = "/Game/Blocks04/SM_" + self.key
        location = (self.origin - [0, 0, 10]) * [100, -100, 100]
        rows.append(actor(self.key, self.role, mesh, location, self.evidence))
        shapes[mesh] = self.slots
