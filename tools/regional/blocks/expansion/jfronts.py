"""J. Caroline to Sophia. Reuse the cut C1 bases under the original trim."""

from collections import defaultdict
from functools import cache

from . import jpublic, regional
from .fronts import BLUE, BUFF, CREAM, MIST, TEAL, Block, Design, c, check_panel, h, sh

PLANS = {
    2317451: Design(
        "Whitewash", 2, 0, 3, 2, "redroof", "PortWine", cross=True, cover=True
    ),
    2317458: Design(BLUE, 2, 0, 3, 0, c.SLATE, "Sash", cover=True),
    2317463: Design("InfillBrick", 1, 6, 1, None, "Tar"),
    2317492: Design("cornflower", 1, 2, 3, 1, "Tar", "navy", shop="ARTS"),
    2317470: Design("Limewash", 1, 3, 3, 1, "Zinc"),
    2317475: Design(CREAM, 1, 4, 1, None, "Tar"),
    2317477: Design(
        CREAM,
        2,
        0,
        6,
        1,
        "sage",
        "navy",
        extra={1: (4, 1)},
        shutters=True,
        details=((-12.1, -181.3), (-12.1, -176.2)),
    ),
    2317482: Design("Whitewash", 1, 0, 1, 0, "Zinc"),
    2317485: Design("InfillBrick", 1, 0, 2, 0, "Tar"),
    2317491: Design(
        c.BRICK,
        1,
        10,
        2,
        1,
        "pale",
        "cornflower",
        closed=(12,),
        raise_eave=1.58,
        extra={1: (3, 1), 0: (9, 2)},
    ),
    2317498: Design(
        BLUE,
        2,
        2,
        3,
        1,
        "pale",
        "Sash",
        cross=True,
    ),
    2317500: Design("Ivory", 1, 3, 1, 0, "Zinc"),
    2317501: Design("Limewash", 1, 1, 1, 0, "redroof"),
    2317504: Design("InfillBrick", 1, 1, 1, 0, "Zinc"),
    2317506: Design("Whitewash", 1, 3, 1, 0, c.SLATE),
    2317507: Design("Whitewash", 2, 2, 2, 1, "tan", "Mahogany", fold="hip"),
    2317508: Design("Whitewash", 1, 0, 1, None, "redroof"),
    2317509: Design(MIST, 2, 2, 3, 1, c.SLATE, "navy", fold="hip"),
    2317515: Design("InfillBrick", 1, 2, 1, 0, "Tar"),
    2317518: Design(CREAM, 2, 2, 3, 1, c.SLATE, "DeepPine", cross=True),
    2317520: Design(c.BRICK, 2, 0, 5, 2, c.SLATE, "Sash", shutters=True, cover=True),
    2317523: Design(TEAL, 2, 4, 3, 1, "pale", "Sash", cross=True),
    2317529: Design("Limewash", 2, 7, 4, 1, "redroof", "Mahogany"),
}
PORCHES = {
    2317499: (2, 4, "Zinc"),
    2317511: (2, 4, "Zinc"),
    2317519: (2, 4, "Zinc"),
    2317524: (2, 4, "pale"),
}
# Height of the original C1 publication identifies attached wings unambiguously.
WINGS = {
    2317448: {
        19.6: Design(CREAM, 2, 1, 5, 2, "Tar", "Mahogany"),
        24.5: Design(CREAM, 2, 0, 5, 2, "Tar", "Sash", shutters=True, cover=True),
    },
    2317462: {
        18.4: Design(c.BRICK, 2, 1, 4, 1, "Tar", "Sash"),
        19.1: Design("Limewash", 2, 1, 3, 1, "Tar", "PortWine", shop="ARTS"),
        14.7: Design("InfillBrick", 1, 7, 2, None, "Tar"),
    },
    2317502: {
        17.8: Design("WeatheredLime", 1, 6, 3, None, "Tar"),
        20.5: Design(
            BUFF,
            2,
            2,
            3,
            1,
            c.SLATE,
            "Sash",
            cover=True,
            cross=True,
            extra={0: (1, None), 4: (1, None), 6: (1, None), 10: (1, None)},
            shutters=True,
        ),
    },
}
HIDE = ("SM_B_Base_0ccb1ad7af80",)

# Protect the existing edited Sophia and Amelia corner.
PRIOR_PARTS = {
    2317466: (
        (-91.41, -130.59),
        (-91.40, -148.66),
        (-84.66, -148.66),
        (-84.67, -130.58),
    ),
}


def mansard(mesh, shape):
    """Follow the existing trapezoid instead of squaring up the corner."""
    outer = list(shape.exterior.coords)[:-1]
    inner = list(
        sh.orient_polygons(shape.buffer(-1.96, join_style="mitre")).exterior.coords
    )[:-1]

    def matching(p):
        return min(inner, key=lambda q: (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2)

    top = 23.97
    for a, b in zip(outer, outer[1:] + outer[:1]):
        c.add(
            mesh,
            c.SLATE,
            (*a, 19.35),
            (*b, 19.35),
            (*matching(b), top),
            (*matching(a), top),
        )
    c.add(mesh, "pale", *((*p, top) for p in inner))
    for v in (-145.42, -141.47, -137.52, -133.73):
        edge = -14.20 + (v + 131.87) * 0.15 / 15.65
        c.dormer(mesh, edge - 0.35, v, 20.11, 0.81, 1.48, 0.56, 1.39)


def rooflights(mesh, key, owner, columns, rows):
    """Set panel corners on the southern slope, with a narrow metallic rim."""
    shape = h.footprint(key)
    recipe = owner.plans[int(key[5:])]
    pts = [c.street((*xy, 0)) for xy in shape.exterior.coords[:-1]]
    u, v, _ = zip(*pts)
    ridge = (min(v) + max(v)) * 0.5
    wall = h.outline(key)
    p = h.plane(wall[recipe.front], wall[(recipe.front + 1) % len(wall)])
    level = owner.grade(p, p.w / 2) + 3.35 * recipe.floors + 0.12 + recipe.raise_eave
    pitch = min(0.45, 5.74 / (max(v) - min(v)))

    def plate(x, y, w, d, mat, thick):
        corners = [
            c.xyz(a, b, level + (max(v) - b) * pitch + thick)
            for a, b in ((x, y), (x + w, y), (x + w, y + d), (x, y + d))
        ]
        check_panel(shape, key, corners)
        c.add(mesh, mat, *corners)

    center = -85.48 if key == "VGIN:2317523" else (min(u) + max(u)) / 2
    for i in range(columns):
        for k in range(rows):
            a, b = (
                center + (i - columns / 2) * 1.15,
                ridge + 0.24 + 1.42 * k,
            )
            plate(a, b, 1.125, 1.4, "Zinc", 0.055)
            plate(a + 0.04, b + 0.04, 1.045, 1.32, "Sash", 0.067)


@cache
def prior():
    rows = {
        k: (HIDE[0], f) for k, (name, f) in c.sources().items() if name == c.HIDE[1]
    }
    if rows.keys() - {regional.owner(i) for i in WINGS} != {
        "VGIN:2317384",
        "VGIN:2317395",
        "VGIN:2317402",
        "VGIN:2317424",
    }:
        raise ValueError("Check overlap with installed B")
    return rows


@cache
def parts(key):
    caps = defaultdict(list)
    for _, tri, _ in prior()[key][1]:
        if c.normal(tri)[2] > 0.01:
            caps[round(tri[0][2], 2)].append(sh.Polygon([p[:2] for p in tri]))
    if caps.keys() != WINGS[int(key[5:])].keys():
        raise ValueError(("Changed C1 wing", key))
    return {z: sh.orient_polygons(sh.union_all(polys)) for z, polys in caps.items()}


class East(Block):
    def sources(self):
        return prior() | super().sources()

    def obstacles(self):
        obstacles = [
            sh.Polygon([c.xyz(u, v, 0)[:2] for u, v in pts])
            for pts in PRIOR_PARTS.values()
        ]
        return sh.STRtree(
            obstacles
            + [h.footprint(regional.owner(i)) for i in self.plans]
            + [p for i in WINGS for p in parts(regional.owner(i)).values()]
        )

    def build(self, key):
        if key not in prior():
            mesh, panels = super().build(key)
            if key in ("VGIN:2317518", "VGIN:2317523"):
                rooflights(mesh, key, self, 4 if key == "VGIN:2317523" else 5, 2)
            if key == "VGIN:2317520":
                h.kit.stack(mesh, -19.6, -238.8, 21.25, 23.28)
            return mesh, panels
        mesh, panels = defaultdict(list), []
        if key not in self.targets:
            # Keep installed B_Trim visible, as in the Charles publication.
            return c.detail(key, prior()[key][1], fittings=defaultdict(list)), []
        for z, shape in parts(key).items():
            group, openings = self.piece(shape, WINGS[int(key[5:])][z])
            if key == "VGIN:2317448" and z == 24.5:
                # Remove the flat cap beneath the dormers.
                del group[c.LIB + "Tar"]
                mansard(mesh, shape)
            for path, faces in group.items():
                mesh[path].extend(faces)
            panels.extend(openings)
        return mesh, panels

    def geometry(self):
        return {"BlockBuilding_" + k[5:]: self.build(k)[0] for k in self.sources()}


group = East("J", jpublic, PLANS, PORCHES)
REGIONAL = group.ids
BLOCKS = {"J": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
TARGETS.update({regional.owner(k): "J" for k in WINGS})
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
