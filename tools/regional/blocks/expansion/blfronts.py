"""Block BL near Frederick and Lafayette."""

from . import blpublic
from .civic import pediment, steps
from .districtfronts import District, cornice, secondary
from .fronts import Design, c, h
from .southfronts import parts
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2316669: (3, 8, "Zinc"), 2316715: (1, 2, "Zinc")}
PLANS = {
    **secondary(()),
    # Match the two Regional02 roof membranes above the existing openings.
    2316714: Design(c.BRICK, 2, 0, 3, 1, "Tar", raise_eave=5.870),
    2316724: Design(c.BRICK, 2, 0, 1, 0, "Tar", raise_eave=3.287),
    2316731: Design(c.BRICK, 1, 9, 3, 1, "Tar", extra={0: (3, 1)}),
    2316751: Design(
        c.BRICK,
        1,
        11,
        3,
        1,
        c.SLATE,
        "Mahogany",
        align=11,
        pitch=0.511,
        fold="hip",
        extra={
            3: (3, 1),
            9: (4, None),
            13: (4, None),
            1: (6, None),
            5: (6, None),
            0: (3, None),
            6: (3, 1),
        },
        raise_eave=1.935,
        portal=True,
        landing=0.181,
        round_heads=(9, 13),
    ),
}


WINGS = {
    2316686: (
        Design(
            "InfillBrick",
            1,
            0,
            5,
            2,
            "redroof",
            extra={4: (5, 2), 5: (5, 2)},
            raise_eave=1.242,
            align=5,
            pitch=0.206,
        ),
        Design(
            c.BRICK,
            3,
            1,
            13,
            (3, 6, 9),
            "Tar",
            "Sash",
            extra={0: (5, 2), 2: (5, 2), 5: (9, 4)},
            balconies=(2, 5),
            alternating=(5,),
        ),
    )
}


class Frederick(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316751:
            entry = next(q for q in panels if q.indices == (11, 1, 0))
            steps(mesh, entry, 0.823, 2.47, 3, tread=0.274, rise=0.166)
            q = walls(self.site(i))[11]
            j = h.Timber(mesh, q)
            j.box("Ivory", -0.146, q.w + 0.146, z - 1.051, z - 0.742, 1.287, -0.037)
            j.box(c.SLATE, -0.205, q.w + 0.205, z - 0.742, z - 0.601, 1.436, -0.089)
            pediment(mesh, q, z - 0.064, q.w + 0.367, 2.196, 6.71, c.SLATE, c.BRICK)
            for edge in walls(self.site(i)):
                j = h.Timber(mesh, edge)
                j.box("Ivory", -0.035, edge.w + 0.035, z - 0.168, z + 0.055, 0.483)
        if i in (2316714, 2316724):
            cornice(mesh, self.site(i), d, z - 0.12 - d.raise_eave - 6.7, levels=False)
        if i == 2316686:
            shape = parts(i)[1]
            design = WINGS[i][1]
            edge = walls(shape)[1]
            level = self.grade(edge, edge.w / 2)
            cornice(mesh, shape, design, level, levels=False)
            # A stepped, dark pair of roof sections follows the slight jog
            # where the one-storey wing meets the Frederick Street block.
            j = h.Timber(mesh, edge)
            a = edge.w - 10.94
            roof = level + 10.17
            j.box("Sash", 0.114, a, roof - 0.09, roof + 0.187, -0.102, -15.496)
            j.box(
                c.BRICK, a, edge.w - 0.034, roof - 0.084, roof + 1.223, -0.047, -15.913
            )
            j.box(
                "Ivory",
                a - 0.109,
                edge.w + 0.171,
                roof + 1.153,
                roof + 1.369,
                0.144,
                -16.117,
            )
            j.box(
                "Sash",
                a - 0.034,
                edge.w + 0.066,
                roof + 1.368,
                roof + 1.494,
                0.076,
                -16.037,
            )
            # Continue the station-side gallery along the exposed end of
            # the taller roof. The middle bay opens onto each landing.
            end = walls(shape)[2]
            j = h.Timber(mesh, end)
            # At this end the site rises 1.64 m. Keep only the top
            # gallery above the ground-level door head.
            y = level + 6.7
            j.box("Ivory", 6.351, end.w, y - 0.131, y + 0.157, 1.612)
            j.box("Ivory", 6.351, end.w, y + 1.176, y + 1.273, 1.596, 1.423)
            for k in range(33):
                x = 6.416 + (end.w - 6.516) * k / 32
                j.box(
                    "Ivory",
                    x - 0.038,
                    x + 0.038,
                    y + 0.141,
                    y + 1.201,
                    1.547,
                    1.478,
                )
            for x in (6.43, end.w - 0.116):
                j.box(
                    "Ivory",
                    x - 0.058,
                    x + 0.058,
                    y + 1.176,
                    y + 1.273,
                    1.568,
                    0.021,
                )
                for k in range(6):
                    a = 0.144 + 0.236 * k
                    j.box(
                        "Ivory",
                        x - 0.039,
                        x + 0.039,
                        y + 0.151,
                        y + 1.206,
                        a + 0.041,
                        a - 0.041,
                    )
            for x in (6.47, 9.63, 12.83, end.w - 0.115):
                h.column(
                    j, x, 1.457, self.grade(end, x, 1.457) - 0.228, roof - 0.314, 0.097
                )
            j.box("Ivory", 6.324, end.w, roof - 0.351, roof - 0.136, 1.735)
            j.box("Sash", 6.234, end.w + 0.028, roof - 0.136, roof - 0.033, 1.838)
            rear = walls(shape)[5]
            j = h.Timber(mesh, rear)
            for f in (1, 2):
                floor = level + 3.35 * f
                j.box(
                    "Ivory", 0.031, rear.w - 0.031, floor - 0.131, floor + 0.157, 1.612
                )
                for n in range(70):
                    x = 0.12 + (rear.w - 0.24) * n / 69
                    j.box(
                        "Ivory",
                        x - 0.038,
                        x + 0.038,
                        floor + 0.145,
                        floor + 1.202,
                        1.547,
                        1.478,
                    )
                j.box(
                    "Ivory",
                    0.013,
                    rear.w - 0.013,
                    floor + 1.176,
                    floor + 1.273,
                    1.596,
                    1.423,
                )
            mechanical(
                mesh,
                [(64.078, 711.325, 1.196), (75.273, 709.276, 1.366)],
                roof + 0.187,
            )

        return mesh, panels


group = Frederick(
    "BL", blpublic, PLANS, porches=PORCHES, protected=PROTECTED, wings=WINGS
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
