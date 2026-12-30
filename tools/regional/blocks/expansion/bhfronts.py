"""Block BH between Hawke and Pitt."""

from dataclasses import replace

from . import bhpublic
from .civic import pediment
from .districtfronts import District, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, c, h
from .jfronts import rooflights
from .nfronts import porch

PROTECTED = (2321402, 2324456)
PORCHES = {
    2321541: (3, 2, "Zinc"),
    2321400: (1, 2, "Zinc"),
    2321406: (1, 2, "Zinc"),
    2321448: (0, 2, "Zinc"),
    2321548: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321434,
            2321447,
            2321461,
            2321479,
            2321493,
            2321509,
            2321512,
            2321513,
            2321531,
            2321533,
            2321537,
            2321543,
            2321550,
        )
    ),
    2321429: house(0, "Whitewash", fold="hip"),
    2321431: house(1, BUFF, door=None, stories=1, bays=1),
    2321436: house(3, CREAM, cross=True),
    2321438: house(3, MIST, cross=True),
    2321443: house(0, "Whitewash", bays=2, cross=True),
    2321453: house(0, CREAM, cross=True),
    2321472: house(
        1, MIST, bays=7, door=(1, 3), extra={0: (2, 1)}, align=1, pitch=0.561
    ),
    2321489: house(0, BUFF, fold="hip"),
    2321491: house(
        1, MIST, bays=13, door=(1, 4, 8, 11), extra={0: (2, 1)}, align=1, pitch=0.561
    ),
    2321492: house(2, BLUE, cross=True),
    2321504: house(0, "Whitewash", cross=True),
    2321514: house(6, MIST, cross=True),
    2321518: house(3, "Whitewash", extra={0: (3, 1)}, align=3),
    2321524: house(2, CREAM, cross=True, bays=2),
    2321526: house(3, "Whitewash", align=3),
    2321536: house(3, MIST, cross=True),
    2321540: house(2, MIST, fold="hip"),
    2321542: house(3, CREAM, cross=True, door=0),
    2321545: house(2, "Whitewash", cross=True),
    2321549: house(7, BLUE, cross=True, pitch=0.641),
    2321560: house(3, "Whitewash", "sage", extra={2: (3, 1)}),
    2324438: house(1, CREAM, stories=1, fold="hip", extra={4: (3, 1)}),
}


class Pitt(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i == 2321492:
            rooflights(mesh, key, self, 7, 2)
        if i in (2321472, 2321491):
            for panel in panels:
                if panel.mat != "HouseDoor" or panel.indices[0] != 1:
                    continue
                q = replace(
                    panel,
                    origin=panel.pt(-1.247, -panel.origin[2], panel.depth),
                    w=2.494,
                )
                head = panel.origin[2] + 2.736
                porch(mesh, q, 1.529, head, 2, c.SLATE, ground=bhpublic)
                pediment(mesh, q, head + 0.362, 2.529, 0.829, 1.636, c.SLATE, "Ivory")
                j = h.Timber(mesh, q)
                for x in (0.34, q.w - 0.34):
                    j.box(
                        "Ivory", x - 0.047, x + 0.047, head - 1.914, head - 1.811, 1.167
                    )
                    for k in range(5):
                        j.box(
                            "Ivory",
                            x - 0.023,
                            x + 0.023,
                            head - 2.768,
                            head - 1.886,
                            0.16 + k * 0.206,
                            0.118 + k * 0.206,
                        )

        return mesh, panels


group = Pitt(
    "BH",
    bhpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321429, 2321514, 2321524),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
