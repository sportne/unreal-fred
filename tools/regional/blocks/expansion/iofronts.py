"""Block IO in the western and northern residential expansion."""

from . import iopublic
from .civic import steps
from .districtfronts import (
    District,
)
from .fronts import BUFF, CREAM, MIST, PAINT, Design, c
from .hyfronts import garden_decks

PROTECTED = ()
PORCHES = {}


def row(runs):
    out = {}
    for index, (side, levels, units) in enumerate(runs):
        for pos, unit in enumerate(units):
            i = 2310000 + unit
            front = {
                7702: 3,
                7709: 4,
                7714: 4,
                7715: 3,
                7716: 4,
                7717: 4,
                7725: 3,
                7729: 3,
                7769: 2,
                7770: 2,
                7772: 2,
            }.get(unit, side)
            rear = {7709: 2, 7722: 4, 7725: 1, 7765: 3, 7769: 4, 7770: 4, 7772: 5}.get(
                unit, (side + 2) % 4
            )
            finish = ("Whitewash", CREAM, BUFF, MIST, "Limewash")[
                (pos // 2 + index) % 5
            ]
            roof = PAINT + "SoAsh_03f2c62ad6868ce5" if index % 3 == 2 else c.SLATE
            out[i] = Design(
                finish,
                levels,
                front,
                2,
                pos % 2,
                roof,
                "Sash",
                align=front,
                pitch=0.349 if levels == 3 else 0.421,
                cover=True,
                landing=0.458,
                extra={rear: (1, None)},
                balconies=(rear,),
                shutters=index % 3 == 0,
                gable=3.672 if pos % 3 == 1 else 0,
            )
    return out


PLANS = {
    2317732: Design(
        "Limewash", 1, 3, 1, None, c.SLATE, align=0, pitch=0.39, closed=(1,)
    ),
    **row(
        (
            (1, 2, [7775, 7774, 7773]),
            (3, 2, [7754, 7752, 7750, 7740, 7739, 7738]),
            (3, 3, [7736, 7734, 7730, 7727]),
            (3, 3, [7724, 7721, 7719, 7717, 7716, 7714]),
            (3, 3, [7712, 7711, 7709, 7707]),
            (2, 2, [7701, 7702, 7704, 7705, 7706, 7708]),
            (2, 2, [7713, 7715, 7718, 7722, 7725, 7729]),
            (1, 3, [7761, 7760, 7764, 7763]),
            (1, 3, [7768, 7767, 7769, 7770, 7772, 7771]),
            (0, 2, [7766, 7765, 7762, 7759, 7758, 7757]),
        )
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            if i == 2317732:
                return mesh, panels
            door = next(a for a in panels if a.mat == "HouseDoor")
            toe = min(
                self.grade(door, x, door.depth + 1.287) for x in (-0.681, 0, 0.681)
            )
            delta = (
                door.origin[2]
                - toe
                - (0.076 if i in (2317736, 2317738, 2317757) else 0.102)
            )
            steps(
                mesh,
                door,
                0.611,
                1.625,
                3,
                tread=0.338,
                rise=max(
                    0.12 if i in (2317736, 2317738, 2317757) else 0.111, delta / 3
                ),
            )
            garden_decks(self, mesh, panels, i)

        return mesh, panels


group = Stafford("IO", iopublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
