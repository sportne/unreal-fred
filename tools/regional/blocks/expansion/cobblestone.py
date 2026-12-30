"""Cobblestone apartment, townhouse and garage variations.

Use the long surveyed faces to align the stair, balcony shafts and hipped
roof on these rotated lots. Repeated balcony bays are inferred from the
spacing of the projections. The center of the roof remains flat.
"""

from dataclasses import replace

from .ajfronts import balcony
from .civic import pediment, steps
from .districtfronts import District, dormer_row
from .folded import FoldedRoof
from .fronts import BUFF, PAINT, Design, c, h
from .westfronts import mechanical, walls

# long entry elevation, opposite entrance, balconies on each side, roof dormers
COURTS = {
    2315711: (8, 37, (4, 15, 35, 39), (4, 6, 15)),
    2315727: (8, 37, (4, 15, 35, 39), (4, 6, 15)),
    2315734: (20, 53, (16, 27, 49, 54), (16, 18, 27)),
    2309211: (49, 18, (16, 22, 45, 56), (45, 47, 56)),
    2315735: (48, 20, (16, 22, 44, 55), (44, 46, 55)),
    2315757: (48, 20, (16, 22, 44, 55), (44, 46, 55)),
    2315738: (36, 8, (4, 10, 32, 43), (32, 34, 43)),
    2315776: (20, 53, (49, 55, 16, 27), (16, 18, 27)),
}
ROWS = {
    2315807: (63, 24, (53, 59, 67, 73), (14, 22, 26, 32)),
    2316253: (58, 21, (48, 54, 62, 68), (14, 18, 24, 28)),
}


def apartment(i):
    front, rear, galleries, _ = COURTS[i]
    ends = tuple(j for j in galleries if walls(h.footprint(f"VGIN:{i}"))[j].w > 10)
    return Design(
        c.BRICK,
        4,
        front,
        3,
        1,
        PAINT + "SoAsh_03f2c62ad6868ce5",
        "Sash",
        align=front,
        fold="well",
        pitch=0.578,
        landing=0.287 if i in (2315711, 2315727) else 0.339,
        extra={
            rear: (3, 1),
            **{j: ((3 if j in ends else 1), None) for j in galleries},
            **({27: (1, None)} if i == 2315757 else {}),
        },
        balconies=galleries,
        alternating=ends,
        faces={j: BUFF for j in galleries},
    )


def row(i):
    front, rear, left, right = ROWS[i]
    return Design(
        c.BRICK,
        3,
        front,
        3,
        1,
        "Zinc",
        "Sash",
        align=front,
        fold="well",
        pitch=0.398,
        extra={
            rear: (3, 1),
            **{k: (3, 1) for k in left},
            **({18: (3, 1), 24: (3, 1)} if i == 2316253 else {}),
        },
        faces={k: "Whitewash" for k in left + right},
        cover=True,
    )


class Cobblestone(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i not in COURTS and i not in ROWS:
            return mesh, panels
        d = self.plans[i]
        shape = self.site(i)
        edges = walls(shape)
        face = edges[d.front]
        grade = self.grade(face, face.w / 2)
        eave = grade + d.floors * 3.35 + 0.12
        roof = FoldedRoof(shape, 0, d.fold, eave, face.n, d.pitch)
        a, b, l, r, _ = roof.cells[0]
        units = []
        for offset in (-0.289, -0.211, -0.069, 0.069, 0.211, 0.289):
            loc = roof.xy(((a + b) / 2, (l + r) / 2 + offset * (r - l)))
            u, v, _ = c.street((*loc, 0))
            units.append((u, v, 1.102))
        mechanical(mesh, units, roof.height(roof.xy(((a + b) / 2, (l + r) / 2))))
        if i in ROWS:
            for k in ROWS[i][2]:
                pediment(mesh, edges[k], eave - 0.111, 4.122, 0.991, 3.478, d.roof)
            return mesh, panels
        for q in panels:
            if q.mat == "HouseDoor":
                if q.indices[0] == d.front:
                    count = (
                        3 if i in (2315735, 2315757, 2315711, 2315727, 2315734) else 2
                    )
                    width = 1.83 if i == 2315738 else 2.729
                    toe = self.grade(q, 0, q.depth + 1.566)
                    rise = (
                        0.163
                        if i == 2315738
                        else max(0.115, min(0.177, (q.origin[2] - 0.102 - toe) / count))
                    )
                    if i == 2315727:
                        # The lowest riser crosses a 14 cm crossfall.
                        rise += 0.009
                    steps(mesh, q, 1.544 - (count - 1) * 0.347, width, count, rise=rise)
                j = h.Timber(mesh, q)
                for s in (-0.863, 0.863):
                    j.box(
                        "Ivory", s - 0.106, s + 0.106, -0.083, q.h + 0.188, 0.369, 0.151
                    )
                j.box("Ivory", -1.301, 1.301, q.h + 0.144, q.h + 0.312, 1.262, 0.171)
            if q.mat == "BalconyDoor":
                base = replace(q, origin=q.pt(0, -0.263, q.depth))
                j = h.Timber(mesh, base)
                balcony(j, 0, 0, "Sash")
                for x in (-1.352, 1.352):
                    j.box("Ivory", x - 0.094, x + 0.094, 0.117, 3.352, 1.293, 1.088)
                    j.box(BUFF, x - 0.056, x + 0.056, 0.098, 3.311, 1.093, -0.009)
                if q.indices[2] == 3:
                    j.box("Ivory", -1.467, 1.467, 3.107, 3.341, 1.467, -0.008)
                    j.box(d.roof, -1.483, 1.483, 3.341, 3.438, 1.538, -0.009)
        for k in COURTS[i][3]:
            dormer_row(
                mesh,
                shape,
                replace(d, front=k),
                eave,
                2 if edges[k].w > 7 else 1,
                0.794,
                roof=roof,
            )
        pediment(mesh, face, eave - 0.067, 7.551, 1.893, 3.702, d.roof)
        return mesh, panels
