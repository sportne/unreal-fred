"""Block JE in the western and northern residential expansion."""

from . import jepublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(
        (
            2315938,
            2315946,
            2315948,
            2315949,
            2315950,
            2315952,
            2315953,
            2315958,
            2315964,
            2315966,
            2315967,
            2315969,
            2315970,
            2315972,
            2315973,
            2315974,
            2315975,
            2315978,
            2315979,
            2315980,
            2315981,
        ),
        aligned=True,
    ),
    2315941: house(2, BUFF, "Tar", 4, 1, shutters=False),
    2315947: house(0, "InfillBrick", "Tar", 6, 1, shutters=False),
    2315954: house(3, CREAM, "Membrane", 4, 1, shutters=False),
    2315959: house(0, "InfillBrick", "Tar", 2, 1, shutters=False),
    2315960: house(1, BUFF, "Tar", 5, 1, raise_eave=1.057, shutters=False),
    2315965: house(1, BUFF, "Membrane", 3, 1, shutters=False),
    2315968: house(0, "InfillBrick", "Membrane", 3, 1, shutters=False),
    2315971: house(2, CREAM, "Tar", 3, 1, shutters=False),
    2315976: house(1, "Whitewash", "Tar", 4, 1, shutters=False),
    2315977: Design("InfillBrick", 1, 1, 2, None, "Membrane"),
    2315982: Design("Limewash", 1, 1, 2, 1, "Tar"),
    2315983: house(0, BUFF, "Membrane", 2, 1, shutters=False),
    2315985: Design("InfillBrick", 1, 0, 3, None, "Tar"),
}


ROUND = (2315946, 2315964, 2315966, 2315972, 2315973, 2315975, 2315980, 2315981)


class Stafford(District):
    def build(self, key):
        if key == "VGIN:2315953":
            from collections import defaultdict

            from .decks import concrete_floor, level

            # Preserve the small circular outline as a concrete pad. Estimate
            # a low capped housing inset clear of the service hall approach.
            pad = h.footprint(key)
            body = pad.buffer(-0.30, join_style="mitre")
            mesh = defaultdict(list)
            concrete_floor(mesh, pad - body, self.ground)
            edges = walls(h.sh.orient_polygons(body))
            top = max(self.grade(p, 0) for p in edges) + 0.68
            level(mesh, body, top, "Zinc")
            for p in edges:
                for material, a, b in (
                    ("Stone", top - 1.12, top - 0.098),
                    ("Zinc", top - 0.098, top),
                ):
                    c.add(
                        mesh, material,
                        p.pt(0, a, 0), p.pt(p.w, a, 0),
                        p.pt(p.w, b, 0), p.pt(0, b, 0),
                    )
            return mesh, []
        if int(key[5:]) in ROUND:
            from collections import defaultdict

            from .decks import level

            site = h.footprint(key)
            edges = walls(site)
            top = max(self.grade(p, p.w / 2) for p in edges) + 0.844
            mesh = defaultdict(list)
            level(mesh, site, top - 0.411, "Sash")
            for p in edges:
                low = min(self.grade(p, x) for x in (0, p.w / 2, p.w)) - 0.581
                j = h.Timber(mesh, p)
                j.box("Stone", -0.063, p.w + 0.063, low, top, 0.067, -0.411)
                j.box(
                    "Ivory",
                    -0.072,
                    p.w + 0.072,
                    top - 0.112,
                    top + 0.024,
                    0.086,
                    -0.422,
                )
            return mesh, []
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

            if i == 2315960:
                from .districtfronts import inset_hip

                q = h.plane(p.pt(0, 0, 2.36)[:2], p.pt(p.w, 0, 2.36)[:2])
                inset_hip(
                    mesh,
                    q,
                    z - 1.163,
                    p.w / 2 - 3.09,
                    p.w / 2 + 3.09,
                    3.12,
                    "Zinc",
                    pitch=0.489,
                )
                j = h.Timber(mesh, p)
                for x in (-2.839, 2.839):
                    a = p.w / 2 + x
                    j.box(
                        "Ivory",
                        a - 0.13,
                        a + 0.13,
                        self.grade(p, a, 2.15) - 0.139,
                        z - 1.111,
                        2.28,
                        2.02,
                    )
                for k in range(5):
                    t = 5.88 + k * 6.579
                    j.box(
                        "Zinc", 6.01, 8.43, z - 0.113, z + 0.452, -t + 1.081, -t - 1.081
                    )
                    j.box(
                        "Ivory",
                        5.974,
                        8.481,
                        z + 0.45,
                        z + 0.623,
                        -t + 1.113,
                        -t - 1.113,
                    )

        return mesh, panels


group = Stafford("JE", jepublic, PLANS, porches=PORCHES, protected=PROTECTED)
REMOVED = (2315962,)
REGIONAL = group.ids + REMOVED
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
