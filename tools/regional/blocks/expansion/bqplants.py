"""Estimated cemetery rows, with smaller uninscribed stones west of the walk."""

from .mplants import profile
from .planting import Garden, planting
from .plants import GRID, np, require, sh
from .public import ROLL


class BurialGround(Garden):
    def lawn(self, name, area, evidence, clusters):
        bed = super().lawn(name, area, evidence, clusters)
        old = np.fromfile(ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)[:, :2] / [
            100,
            -100,
        ]
        trunks = old[sh.contains_xy(self.public.district(), *old.T)] @ GRID.T
        centers = sh.MultiPoint([*trunks, *[row[1:3] for row in self.data["trees"]]])
        # A clear perimeter, both transverse walks and the crosswall remain open.
        if "plot" in self.data:
            free = area.intersection(sh.box(*self.data["plot"]))
        else:
            free = area.intersection(sh.box(-685, 12, -605, 233))
            free -= sh.box(-688, 105, -600, 115)
            free -= sh.Point(-649, 170).buffer(5.6)
        free = free.buffer(-1.15) - centers.buffer(2.7)
        sh.prepare(free)
        placements = []
        for x, y, n, spacing, scale in self.data["rows"]:
            for i in range(n):
                point = sh.Point(x + spacing * i, y)
                if not free.contains(point):
                    continue
                mesh = profile((i * 3 + int(y)) % 7)
                v = np.array(mesh.vertices)
                v[:, :2] *= scale
                v[:, 2] = np.where(v[:, 2] > 0, v[:, 2] * scale, v[:, 2])
                xy = v[:, :2] + np.array(point.coords[0]) @ GRID
                placements.append((mesh, v, xy))
        # Sample the slope for the whole field with a single terrain index.
        heights = iter(
            bed.height(np.concatenate([xy for _, _, xy in placements])) + 0.008
        )
        count = 0
        for mesh, v, xy in placements:
            z = np.fromiter(heights, float, count=len(xy))
            if np.ptp(z) > 0.13:
                continue
            world = np.c_[xy, v[:, 2] + z.mean()]
            feet = v[:, 2] < -0.15
            require((world[feet, 2] < z[feet] - 0.08).all(), "Exposed marker")
            local = (world - bed.xyz) * [100, -100, 100]
            slots = list(mesh.slots_by_mat)
            uv = np.array(mesh.uvs)
            for face, slot in zip(mesh.faces, mesh.slots, strict=True):
                key = "/Game/MarketSquare/Exteriors_3L1/MI_3L_" + slots[slot]
                bed.parts.setdefault(key, []).append(
                    (local[face].tolist(), uv[face].tolist(), [(1.0, 1.0, 1.0)] * 3)
                )
            count += 1
        require(
            count > (3 if "plot" in self.data else 200),
            "Check cemetery rows against ground",
        )
        return bed


base = planting("BQ")
DATA = base.data
group = BurialGround(base.public, DATA, base.exclusions)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
