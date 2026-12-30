"""Street and garden elevations of the Greenbrier brick ranges."""

from math import ceil

from .beatson import panel_band
from .districtfronts import District
from .fronts import Design, c, h


def flats(edge, rear, ranges, *, openings=None):
    return Design(
        "InfillBrick",
        3,
        edge,
        3 * ranges,
        tuple(3 * k + 1 for k in range(ranges)),
        c.LIB + "tan",
        align=edge,
        pitch=0.318,
        extra=({rear: (3 * ranges, None)} if rear is not None else {})
        | (openings or {}),
    )


class Courts(District):
    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        if d.floors != 3 or (i != d.front and (i not in d.extra or d.extra[i][0] < 3)):
            return super().facade(mesh, panels, wall, i, d, base, level, cap)
        groups = (d.bays if i == d.front else d.extra[i][0]) // 3
        span = wall.w / groups
        side_sill = 0.794
        lift = 0
        if i != d.front:
            # Keep the garden sills in line across adjoining balcony bays.
            # The uphill wall can stand over a metre above the entry grade.
            steps = ceil(wall.w)
            high = max(self.grade(wall, wall.w * n / steps) for n in range(steps + 1))
            lift = max(0, high + 0.21 - (level + side_sill))
        j = h.Timber(mesh, wall)
        for k in range(groups):
            start = k * span
            for f in range(3):
                x = start + 0.5 * span
                low = level + 3.35 * f
                if f == 0 and i == d.front:
                    foot = max(self.grade(wall, x + t) for t in (-0.48, 0, 0.48))
                    center = (x, 0.96, foot + 0.052, 2.32, "door")
                    j.box(
                        "Sash",
                        x - 1.35,
                        x + 1.35,
                        foot + 2.512,
                        foot + 2.702,
                        1.01,
                        -0.016,
                    )
                elif f:
                    center = (x, 1.107, low + 0.148, 2.297, "deck")
                    half = min(1.938, span * 0.195)
                    j.box(
                        "Stone",
                        x - half,
                        x + half,
                        low - 0.13,
                        low + 0.067,
                        1.055,
                        -0.021,
                    )
                    for s in (-1, 1):
                        edge = x + s * half
                        j.box(
                            d.wall,
                            edge - 0.135,
                            edge + 0.135,
                            low - 0.127,
                            min(low + 3.35, cap),
                            1.097,
                            -0.022,
                        )
                    j.box(
                        "Sash",
                        x - half,
                        x + half,
                        low + 1.089,
                        low + 1.17,
                        1.086,
                        1.014,
                    )
                    for bar in range(1, 18):
                        pos = x - half + half * bar / 9
                        j.box(
                            "Sash",
                            pos - 0.019,
                            pos + 0.019,
                            low + 0.063,
                            low + 1.101,
                            1.071,
                            1.025,
                        )
                    if f == 2:
                        j.box(
                            "Ivory",
                            x - half - 0.178,
                            x + half + 0.178,
                            cap - 0.147,
                            cap + 0.077,
                            1.182,
                            -0.019,
                        )
                else:
                    center = (x, 1.466, low + 0.877, 1.551, "")
                lights = [(center[0] - start, *center[1:])]
                for sign in (-1, 1):
                    lights.append(
                        (
                            span * (0.5 + 0.326 * sign),
                            min(1.847, span * 0.197),
                            low + side_sill,
                            1.742,
                            "",
                        )
                    )
                if not f and lift:
                    # Leave 22 cm of brick below the first balcony soffit.
                    lights = [
                        (u, w, sill + lift, min(height, low + 3.0 - sill - lift), kind)
                        for u, w, sill, height, kind in lights
                    ]
                section = h.plane(
                    wall.pt(start, 0, 0)[:2], wall.pt(start + span, 0, 0)[:2]
                )
                panel_band(
                    mesh,
                    panels,
                    section,
                    i,
                    f,
                    d.wall,
                    low if f else base,
                    cap if f == 2 else low + 3.35,
                    sorted(lights),
                )
