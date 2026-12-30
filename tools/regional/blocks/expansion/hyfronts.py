"""Block HY in the western and northern residential expansion."""

from . import hypublic
from .civic import steps
from .districtfronts import (
    District,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, PAINT, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}


def row(runs):
    out = {}
    for index, units in enumerate(runs):
        for pos, unit in enumerate(units):
            i = 2310000 + unit
            front = (0 if unit != 7726 else 1, 1, 3, 2)[index]
            rear = (front + 2) % 4 if unit != 7726 else 3
            finish = ("Whitewash", CREAM, BUFF, MIST, "Limewash")[
                (pos // 2 + index) % 5
            ]
            roof = PAINT + "SoAsh_03f2c62ad6868ce5" if index == 3 else c.SLATE
            out[i] = Design(
                finish,
                3 if index in (1, 2) else 2,
                front,
                2,
                pos % 2,
                roof,
                "Sash",
                align=front,
                pitch=0.373,
                cover=True,
                landing=0.458,
                extra={rear: (1, None)},
                balconies=(rear,),
                shutters=index == 0,
                gable=3.672 if pos % 3 == 1 and unit != 7723 else 0,
            )
    return out


PLANS = {
    **secondary(
        (
            2317720,
            2317723,
            2317726,
            2317728,
            2317731,
            2317733,
            2317735,
            2317737,
            2317741,
            2317743,
            2317744,
            2317745,
            2317746,
            2317747,
            2317748,
            2317749,
            2317751,
            2317753,
            2317755,
            2317756,
        ),
        aligned=True,
    ),
    **row(
        (
            [7720, 7723, 7726, 7731],
            [7728, 7733, 7735, 7737],
            [7744, 7743, 7746, 7745, 7748, 7747],
            [7741, 7749, 7751, 7753, 7755, 7756],
        )
    ),
}


def garden_decks(group, mesh, panels, owner):
    """Shaw Court decks share a pair of posts from grade to the top rail."""
    doors = [p for p in panels if p.mat == "BalconyDoor"]
    if not doors:
        return
    edge = walls(group.site(owner))[doors[0].indices[0]]
    mid = edge.w / 2
    half = min(1.93, mid - 0.28)
    depth = 1.87
    if not group.clear(edge, mid - half, mid + half, depth):
        raise ValueError(("Check Shaw deck clearance", owner))
    left, right = mid - half, mid + half
    posts = (left + 0.105, right - 0.105)
    timber = PAINT + "ReBalcony_b0e4771537fdf8cc"
    floor = PAINT + "RvBark_abd091b3e4df10a6"
    rail = timber if owner % 4 < 2 else PAINT + "SoMetal_b95955902e632790"
    j = h.Timber(mesh, edge)
    levels = [q.origin[2] - 0.081 for q in doors]
    front = depth - 0.106
    for x in posts:
        z = group.grade(edge, x, front)
        j.box(
            "Stone",
            x - 0.123,
            x + 0.123,
            z - 0.181,
            z + 0.151,
            front + 0.123,
            front - 0.123,
        )
        j.box(
            timber,
            x - 0.074,
            x + 0.074,
            z + 0.126,
            max(levels) + 1.044,
            front + 0.074,
            front - 0.074,
        )
    for z in levels:
        j.box(floor, left, right, z - 0.113, z, depth, -0.025)
        j.box(timber, left, right, z - 0.311, z - 0.11, front + 0.081, front - 0.081)
        j.box(rail, left, right, z + 0.971, z + 1.047, front + 0.063, front - 0.063)
        for k in range(1, 20):
            x = posts[0] + (posts[1] - posts[0]) * k / 20
            j.box(
                rail,
                x - 0.023,
                x + 0.023,
                z - 0.009,
                z + 0.983,
                front + 0.023,
                front - 0.023,
            )
        for x in posts:
            j.box(
                rail, x - 0.054, x + 0.054, z + 0.965, z + 1.041, front - 0.058, -0.024
            )
            for k in range(1, 10):
                t = front * k / 10
                j.box(
                    rail,
                    x - 0.023,
                    x + 0.023,
                    z - 0.009,
                    z + 0.977,
                    t + 0.023,
                    t - 0.023,
                )
        for x in (*posts, mid):
            j.box(
                floor, x - 0.047, x + 0.047, z - 0.261, z - 0.11, front - 0.071, -0.024
            )


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )

            door = next(a for a in panels if a.mat == "HouseDoor")
            toe = min(
                self.grade(door, x, door.depth + 1.287) for x in (-0.681, 0, 0.681)
            )
            delta = door.origin[2] - toe - 0.102
            steps(mesh, door, 0.611, 1.625, 3, tread=0.338, rise=max(0.111, delta / 3))
            garden_decks(self, mesh, panels, i)
            if i in (2317746, 2317747, 2317723):
                solar_bank(
                    mesh, key, self.site(i), d, z, 3, 2, (-1,) if i != 2317723 else (1,)
                )

        return mesh, panels


group = Stafford("HY", hypublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
