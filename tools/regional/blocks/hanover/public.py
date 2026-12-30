"""Transient Hanover comparison group. Coordinates are Blocks01 metres.

Use hanover.public after adding the blocks folder to sys.path. The plant
group is independent. All visible finishes follow the installed surface.
"""

import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from blocks import street as kit
from blocks import street_ground as central

np, sh, GRID = kit.np, kit.sh, kit.GRID
ROOT, ROLL = central.ROOT, central.ROLL
SCRATCH = ROLL / "Blocks02/public"
if not central.SITE.exists():
    central.SITE = SCRATCH / "3m4/site.json"


@cache
def layers():
    """Join C1, C2 and the original streets without changing a shared layer."""
    # C1 ends at north = -250 m, across the Princess Anne and Hanover corner.
    # Include whole triangles on both sides for correct interpolation.
    items = {}
    for source in (central.layers(), {k: v[0] for k, v in central._tile("C2").items()}):
        for label, world in source.items():
            local = world[:, :, :2] @ GRID.T
            keep = ((local.min(1) <= [115, -100]) & (local.max(1) >= [-115, -265])).all(
                1
            )
            if keep.any():
                items.setdefault(label, []).append(world[keep])
    return {k: np.concatenate(parts) for k, parts in items.items()}


@cache
def _bounds():
    return {k: (v[:, :, :2].min(1), v[:, :, :2].max(1)) for k, v in layers().items()}


def patch(xy, radius=0):
    xy = np.asarray(xy)
    for label, (lo, hi) in _bounds().items():
        mask = ((lo <= xy + radius) & (hi >= xy - radius)).all(1)
        if mask.any():
            yield label, layers()[label][mask]


def surface(xy):
    """Topmost installed NAVD88 elevation (m) and label at an EN point."""
    hits = [
        (float(z), label)
        for label, tri in patch(xy)
        if np.isfinite(z := central._heights(tri, [xy])[0])
    ]
    if not hits:
        raise ValueError(f"No local grade at {xy}")
    return max(hits)


def placements():
    from . import street, yards

    return street.placements() + yards.placements()


def geometry():
    from . import street, yards

    return street.geometry() | yards.geometry()


WALK = ("SiteSidewalk", "SiteGround", "SiteSlab", "ground")
GRAVEL = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Limestone"
REPEAT = {
    GRAVEL: 2.45,
    kit.STRIPE: 1.5,
    kit.CONCRETE: 1.6,
    kit.CURB: 1.5,
    kit.BRICK: 2.4,
    kit.ASPHALT: 4.0,
}


def actor(key, role, mesh, location, evidence, yaw=0.0):
    return {
        "id": key,
        "role": role,
        "mesh": mesh,
        "xyz_cm": [float(v) for v in location],
        "rotation": [0, yaw, 0],
        "scale": [1, 1, 1],
        "evidence": evidence,
    }


@cache
def footprints(label):
    return sh.polygons(layers()[label][:, :, :2] @ GRID.T)


class Surface:
    """A batch of clipped finishes, sharing one local origin across both tiles."""

    def __init__(self, key, role, evidence):
        self.key = key
        self.role = role
        self.evidence = evidence
        self.origin = None
        self.slots = {}

    def lay(self, area, labels, material, turn=False, lift=kit.LIFT, relief=None):
        # Carry each source face through triangulation as in Blocks01. At
        # tile borders use one local origin even across different finishes.
        axes = np.array([[0, 1], [1, 0]]) if turn else np.diag([-1.0, 1.0])
        projection = axes / REPEAT[material]
        center = np.array(area.centroid.coords[0]) @ GRID
        count = 0
        for label in labels:
            if area.is_empty:
                break
            plan = footprints(label)
            ids = np.flatnonzero(sh.intersects(plan, area))
            if not len(ids):
                continue
            cuts = sh.intersection(plan[ids], area)
            if label != labels[-1]:
                area = area.difference(sh.union_all(cuts))
            tris, parents = sh.get_parts(
                sh.constrained_delaunay_triangles(cuts), return_index=True
            )
            keep = sh.area(tris) > 1e-6
            if not keep.any():
                continue
            uv = sh.get_coordinates(sh.orient_polygons(tris[keep])).reshape(-1, 4, 2)[
                :, :3
            ]
            xy = uv @ GRID
            a, b, c = layers()[label][ids[parents[keep]]].transpose(1, 0, 2)
            n = np.cross(b - a, c - a)
            z = a[:, None, 2] - (
                ((xy - a[:, None, :2]) * n[:, None, :2]).sum(2) / n[:, None, 2]
            )
            z += lift
            if relief is not None:
                z += relief(uv)
            if self.origin is None:
                self.origin = np.r_[center, z[0, 0]]
            p = ((np.dstack((xy, z)) - self.origin) * [100, -100, 100]).astype("<f4")
            # C1 and C2 vertices round independently. Reject projected slivers
            # that invert when the game reads the local float32 buffers.
            good = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] < -0.001
            tex = uv[good] @ projection
            if material == GRAVEL:
                # Slip the crushed-stone grain off the street axes. A slow
                # variation in phase breaks the repeated lines in long views.
                tex = tex @ np.array([[0.91, 0.43], [-0.43, 0.91]])
                tex += 0.24 * np.sin(tex[:, :, ::-1] * 0.86)
            tex -= np.rint(tex.mean(axis=1, keepdims=True))
            slot = self.slots.setdefault(material, [])
            slot.extend(
                (v, t, [(1.0, 1.0, 1.0)] * 3)
                for v, t in zip(p[good].tolist(), tex.tolist(), strict=True)
            )
            count += int(good.sum())
        if not count:
            raise ValueError(f"No supported {material} at {self.key}")

    def emit(self, rows, shapes):
        mesh = "/Game/Blocks02/SM_" + self.key
        location = (self.origin - [0, 0, 10]) * [100, -100, 100]
        rows.append(actor(self.key, self.role, mesh, location, self.evidence))
        shapes[mesh] = self.slots
