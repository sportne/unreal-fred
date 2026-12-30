"""Parking lots, paved passages and pedestrian access around the Charles blocks."""

from functools import cache

from . import plants, street
from .public import GRID, Surface, actor, central, kit, np, patch, sh

# isort: split
from streetscene import lowplants as low

NOTE = (
    "Fredericksburg Parcel Viewer EagleView, March 2026. "
    "Paving limits, parking dimensions and access inferred."
)
# The access walk links the Princess Anne sidewalk to the center island.
# Continue paving through the stepped setbacks beside 904 and the passage
# between the Charles houses. Omit paving under the planted beds.
# Join the Charles walk to all four stoops. The nearest step toe is
# at 59.58 m. A 1.46 m through strip continues past the recessed doors.
COURT_WALK = sh.union_all(
    [
        sh.box(-190.4, 58.12, -155.0, 60.02),
        sh.box(-179.35, 60, -155, 61),
        sh.box(-173.45, 61, -155, 61.95),
        sh.box(-167.8, 61.95, -164.1, 64.75),
        sh.box(-157.58, 61.95, -155.0, 73.15),
    ]
)
PATHS = sh.union_all(
    [
        COURT_WALK,
        sh.box(-113.75, 87, -109.7, 90),
        sh.box(-131.5, 87, -128, 90),
        sh.box(-150, 87, -148, 90),
        sh.box(-117.3, -80.5, -112.45, -50.3),
        sh.box(-149.5, -80.5, -117.3, -78),
        sh.box(-190.4, 73.15, -155, 73.65),
        sh.box(-191, 73.65, -187.7, 79),
        sh.box(-190.5, 107.2, -182.5, 111),
    ]
)
COURTS = {
    "F_Lot": sh.box(-150.85, 48.4, -109.7, 111)
    | sh.box(-158, 60, -150.85, 79)
    | sh.box(-120.3, 35.7, -109.7, 48.4),
    "F_Charles": sh.box(-191, 43, -152.5, 60)
    | sh.box(-191, 79, -150.85, 89)
    | sh.box(-183.0, 25.3, -177.6, 43),
    "G_Court": sh.box(-141, -36, -121, -9.52) | sh.box(-121.1, -27.6, -119.1, -18.4),
    "G_Lot": sh.union_all(
        [
            sh.box(-190.5, -58, -148, -49.9),
            sh.box(-185, -97.4, -145.5, -56),
            sh.box(-190.5, -97.5, -184.5, -90),
            sh.box(-146, -97.45, -112, -80.5),
            sh.box(-150.75, -55.5, -117, -47.3),
            sh.box(-150.75, -47.8, -148.5, -35.6),
        ]
    ),
}


@cache
def yards():
    covered = sh.union_all(
        [*street.walks().values(), *(p for _, p, *_ in plants.lawns())]
    )
    result = {}
    for name, plan in {"Paths": PATHS, **COURTS}.items():
        result[name] = plan - covered
        covered |= plan
    return result


def bar(a, b, width=0.1):
    return sh.LineString((a, b)).buffer(width / 2, cap_style="flat")


def row(x, y, count, depth, pitch=2.69, turn=False):
    def pt(i, offset):
        if turn:
            return x + i * pitch, y + offset
        return x + offset, y + i * pitch

    return sh.union_all(
        [bar(pt(j, 0), pt(j, depth)) for j in range(count + 1)]
        + [bar(pt(0, 0), pt(count, 0))]
    )


@cache
def markings():
    # Four inward-facing rows flank two aisles. Gaps beside the crossing
    # and at the bottom of the U leave room to reach the shops and return.
    top = []
    for x, depth in [(-149.7, 5), (-131.8, -5), (-127.7, 4.68), (-114.02, -4.68)]:
        top.append(
            row(x, 80.0, 2, depth, 3.14) if x < -140 else row(x, 73.38, 5, depth, 2.66)
        )
        top.append(row(x, 90.27, 6, depth, 2.71))
    for i in range(8):
        top.append(bar((-127.56 + i * 1.83, 87.39), (-127.56 + i * 1.83, 89.61), 0.58))
    for i in range(9):
        top.append(bar((-147.52 + i * 1.94, 87.39), (-147.52 + i * 1.94, 89.61), 0.58))
    top.append(row(-140.6, 62.7, 6, -5.2, 2.76, turn=True))
    # Cross parking in the lower lot stops at the reserved tree island.
    bottom = [
        row(-179.35, -89.8, 11, 5.1),
        row(-162.55, -89.8, 11, -5.1),
        row(-150.65, -76.1, 6, -5.1),
        row(-137.6, -96.8, 8, 5.03, turn=True),
    ]
    return {
        "F_Lot": sh.union_all(top),
        "F_Charles": row(-186.6, 57.90, 10, -4.95, turn=True),
        "G_Court": row(-140.1, -31.8, 6, 5.05) | row(-123.65, -31.8, 6, -5.05),
        "G_Lot": sh.union_all(bottom),
    }


# Visual driveway flares only. Match the installed C1 curb and gutter section.
APRONS = {
    "FA_West": (-145.75, -138.35),
    "FA_East": (-123.95, -116.55),
    "FC_South": (46.0, 52.0),
    "FC_North": (80.0, 86.0),
    "GC_Lot": (-57.0, -51.0),
}


def apron(key, lo, hi):
    out = street.OUT[key[:2]] @ GRID
    basis = np.array([out, [-out[1], out[0]]])
    lo, hi = -hi, -lo
    depth = 116.1 if key.startswith("FA") else 195.0
    mid = (hi + lo) / 2
    local = dict(patch([depth, mid] @ basis, (hi - lo) / 2 + 1))
    support = np.vstack([local["Curb"], local["Gutter"]])
    plan = sh.union_all(sh.polygons(local["Curb"][:, :, :2] @ basis.T))
    breaks = (support[:, :, :2] @ basis.T)[:, :, 1]
    seq = np.linspace(lo, hi, int(np.ceil((hi - lo) / 0.25)) + 1)
    s = np.unique(
        np.r_[
            seq, lo + 0.5, hi - 0.5, np.round(breaks[(breaks > lo) & (breaks < hi)], 3)
        ]
    )
    spans = np.stack(
        [np.c_[s * 0 + depth - 0.65, s], np.c_[s * 0 + depth + 0.65, s]], axis=1
    )
    limits = sh.bounds(sh.intersection(plan, sh.linestrings(spans)))
    if not np.allclose(limits[:, 2] - limits[:, 0], 0.18, atol=0.0001):
        raise ValueError("Check curb width " + key)
    d = limits[:, :1] + np.array([0.003, 0.1445, 0.1805, 0.473])
    grid = np.stack([d, np.broadcast_to(s[:, None], d.shape)], axis=2)
    xy = grid @ basis
    z = central._heights(support, xy.reshape(-1, 2)).reshape(d.shape)
    if not np.isfinite(z).all():
        raise ValueError("Check curb support " + key)
    fade = np.clip(np.minimum(s - lo, hi - s) / 0.5, 0, 1)
    slope = z[:, 1] + (0.036 / 0.3285) * (z[:, 3] - z[:, 1])
    z[:, 2] += np.maximum(0.0, slope - z[:, 2]) * fade
    p = np.dstack([xy, z + 0.003])
    origin = p.mean((0, 1))
    positions = ((p - origin) * [100, -100, 100]).reshape(-1, 3)
    tex = ((grid - grid[0, 0]) * [-1.0, 1.0] / 1.6).reshape(-1, 2)
    faces = []
    for a in range(len(positions) - 4):
        if a % 4 == 3:
            continue
        for indices in ([a, a + 1, a + 5], [a, a + 5, a + 4]):
            faces.append(
                (
                    positions[indices].tolist(),
                    tex[indices].tolist(),
                    [(1.0, 1.0, 1.0)] * 3,
                )
            )
    return ((origin - [0, 0, 10]) * [100, -100, 100]).tolist(), {kit.CONCRETE: faces}


@cache
def _build():
    rows, meshes = [], {}
    for key, plan in yards().items():
        mesh = Surface("YD_" + key, "yard", NOTE)
        mesh.lay(plan, ["ground"], kit.CONCRETE if key == "Paths" else kit.ASPHALT)
        mesh.emit(rows, meshes)
    for key, plan in markings().items():
        mesh = Surface("YD_" + key + "_Stalls", "parking paint", NOTE)
        mesh.lay(plan, ["ground"], kit.STRIPE, lift=0.014)
        if key == "G_Lot":
            mesh.slots[low.PALETTE] = [
                (p, t, [(0.49, 0.32, 0.089)] * 3)
                for p, t, _ in mesh.slots.pop(kit.STRIPE)
            ]
        mesh.emit(rows, meshes)
    for key, limits in APRONS.items():
        path = "/Game/Blocks03/SM_Apron_" + key
        origin, meshes[path] = apron(key, *limits)
        rows.append(actor("Street_" + key + "_Apron", "curb apron", path, origin, NOTE))
    return rows, meshes


def placements():
    return _build()[0]


def geometry():
    return _build()[1]
