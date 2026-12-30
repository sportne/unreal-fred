"""Block AN along Fauquier and Hawke."""

from . import anpublic
from .districtfronts import District, house, secondary
from .fronts import CREAM, MIST, c
from .vfronts import OLIVE
from .westfronts import dormers, walls

PROTECTED = (2313002, 2313053)
PORCHES = {
    2312969: (3, 4, "Zinc"),
    2313035: (0, 2, "Zinc"),
    2313052: (0, 2, "redroof"),
    2313072: (2, 2, "Zinc"),
    2313079: (2, 2, "sage"),
}
PLANS = {
    **secondary(
        (
            2312978,
            2312985,
            2312993,
            2313015,
            2313017,
            2313018,
            2313039,
            2313040,
            2313041,
            2313042,
            2313044,
            2313056,
            2313063,
        )
    ),
    2312976: house(1, "Whitewash", bays=5, pitch=0.431, extra={0: (7, 3)}),
    2312980: house(1, MIST, bays=5),
    2312997: house(7, c.BRICK, bays=5, fold="hip"),
    2313003: house(7, CREAM, stories=1, fold="hip", extra={8: (3, 1)}),
    2313012: house(0, "Whitewash", cross=True),
    2313026: house(0, c.BRICK, stories=1, bays=5, fold="hip"),
    2313043: house(0, "Whitewash", "tan", cross=True),
    2313058: house(
        0, CREAM, pitch=0.473, details=((282.27, -457.841), (282.27, -461.516))
    ),
    2313070: house(4, MIST, cross=True),
    2313078: house(6, OLIVE, cross=True),
}


class Hawke(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312976:
            dormers(
                mesh,
                (277.576, 281.927),
                -374.232,
                z + 0.561,
                1,
                0.745,
                1.072,
                0.398,
                4.771,
            )

        return mesh, panels


group = Hawke("AN", anpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
