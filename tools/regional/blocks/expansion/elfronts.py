"""Block EL near Bunker."""

from . import elpublic
from .districtfronts import (
    cornice,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = (2320089,)
PORCHES = {
    2320097: (1, 2, "Zinc"),
    2321193: (1, 2, "Zinc"),
    2321213: (1, 4, "Zinc"),
}
PLANS = {
    2320135: None,  # service enclosure at the rear of the school
    **secondary(
        (
            2320090,
            2320094,
            2320095,
            2320096,
            2320100,
            2320106,
            2320107,
            2320108,
            2320109,
            2320110,
            2320114,
            2320115,
            2320117,
            2320122,
            2320123,
            2320125,
            2320126,
            2320128,
            2320129,
            2321217,
            2321223,
            2321244,
            2321247,
            2321264,
            2321292,
        )
    ),
    2320086: house(3, MIST, align=9, stories=1),
    2320092: house(3, CREAM, align=7, stories=1, bays=2),
    2320093: house(0, "Whitewash", align=1, stories=1),
    2320105: house(1, CREAM, "PortWine", align=0, stories=1),
    2320113: house(0, c.BRICK, align=0, stories=1),
    2320118: Design(CREAM, 1, 0, 3, None, "Zinc", align=0),
    2320119: Design(MIST, 1, 4, 2, None, c.SLATE, align=4),
    2320121: house(3, "Whitewash", align=3, stories=1),
    2320127: house(1, MIST, align=0, fold="hip", stories=1, extra={3: (2, None)}),
    2320130: house(10, "Whitewash", align=13, stories=1, bays=1, fold="hip"),
    2320131: house(6, MIST, align=6, stories=1),
    2320134: house(0, CREAM, align=0, stories=1),
    2320144: Design(
        c.BRICK,
        5,
        32,
        7,
        3,
        "Tar",
        "Sash",
        raise_eave=0.34,
        extra={2: (13, 6), 9: (10, None), 23: (15, 7), 38: (11, None), 56: (7, None)},
        upper_only=(16, 18, 20),
    ),
    2321205: house(1, CREAM, align=0, bays=1, stories=1, extra={3: (2, None)}),
    2321231: house(5, MIST, align=8, bays=2, stories=1),
    2321248: house(4, "Whitewash", align=4, stories=1),
}


from .arcades import Dropoff


class Bunker(Dropoff):
    canopy = (2320144, 32, 44)

    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if recipe.floors == 5:
            from dataclasses import replace

            if i in (2, 9, 32, 38):
                recipe = replace(recipe, workshop=True)
        super().facade(mesh, panels, wall, i, recipe, base, level, cap)

    def school(self, mesh, p, z, d):
        # Both white-edged crescents return to a glazed wall behind the outer piers.
        from math import cos, sin, tau

        level = self.grade(p, p.w / 2)
        edges = self.shelter(mesh, level + 3.402, 0.414, "Zinc", "Ivory")
        self.shelter(mesh, level + 6.761, 0.443, "Tar", "Ivory")
        for i in (35, 36, 37, 38, 39, 40):
            q = edges[i]
            j = h.Timber(mesh, q)
            for ht in (3.453, 4.277):
                j.box("Sash", 0, q.w, level + ht, level + ht + 0.075, -0.138, -0.22)
            for k in range(int(q.w / 0.933) + 1):
                a = (k + 0.5) * q.w / (int(q.w / 0.933) + 1)
                j.box(
                    "Sash",
                    a - 0.022,
                    a + 0.022,
                    level + 3.37,
                    level + 4.32,
                    -0.153,
                    -0.196,
                )
            for x in (
                (1.43, 6.52, 11.512)
                if i in (35, 40)
                else (q.w - 0.47,)
                if i != 37
                else ()
            ):
                bottom = self.grade(q, x, -0.57) - 0.34
                j.box(
                    c.BRICK, x - 0.354, x + 0.354, bottom, level + 6.377, -0.176, -0.931
                )
                j.box(
                    "Stone", x - 0.387, x + 0.387, bottom, level + 0.462, -0.145, -0.967
                )
        # Short glazed cylinder where the two covered galleries meet.
        mid = p.w / 2
        for k in range(24):
            x = lambda k, t, r: p.pt(
                mid + r * cos(tau * k / 24), t, 3.541 + r * sin(tau * k / 24)
            )
            for material, lo, hi, r in (
                ("Ivory", 6.72, 7.11, 2.81),
                ("RetailDark", 7.11, 8.461, 2.69),
                ("Ivory", 8.461, 8.669, 2.86),
            ):
                a, b = level + lo, level + hi
                c.add(
                    mesh,
                    material,
                    x(k, a, r),
                    x(k + 1, a, r),
                    x(k + 1, b, r),
                    x(k, b, r),
                )
            c.add(mesh, "Tar", x(k, b, r), x(k + 1, b, r), x(0, b, 0))
            xx = mid + 2.684 * cos(tau * k / 24)
            yy = 3.541 + 2.684 * sin(tau * k / 24)
            h.Timber(mesh, p).box(
                "Ivory",
                xx - 0.076,
                xx + 0.076,
                level + 7.029,
                level + 8.522,
                yy + 0.076,
                yy - 0.076,
            )
        cornice(mesh, self.site(2320144), d, level, levels=False)
        # Stairs, mechanical enclosures and duct runs above the main roof.
        for i in (2, 9, 23, 49, 67):
            q = edges[i]
            j = h.Timber(mesh, q)
            center = q.w * 0.378
            j.box(
                c.BRICK,
                center - 3.39,
                center + 3.39,
                z - 0.18,
                z + 1.983,
                -2.331,
                -7.69,
            )
            j.box(
                "Ivory",
                center - 3.54,
                center + 3.54,
                z + 1.982,
                z + 2.164,
                -2.169,
                -7.821,
            )
            j.box(
                "Zinc",
                center - 1.34,
                center + 1.34,
                z + 0.353,
                z + 1.368,
                -2.269,
                -2.44,
            )
            j.box(
                "Whitewash",
                center + 2.95,
                q.w * 0.862,
                z + 0.181,
                z + 0.826,
                -4.59,
                -5.544,
            )
            j.box(
                "Whitewash",
                q.w * 0.862 - 0.944,
                q.w * 0.862,
                z - 0.132,
                z + 0.825,
                -4.73,
                -9.53,
            )
        mechanical(
            mesh,
            [
                (551, -1347, 1.34),
                (575, -1352, 1.22),
                (583, -1361, 1.061),
                (591, -1374, 1.067),
                (562, -1357, 1.525),
            ],
            z,
        )

    def build(self, key):
        if key == "VGIN:2320135":
            from collections import defaultdict

            mesh = defaultdict(list)
            edges = walls(self.site(2320135))
            z = max(self.grade(w, 0) for w in edges) + 1.47
            for i, edge in enumerate(edges):
                j = h.Timber(mesh, edge)
                for a, b in (
                    [(0, edge.w)] if i != 3 else [(0, 0.97), (edge.w - 0.97, edge.w)]
                ):
                    j.box(c.BRICK, a, b, z - 2.26, z, -0.029, -0.222)
                    j.box("Ivory", a - 0.019, b + 0.019, z, z + 0.105, -0.003, -0.255)
            h.Timber(mesh, edges[1]).box(
                "Flashing", 0.748, 2.64, z - 2, z + 0.176, -1.35, -3.81
            )
            return mesh, []
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2320144:
            self.school(mesh, p, z, d)

        return mesh, panels


group = Bunker(
    "EL",
    elpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320113, 2320121, 2320131),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
