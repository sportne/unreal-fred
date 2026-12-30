"""Repeated double houses between Dixon, Princess Anne and Caroline."""

from .districtfronts import District, solar_bank, wing
from .fronts import BUFF, Design, c, h
from .westfronts import walls


def paired(front, bays=10, lift=0):
    doors = tuple(int(bays * x) for x in (0.24, 0.74))
    return Design(
        "Whitewash",
        2,
        front,
        bays,
        doors,
        "Zinc",
        "Sash",
        align=front,
        pitch=0.431,
        raise_eave=lift,
    )


class Caroline(District):
    def gallery(self, mesh, panels, edges, shape, i, count, finish):
        super().gallery(mesh, panels, edges, shape, i, count, finish)
        if count:
            return
        # Narrow eaves are cantilevered. Bridge millimetre-scale seams at the
        # surveyed joins with the thin lip of the fascia.
        roof = self.grade(edges[i], edges[i].w / 2) + 3.06
        for side in edges:
            h.Timber(mesh, side).box(
                "Ivory", 0, side.w, roof + 0.04, roof + 0.156, 0.045, -0.026
            )

    def build(self, key):
        i = int(key[5:])
        if i == 2316026:
            # The street side has the longer ridge. The dark roof belongs to
            # the yard wing, with real openings cut into both sides.
            main = wing(
                key,
                list(range(12, 26)),
                Design(
                    c.BRICK,
                    3,
                    22,
                    11,
                    5,
                    c.SLATE,
                    "Sash",
                    align=22,
                    pitch=0.233,
                    extra={12: (5, None)},
                ),
            )
            rear = wing(
                key,
                list(range(12)) + [12] + list(range(25, 32)),
                Design(c.BRICK, 3, 0, 7, 3, "Tar", extra={31: (5, 2)}),
            )
            mesh, panels = self.sections(self.site(i), [main, rear])
            from .campusfronts import vents

            p = walls(rear[0])[rear[1].front]
            vents(mesh, rear[0], self.grade(p, p.w / 2) + 10.17, 7)
            return mesh, panels
        mesh, panels = super().build(key)
        if i in (2315720, 2316009, 2316091, 2316140, 2316035):
            d = self.plans[i]
            shape = self.site(i)
            p = walls(shape)[d.front]
            z = self.grade(p, p.w / 2) + 6.82 + d.raise_eave
            side = 1 if c.street((*p.n, 0))[1] > 0 else -1
            solar_bank(mesh, key, shape, d, z, 11, 2, (side,))
        return mesh, panels

    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        if d.wall == "Whitewash" and d.floors == 2 and d.pitch == 0.431:
            # Use the same exact bay station on both floors at each party wall.
            # Split the solid apron below the sill without overlaying openings.
            from .beatson import panel_band

            bays, doors = (
                (d.bays, d.door)
                if i == d.front
                else d.extra.get(i, (max(1, round(wall.w / 3.46)), ()))
            )
            for floor in range(2):
                lights = []
                for bay in range(bays):
                    x = (bay + 0.5) * wall.w / bays
                    door = not floor and bay in doors
                    if not self.clear(wall, x - 0.68, x + 0.68, 1.18):
                        if door:
                            raise ValueError(
                                ("Check apartment entry", c.street(wall.pt(x, 0, 0)))
                            )
                        continue
                    grade = max(self.grade(wall, x + dx) for dx in (-0.51, 0, 0.51))
                    sill = (
                        level + 4.261 + d.raise_eave
                        if floor
                        else grade + (0.04 if door else 0.777)
                    )
                    lights.append(
                        (
                            x,
                            1.012 if door else 1.086,
                            sill,
                            2.288 if door else 1.721,
                            "door" if door else "",
                        )
                    )
                band = level + 3.415 + d.raise_eave
                panel_band(
                    mesh,
                    panels,
                    wall,
                    i,
                    floor,
                    d.wall if floor else (c.BRICK if d.front % 2 else BUFF),
                    band if floor else base,
                    cap if floor else band,
                    lights,
                )
            return
        super().facade(mesh, panels, wall, i, d, base, level, cap)
