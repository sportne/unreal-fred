"""Block GL in the western and northern residential expansion."""

from collections import defaultdict

from . import glpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, PAINT, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2309590: (3, 4, "Zinc"),
    2309592: (3, 2, "Zinc"),
    2309596: (5, 4, "Zinc"),
    2309605: (5, 2, "Zinc"),
    2309614: (1, 2, "Zinc"),
    2309615: (4, 2, "Zinc"),
    2309617: (2, 4, "Zinc"),
}
PLANS = {
    **secondary((2309632,), aligned=True),
    2309576: house(1, BUFF, align=1, bays=5, stories=1, fold="hip"),
    2309583: house(1, MIST, align=1, cross=True, stories=1),
    2309587: house(1, CREAM, align=0, stories=1),
    2309597: house(1, MIST, align=1, fold="hip", stories=1),
    2309599: house(
        2,
        CREAM,
        PAINT + "ReBrown_2bd4802a05e398c3",
        align=2,
        extra={0: (1, None)},
        shield="DeepPine",
    ),
    2309603: house(3, "Whitewash", align=3, cross=True, stories=1),
    2309606: Design("Whitewash", 1, 0, 2, None, "Zinc", align=0),
    2309608: Design("Whitewash", 1, 3, 3, None, "Zinc", align=3),
    2309610: house(
        9,
        c.BRICK,
        align=0,
        extra={7: (1, None), 11: (1, None)},
        paint="Ivory",
        cover=True,
    ),
    2309616: house(
        5,
        MIST,
        PAINT + "SoAsh_03f2c62ad6868ce5",
        align=5,
        cross=True,
        stories=1,
        paint="Mahogany",
        shield="navy",
    ),
    2309620: Design("Whitewash", 1, 3, 3, None, "Zinc", align=3),
    2309621: house(5, BUFF, align=5, stories=1, bays=5, fold="hip"),
    2309622: house(
        1,
        c.BRICK,
        align=1,
        fold="hip",
        extra={3: (2, None), 5: (1, None), 6: (5, None), 8: (3, None), 11: (3, None)},
    ),
    2309626: house(7, "Whitewash", align=0, stories=1),
    2309633: house(3, MIST, align=3, cross=True),
    2309636: house(4, CREAM, align=4, stories=1, fold="hip", extra={7: (3, None)}),
    2309647: house(6, BUFF, align=6, stories=1, extra={4: (1, None), 7: (3, None)}),
}


class Dandridge(District):
    def build(self, key):
        if key == "VGIN:2309592":
            # The survey strip follows the recessed window bay. Keep its
            # owner but place the entry gable on the Brent door and walk.
            front = walls(self.site(2309603))[PLANS[2309603].front]
            center = front.w / 2
            portico = h.plane(
                front.pt(center - 1.48, 0, 0)[:2],
                front.pt(center + 1.48, 0, 0)[:2],
            )
            mesh = defaultdict(list)
            porch(
                mesh,
                portico,
                1.78,
                self.grade(front, center) + 2.767,
                2,
                "Zinc",
                peak=0.873,
                ground=self.ground,
            )
            return mesh, []
        mesh, panels = super().build(key)
        if key == "VGIN:2309599":
            # The entrance turns west on this corner. Carry the shutters
            # around to the three bays on the north-facing gable.
            for pane in panels:
                if pane.indices[0] == 5:
                    h.shutters(mesh, pane, "DeepPine")
        if key == "VGIN:2309610":
            p = walls(self.site(2309610))[9]
            x = p.w / 2
            z = self.grade(p, x) + 7.32
            j = c.Joinery(mesh, p)
            j.box("Ivory", x - 0.489, x + 0.489, z, z + 0.717, 0.108)
            for i in range(5):
                sill = z + 0.085 + i * 0.116
                j.box("Sash", x - 0.398, x + 0.398, sill, sill + 0.078, 0.15, 0.076)
        return mesh, panels


group = Dandridge(
    "GL",
    glpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309576, 2309587, 2309599, 2309616, 2309621, 2309633),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
