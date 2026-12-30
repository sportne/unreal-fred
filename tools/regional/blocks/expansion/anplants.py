"""Rear garden ring and sparse uninscribed tablets on the Hawke lawn."""

from .mplants import profile
from .planting import Garden, planting
from .plants import GRID, np, require, sh
from .public import ROLL


class Hawke(Garden):
    def lawn(self, name, *args):
        bed = super().lawn(name, *args)
        if name != "ANHawke":
            return bed
        trunks = np.fromfile(ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)[:, :2] / [
            100,
            -100,
        ]
        occupied = sh.MultiPoint(
            trunks[sh.contains_xy(self.public.district(), *trunks.T)]
        )
        for x, y, style in self.data["tablets"]:
            stone = profile(style)
            pts = np.array(stone.vertices)
            xy = pts[:, :2] + [x, y] @ GRID
            plan = sh.MultiPoint(xy).convex_hull
            require(bed.shape.contains(plan.buffer(1.15)), "Hawke wall clearance")
            require(plan.distance(occupied) > 1.18, "Hawke markers too close")
            occupied = occupied.union(plan)
            grade = bed.height(xy) + 0.008
            world = np.c_[xy, pts[:, 2] + grade.mean()]
            feet = pts[:, 2] < -0.15
            require(
                np.ptp(grade) < 0.13 and (world[feet, 2] < grade[feet] - 0.08).all(),
                "Hawke marker support",
            )
            local = (world - bed.xyz) * [100, -100, 100]
            materials = list(stone.slots_by_mat)
            uv = np.array(stone.uvs)
            for face, slot in zip(stone.faces, stone.slots, strict=True):
                material = "/Game/MarketSquare/Exteriors_3L1/MI_3L_" + materials[slot]
                bed.parts.setdefault(material, []).append(
                    (local[face].tolist(), uv[face].tolist(), [(1.0, 1.0, 1.0)] * 3)
                )
        return bed


base = planting("AN")
DATA = base.data
group = Hawke(base.public, DATA, base.exclusions)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
