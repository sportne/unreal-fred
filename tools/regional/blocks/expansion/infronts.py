"""Block IN in the western and northern residential expansion."""

from . import inpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2324612: (3, 2, "Zinc"), 2324615: (6, 4, "Zinc")}
PLANS = {
    **secondary((2321821, 2324616), aligned=True),
    2321783: house(0, "Whitewash", align=0),
    2321802: None,
    2321809: None,
    2324611: house(0, "Whitewash", align=9, bays=1, extra={3: (3, 1)}, fold="hip"),
    2324613: house(2, CREAM, align=2, stories=1),
    2324614: house(2, MIST, align=2),
}


class Stafford(District):
    def build(self, key):
        if key in ("VGIN:2321809", "VGIN:2321802"):
            from collections import defaultdict
            from math import cos, pi, sin

            from .beatson import panel_band
            from .decks import level

            mesh, panels = defaultdict(list), []
            shape = self.site(int(key[5:]))
            edges = walls(shape)
            if key == "VGIN:2321802":
                # Short enclosure, open to the sky.
                top = max(self.grade(p, 0) for p in edges) + 1.75
                for p in edges:
                    j = h.Timber(mesh, p)
                    j.box(
                        "Stone",
                        0,
                        p.w,
                        min(self.grade(p, x) for x in (0, p.w)) - 0.47,
                        top,
                        0.002,
                        -0.21,
                    )
                    j.box("Ivory", 0, p.w, top, top + 0.121, 0.047, -0.263)
                return mesh, panels
            # The land tile ends at the river wall. Respect the installed
            # utility building's surveyed underside and roof elevations.
            base = 0.26
            z = 21.31
            level(mesh, shape, z, "Zinc")
            for i, p in enumerate(edges):
                lower = []
                upper = []
                if i == 0:
                    x = p.w / 2
                    sill = max(self.grade(p, x + t) for t in (-0.478, 0, 0.478)) + 0.04
                    lower = [(x, 0.954, sill, 2.318, "door")]
                    upper = [(t, 1.379, 16.231, 1.379, "") for t in (5.88, 18.1)]
                if i == 1:
                    lower = [(t, 1.615, 10.226, 1.884, "") for t in (3.19, 6.99, 10.73)]
                    upper = [(t, 1.644, 16.216, 1.644, "") for t in (3.19, 10.73)]
                panel_band(mesh, panels, p, i, 0, "Whitewash", base, 13.816, lower)
                panel_band(mesh, panels, p, i, 1, "Whitewash", 13.816, z, upper)
                j = h.Timber(mesh, p)
                j.box("Ivory", 0, p.w, z - 0.317, z + 0.305, 0.192, -0.325)
            p = edges[0]
            for x in (5.32, 18.584):
                j = h.Timber(mesh, p)
                j.box(
                    "Zinc", x - 1.446, x + 1.446, z - 0.176, z + 1.411, -6.217, -8.711
                )
                j.box(
                    "Flashing",
                    x - 1.599,
                    x + 1.599,
                    z + 1.397,
                    z + 1.574,
                    -6.058,
                    -8.892,
                )
            for x in (4.024, 11.912, 19.874):
                for k in range(20):

                    def ring(r, t, a, x=x):
                        return p.pt(
                            x + r * cos(a * pi / 10),
                            z + t,
                            -1.891 - r * sin(a * pi / 10),
                        )

                    a, b = k, k + 1
                    c.add(
                        mesh,
                        "Zinc",
                        ring(0.772, -0.03, a),
                        ring(0.772, -0.03, b),
                        ring(0.772, 4.21, b),
                        ring(0.772, 4.21, a),
                    )
                    c.add(
                        mesh,
                        "Sash",
                        ring(0.655, -0.02, b),
                        ring(0.655, -0.02, a),
                        ring(0.655, 4.21, a),
                        ring(0.655, 4.21, b),
                    )
                    c.add(
                        mesh,
                        "Ivory",
                        ring(0.772, 4.21, a),
                        ring(0.772, 4.21, b),
                        ring(0.655, 4.21, b),
                        ring(0.655, 4.21, a),
                    )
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

            if i in (2321783, 2324611, 2324614):
                u, v, _ = c.street(p.pt(1.633, 0, -3.632))
                h.kit.stack(mesh, u, v, z - 0.216, z + 3.867, 0.965)

        return mesh, panels


group = Stafford("IN", inpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
