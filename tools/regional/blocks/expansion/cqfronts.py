"""Block CQ near the canal."""

from . import cqpublic
from .civic import pediment
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {
    2320662: (0, 4, "Zinc"),
    2320674: (2, 2, "Zinc"),
    2320683: (1, 2, "Zinc"),
    2320695: (1, 2, "Zinc"),
    2320702: (1, 4, "Zinc"),
    2320715: (1, 4, "Zinc"),
    2320726: (1, 4, "Zinc"),
    2320731: (1, 2, "Zinc"),
    2320742: (1, (1.05, 2.62), "Zinc"),
    2321469: (2, 4, "Zinc"),
    2321490: (0, 4, "Zinc"),
    2320736: (1, 2, "Zinc"),
    2321356: (1, 2, "Zinc"),
    2321413: (1, 2, "Zinc"),
    2321440: (1, 4, "Zinc"),
    2321478: (2, 2, "Zinc"),
    2321482: (4, 3, "Zinc"),
    2321487: (2, 2, "Zinc"),
    2321525: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320631,
            2320632,
            2320636,
            2320657,
            2320661,
            2320663,
            2320664,
            2320666,
            2320668,
            2320671,
            2320685,
            2320688,
            2320720,
            2320725,
            2320737,
            2320757,
            2320763,
            2321365,
            2321375,
            2321391,
            2321396,
            2321426,
            2321449,
            2321454,
            2321466,
            2321468,
            2321476,
            2321480,
            2321481,
            2321484,
            2321488,
            2321495,
            2321498,
            2321501,
            2321505,
            2321506,
            2321519,
            2321522,
            2321532,
            2321535,
            2321538,
            2321556,
            2321558,
            2321569,
        )
    ),
    2320630: house(1, MIST, align=1, fold="hip"),
    2320637: Design(
        BUFF,
        1,
        24,
        3,
        1,
        "pale",
        "Mahogany",
        align=24,
        cross=True,
        raise_eave=3.686,
        pitch=0.431,
        portal=True,
        landing=0.638,
        extra={3: (6, None), 8: (3, None), 22: (5, None), 9: (0, None), 4: (0, None)},
        tall_lights=(3, 22),
    ),
    2320653: house(1, "Whitewash", align=1, stories=1, door=None),
    2320665: house(2, MIST, align=2, fold="hip"),
    2320667: house(0, CREAM, align=0, stories=1, door=None),
    2320669: house(4, CREAM, align=4, fold="hip", extra={6: (2, None)}),
    2320677: house(4, MIST, align=4, fold="hip"),
    2320693: house(3, "Whitewash", stories=1, align=3, door=0),
    2320703: house(1, MIST, stories=1, align=1),
    2320711: house(1, CREAM, stories=1, align=1, bays=1),
    2320714: house(1, "Whitewash", stories=1, align=1, cross=True),
    2320721: house(1, CREAM, stories=1, align=1, door=None),
    2320730: house(1, MIST, stories=1, align=1, cross=True),
    2320743: house(1, "Whitewash", stories=1, align=1),
    2320759: house(5, CREAM, stories=1, align=5, bays=2, door=0),
    2320775: house(1, "Whitewash", stories=1, align=1, cross=True, door=0),
    2321371: house(1, "Whitewash", align=1, fold="hip"),
    2321394: house(3, CREAM, align=3, fold="hip", extra={5: (2, None)}),
    2321410: house(9, c.BRICK, align=9, fold="hip", extra={10: (3, 1)}),
    2321412: house(1, "Whitewash", align=1, cross=True),
    2321417: house(1, MIST, align=1),
    2321428: house(7, CREAM, bays=1, align=7, cross=True, extra={1: (1, None)}),
    2321439: house(10, "Whitewash", align=10, fold="hip"),
    2321442: house(1, "Whitewash", bays=1, align=1, cross=True, extra={3: (1, None)}),
    2321452: Design(
        "Whitewash",
        1,
        1,
        1,
        None,
        "Zinc",
        align=0,
        garage=True,
        service_finish="DeepPine",
    ),
    2321463: house(1, MIST, align=1, cross=True),
    2321465: house(6, c.BRICK, align=6, fold="hip", extra={7: (7, None)}),
    2321471: house(10, BUFF, align=10, fold="hip", extra={5: (2, 1), 7: (2, None)}),
    2321477: house(2, "Whitewash", align=2, fold="hip", stories=1, bays=5),
    2321486: house(2, CREAM, align=2),
    2321500: house(4, "Whitewash", align=4, cross=True),
    2321507: house(0, CREAM, align=1, pitch=0.418, bays=5),
    2321515: house(6, c.BRICK, align=6, fold="hip"),
    2321530: house(4, "Whitewash", align=4, stories=1, pitch=0.391),
    2321539: house(2, MIST, align=2),
    2321551: house(6, "Whitewash", align=6, cross=True),
    2321568: house(9, CREAM, align=9, fold="hip"),
}


class Canal(District):
    def site(self, i):
        if i != 2320637:
            return super().site(i)
        # First two vertices mark the portico eave, ahead of the west wall.
        return h.sh.Polygon(h.outline("VGIN:2320637")[2:])

    def church(self, key, d):
        from dataclasses import replace
        from math import cos, pi, sin

        nave, front = wing(key, [2, 3, 4, 7, 8, 9, 22, 23, 24], d)
        front = replace(
            front,
            tall_lights=tuple(k for k, v in front.extra.items() if v[0] in (5, 6)),
        )
        transept = Design(
            BUFF,
            1,
            5,
            3,
            None,
            "pale",
            align=5,
            cross=True,
            pitch=0.348,
            raise_eave=0.952,
            extra={7: (0, None)},
        )
        hall = Design(
            BUFF,
            2,
            18,
            7,
            3,
            "pale",
            "Sash",
            align=18,
            pitch=0.38,
            extra={9: (0, None), 12: (5, 2), 15: (3, None), 17: (3, 1), 22: (0, None)},
        )
        wing_shape, annex = wing(key, list(range(9, 23)), hall)
        mesh, panels = self.sections(
            self.site(2320637),
            [(nave, front), wing(key, [4, 5, 6, 7], transept), (wing_shape, annex)],
        )
        q = walls(wing_shape)[annex.front]
        canopy(
            mesh,
            q,
            self.grade(q, q.w / 2) + 2.94,
            "Zinc",
            2.954,
            q.w / 2 - 3.726,
            q.w / 2 + 3.726,
        )
        p = walls(nave)[front.front]
        x = p.w / 2
        level = self.grade(p, x)
        head = level + 6.53
        entry = next(
            q
            for q in panels
            if q.mat == "HouseDoor"
            and q.indices[0] == front.front
            and q.indices[1] == 1
        )
        # The road here climbs across the entry by about 0.62 m.
        # Run the low treads into the terrain at the uphill end.
        step = c.Joinery(mesh, entry)
        for k in range(5):
            back = entry.depth + (0.0 if k == 0 else 1.232 + 0.333 * (k - 1))
            step.box(
                "Stone",
                -1.123,
                1.123,
                -1.218,
                -0.102 - k * 0.143,
                entry.depth + 1.232 + k * 0.333,
                back - 0.015,
            )
        j = h.Timber(mesh, p)
        # Match the column feet on a pair of stone cheeks. Each returns to
        # the side of the stair while the lower treads meet rising ground.
        datum = level + 1.117
        for lo, hi in ((x - 3.592, x - 1.12), (x + 1.12, x + 3.592)):
            j.box("Stone", lo, hi, level - 1.381, datum - 0.157, 3.492, 0.311)
            j.box("Ivory", lo - 0.012, hi + 0.012, datum - 0.157, datum, 3.554, 0.246)
        for offset in (-3.181, -1.541, 1.541, 3.181):
            h.column(
                j,
                x + offset,
                3.135,
                datum,
                head,
                0.18,
            )
        j.box("Ivory", x - 3.71, x + 3.71, head, head + 0.518, 3.612, -0.044)
        outer = h.plane(p.pt(0, 0, 3.527)[:2], p.pt(p.w, 0, 3.527)[:2])
        pediment(mesh, outer, head + 0.518, 7.544, 1.835, 3.638, "Zinc")
        for roofside in walls(nave):
            if roofside.w > 13.97:
                h.Timber(mesh, roofside).box(
                    "Ivory", 0, roofside.w, head + 0.281, head + 0.602, 0.32, -0.183
                )

        base = level + 10.212
        u, v, _ = c.street(p.pt(x, 0, -3.214))
        j = h.Timber(mesh, c.east(u, v, 0))
        for radius, a, b in ((1.845, -1.893, 2.59), (1.247, 2.661, 5.855)):
            j.box("Whitewash", -radius, radius, base + a, base + b, radius, -radius)
            lip = radius + 0.218
            j.box("Ivory", -lip, lip, base + b - 0.128, base + b + 0.167, lip, -lip)
            j.box("Zinc", -lip, lip, base + b + 0.168, base + b + 0.283, lip, -lip)
            for side in (1, -1):
                lo, hi = sorted((side * (radius - 0.045), side * (radius + 0.061)))
                z = base + b - 2.167
                j.box("Sash", -0.597, 0.597, z, z + 1.627, hi, lo)
                j.box("Sash", lo, hi, z, z + 1.627, 0.597, -0.597)
                for k in range(8):
                    t = z + 0.086 + k * 0.199
                    j.box("Ivory", -0.618, 0.618, t, t + 0.084, hi + 0.047, lo - 0.047)
                    j.box("Ivory", lo - 0.047, hi + 0.047, t, t + 0.084, 0.618, -0.618)
        ring = [
            c.xyz(u + 1.481 * cos(i * pi / 4), v + 1.481 * sin(i * pi / 4), base + 6.14)
            for i in range(8)
        ]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            c.add(mesh, "Sash", a, b, c.xyz(u, v, base + 14.661))
        j.box("Ivory", -0.044, 0.044, base + 14.445, base + 15.481, 0.044, -0.044)
        return mesh, panels

    def build(self, key):
        if key != "VGIN:2320637":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS and i != 2320637:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321507:
            solar_bank(mesh, key, self.site(i), d, z, 14, 3)
        if i == 2321530:
            dormer_row(mesh, self.site(i), d, z, 2, 1.135)
        if i == 2320637:
            return self.church(key, PLANS[i])

        return mesh, panels


group = Canal(
    "CQ",
    cqpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2320630,
        2320669,
        2320711,
        2321394,
        2321410,
        2321412,
        2321417,
        2321439,
        2321442,
        2321471,
        2321500,
        2321515,
        2321539,
        2321551,
        2321568,
    ),
)
POOL = (2320670, 2320672, 2320673)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
