"""Block BA by Jackson and Lafayette."""

from dataclasses import replace

from . import bapublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, Block, Design, c, h, sh
from .southfronts import parts
from .westfronts import mechanical, walls

PROTECTED = (2316813, 2316824, 2316834, 2316862)
PORCHES = {
    2316955: (2, 2, "Zinc"),
    2316969: (2, 2, "Zinc"),
    2316978: (2, 2, "Zinc"),
    2316989: (2, 2, "Zinc"),
    2317003: (2, 2, "Zinc"),
    2316952: (2, 2, "Zinc"),
    2316961: (2, 2, "Zinc"),
    2316974: (2, 2, "Zinc"),
    2316985: (2, 2, "Zinc"),
    2316995: (2, 2, "Zinc"),
    2316928: (0, 2, "Tar"),
    2316939: (0, 2, "Tar"),
    2316945: (0, 2, "Tar"),
    2316963: (0, 2, "Tar"),
    2316984: (0, 2, "Tar"),
    2316959: (0, 4, "navy"),
    2317040: (3, 2, "Zinc"),
    2316889: (3, 2, "Zinc"),
    2316886: (3, 2, "Zinc"),
}
MIA = {2316937: 0, 2316948: 0, 2316960: 2, 2316973: 0, 2316982: 2, 2316994: 0}
# Five Sophia apartments have the entrance on the recessed wall of
# the portico. Keep the terrace above the forward pair of windows.
PORTICOS = {
    2316954: 2316955,
    2316975: 2316969,
    2316981: 2316978,
    2316987: 2316989,
    2317008: 2317003,
}
SOPHIA = {
    2316941: 2,
    2316954: 2,
    2316962: 2,
    2316975: 6,
    2316981: 6,
    2316987: 2,
    2317000: 4,
    2317008: 6,
}
WINGS = {
    2316983: (
        Design(
            "Whitewash",
            1,
            4,
            3,
            1,
            "pale",
            fold="vault",
            align=1,
            pitch=0.398,
            raise_eave=1.739,
        ),
        Design(
            c.BRICK,
            3,
            2,
            3,
            1,
            c.SLATE,
            "navy",
            align=2,
            pitch=0.53,
            extra={0: (3, 1), 4: (3, 1)},
        ),
    )
}
PLANS = {
    **{
        i: Design(
            "InfillBrick",
            3,
            j,
            3,
            1,
            "Tar",
            "Sash",
            extra={2 if i in (2316937, 2316994) else 4: (3, 1)},
        )
        for i, j in MIA.items()
    },
    **{
        i: Design(
            c.BRICK,
            3,
            j,
            2,
            None if i in PORTICOS else 0,
            "Membrane",
            "Sash",
            extra={
                4 if i == 2316941 else 0: (2, 1),
                **({4: (1, 0)} if i in PORTICOS else {}),
            },
        )
        for i, j in SOPHIA.items()
    },
    **secondary(
        (
            2316815,
            2316822,
            2316827,
            2316828,
            2316836,
            2316841,
            2316843,
            2316867,
            2316900,
            2316907,
            2316917,
            2316944,
            2316958,
            2316968,
            2316970,
            2316993,
            2317004,
            2317010,
            2317015,
            2317016,
            2317020,
            2317022,
            2317026,
            2317036,
        )
    ),
    2316868: house(0, "Whitewash", cross=True),
    2316876: house(0, BUFF, "Zinc", bays=2),
    2316897: house(0, CREAM, "redroof", bays=2),
    2316911: house(0, "Whitewash", "redroof", bays=2),
    2316920: house(0, c.BRICK, bays=5, cross=True),
    2316926: house(2, CREAM, "Zinc", stories=1, door=None, bays=1),
    2316935: Design("Whitewash", 1, 8, 3, 1, "Membrane"),
    2316884: house(1, CREAM, "Zinc", bays=2),
    2316895: house(3, c.BRICK, bays=3, align=3, pitch=0.518),
    2316902: house(3, BUFF, "Tar", shutters=False, bays=1),
    2316925: Design("InfillBrick", 2, 1, 3, 1, "Membrane", extra={4: (7, 3)}),
    2317001: house(0, CREAM, cross=True),
    2317009: house(0, BUFF, "Zinc", cross=True, stories=1),
    2317012: house(3, c.BRICK, "Tar", bays=5, extra={0: (1, 0)}),
    2317021: house(5, CREAM, "Zinc"),
    2317030: house(5, "Whitewash", "redroof"),
    2317039: house(7, BLUE, fold="hip"),
    2317045: house(5, "Whitewash", cross=True),
    2317049: house(3, MIST, "Zinc", bays=2),
}


class Upper(Block):
    """The third-floor deck replaces terrain for a setback storey."""

    def grade(self, p, x, d=0.08):
        return self.ground

    def clear(self, *args):
        return True


def terrace(mesh, panels, p, z, west, roof):
    # Measure back from the recessed entry face and terminate the rail
    # before the projecting masonry of each neighbor.
    a, b = 0.107, p.w - 0.107
    u = Upper("BA", z, {})
    strip = sh.orient_polygons(
        sh.Polygon(
            [
                p.pt(x, 0, -d)[:2]
                for x, d in ((a, 1.52), (b, 1.52), (b, 9.013), (a, 9.013))
            ]
        )
    )
    walls_above = walls(strip)
    front = max(
        range(len(walls_above)),
        key=lambda i: sum(a * b for a, b in zip(walls_above[i].n, p.n)),
    )
    upper, openings = u.piece(
        strip,
        Design(
            "InfillBrick",
            1,
            front,
            2,
            0,
            roof,
            "Sash",
            closed=((front + 1) % 4, (front + 3) % 4),
        ),
    )
    for path, rows in upper.items():
        mesh[path].extend(rows)
    panels.extend(
        replace(p, mat="BalconyDoor") if p.mat == "HouseDoor" else p for p in openings
    )
    j = h.Timber(mesh, p)
    for k in range(15):
        x = a + (b - a) * k / 14
        j.box("Sash", x - 0.026, x + 0.026, z - 0.065, z + 1.076, -0.045, -0.116)
    j.box("Sash", a - 0.041, b + 0.041, z + 1.048, z + 1.146, -0.018, -0.154)
    for x in (a, b):
        j.box("Sash", x - 0.034, x + 0.034, z + 1.041, z + 1.137, -0.145, -1.572)
    if not west:
        u, v, _ = c.street(p.pt(p.w * 0.5, 0, -6.517))
        mechanical(mesh, [(u, v, 0.794)], z + 3.47)


class Jackson(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316895:
            dormer_row(mesh, self.site(i), d, z, 2)
        if i == 2316925:
            mechanical(mesh, [(-82, 596, 1.58)], z)
        if i == 2316983:
            shape = parts(i)[1]
            d = WINGS[i][1]
            for edge in (0, 2, 4):
                z = self.grade(walls(shape)[2], walls(shape)[2].w / 2) + 10.17
                dormer_row(
                    mesh,
                    shape,
                    replace(d, front=edge),
                    z,
                    1,
                    1.384 if edge != 2 else 0.916,
                )
            for door in panels:
                if door.mat == "HouseDoor" and door.indices[0] in (0, 2, 4):
                    j = c.Joinery(mesh, door)
                    j.box("navy", -1.352, 1.352, 2.671, 2.971, 1.137)
        if i in MIA or i in SOPHIA:
            terrace(mesh, panels, p, z, i in MIA, d.roof)

        return mesh, panels


group = Jackson(
    "BA", bapublic, PLANS, porches=PORCHES, protected=PROTECTED, wings=WINGS
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
