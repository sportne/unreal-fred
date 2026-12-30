"""Block CG near Littlepage."""

from . import cgpublic
from .districtfronts import District, dormer_row, house, secondary, wing
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {2312026: (1, 4, "Zinc"), 2312101: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2312025,
            2312034,
            2312040,
            2312044,
            2312045,
            2312053,
            2312054,
            2312057,
            2312059,
            2312063,
            2312064,
            2312072,
            2312078,
            2312085,
            2312089,
        )
    ),
    2312013: house(7, c.BRICK, align=7, cross=True, extra={4: (1, 0)}),
    2312027: house(1, CREAM, bays=2, align=1, cross=True, extra={3: (2, None)}),
    2312030: house(3, "Whitewash", align=3, cross=True),
    2312039: house(3, c.BRICK, align=3),
    2312043: house(5, "Whitewash", door=None, stories=1, align=5),
    2312050: house(
        3, c.BRICK, align=3, pitch=0.478, bays=1, extra={1: (1, None), 5: (1, None)}
    ),
    2312051: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2312055: house(
        5, BUFF, "tan", align=5, pitch=0.717, bays=1, extra={9: (1, None), 7: (1, None)}
    ),
    2312062: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2312070: house(2, c.BRICK, align=2, bays=2, extra={5: (3, 1)}),
    2312077: house(
        3, "Whitewash", align=3, pitch=0.431, fold=2, bays=3, extra={17: (3, None)}
    ),
    2312080: house(9, MIST, align=9, cross=True),
    2312082: house(1, "Whitewash", door=None, stories=1, align=1),
    2312084: house(11, "Whitewash", align=11, cross=True),
    2312092: house(7, CREAM, align=7, cross=True),
    2312097: house(7, MIST, bays=1, align=7, cross=True, extra={9: (1, None)}),
    2312102: house(13, "Whitewash", align=13, fold="hip", extra={8: (3, 1)}),
}


class Littlepage(District):
    def build(self, key):
        if key != "VGIN:2312055":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2312050, 2312055):
            from dataclasses import replace

            # The rear extension is set in from both gable ends. Give the
            # wider front its own ridge, terminating at the eave corners.
            if i == 2312055:
                front, design = wing(
                    key,
                    list(range(3, 13)),
                    replace(d, extra={**d.extra, 12: (0, None)}),
                )
                extension = wing(
                    key,
                    [0, 1, 2, 3, 12, 13],
                    Design(
                        BUFF, 2, 13, 2, None, "tan", align=13, fold="hip", closed=(3,)
                    ),
                )
                mesh, panels = self.sections(self.site(i), [(front, design), extension])
                for index in (design.front, (design.front + 4) % 10):
                    dormer_row(mesh, front, replace(design, front=index), z, 1, 0.729)
            else:
                for index in (1, 5):
                    dormer_row(mesh, self.site(i), replace(d, front=index), z, 1, 0.921)
        if i == 2312030:
            porch(mesh, p, 1.526, z - 3.874, 2, "Zinc", ground=cgpublic)
        if i == 2312077:
            dormer_row(mesh, self.site(i), d, z, 2, 1.145)

        return mesh, panels


group = Littlepage(
    "CG",
    cgpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312027, 2312050, 2312055, 2312077, 2312080, 2312084, 2312092),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
