"""Block CX near Dixon."""

from . import cxpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    solar_bank,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2316274: (0, 2, "Zinc"),
    2316218: (0, 2, "Zinc"),
    2316231: (2, 4, "Zinc"),
    2316246: (2, 2, "Zinc"),
    2316256: (3, 2, "Zinc"),
    2316273: (2, 2, "Zinc"),
    2316280: (4, 2, "Zinc"),
    2316287: (0, 2, "Zinc"),
    2316308: (2, 2, "Zinc"),
    2316341: (2, 2, "Zinc"),
    2316334: (0, 2, "Zinc"),
    2316349: (0, 0, "Zinc"),
    2316399: (3, 2, "Zinc"),
    2316404: (3, 0, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316184,
            2316199,
            2316205,
            2316236,
            2316239,
            2316240,
            2316258,
            2316260,
            2316262,
            2316263,
            2316277,
            2316290,
            2316297,
            2316303,
            2316311,
            2316313,
            2316322,
            2316324,
            2316328,
            2316333,
            2316338,
            2316367,
            2316376,
            2316383,
            2316409,
            2316415,
            2316416,
        )
    ),
    2316181: house(0, c.BRICK, align=0, fold="hip", bays=5, extra={1: (3, 1)}),
    2316228: house(
        12,
        c.BRICK,
        bays=5,
        align=12,
        fold="hip",
        extra={11: (3, 1), 10: (2, None), 14: (0, None)},
    ),
    2316234: house(0, "Whitewash", align=0, cross=True, stories=3),
    2316254: house(4, "Whitewash", align=0, bays=5),
    2316259: house(0, MIST, align=0, cross=True, bays=2, extra={2: (1, None)}),
    2316272: house(2, CREAM, "redroof", align=2, cross=True, bays=2),
    2316278: house(2, "Whitewash", align=1),
    2316285: house(0, "Whitewash", align=0, fold="hip", bays=1, extra={2: (1, None)}),
    2316294: house(4, CREAM, "redroof", align=1, bays=3),
    2316305: house(2, YELLOW, align=1, bays=2),
    2316307: house(0, MIST, align=0, cross=True),
    2316323: house(4, "Whitewash", align=4, fold="hip"),
    2316332: house(0, "Whitewash", align=0, stories=2, garage=True, bays=3),
    2316344: house(0, MIST, stories=1, align=0, cross=True),
    2316350: house(8, BUFF, align=9, fold="hip"),
    2316360: house(2, BUFF, align=1, bays=2),
    2316364: house(0, "Whitewash", stories=1, align=0, cross=True),
    2316375: house(8, "Whitewash", stories=1, align=8, cross=True),
    2316389: Design(
        c.BRICK, 2, 0, 5, 2, "Tar", "Sash", extra={5: (5, 2)}, storefront=True
    ),
    2316394: house(3, CREAM, align=3, cross=True),
    2316401: house(5, MIST, align=5, cross=True),
    2316405: house(4, YELLOW, align=4, fold="hip"),
    2316419: house(3, "Whitewash", stories=1, align=3),
    2316427: house(6, CREAM, align=6, fold="hip"),
    2316447: house(2, c.BRICK, align=2, fold="hip", extra={3: (5, 2)}),
}


WINGS = {
    2316385: (
        Design(
            MIST,
            2,
            4,
            3,
            1,
            "redroof",
            "Sash",
            align=3,
            pitch=0.572,
            extra={0: (0, None)},
        ),
        Design(
            MIST,
            1,
            1,
            3,
            None,
            "redroof",
            "Sash",
            align=1,
            pitch=0.321,
            extra={0: (0, None), 2: (0, None)},
        ),
        Design(
            MIST,
            2,
            1,
            5,
            2,
            "redroof",
            "Sash",
            align=1,
            pitch=0.541,
            extra={2: (0, None), 3: (5, None)},
        ),
    )
}


class Dixon(District):
    def build(self, key):
        # Small eave strips can be offset from the door by half their width.
        # Locate the supported canopy on the door axis, within the house width.
        entry = {
            2316218: (2316234, 7.981, 1.614),
            # Keep the mapped span including the porch kit's projecting zinc cap.
            2316287: (2316307, 4.47 - 0.32, 1.90 - 0.114),
            2316334: (2316344, 3.914, 1.639),
            2316349: (2316364, 3.088, 1.416),
        }
        owner = int(key[5:])
        if owner in entry:
            from collections import defaultdict
            from dataclasses import replace

            i, width, depth = entry[owner]
            p = walls(self.site(i))[0]
            face = replace(p, origin=p.pt((p.w - width) / 2, 0, 0), w=width)
            mesh = defaultdict(list)
            porch(
                mesh,
                face,
                depth,
                self.grade(p, p.w / 2) + 2.862,
                4 if width > 6 else 2,
                "Zinc",
                ground=cxpublic,
            )
            return mesh, []
        if key != "VGIN:2316228":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316228:
            north = house(16, CREAM, align=16, fold="hip", extra={19: (0, None)})
            rear = house(
                5,
                "Whitewash",
                "Zinc",
                align=5,
                stories=1,
                extra={10: (0, None), 15: (0, None), 22: (0, None)},
            )
            end = house(1, c.BRICK, align=1, extra={3: (0, None)})
            parts = (
                wing(key, [10, 11, 12, 13, 14], d),
                wing(key, [15, 16, 17, 18, 19], north),
                wing(key, [0, 1, 2, 3, 22, 23], end),
                wing(key, [*range(3, 11), 14, 15, 19, 20, 21, 22], rear),
            )
            mesh, panels = self.sections(self.site(i), parts)
        if i in (2316254, 2316278, 2316360):
            n, r = {2316254: (5, 2), 2316278: (8, 1), 2316360: (10, 1)}[i]
            solar_bank(mesh, key, self.site(i), d, z, n, r)
        if i == 2316389:
            cornice(mesh, self.site(i), d, z - 7.14)

        return mesh, panels


group = Dixon(
    "CX",
    cxpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    north_setbacks={2316419: (845, 0.813), 2316447: (844, 0.539)},
    porch_ids=(2316259, 2316323, 2316375, 2316405, 2316419, 2316427),
    wings=WINGS,
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
