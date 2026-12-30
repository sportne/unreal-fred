"""Charles streets and yards in the Blocks01 grid. Ground elevations in NAVD88."""

import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from blocks import street as kit
from blocks import street_ground as central

np, sh, GRID = kit.np, kit.sh, kit.GRID
ROOT, ROLL = central.ROOT, central.ROLL
SCRATCH = ROLL / "Blocks03/public"
if not central.SITE.exists():
    central.SITE = SCRATCH / "3m4/site.json"

# isort: split
from blocks.hanover.public import REPEAT, actor

WALK = ("SiteSidewalk", "SiteGround", "SiteSlab", "SiteBrick", "ground")
patch, surface = central.patch, central.surface


@cache
def layers():
    """Both entire blocks lie on C1 and the original 3M4 streets."""
    result = {}
    for label, world in central.layers().items():
        uv = world[:, :, :2] @ GRID.T
        keep = ((uv.min(1) <= [-83, 139]) & (uv.max(1) >= [-216, -138])).all(1)
        if keep.any():
            result[label] = world[keep]
    return result


@cache
def footprints(label):
    return sh.polygons(layers()[label][:, :, :2] @ GRID.T)


def placements():
    from . import street, yards

    return street.placements() + yards.placements()


def geometry():
    from . import street, yards

    return street.geometry() | yards.geometry()


# The Blocks01 transfer already carries the slope of each source triangle.
# Reuse its UV layout and lift. Cull rounding slivers after the local pivot
# has been applied, as one side of William was rounded independently.


class Surface:
    def __init__(self, key, role, evidence):
        self.key = key
        self.role = role
        self.evidence = evidence
        self.origin = None
        self.slots = {}

    def lay(self, area, labels, material, turn=False, lift=kit.LIFT, relief=None):
        axes = np.array([[0, 1], [1, 0]]) if turn else np.diag([-1.0, 1.0])

        def depth(uv):
            return lift - kit.LIFT + (0 if relief is None else relief(uv))

        self.origin, slots = kit._overlay(
            area, labels, material, axes / REPEAT[material], self.origin, depth
        )
        self.add(material, slots[material])

    def add(self, material, faces):
        p = np.asarray([v for v, _, _ in faces], dtype="<f4")
        normals = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        self.slots.setdefault(material, []).extend(
            faces[i] for i in np.flatnonzero(normals[:, 2] < -0.001)
        )

    def emit(self, rows, shapes):
        mesh = "/Game/Blocks03/SM_" + self.key
        rows.append(actor(self.key, self.role, mesh, self.origin, self.evidence))
        shapes[mesh] = self.slots
