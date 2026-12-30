"""Block HT in the western and northern residential expansion."""

from . import htpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    wing,
)
from .folded import FoldedRoof
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2308650: (0, 2, "Zinc"),
    2308652: (0, 2, "Zinc"),
    2308655: (2, 2, "Zinc"),
    2308657: (0, 4, "Zinc"),
    2308658: (1, 6, "Zinc"),
    2308659: (0, 2, "Zinc"),
    2308666: (1, 4, "Zinc"),
    2309208: (9, 2, "Zinc"),
    2310914: (3, 2, "Zinc"),
    2310922: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2308644,
            2308645,
            2308646,
            2308648,
            2308653,
            2308654,
            2308656,
            2308660,
            2308662,
            2308663,
            2308664,
            2308665,
            2309897,
            2309898,
            2309899,
            2310913,
            2310916,
            2310917,
            2310918,
            2310919,
            2310921,
            2310923,
        ),
        aligned=True,
    ),
    2308647: Design(BUFF, 1, 1, 10, 4, "Tar"),
    2308649: Design(CREAM, 1, 3, 11, 5, "Tar", garage=True),
    2308651: Design(BUFF, 1, 1, 3, 1, "Membrane"),
    2308661: Design(
        BUFF,
        1,
        5,
        9,
        4,
        "Tar",
        extra={0: (11, 5), 10: (11, 4), 13: (5, 2), 17: (5, 2)},
        raise_eave=1.174,
        ribbon=True,
    ),
    2308667: house(13, c.BRICK, bays=1, stories=1, align=0),
    2309070: Design(
        "Whitewash",
        1,
        1,
        10,
        5,
        "Tar",
        garage=True,
        extra={3: (6, 3)},
        service_bays=tuple((3, i) for i in [0, 1, 2, 4, 5]),
        raise_eave=0.423,
    ),
    2309212: house(0, CREAM, align=0, stories=1),
    2309222: house(3, CREAM, align=0, stories=1),
    2310915: house(5, c.BRICK, bays=5, align=5),
    2310924: None,
    2310925: house(14, "Whitewash", bays=5, align=14, fold="hip", extra={5: (3, 1)}),
}


def court_cladding(mesh, shape, design, grade):
    # Estimated sheet joints on the blind court wall and both gable ends.
    # Carry a level concrete curb around the corners above the playing fields.
    edges = walls(shape)
    long = edges[design.front]
    level = grade(long, long.w / 2)
    roof = FoldedRoof(
        shape, 0, 1, level + 3.47 + design.raise_eave, long.n, design.pitch
    )
    curb = level + 1.052
    for face in (0, 1, 2):
        p = edges[face]
        j = h.Timber(mesh, p)
        j.box("Ash", 0, p.w, level - 0.51, curb, 0.073)
        j.box("Zinc", 0, p.w, curb - 0.009, curb + 0.083, 0.108)
        bays = round(p.w / 6.25)
        for k in range(1, 2 * bays):
            x = p.w * k / (2 * bays)
            # Raised battens at the frame lines, finer joints between them.
            r, depth, material = (0.022, 0.023, "Ash") if k % 2 else (0.086, 0.102, "Stone")
            top = roof.height(p.pt(x, 0, 0)[:2]) - 0.163
            j.box(material, x - r, x + r, curb + 0.079, top, depth)


class Stafford(District):
    def build(self, key):
        if key == "VGIN:2310924":
            court = Design(
                "Whitewash",
                1,
                1,
                0,
                None,
                "Zinc",
                align=1,
                pitch=0.139,
                raise_eave=4.97,
                closed=(0, 1, 2, 3, 4, 5),
            )
            entry = Design(
                BUFF,
                1,
                13,
                3,
                1,
                "Tar",
                extra={7: (7, 3), 20: (7, 3)},
                raise_eave=0.754,
            )
            shape = self.site(2310924)
            main = wing(key, [0, 1, 2, 3, 4, 24], court)
            winglet = wing(key, list(range(4, 25)), entry)
            from dataclasses import replace

            j = winglet[1]
            winglet = winglet[0], replace(j, closed=((j.front - 10) % 21,))
            mesh, panels = self.sections(shape, [main, winglet])
            court_cladding(mesh, *main, self.grade)
            p = walls(shape)[13]
            z = self.grade(p, p.w / 2) + 4.224
            from .campusfronts import colonnade

            colonnade(mesh, p, self.grade, 7.28, 2.03, 4.12)
            for k in (7, 20):
                wall = walls(shape)[k]
                for offset in (7, 18.5):
                    u, v, _ = c.street(wall.pt(offset, 0, -2.36))
                    mechanical(mesh, [(u, v, 0.786)], z)
            return mesh, panels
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

            if i in (2308661, 2309070):
                cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave, levels=False)
            if i == 2308661:
                from .campusfronts import vents

                vents(mesh, self.site(i), z, 4, True)

        return mesh, panels


group = Stafford("HT", htpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
