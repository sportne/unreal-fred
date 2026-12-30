"""Block FJ south of Lafayette."""

from . import fjpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2309184: (1, 2, "Zinc"),
    2309192: (1, 2, "Zinc"),
    2309195: (1, 2, "Zinc"),
    2309203: (1, 2, "Zinc"),
    2309207: (3, 2, "Zinc"),
    2309204: (3, 2, "Zinc"),
}
PLANS = {
    **secondary((2309198, 2309200, 2309205, 2309209)),
    2309196: Design(
        "Whitewash",
        1,
        3,
        1,
        0,
        "Zinc",
        align=3,
        pitch=0.282,
        closed=(0, 2),
        extra={1: (1, None)},
        raise_eave=-0.164,
    ),
    2309183: house(2, MIST, align=2, stories=1),
    2309185: Design(
        c.BRICK,
        1,
        3,
        1,
        0,
        "Membrane",
        extra={5: (4, None)},
        workshop=True,
        raise_eave=1.235,
    ),
    2309186: house(7, BUFF, align=7, stories=1),
    2309187: Design(
        c.BRICK,
        1,
        5,
        19,
        (3, 10, 15),
        "Membrane",
        "Sash",
        raise_eave=2.726,
        extra={7: (22, (4, 18)), 0: (7, None), 6: (7, None)},
        workshop=True,
    ),
    2309190: house(5, "Whitewash", align=0, bays=2),
    2309191: Design("Whitewash", 1, 0, 1, None, c.SLATE, align=1, garage=True),
    2309199: house(3, CREAM, align=3, stories=1, door=None),
    2309202: house(3, CREAM, align=0, door=None),
    2309206: house(3, CREAM, align=0),
    2309201: house(5, "Whitewash", align=4),
    2309210: house(7, BLUE, align=4),
    2309213: house(11, "Whitewash", align=11, stories=1),
    2309215: house(3, CREAM, align=3, fold="hip", stories=1),
}


class StationRows(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309187:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            # Glass-sided roof monitor set back all around the factory.
            from dataclasses import replace

            center = h.Timber(
                mesh, replace(c.east(1071.34, 796.69, z), n=c.xyz(0, 1, 0)[:2])
            )
            center.box("Ivory", -28.134, 28.134, 1.91, 2.14, 3.014, -3.014)
            center.box("Flashing", -28, 28, -0.03, 0.258, 2.832, -2.832)
            for sign in (-1, 1):
                edge = sign * 27.9
                center.box(
                    "Whitewash", edge - 0.1, edge + 0.1, 0.253, 1.918, 2.832, -2.832
                )
                for t in range(-10, 10):
                    a = t * 2.78
                    center.box(
                        "Ivory",
                        a,
                        a + 0.081,
                        0.252,
                        1.915,
                        sign * 2.75 + 0.058,
                        sign * 2.75 - 0.058,
                    )
                    center.box(
                        "RetailGlass",
                        a + 0.081,
                        a + 2.78,
                        0.258,
                        1.91,
                        sign * 2.65 + 0.026,
                        sign * 2.65 - 0.026,
                    )
            mechanical(mesh, [(1040, 790, 1.2), (1044, 790, 1.2), (1103, 801, 1.3)], z)

        return mesh, panels


group = StationRows(
    "FJ",
    fjpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309186, 2309210, 2309213),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
