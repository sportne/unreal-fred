"""Brompton rear gardens and the pale mature trunk visible between houses."""

from .planting import Garden, planting
from .plants import kit, low, np


class Gardens(Garden):
    def tree(self, entry, shapes):
        bed = super().tree(entry, shapes)
        if entry[0] != "CDGreen01":
            return bed
        # Follow the original city mesh up through its first forks. Keep
        # darker wood on the roots, twig tips and irregular patches of bark.
        mesh = kit.load(kit.SAVED / "phase4a1/transfer/BroadTree.json")["meshes"][0]
        pos = np.array(mesh["vertices"])
        faces = np.array(mesh["faces"])[np.asarray(mesh["slots"]) == 0]
        xyz = pos + 0.004 * np.array(mesh["normals"])
        row = bed.rows[0]
        frame = kit.basis(
            {"yaw_deg": row["rotation"][1], "pitch_deg": 0, "roll_deg": 0}
        )
        base = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
        local = ((xyz * row["scale"] * [1, -1, 1]) @ frame + base - bed.xyz) * [
            100,
            -100,
            100,
        ]
        bed.parts.setdefault(low.PALETTE, [])
        for face, (x, y, z) in zip(faces, pos[faces].mean(axis=1), strict=True):
            mottling = np.sin(43 * x + 7 * z) * np.cos(47 * y - 16 * z)
            if 0.08 < z < 3.65 and mottling > -0.72:
                shade = 0.50 + 0.19 * float(mottling)
                low.solid(
                    bed.parts,
                    *local[face].tolist(),
                    (shade, shade * 0.95, shade * 0.84),
                    True,
                )
        return bed


base = planting("CD")
DATA = base.data
group = Gardens(base.public, DATA, base.exclusions)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
