"""Block HL in the western and northern residential expansion."""

from . import hlpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h

PROTECTED = ()
PORCHES = {
    2307675: (1, 2, "Zinc"),
    2307680: (1, 2, "Zinc"),
    2307690: (0, 2, "Zinc"),
    2307709: (0, 2, "Zinc"),
    2307720: (0, 2, "Zinc"),
    2307742: (0, 2, "Zinc"),
    2307751: (0, 2, "Zinc"),
    2307799: (0, 2, "Zinc"),
    2307833: (0, 2, "Zinc"),
    2307862: (0, 2, "Zinc"),
    2307888: (0, 2, "Zinc"),
    2307933: (3, 2, "Zinc"),
    2307944: (1, 2, "Zinc"),
    2307997: (1, 2, "Zinc"),
    2308027: (1, 2, "Zinc"),
    2308068: (3, 2, "Zinc"),
    2308097: (3, 2, "Zinc"),
    2308130: (2, 2, "Zinc"),
    2308143: (3, 2, "Zinc"),
    2308156: (3, 2, "Zinc"),
}
from .beatson import Rows

RUNS = (
    ((1, 0), (2307772, 2307778, 2307782, 2307787, 2307793, 2307798, 2307805, 2307813)),
    ((-1, 0), (2307825, 2307831, 2307834, 2307837, 2307846, 2307851, 2307858)),
    ((1, 0), (2307867, 2307878, 2307883, 2307889, 2307897, 2307906, 2307908)),
    ((-1, 0), (2307873, 2307880, 2307886, 2307893)),
    ((1, 0), (2307923, 2307935, 2307942, 2307954, 2307964, 2307974, 2307981, 2307986)),
    ((-1, 0), (2307926, 2307932, 2307940, 2307949, 2307962, 2307970, 2307982)),
    ((-1, 0), (2307996, 2308006, 2308011, 2308017, 2308022, 2308031, 2308037)),
    ((0, -1), (2308087, 2308091, 2308099, 2308104, 2308109, 2308111, 2308116)),
    ((0, 1), (2308158, 2308164, 2308165, 2308169, 2308167, 2308178, 2308177)),
    ((0, -1), (2308272, 2308276, 2308280, 2308286, 2308294, 2308296, 2308302)),
    ((0, 1), (2308399, 2308398, 2308406, 2308410, 2308409, 2308420, 2308436)),
    ((0, -1), (2308505, 2308511, 2308526, 2308523, 2308531, 2308538, 2308542)),
)
town = Rows("HL", hlpublic, RUNS, uphill=True)
from dataclasses import replace

town.units[2307858] = replace(town.units[2307858], door=0)
# The party wall cuts inward by 0.52 m at the end of this roof return.
town.units[2308294] = replace(town.units[2308294], gable=3.64)


def detached(entry, garage, paint):
    return Design(
        paint,
        2,
        entry,
        1,
        0,
        c.SLATE,
        align=entry,
        fold="hip",
        extra={garage: (2, None)},
        service_bays=((garage, 0), (garage, 1)),
    )


PLANS = {
    **town.units,
    **secondary(
        (
            2307681,
            2307689,
            2307691,
            2307696,
            2307706,
            2307749,
            2307774,
            2307794,
            2307841,
            2307866,
            2307903,
            2307912,
            2307987,
            2308007,
            2308016,
            2308025,
            2308054,
            2308057,
            2308064,
            2308073,
            2308093,
            2308137,
        ),
        aligned=True,
    ),
    2307684: detached(0, 4, CREAM),
    2307693: detached(0, 4, MIST),
    2307697: detached(0, 2, "Whitewash"),
    2307712: detached(4, 0, MIST),
    2307725: detached(4, 0, "Whitewash"),
    2307745: detached(4, 0, CREAM),
    2307757: detached(4, 0, BLUE),
    2307773: detached(4, 0, c.BRICK),
    2307806: detached(4, 0, BUFF),
    2307839: detached(4, 0, MIST),
    2307870: detached(0, 2, CREAM),
    2307907: detached(0, 2, BLUE),
    2307927: detached(3, 5, "Whitewash"),
    2307983: Design(BUFF, 2, 1, 5, 1, c.SLATE, align=1, shutters=True),
    2307956: Design(BUFF, 1, 1, 2, None, c.SLATE, align=1, cross=True, garage=True),
    2307975: Design(CREAM, 1, 1, 2, None, c.SLATE, align=1, cross=True, garage=True),
    2307999: Design(BLUE, 1, 1, 2, None, c.SLATE, align=1, cross=True, garage=True),
    2308002: house(3, CREAM, bays=1, align=5),
    2308019: house(3, BLUE, bays=1, align=5),
    2308048: house(
        3, MIST, bays=1, align=1, extra={1: (2, None)}, service_bays=((1, 0), (1, 1))
    ),
    2308049: detached(3, 1, "Whitewash"),
    2308090: house(3, c.BRICK, bays=1, align=1),
    2308102: Design(c.BRICK, 1, 3, 2, None, c.SLATE, align=3, cross=True, garage=True),
    2308129: house(9, BUFF, bays=3, align=9),
    2308115: Design(BUFF, 1, 1, 2, None, c.SLATE, align=1, cross=True, garage=True),
    2308140: detached(3, 5, "Whitewash"),
    2308155: detached(3, 5, MIST),
}


class Homes(District):
    def build(self, key):
        if key in town.targets:
            return town.build(key)
        mesh, panels = super().build(key)
        if key == "VGIN:2307907":
            p = next(p for p in panels if p.mat == "HouseDoor")
            j = h.Timber(mesh, p)
            # On the cross-slope, bury the uphill half of the lower tread.
            j.box("Stone", -0.703, 0.703, -0.732, -0.036, p.depth + 0.614, -0.02)
            j.box(
                "Stone", -0.703, 0.703, -0.736, -0.171, p.depth + 0.991, p.depth + 0.611
            )
        return mesh, panels


group = Homes("HL", hlpublic, PLANS, porches=PORCHES, protected=PROTECTED)
STRIPS = (
    2307775,
    2307781,
    2307786,
    2307792,
    2307795,
    2307801,
    2307804,
    2307809,
    2307811,
    2307814,
    2307817,
    2307818,
    2307826,
    2307832,
    2307838,
    2307855,
    2307863,
    2307864,
    2307871,
    2307872,
    2307882,
    2307887,
    2307896,
    2307904,
    2307910,
    2307911,
    2307913,
    2307915,
    2307918,
    2307920,
    2307928,
    2307931,
    2307936,
    2307941,
    2307950,
    2307952,
    2307963,
    2307971,
    2307973,
    2307977,
    2307980,
    2307984,
    2307985,
    2307991,
    2307994,
    2308003,
    2308008,
    2308014,
    2308061,
    2308062,
    2308070,
    2308072,
    2308075,
    2308078,
    2308083,
    2308163,
    2308168,
    2308171,
    2308175,
    2308176,
    2308185,
    2308186,
    2308218,
    2308221,
    2308223,
    2308224,
    2308233,
    2308235,
    2308261,
    2308403,
    2308408,
    2308414,
    2308424,
    2308425,
    2308434,
    2308442,
    2308452,
    2308455,
    2308467,
    2308469,
    2308481,
    2308492,
    2308503,
)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
