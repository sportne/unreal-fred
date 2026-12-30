"""George cemetery. Reuse uninscribed 3L.1 stone profiles and material instances."""

import json
import sys
from functools import cache
from pathlib import Path

from . import mpublic
from .plants import GRID, Planting, np, require, sh, yard_limits
from .public import ROLL, ROOT

# The original churchyard script imports its sibling 'kit' as a top-level module.
sys.path.insert(0, str(ROOT / "tools/phase3l"))
try:
    import site_detail as church
finally:
    sys.path.pop(0)

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())


@cache
def clear():
    return yard_limits(mpublic)


@cache
def profile(style):
    mesh = church.Mesh("Tablet", (0, 0, 0), church.FINISH)
    width, depth, height = (
        (0.61, 0.15, 1.20),
        (0.47, 0.12, 0.93),
        (0.54, 0.12, 1.03),
        (0.49, 0.13, 0.87),
        (0.40, 0.11, 0.72),
        (0.57, 0.14, 1.06),
        (0.51, 0.14, 1.11),
    )[style]
    church.tablet(mesh, style, 0, 0, width, depth, 0, height)
    return mesh


class Gardens(Planting):
    def lawn(self, name, *args):
        bed = super().lawn(name, *args)
        if name != "MCemetery":
            return bed
        trunks = np.fromfile(ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)[:, :2] / [
            100,
            -100,
        ]
        old = sh.MultiPoint(trunks[sh.contains_xy(mpublic.district(), *trunks.T)])
        new = sh.MultiPoint([[x, y] @ GRID for _, x, y, *_ in self.data["trees"]])
        gates = sh.transform(
            sh.union_all(
                [
                    sh.box(-245.15, -111, -242.25, -106),
                    sh.box(-215.4, -65.05, -210, -62.3),
                ]
            ),
            lambda xy: xy @ GRID,
        )
        occupied = []
        for x, y, style in self.data["stones"]:
            mesh = profile(style)
            verts = np.array(mesh.vertices)
            xy = verts[:, :2] + [x, y] @ GRID
            footprint = sh.MultiPoint(xy).convex_hull
            require(
                bed.shape.contains(footprint.buffer(1.40)),
                f"Stone at wall or gate {x, y}",
            )
            require(old.distance(footprint) > 1.20, f"Stone at retained trunk {x, y}")
            require(
                all(other.distance(footprint) > 0.45 for other in occupied),
                f"Stone overlap {x, y}",
            )
            require(new.distance(footprint) > 1.2, f"Stone at new trunk {x, y}")
            require(gates.disjoint(footprint), f"Stone blocks gate {x, y}")
            occupied.append(footprint)
            z = bed.height(xy) + 0.008
            require(np.ptp(z) < 0.14, f"Rough marker grade {x, y}")
            world = np.c_[xy, verts[:, 2] + z.mean()]
            feet = verts[:, 2] < -0.15
            require(
                (world[feet, 2] < z[feet] - 0.08).all(), f"Exposed stone base {x, y}"
            )
            local = (world - bed.xyz) * [100, -100, 100]
            materials = list(mesh.slots_by_mat)
            uv = np.array(mesh.uvs)
            for face, slot in zip(mesh.faces, mesh.slots, strict=True):
                material = "/Game/MarketSquare/Exteriors_3L1/MI_3L_" + materials[slot]
                bed.parts.setdefault(material, []).append(
                    (local[face].tolist(), uv[face].tolist(), [(1.0, 1.0, 1.0)] * 3)
                )
        return bed


group = Gardens(mpublic, DATA, clear)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
