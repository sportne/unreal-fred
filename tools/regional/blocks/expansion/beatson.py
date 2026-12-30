"""Beatson attached houses. Garage, deck and upper bay share the facade datum."""

from dataclasses import dataclass, replace

from .districtfronts import District, dormer_row, solar_bank
from .fronts import BLUE, BUFF, CREAM, MIST, PAINT, Design, c, h
from .westfronts import walls

# Smooth painted finishes on the Highland rows, including the bay returns.
PALE_SIDING = PAINT + "SwPale_bff97c69dba5cf90"
WHITE_DOOR = PAINT + "SoWhiteDoor_0fd2d960e9993074"


def panel_band(
    mesh,
    panels,
    wall,
    index,
    floor,
    paint,
    lower,
    upper,
    lights,
    garage_finish="Whitewash",
):
    # Ordered openings leave a solid wall only between the recessed jambs.
    def panel(a, b, z, t):
        if b - a > 0.0001 and t - z > 0.0001:
            c.add(
                mesh,
                paint,
                *(
                    wall.pt(x, height, 0)
                    for x, height in ((a, z), (b, z), (b, t), (a, t))
                ),
            )

    edge = 0
    for k, (x, w, sill, height, kind) in enumerate(lights):
        a, b = x - w / 2, x + w / 2
        top = sill + height
        if a < edge + 0.047 or b > wall.w - 0.047 or sill <= lower or top >= upper:
            raise ValueError(
                ("Opening beyond panel", index, k, a, b, sill, lower, top, upper)
            )
        panel(edge, a, lower, upper)
        panel(a, b, lower, sill)
        panel(a, b, top, upper)
        p = h.cut(
            mesh,
            wall,
            paint,
            a,
            b,
            sill,
            top,
            (index, k, floor),
            "Sash" if kind in ("door", "deck") else "",
            kind == "garage",
            service_finish=garage_finish,
        )
        panels.append(replace(p, mat="BalconyDoor") if kind == "deck" else p)
        edge = b
    panel(edge, wall.w, lower, upper)


def pair(x, z, span):
    w = min(0.887, (span - 0.456) * 0.5)
    return [(x + sign * (w + 0.215) * 0.5, w, z, 1.645, "") for sign in (-1, 1)]


@dataclass(frozen=True)
class Unit(Design):
    uphill_bay: float = 0
    entry_inset: float = 0


class Rows(District):
    def __init__(
        self,
        label,
        ground,
        runs,
        *,
        estimates=None,
        solar=(),
        uphill=False,
        corners=None,
        front_setback=None,
        uphill_bays=None,
        entries=None,
        smooth_paint=False,
    ):
        self.estimates = estimates or {}
        self.solar = solar
        self.smooth_paint = smooth_paint
        self.beatson = label in ("FL", "FM", "FN", "IS", "IT", "IU", "IY", "IZ", "JA")
        self.highland = label in ("HJ", "HK", "HL", "HW")
        designs = {}
        self.rows = {}
        for row, (direction, owners) in enumerate(runs):
            for slot, owner in enumerate(owners):
                shape = (
                    self.estimates[owner]
                    if estimates
                    else h.footprint("VGIN:" + str(owner))
                )
                if corners and owner in corners:
                    # Use the full-width wall behind an observed projecting bay.
                    # The panel course below builds the projecting bay itself.
                    ring = h.outline("VGIN:" + str(owner))
                    outline = h.sh.Polygon([ring[k] for k in corners[owner]])
                    if (
                        not outline.is_valid
                        or shape.symmetric_difference(outline).area > 4
                    ):
                        raise ValueError(("Check bay", owner))
                    shape = outline
                faces = walls(shape)
                normals = [c.street((*p.n, 0))[:2] for p in faces]
                i = max(
                    range(len(faces)),
                    key=lambda i: sum(x * y for x, y in zip(normals[i], direction)),
                )
                rear = min(
                    range(len(faces)),
                    key=lambda i: sum(x * y for x, y in zip(normals[i], direction)),
                )
                if front_setback and row in front_setback:
                    # Keep the garage lane fixed. Pull the pair of front corners
                    # in along their own party walls to maintain pedestrian width.
                    ring = list(shape.exterior.coords)[:-1]
                    first = ring.index(min(ring))
                    ring = ring[first:] + ring[:first]
                    if len(ring) != 4:
                        raise ValueError(("Setback on non-rectangle", owner))
                    a, b = i, (i + 1) % 4
                    for j, k in ((a, (a - 1) % 4), (b, (b + 1) % 4)):
                        pa, pb = ring[j], ring[k]
                        scale = front_setback[row] / h.sh.Point(pa).distance(
                            h.sh.Point(pb)
                        )
                        ring[j] = tuple(x + scale * (y - x) for x, y in zip(pa, pb))
                    shape = h.sh.Polygon(ring)
                    faces = walls(shape)
                # Attachments meet along the long party walls. Keep only end lights.
                finish = (MIST, "Whitewash", BLUE, BUFF, CREAM, "Limewash")[
                    (row * 2 + slot // 2) % 6
                ]
                if self.highland:
                    # The inner Track Circle units alternate gray and light
                    # siding. The longer rows also have warm paired bays.
                    if label == "HW":
                        finish = (MIST, PALE_SIDING, MIST, CREAM)[(slot + row) % 4]
                    else:
                        finish = (MIST, CREAM, CREAM, BUFF, PALE_SIDING, BLUE, MIST)[
                            (slot + 2 * row) % 7
                        ]
                recipe = Unit(
                    finish,
                    3,
                    i,
                    2,
                    (slot + row) % 2,
                    c.SLATE,
                    "Sash",
                    uphill_bay=(uphill_bays or {}).get(owner, 0),
                    entry_inset=(entries or {}).get(owner, 0),
                    align=i,
                    pitch=0.406,
                    extra={rear: (1, None)},
                    raise_eave=0.451,
                    closed=tuple(
                        k
                        for k in range(len(faces))
                        if k not in (i, rear) and slot not in (0, len(owners) - 1)
                    ),
                    gable=min(4.15, faces[i].w - 0.32)
                    if (
                        (slot + row) % 4 == 1
                        or (label in ("IS", "IT", "IU") and (slot + row) % 4 == 2)
                    )
                    else 0,
                )
                if uphill:
                    # A lane can be almost a storey above the opposite sidewalk.
                    # Keep the front threshold at grade and lift the upper rooms
                    # together until a full-height garage fits at the rear.
                    approach = faces[rear]
                    front = faces[i]
                    slope = (
                        ground.surface(approach.pt(approach.w / 2, 0, 0)[:2])[0]
                        - ground.surface(front.pt(front.w / 2, 0, 0)[:2])[0]
                    )
                    if recipe.uphill_bay:
                        high = ground.surface(approach.pt(recipe.uphill_bay, 0, 0)[:2])[
                            0
                        ]
                        slope = (
                            high
                            - ground.surface(front.pt(front.w / 2, 0, 0)[:2])[0]
                            + 0.268
                        )
                    recipe = replace(
                        recipe, raise_eave=recipe.raise_eave + max(0, slope - 0.468)
                    )
                designs[owner] = recipe
                self.rows[owner] = (shape, slot, row)
        self.units = designs
        super().__init__(label, ground, {} if estimates else designs)
        if estimates:
            self.retained = list(estimates.values())

    def build(self, key):
        owner = key if key in self.estimates else int(key[5:])
        shape, slot, row = self.rows[owner]
        d = self.units[owner]
        return_roof = self.beatson or self.highland
        mesh, panels = self.piece(shape, replace(d, gable=0) if return_roof else d)
        p = walls(shape)[d.front]
        z = self.grade(p, p.w / 2) + 3.35 * d.floors + 0.12 + d.raise_eave
        if return_roof and d.gable:
            # The two dark roof planes go back into the long ridge.
            # Keeping the siding on the front avoids pale triangular
            # extrusions on the roof.
            from .civic import pediment

            pediment(mesh, p, z + 0.029, d.gable, d.gable * 0.348, 4.21, d.roof, d.wall)
            for k in range(4):
                half = 0.473 - k * 0.069
                t = z + 0.373 + k * 0.115
                h.Timber(mesh, p).box(
                    "Sash",
                    -half + p.w / 2,
                    half + p.w / 2,
                    t,
                    t + 0.056,
                    0.284,
                    0.164,
                )
        if self.highland and (slot + row) % 3 == 1 and p.w > 4.55:
            for q in panels:
                if q.indices[0] == d.front and q.indices[2] and q.w > 1:
                    h.shutters(mesh, q)
        if self.beatson:
            for q in panels:
                if q.mat != "HousePane" or q.w > 2:
                    continue
                casing = h.Timber(mesh, q)
                half = q.w / 2
                for x in (-half - 0.042, half + 0.042):
                    casing.box(
                        "Ivory",
                        x - 0.041,
                        x + 0.041,
                        -0.036,
                        q.h + 0.033,
                        q.depth + 0.068,
                        q.depth - 0.012,
                    )
                casing.box(
                    "Ivory",
                    -half - 0.126,
                    half + 0.126,
                    q.h + 0.037,
                    q.h + 0.163,
                    q.depth + 0.107,
                    q.depth - 0.013,
                )
                casing.box(
                    "Stone",
                    -half - 0.121,
                    half + 0.121,
                    -0.118,
                    -0.022,
                    q.depth + 0.148,
                    q.depth - 0.011,
                )
        if self.label in ("IS", "IT", "IU"):
            from .decks import service_apron

            service_apron(
                mesh, panels, self.grade, skirt=1.635 if d.uphill_bay else 0.51
            )
        if owner in self.solar:
            solar_bank(mesh, key, shape, d, z, 4, 2, sides=(-1,))
        elif self.highland:
            if (slot + row) % 3 == 0:
                # The squat vent sits on the rear pitch just below the ridge.
                from .folded import FoldedRoof

                rear = walls(shape)[next(iter(d.extra))]
                ridge = FoldedRoof(shape, 0, 1, z, p.n, d.pitch)
                x = rear.w / 2
                vent = ridge.height(rear.pt(x, 0, -3.17)[:2])
                j = h.Timber(mesh, rear)
                j.box(
                    "Sash",
                    x - 0.249,
                    x + 0.249,
                    vent - 0.17,
                    vent + 0.222,
                    -2.943,
                    -3.397,
                )
                j.box(
                    "Sash",
                    x - 0.319,
                    x + 0.319,
                    vent + 0.22,
                    vent + 0.307,
                    -2.889,
                    -3.451,
                )
        elif (slot + row) % 5 == 2 and not d.gable:
            dormer_row(mesh, shape, d, z, 2, 0.79)
        return mesh, panels

    def ground_windows(self, wall, lights, soffit, *, paired=False):
        # Include the 118 mm stone sill and the outer corners of its projection.
        grades = [
            max(
                self.grade(wall, x + side * (w / 2 + 0.121), depth)
                for side in (-1, 0, 1)
                for depth in (-0.17, 0, 0.148)
            )
            for x, w, *_ in lights
        ]
        result = []
        for light, grade in zip(lights, grades, strict=True):
            x, w, sill, height, kind = light
            # Twin lights under one deck share a sill. End windows can step uphill.
            sill = max(sill, (max(grades) if paired else grade) + 0.225)
            height = min(height, soffit - 0.163 - 0.06 - sill)
            if height < 0.78:
                raise ValueError(("Check uphill window at", wall.pt(x, sill, 0)))
            result.append((x, w, sill, height, kind))
        return result

    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        front = i == d.front
        if not front and i not in d.extra:
            if self.beatson and i not in d.closed and wall.w > 5:
                n = round(wall.w / 3.7)
                xs = [(slot + 0.5) * wall.w / n for slot in range(n)]
                xs = [t for t in xs if self.clear(wall, t - 0.676, t + 0.676, 0.78)]
                if xs:
                    j = h.Timber(mesh, wall)
                    for floor in range(3):
                        bottom = level + floor * 3.35
                        lights = [(t, 1.08, bottom + 0.859, 1.61, "") for t in xs]
                        if not floor:
                            lights = self.ground_windows(wall, lights, level + 3.221)
                        panel_band(
                            mesh,
                            panels,
                            wall,
                            i,
                            floor,
                            d.wall if floor else c.BRICK,
                            bottom if floor else base,
                            cap if floor == 2 else bottom + 3.35,
                            lights,
                        )
                    j.box(
                        "Stone", 0, wall.w, level + 3.221, level + 3.403, 0.098, -0.021
                    )
                    j.box("Ivory", 0, wall.w, cap - 0.084, cap + 0.18, 0.119, -0.014)
                    for a in (0, wall.w - 0.205):
                        j.box("Ivory", a, a + 0.205, level + 3.394, cap, 0.082, -0.016)
                    return
            return super().facade(mesh, panels, wall, i, d, base, level, cap)
        j = h.Timber(mesh, wall)
        x = wall.w / 2
        upper = level + (d.raise_eave - 0.451)
        deck = upper + 3.257
        finish = d.wall if front or self.beatson or self.highland else "Limewash"
        if front:
            # The shallow 8 square meter strips in the survey mark projections at the bays or decks.
            u = wall.w * (0.255 + 0.49 * d.door)
            v = wall.w - u
            if d.entry_inset:
                u = wall.w - d.entry_inset
            foot = max(self.grade(wall, u + t) for t in (-0.513, 0, 0.513))
            lights = sorted(
                [
                    (u, 0.902 if d.entry_inset else 1.012, foot + 0.059, 2.329, "door"),
                    (v, 1.006, level + 0.892, 1.504, ""),
                ]
            )
            panel_band(
                mesh,
                panels,
                wall,
                i,
                0,
                "Whitewash" if finish == BUFF else "InfillBrick",
                base,
                deck,
                lights,
            )
            j.box("Ivory", 0.027, wall.w - 0.027, deck - 0.241, deck, 0.731, -0.026)
            reach = 0.712 if self.estimates else 0.962
            left, right = v - x * 0.459, v + x * 0.459
            for a, b in ((0, left), (right, wall.w)):
                q = h.plane(wall.pt(a, 0, 0)[:2], wall.pt(b, 0, 0)[:2])
                if a < u < b:
                    for floor in (1, 2):
                        panel_band(
                            mesh,
                            panels,
                            q,
                            i,
                            floor,
                            finish,
                            deck + (floor - 1) * 3.35,
                            deck + 3.35 if floor == 1 else cap,
                            [(u - a, 1.058, upper + 3.35 * floor + 0.902, 1.662, "")],
                        )
                else:
                    panel_band(mesh, panels, q, i, 1, finish, deck, cap, [])
            bay = h.plane(wall.pt(left, 0, reach)[:2], wall.pt(right, 0, reach)[:2])
            # The new Kinross rows have broad smooth faces and matching
            # returns. Keep the wood finish on the narrower trim.
            face = PALE_SIDING if self.smooth_paint else "Ivory"
            if self.highland:
                face = CREAM if finish in (MIST, PALE_SIDING) else PALE_SIDING
                j.box(
                    "Ivory",
                    left,
                    right,
                    deck + 3.219,
                    deck + 3.412,
                    reach + 0.064,
                    reach - 0.047,
                )
            for floor in (1, 2):
                panel_band(
                    mesh,
                    panels,
                    bay,
                    i,
                    floor,
                    face,
                    deck + (floor - 1) * 3.35,
                    deck + 3.35 if floor == 1 else cap,
                    pair(bay.w / 2, upper + floor * 3.35 + 0.86, bay.w),
                )
            for a, b in ((left, left + 0.055), (right - 0.055, right)):
                j.box(face, a, b, deck, cap, reach, -0.011)
            j.box("Ivory", left, right, deck - 0.108, deck, reach, -0.015)
            j.box(
                "Sash",
                left - 0.043,
                right + 0.043,
                cap - 0.046,
                cap + 0.132,
                reach + 0.095,
                -0.042,
            )
            j.box("Ivory", 0, wall.w, cap + 0.042, cap + 0.236, 0.164, -0.035)
        else:
            offset = d.uphill_bay or x
            span = 2.794 if d.uphill_bay else min(4.77, wall.w - 0.88)
            z = self.grade(wall, offset) + 0.07
            door_paint = "Whitewash"
            base_paint = finish
            if self.highland:
                door_paint = CREAM if d.door else WHITE_DOOR
                base_paint = "InfillBrick" if finish == BLUE else "Whitewash"
            if self.beatson:
                white = WHITE_DOOR if self.smooth_paint else "Whitewash"
                door_paint = (white, MIST, "Zinc", CREAM)[
                    int(d.door) + (2 if finish in (BLUE, BUFF, MIST) else 0)
                ]
                base_paint = "InfillBrick" if finish != BLUE else c.BRICK
                w = span / 2
                for center in (offset - w - 0.086, offset + w + 0.086):
                    j.box(
                        "Ivory",
                        center - 0.081,
                        center + 0.081,
                        z - 0.031,
                        z + 2.566,
                        0.093,
                        -0.021,
                    )
                j.box(
                    "Ivory",
                    offset - w - 0.223,
                    offset + w + 0.223,
                    z + 2.455,
                    z + 2.627,
                    0.143,
                    -0.07,
                )
                j.box("Stone", 0, wall.w, deck - 0.245, deck - 0.056, 0.067, -0.028)
                for a in (0.015, wall.w - 0.186):
                    j.box("Ivory", a, a + 0.171, deck - 0.07, cap, 0.083, -0.036)
            panel_band(
                mesh,
                panels,
                wall,
                i,
                0,
                base_paint,
                base,
                deck,
                [(offset, span, z, 2.451, "garage")],
                garage_finish=door_paint,
            )
            panel_band(
                mesh,
                panels,
                wall,
                i,
                1,
                finish,
                deck,
                deck + 3.35,
                [(x, 1.017, deck + 0.226, 2.376, "deck")],
            )
            panel_band(
                mesh,
                panels,
                wall,
                i,
                2,
                finish,
                deck + 3.35,
                cap,
                pair(x, upper + 7.573, wall.w),
            )
            e = deck + 0.145
            if self.beatson:
                # Each raised landing is independent. Retain the full width
                # of the roll-up opening below the two end brackets.
                half = min(1.849, x - 0.598) if d.door else min(1.617, x - 0.739)
                j.box("Stone", x - half, x + half, e - 0.248, e, 1.483, -0.025)
                j.box(
                    "Ivory",
                    x - half - 0.02,
                    x + half + 0.02,
                    e - 0.213,
                    e - 0.026,
                    1.507,
                    1.437,
                )
                j.box("Ivory", x - half, x + half, e + 0.919, e + 1.022, 1.503, 1.367)
                for a in (x - half + 0.074, x + half - 0.074):
                    j.box("Ivory", a - 0.07, a + 0.07, e, e + 1.104, 1.518, 1.36)
                    j.box(
                        "Ivory",
                        a - 0.056,
                        a + 0.056,
                        e + 0.919,
                        e + 1.022,
                        1.387,
                        -0.012,
                    )
                    for k in range(1, 8):
                        j.box(
                            "Ivory",
                            a - 0.023,
                            a + 0.023,
                            e,
                            e + 0.965,
                            0.17 * k + 0.047,
                            0.17 * k,
                        )
                    j.box(
                        "Sash",
                        a - 0.082,
                        a + 0.082,
                        e - 0.396,
                        e - 0.246,
                        1.354,
                        -0.018,
                    )
                n = round((half * 2 - 0.148) / 0.166)
                for k in range(1, n):
                    u = x + (half - 0.074) * (2 * k / n - 1)
                    j.box("Ivory", u - 0.023, u + 0.023, e, e + 0.96, 1.466, 1.418)
                return
            rail = "Sash" if self.highland else "Ivory"
            planks = ("Mahogany" if d.door else rail) if self.highland else "Stone"
            j.box(planks, 0.155, wall.w - 0.155, e - 0.216, e, 1.484, -0.024)
            j.box(rail, 0.151, wall.w - 0.151, e + 0.924, e + 1.022, 1.49, 1.372)
            for a in (0.203, wall.w - 0.203):
                j.box(rail, a - 0.054, a + 0.054, e + 0.924, e + 1.022, 1.387, -0.011)
                j.box(rail, a - 0.073, a + 0.073, e, e + 1.091, 1.496, 1.351)
                for k in range(1, 8):
                    j.box(
                        rail,
                        a - 0.024,
                        a + 0.024,
                        e,
                        e + 0.962,
                        k * 0.17 + 0.05,
                        k * 0.17,
                    )
            n = round((wall.w - 0.452) / 0.188)
            for k in range(1, n):
                s = 0.226 + (wall.w - 0.452) * k / n
                j.box(rail, s - 0.021, s + 0.021, e, e + 0.959, 1.45, 1.403)


class Nolan(Rows):
    """Short drives on the street and timber decks on the garden side."""

    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        front = i == d.front
        if not front and i not in d.extra:
            return super().facade(mesh, panels, wall, i, d, base, level, cap)
        span = wall.w
        j = h.Timber(mesh, wall)
        floor = level + 3.47 + d.raise_eave - 0.451
        center = span * 0.5
        if front:
            door = span * (0.216 if d.door == 0 else 0.784)
            bay = span * (0.636 if d.door == 0 else 0.364)
            w = min(3.45, span * 0.522)
            foot = max(self.grade(wall, door + t) for t in (-0.462, 0, 0.462)) + 0.037
            sill = (
                max(self.grade(wall, bay + t) for t in (-w * 0.5, 0, w * 0.5)) + 0.037
            )
            lights = sorted(
                [(door, 0.914, foot, 2.34, "door"), (bay, w, sill, 2.369, "garage")]
            )
            panel_band(
                mesh,
                panels,
                wall,
                i,
                0,
                "InfillBrick",
                base,
                floor,
                lights,
                garage_finish="Whitewash" if d.door == 0 else CREAM,
            )
            for x in (bay - 0.5 * w - 0.072, bay + 0.5 * w + 0.072):
                j.box(
                    "Ivory",
                    x - 0.071,
                    x + 0.071,
                    sill - 0.082,
                    sill + 2.452,
                    0.105,
                    -0.02,
                )
            j.box(
                "Ivory",
                bay - 0.5 * w - 0.169,
                bay + 0.5 * w + 0.169,
                sill + 2.367,
                sill + 2.525,
                0.126,
                -0.012,
            )
            j.box(
                "Sash",
                door - 0.91,
                door + 0.91,
                foot + 2.581,
                foot + 2.799,
                0.974,
                -0.024,
            )
        else:
            panel_band(
                mesh,
                panels,
                wall,
                i,
                0,
                d.wall,
                base,
                floor,
                self.ground_windows(
                    wall, pair(center, floor - 2.497, span), floor - 0.194, paired=True
                ),
            )
        j.box("Ivory", 0, span, floor - 0.141, floor + 0.033, 0.116, -0.014)
        for f in range(1, 3):
            bottom = floor + 3.35 * (f - 1)
            if not front and f == 1:
                lights = [(center, 1.118, bottom + 0.202, 2.224, "deck")]
            else:
                lights = [
                    (center + shift * span * 0.298, 1.101, bottom + 0.809, 1.59, "")
                    for shift in (-1, 0, 1)
                ]
            panel_band(
                mesh,
                panels,
                wall,
                i,
                f,
                d.wall,
                bottom,
                cap if f == 2 else bottom + 3.35,
                lights,
            )
        if not front:
            from .ajfronts import balcony

            half = min(2.173, span * 0.371)
            balcony(j, center, floor - 0.061, "Ivory", half)
            for x in (center - half + 0.068, center + half - 0.068):
                j.box(
                    "Sash",
                    x - 0.078,
                    x + 0.078,
                    self.grade(wall, x, 1.181) - 0.118,
                    floor - 0.078,
                    1.266,
                    1.098,
                )

    def build(self, key):
        mesh, panels = super().build(key)
        from .decks import service_apron

        service_apron(mesh, panels, self.grade)
        return mesh, panels
