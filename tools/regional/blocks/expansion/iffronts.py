"""Block IF in the western and northern residential expansion."""

from dataclasses import dataclass

from . import ifpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, PAINT, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}


@dataclass(frozen=True)
class Garage(Design):
    owner: int = 0


def garage(i):
    edge = 35 if i == 2315708 else 1
    count = 3 if i == 2315799 else 10
    return Garage(
        BUFF,
        1,
        edge,
        count,
        None,
        PAINT + "SoAsh_03f2c62ad6868ce5",
        owner=i,
        garage=True,
        service_finish="Flashing",
        align=edge,
        pitch=0.343,
        closed=tuple(k for k in range(36) if k != edge),
    )


PLANS = {
    **secondary((2315703, 2315709, 2316366), aligned=True),
    2315701: house(3, CREAM, align=0, stories=1),
    2315710: house(6, c.BRICK, align=7, stories=1),
    **{
        i: garage(i)
        for i in (
            2315706,
            2315707,
            2315708,
            2315715,
            2315726,
            2315740,
            2315799,
            2316204,
            2316271,
            2316331,
        )
    },
}


# The eave outlines extend over the Cobblestone walk. Estimated recesses
# keep the front doors and roof edges fixed. The short three-bay row
# (2315799) only has storage depth here.
SETBACK = {
    2315706: 0.96,
    2315707: 0.85,
    2315715: 0.77,
    2315726: 0.68,
    2315740: 0.55,
    2315799: 0.90,
    2316204: 0.27,
}


class Cobblestone(District):
    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        # Only the rectangular garage rows have a continuous blind back.
        if isinstance(d, Garage) and d.front == 1 and i != d.front:
            inset = SETBACK.get(d.owner, 0)
            if inset:
                left, _, right, back = walls(self.site(d.owner))
                a = right.pt(right.w - inset, 0, 0)[:2]
                b = left.pt(inset, 0, 0)[:2]
                if i == 0:
                    wall = h.plane(b, left.pt(left.w, 0, 0)[:2])
                elif i == 2:
                    wall = h.plane(right.origin[:2], a)
                else:
                    wall = h.plane(a, b)
                    c.add(
                        mesh,
                        CREAM,
                        back.pt(0, cap, 0),
                        (*a, cap),
                        (*b, cap),
                        back.pt(back.w, cap, 0),
                    )
            if i == 3:
                # Raised dividers follow the bay spacing on the rail side.
                j = c.Joinery(mesh, wall)
                curb = max(self.grade(wall, x) for x in (0, wall.w / 2, wall.w)) + 0.31
                j.box("Ash", 0, wall.w, base, curb, 0.054)
                j.box("Zinc", 0, wall.w, curb, curb + 0.053, 0.072)
                for k in range(1, d.bays):
                    x = k * wall.w / d.bays
                    j.box(CREAM, x - 0.092, x + 0.092, curb + 0.053, cap, 0.113)
        super().facade(mesh, panels, wall, i, d, base, level, cap)


group = Cobblestone("IF", ifpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
