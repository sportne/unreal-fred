"""Formal grounds. A pair of rounded topiary rows with lower box borders."""

from functools import cached_property

from . import alpublic
from .houses import footprint
from .planting import Garden
from .plants import GRID, HERE, PREFIX, charles, kit, low, np, sh

DATA = kit.load(HERE / "alplants.json")
BOX = PREFIX + "ALBox"


def topiary():
    """Round the existing clipped foliage, keeping the original rooted stems."""
    result = low.geometry(low.HEDGE)

    def round_tip(pt):
        x, y, z = pt
        t = min(1, max(0, (z - 35) / 40))
        factor = np.sqrt(1 - 0.79 * t * t)
        return float(x * factor), float(y * factor), z

    return {
        slot: [(tuple(round_tip(p) for p in xyz), uv, rgb) for xyz, uv, rgb in parts]
        for slot, parts in result.items()
    }


class Manor(Garden):
    @cached_property
    def grounds(self):
        bodies = [
            sh.transform(footprint(f"VGIN:{i}"), lambda xy: xy @ GRID.T).buffer(
                0.61, join_style="mitre"
            )
            for i in self.data["reserve"]
        ]
        cuts = [sh.box(*b) for b in self.data["cuts"]]
        return self.public.green().difference(sh.union_all(bodies + cuts))

    def lawns(self):
        for name, evidence in self.data["groups"].items():
            yield (
                name,
                self.grounds,
                evidence,
                [charles.drift(*s) for s in self.data["lawns"][name]["drifts"]],
            )

    def lawn(self, name, area, evidence, clusters):
        bed = super().lawn(name, area, evidence, clusters)
        # Break up parallel repeats across the open lawn. Derive both UV
        # offsets and tint from position so cut triangles still share edges.
        sod = bed.parts[kit.SOD]
        uv = np.asarray([face[1] for face in sod]) @ [[0.78, 0.31], [-0.31, 0.78]]
        phase = np.sin(uv[..., ::-1] * [0.61, 0.49])
        color = (0.89 + 0.05 * phase.mean(axis=2, keepdims=True)) * [1, 0.99, 1]
        sod[:] = [
            (face[0], texture, tint)
            for face, texture, tint in zip(
                sod, (uv + 0.21 * phase).tolist(), color.tolist(), strict=True
            )
        ]
        for j, (x, start, end) in enumerate(self.data["rows"]):
            count = 1 + round((end - start) / 1.14)
            for i, y in enumerate(np.linspace(start, end, count)):
                bed.plant(
                    f"box{j}_{i}", (x, y), low.HEDGE, (1.38, 1.29, 1.81), 90, 0.008
                )
        return bed

    @cached_property
    def _transfer(self):
        # Replace only the foliage above stem height. Bed tests use the same
        # root positions and a conservative, untrimmed crown envelope.
        rows, meshes = super()._transfer
        for row in rows:
            if "_box" in row["id"]:
                row["mesh"] = BOX
        meshes[BOX] = topiary()
        return rows, meshes


group = Manor(alpublic, DATA)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
