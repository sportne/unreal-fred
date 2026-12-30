"""Block HO in the western and northern residential expansion."""

from collections import defaultdict

from . import hopublic
from .beatson import panel_band
from .districtfronts import (
    District,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
# Map the small rear outlines to their houses. Offsets follow each
# rear wall, inset from the side fences. Two landings have split IDs.
DECKS = {
    2307154: (2307156, 0.45, 6.23, 3.39),
    2307163: (2307167, 0.36, 6.17, 3.22),
    2307160: (2307158, 1.62, 5.08, 3.44),
    2307176: (2307177, 4.33, 6.49, 1.73),
    2307184: (2307178, 1.64, 6.02, 3.46),
    2307194: (2307200, 0.45, 3.95, 3.41),
    2307191: (2307200, 3.95, 6.44, 3.41),
    2307199: (2307211, 0.72, 5.98, 3.66),
    2307208: (2307218, 0.57, 6.22, 3.64),
    2307217: (2307227, 0.21, 3.04, 3.46),
    2307225: (2307236, 0.49, 2.75, 3.02),
    2307226: (2307236, 2.75, 6.52, 3.02),
    2307232: (2307249, 0.74, 6.48, 3.64),
    2307238: (2307257, 4.34, 6.27, 3.32),
}
PORCHES = dict.fromkeys(DECKS)
ACCESS = {owner: (1 if a >= 3.95 else 0) for owner, a, _, _ in DECKS.values()}


def run(front, owners):
    designs = {}
    for slot, owner in enumerate(owners):
        paint = (MIST, "Whitewash", BUFF, c.BRICK, CREAM, MIST, c.BRICK, CREAM)[slot]
        door = (slot + front) % 2
        designs[2300000 + owner] = Design(
            paint,
            3,
            front,
            2,
            door,
            c.SLATE,
            "Sash",
            align=front,
            pitch=0.37,
            gable=3.45 if slot % 4 == 0 else 0,
            service_bays=((front, 1 - door),),
            closed=()
            if slot in (0, len(owners) - 1)
            else ((front - 1) % 4, (front + 1) % 4),
        )
    return designs


PLANS = {
    **run(3, [7142, 7149, 7156, 7167, 7173, 7179, 7187, 7196]),
    **run(1, [7158, 7166, 7170, 7172, 7177, 7178]),
    **run(2, [7200, 7211, 7218, 7227, 7236, 7249, 7257]),
}


class Stafford(District):
    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        owner = next((k for k in ACCESS if PLANS[k] is d), None)
        if owner is None or i != (d.front + 2) % 4:
            return super().facade(mesh, panels, wall, i, d, base, level, cap)
        sections = [(a, b) for house, a, b, _ in DECKS.values() if house == owner]
        lo, hi = min(a for a, _ in sections), max(b for _, b in sections)
        for f in range(3):
            bottom = level + 3.35 * f
            lights = []
            for k in (0, 1):
                x = wall.w * (0.25 + 0.5 * k)
                if f == 1 and k == ACCESS[owner]:
                    x = min(max(x, lo + 0.845), hi - 0.845)
                    lights.append((x, 1.08, bottom + 0.217, 2.334, "deck"))
                elif f or d.front != 2:
                    # On the uphill row the rear grade covers the lower room.
                    lights.append((x, 1.08, bottom + 0.98, 1.59, ""))
            panel_band(
                mesh,
                panels,
                wall,
                i,
                f,
                d.wall,
                bottom if f else base,
                cap if f == 2 else bottom + 3.35,
                lights,
            )

    def landing(self, i):
        owner, a, b, depth = DECKS[i]
        d = PLANS[owner]
        edges = walls(self.site(owner))
        front = edges[d.front]
        w = edges[(d.front + 2) % 4]
        z = self.grade(front, front.w / 2) + 3.35 + 0.136
        mesh = defaultdict(list)
        j = h.Timber(mesh, w)
        j.box("Mahogany", a, b, z - 0.207, z, depth, -0.019)
        j.box("Whitewash", a, b, z - 0.232, z - 0.017, depth + 0.034, depth - 0.061)
        for x in (a + 0.126, b - 0.126):
            post = depth - 0.167
            j.box(
                "Mahogany",
                x - 0.098,
                x + 0.098,
                self.grade(w, x, post) - 0.209,
                z - 0.18,
                post + 0.098,
                post - 0.098,
            )

        def railing(wall):
            j = h.Timber(mesh, wall)
            j.box("Whitewash", 0, wall.w, z + 0.956, z + 1.069, 0.069, -0.069)
            n = round(wall.w / 0.18)
            for k in range(n + 1):
                x = wall.w * k / n
                r = 0.061 if k in (0, n) else 0.021
                j.box("Whitewash", x - r, x + r, z - 0.016, z + 1.008, r, -r)

        railing(
            h.plane(
                w.pt(a + 0.071, 0, depth - 0.071)[:2],
                w.pt(b - 0.071, 0, depth - 0.071)[:2],
            )
        )
        for x in (a, b):
            if any(
                house == owner and (x == u or x == v) and key != i
                for key, (house, u, v, _) in DECKS.items()
            ):
                continue
            x += 0.071 if x == a else -0.071
            railing(h.plane(w.pt(x, 0, 0.059)[:2], w.pt(x, 0, depth - 0.228)[:2]))
        return mesh, []

    def build(self, key):
        i = int(key[5:])
        if i in DECKS:
            return self.landing(i)
        mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )
        if i in PLANS:
            from .decks import service_apron

            service_apron(mesh, panels, self.grade)
            if i in (2307149, 2307170, 2307236):
                solar_bank(
                    mesh,
                    key,
                    self.site(i),
                    d,
                    z,
                    4,
                    2,
                    sides=(-1,) if d.front == 2 else (1,),
                )

        return mesh, panels


group = Stafford("HO", hopublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
