"""Amelia–Lewis facade details, based on the installed regional eave polygons."""

from collections import defaultdict
from dataclasses import dataclass, field, replace
from functools import cache
from itertools import pairwise

from . import houses as h
from . import public, regional
from .folded import FoldedRoof

c, sh = h.c, public.sh


PAINT = "/Game/World/MarketStreets/Context/Materials/MI_WP_"
BLUE = PAINT + "GeSteel_58cdff7d824d06e7"
MIST = PAINT + "SoBlock_8eb6379bbdea6a22"
BUFF = PAINT + "NpBuff_bb59d426a5c415c1"
CREAM = PAINT + "ChCream_a431860de1f36f5e"
TEAL = PAINT + "CrSoftGreen_8555e83b81b96fb1"


@dataclass(frozen=True)
class Design:
    # Edge numbers correspond to houses.outline. The bay index starts at zero.
    wall: str
    floors: int
    front: int
    bays: int
    door: int | tuple | None
    roof: str = c.SLATE
    paint: str = "DeepPine"
    cross: bool = False
    shutters: bool = False
    shop: str = ""
    extra: dict = field(default_factory=dict)
    closed: tuple = ()
    cover: bool = False
    fold: str | int | tuple | None = None
    details: tuple = ()
    raise_eave: float = 0.0
    upper_only: tuple = ()
    landing: float = 0.0
    gable: float = 0.0
    shield: str = "Sash"
    ribbon: bool = False
    garage: bool = False
    sections: tuple = ()
    stilts: bool = False
    pitch: float = 0
    chapel: bool = False
    round_heads: tuple = ()
    portal: bool = False
    align: int | None = None
    balconies: tuple = ()
    alternating: tuple = ()
    joint_ridge: tuple = ()
    storefront: bool = False
    faces: dict = field(default_factory=dict)
    service_finish: str = "Whitewash"
    service_bays: tuple = ()
    workshop: bool = False
    leaf_width: float = 1.08
    tall_lights: tuple = ()
    full_lights: tuple = ()
    portal_width: float = 1.866
    ground_finish: str = ""


def check_panel(shape, key, corners):
    """Keep the whole support plate inside the eave ring, even beside a notch."""
    footprint = sh.Polygon([point[:2] for point in corners])
    if not shape.covers(footprint):
        raise ValueError(
            ("Unsupported roof panel", key, footprint.difference(shape).area)
        )


class Block:
    def __init__(self, label, ground, plans, porches=None, retained=()):
        self.label, self.ground = label, ground
        self.plans, self.porches = plans, porches or {}
        self.ids = tuple(sorted(plans.keys() | self.porches.keys()))
        self.targets = {regional.owner(i): label for i in self.ids}
        self.retained = retained
        self.build = cache(self.build)
        self.obstacles = cache(self.obstacles)

    def sources(self):
        return regional.sources(self.ids)

    def placements(self):
        for key, (name, _) in self.sources().items():
            yield {
                "id": "Building_" + key[5:],
                "mesh": "BlockBuilding_" + key[5:],
                "xyz_cm": [0, 0, -1000],
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "role": "exterior" if key in self.targets else "retained",
                "evidence": f"{key} in {name}, " + self.targets.get(key, "unchanged"),
            }

    def geometry(self):
        return {"BlockBuilding_" + key[5:]: self.build(key)[0] for key in self.targets}

    def panels(self, key):
        return self.build(key)[1]

    def entrances(self):
        for key in self.targets:
            for p in self.panels(key):
                if p.mat == "HouseDoor":
                    yield key, p

    def grade(self, wall, x, d=0.08):
        return self.ground.surface(wall.pt(x, 0, d)[:2])[0]

    def obstacles(self):
        return sh.STRtree(
            [h.footprint(regional.owner(i)) for i in self.plans] + list(self.retained)
        )

    def clear(self, wall, a, b, depth):
        # Include the complete aperture, projecting sill and free approach.
        fore = sh.Polygon(
            [
                wall.pt(x, 0, d)[:2]
                for x, d in ((a, 0.035), (b, 0.035), (b, depth), (a, depth))
            ]
        )
        return len(self.obstacles().query(fore, predicate="intersects")) == 0

    def build(self, key):
        owner = int(key[5:])
        shape = h.footprint(key)
        return self.piece(shape, self.plans.get(owner), self.porches.get(owner))

    def sections(self, shape, designs):
        """Check a stepped roof or cut courtyard against the published footprint."""
        combined = sh.union_all([piece for piece, _ in designs])
        if shape.symmetric_difference(combined).area > 0.0001:
            raise ValueError("Changed footprint at a roof division")
        mesh, panels = defaultdict(list), []
        for outline, design in designs:
            group, openings = self.piece(outline, design)
            for path, faces in group.items():
                mesh[path].extend(faces)
            panels.extend(openings)
        return mesh, panels

    def piece(self, shape, recipe, porch=None):
        mesh, panels = defaultdict(list), []
        xy = list(shape.exterior.coords)[:-1]
        start = xy.index(min(xy))
        pts = xy[start:] + xy[:start]
        walls = [h.plane(a, b) for a, b in pairwise(pts + pts[:1])]
        if shape.interiors:
            # Clockwise courtyard edges return into the open garden and may
            # face an independent, smaller C2 volume inside the same envelope.
            for ring in shape.interiors:
                walls.extend(h.plane(a, b) for a, b in pairwise(ring.coords))
        if porch:
            self.gallery(mesh, panels, walls, shape, *porch)
            return mesh, panels
        front = walls[recipe.front]
        level = self.grade(front, front.w / 2)
        base = min(self.grade(p, p.w / 2) for p in walls) - 1.0
        if recipe.stilts:
            base = level + 2.86
            level += 3.058
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(shape)):
                soffit = tri.exterior.coords[:-1]
                c.add(
                    mesh,
                    "Ivory",
                    *((*p, base) for p in soffit[:: -1 if tri.exterior.is_ccw else 1]),
                )
        # Limit overall rise on deep wings. Side gables have the ridge parallel
        # to the entrance face. A front gable turns it through ninety degrees.
        nx, ny, _ = c.street((*front.n, 0))
        axis = int(abs(nx) < abs(ny)) ^ int(recipe.cross)
        run = [c.street((*p, 0))[axis] for p in pts]
        span = max(run) - min(run)
        ridge = (max(run) + min(run)) * 0.5
        flat = recipe.roof in ("Tar", "Membrane")
        rise = 0 if flat else min(2.87, span * 0.225)
        if recipe.pitch:
            rise = span * 0.5 * recipe.pitch
        eave = (
            recipe.raise_eave
            + level
            + 3.35 * recipe.floors
            + (0.44 if recipe.shop or recipe.storefront else 0.12)
        )
        roof = h.Roof(
            tuple(range(len(pts))),
            axis,
            ridge,
            eave + rise,
            2 * rise / span,
            "pale" if recipe.roof == "Membrane" else recipe.roof,
            recipe.floors,
        )
        if recipe.joint_ridge:
            axis, station, peak, pitch = recipe.joint_ridge
            roof = replace(roof, axis=axis, ridge=station, peak=peak, slope=pitch)
        folded = None
        if recipe.align is not None:
            # On streets that turn away from the downtown grid, align the
            # ridge to the actual eave edge. This also works on a split wing.
            a, b = walls[recipe.align].n
            normal = (-b, a) if recipe.cross else (a, b)
            folded = FoldedRoof(
                shape, axis, recipe.fold or 1, eave, normal, recipe.pitch
            )
        elif recipe.fold:
            folded = FoldedRoof(shape, axis, recipe.fold, eave)

        if folded:
            folded.mesh(mesh, recipe.roof)
        else:
            h.roof_mesh(mesh, roof, shape)
        if recipe.gable:
            # A cross gable terminates inside the main hip, above the cornice.
            j = h.Timber(mesh, front)
            x, r = front.w / 2, recipe.gable / 2
            base_z = eave - 0.076
            crest = eave + r * 0.766
            j.strip(
                recipe.wall,
                ((x - r, base_z), (x + r, base_z), (x, crest)),
                0.075,
                -span * 0.475,
            )
            for end in (x - r, x + r):
                j.bar("Ivory", end, base_z, x, crest, 0.18, 0.226)
                j.bar(
                    "Zinc" if flat else recipe.roof,
                    end,
                    base_z + 0.11,
                    x,
                    crest + 0.11,
                    0.112,
                    0.316,
                )
            for i in range(5):
                half = 0.55 - 0.058 * i
                z = base_z + 0.31 + 0.106 * i
                j.box("Sash", x - half, x + half, z, z + 0.073, 0.116, 0.066)
        for u, v in recipe.details:
            z = roof.height(c.xyz(u, v, 0)[:2])
            c.dormer(mesh, u, v, z - 0.012, 0.75, 1.13, 0.46, 1.72 / roof.slope)
        for i, wall in enumerate(walls):
            cap = (
                eave
                if folded
                else min(roof.height(wall.pt(x, 0, 0)[:2]) for x in (0, wall.w))
            ) - 0.245
            style = (
                replace(recipe, wall=recipe.faces[i]) if i in recipe.faces else recipe
            )
            self.facade(mesh, panels, wall, i, style, base, level, cap)
            if folded:
                folded.verge(mesh, wall, style.wall, cap)
            else:
                h.verge(mesh, wall, roof, style.wall, cap)
        return mesh, panels

    def balcony_opening(self, recipe, i, k, f, bays, level):
        if (
            f
            and i in recipe.balconies
            and (k % 2 == 0 if i in recipe.alternating else k == bays // 2)
        ):
            sill = level + 3.35 * f + 0.263
            return sill, sill + 2.317

    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        primary = i == recipe.front
        bays, door = (
            (recipe.bays, recipe.door)
            if primary
            else recipe.extra.get(
                i, (round(wall.w / 3.7) if wall.w >= 2.6 else 0, None)
            )
        )
        if i in recipe.closed:
            bays = 0

        def fill(a, b, z, t):
            # Break the solid wall strips on the storey line, including
            # the gap between ground-floor heads and upper sills.
            if recipe.ground_finish and z < level + 3.35 < t:
                fill(a, b, z, level + 3.35)
                fill(a, b, level + 3.35, t)
                return
            if a < b and z < t:
                c.add(
                    mesh,
                    recipe.ground_finish
                    if recipe.ground_finish and z < level + 3.35
                    else recipe.wall,
                    *(wall.pt(x, l, 0) for x, l in ((a, z), (b, z), (b, t), (a, t))),
                )

        edge = 0
        for k in range(bays):
            pitch = wall.w / bays
            x = (k + 0.5) * pitch
            store = recipe.workshop or primary and (recipe.shop or recipe.storefront)
            width = min(1.08, 0.58 * pitch)
            entry = k in door if isinstance(door, tuple) else k == door
            if entry:
                width = min(width, recipe.leaf_width)
            if recipe.portal and primary and entry:
                width = min(recipe.portal_width, 0.69 * pitch)
            roll_up = (primary and recipe.garage) or (i, k) in recipe.service_bays
            if (store or recipe.ribbon or roll_up) and not entry:
                width = min(3.21, 0.82 * pitch)
            a, b = x - width / 2, x + width / 2
            if i not in recipe.upper_only and not self.clear(
                wall, a - 0.12, b + 0.12, 1.18 if entry else 0.78
            ):
                if entry:
                    raise ValueError(
                        ("Blocked entrance", i, k, c.street(wall.pt(x, 0, 0)))
                    )
                continue
            fill(edge, a, base, cap)
            grades = [self.grade(wall, s) for s in (a, x, b)]
            foot = level if recipe.portal and primary and entry else max(grades)
            lip = max(0.028, min(0.066, 0.185 - (foot - min(grades))))
            bottom = base
            for f in range(recipe.floors):
                if f == 0 and i in recipe.upper_only:
                    continue
                leaf = entry and not f
                service = roll_up and not leaf and not f
                sill = (
                    foot + lip + (recipe.landing if primary else 0)
                    if leaf
                    else max(
                        level + 3.35 * f + (0.46 if store and not f else 0.98),
                        foot + 0.64 if recipe.raise_eave else -1,
                    )
                )
                head = sill + (2.34 if leaf else (2.06 if store and not f else 1.59))
                balcony = self.balcony_opening(recipe, i, k, f, bays, level)
                if balcony:
                    sill, head = balcony
                if leaf and recipe.portal and primary:
                    head = sill + 3.012
                if i in recipe.round_heads and not leaf:
                    head = sill + 2.071
                if (recipe.chapel or i in recipe.tall_lights) and not leaf:
                    head = sill + 3.917
                if (i, k) in recipe.full_lights and not leaf:
                    head = cap - 0.451
                if service:
                    sill, head = foot + 0.09, foot + 2.71
                if (
                    not leaf
                    and not service
                    and (sill < foot + 0.21 or sill < bottom + 0.19)
                ):
                    continue
                if head + 0.26 >= cap:
                    if leaf:
                        raise ValueError(("Low eave", i, k))
                    continue
                fill(a, b, bottom, sill)
                inset = (
                    max(0, (width - 1.23) * 0.5)
                    if store and f and self.label in "LMOPQ"
                    else 0
                )
                if inset:
                    fill(a, a + inset, sill, head)
                    fill(b - inset, b, sill, head)
                p = h.cut(
                    mesh,
                    wall,
                    recipe.ground_finish
                    if recipe.ground_finish and f == 0
                    else recipe.wall,
                    a + inset,
                    b - inset,
                    sill,
                    head,
                    (i, k, f),
                    recipe.paint if leaf or balcony else "",
                    service,
                    (recipe.chapel or i in recipe.round_heads)
                    and not leaf
                    or (leaf and recipe.portal and primary),
                    recipe.service_finish,
                    recipe.workshop,
                )
                panels.append(replace(p, mat="BalconyDoor") if balcony else p)
                if leaf and primary and recipe.cover:
                    j = c.Joinery(mesh, wall)
                    j.box("Ivory", x - 0.88, x + 0.88, head + 0.255, head + 0.41, 0.64)
                    j.box(
                        "Flashing", x - 0.94, x + 0.94, head + 0.41, head + 0.49, 0.72
                    )
                    for offset in (-0.722, 0.722):
                        j.box(
                            "Ivory",
                            x + offset - 0.048,
                            x + offset + 0.048,
                            head - 0.18,
                            head + 0.255,
                            0.23,
                        )
                if not leaf and primary and recipe.shutters and pitch >= 2.15:
                    h.shutters(mesh, p, recipe.shield)
                bottom = head
                if (i, k) in recipe.full_lights and not leaf:
                    break
            fill(a, b, bottom, cap)
            edge = b
        fill(edge, wall.w, base, cap)
        if primary and recipe.shop:
            sign = replace(
                wall,
                origin=wall.pt(wall.w / 2, level + 2.74, 0),
                w=wall.w - 0.1,
                h=0.515,
            )
            h.kit.sign(mesh, sign, recipe.paint, recipe.shop, "Ivory")
            c.Joinery(mesh, sign).box(
                "Ivory", -wall.w / 2, wall.w / 2, 0.515, 0.631, 0.182
            )

    def gallery(
        self,
        mesh,
        panels,
        walls,
        shape,
        i,
        count,
        finish,
        glazed=False,
        post_back=0.22,
        radius=0.137,
    ):
        p = walls[i]
        level = self.grade(p, p.w / 2) + 3.06
        thickness = 0.318 if self.label in ("J", "DG", "DH") else 0.19
        for triangle in sh.get_parts(sh.constrained_delaunay_triangles(shape)):
            pts = triangle.exterior.coords[:-1]
            if not triangle.exterior.is_ccw:
                pts = pts[::-1]
            c.add(mesh, finish, *((*xy, level + thickness) for xy in pts))
            c.add(mesh, "Ivory", *((*xy, level) for xy in reversed(pts)))
        for wall in walls:
            c.add(
                mesh,
                "Ivory",
                *(
                    wall.pt(x, z, 0)
                    for x, z in (
                        (0, level),
                        (wall.w, level),
                        (wall.w, level + thickness),
                        (0, level + thickness),
                    )
                ),
            )
        if self.label in ("J", "DG", "DH"):
            edge = h.Timber(mesh, p)
            edge.box(
                "Ivory",
                -0.08,
                p.w + 0.08,
                level + 0.212,
                level + thickness,
                0.106,
                -0.095,
            )
            edge.box(
                finish,
                -0.112,
                p.w + 0.112,
                level + thickness,
                level + thickness + 0.072,
                0.149,
                -0.133,
            )
        if glazed:
            # Banked white sash beneath the gallery roof. Keep the opening
            # directly in front of the entrance to the deeper room.
            level0 = level - 3.06
            for k, wall in enumerate(walls):
                if k == 2:
                    continue

                cuts = [(0, 8.43, 4), (10.18, p.w, 6)] if k == 0 else [(0, wall.w, 1)]
                j = h.Timber(mesh, wall)
                for a, b, n in cuts:
                    for m in range(n):
                        s = a + (b - a) * m / n
                        t = a + (b - a) * (m + 1) / n
                        x = (s + t) / 2
                        j.box(
                            "Whitewash",
                            s,
                            t,
                            level0 - 0.62,
                            level0 + 0.59,
                            0.004,
                            -0.178,
                        )
                        j.box("Ivory", s, t, level - 0.32, level, 0.004, -0.178)
                        for l, r in ((s, s + 0.083), (t - 0.083, t)):
                            j.box(
                                "Ivory",
                                l,
                                r,
                                level0 + 0.59,
                                level - 0.32,
                                0.004,
                                -0.178,
                            )
                        panel = replace(
                            wall,
                            origin=wall.pt(x, level0 + 0.59, -0.168),
                            w=t - s - 0.166,
                            h=level - 0.32 - level0 - 0.59,
                            depth=0.168,
                            indices=(k, m),
                        )
                        c.add(
                            mesh,
                            "RetailGlass",
                            *(
                                panel.pt(u, z, 0)
                                for u, z in (
                                    (-panel.w / 2, 0),
                                    (panel.w / 2, 0),
                                    (panel.w / 2, panel.h),
                                    (-panel.w / 2, panel.h),
                                )
                            ),
                        )
                        h.kit.grid(c.Joinery(mesh, panel), "Ivory", 3, 4)
                        panels.append(panel)
            return
        if i == 0 and len(walls) == 8:
            p = replace(p, w=walls[6].w)
        j = h.Timber(mesh, p)
        # Offset porches can give post positions along the eave in metres
        # when evenly spaced supports would obstruct an entrance.
        positions = count if isinstance(count, tuple) else (
            0.25 + k * (p.w - 0.5) / (count - 1) for k in range(count)
        )
        for x in positions:
            z = self.grade(p, x, -post_back) - 0.12
            h.column(j, x, -post_back, z, level, radius)
