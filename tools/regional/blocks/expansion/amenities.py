"""Preview furniture for the Greenbrier pool and the two open river shelters."""

from itertools import pairwise

from . import cemetery, public
from .public import GRID, Surface, np

STEEL = "/Game/MarketSquare/Exteriors_3L1/MI_3L_dark"
CAP = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Flashing"
WOOD = "/Game/MarketSquare/Square/MI_Market_timber"

# Follow the paved surround rather than narrowing the raised deck. The bend
# by 2306390 leaves room between the shed and fence as well as inside the rail.
COURT = (
    (-2259.57, -211.86),
    (-2237.32, -219.24),
    (-2239.65, -227.78),
    (-2250.89, -255.40),
    (-2254.00, -252.30),
    (-2265.65, -247.66),
    (-2271.13, -247.03),
)


def _fence(site, rows):
    # JC_Apron rises above the source ground, with slope changes at the shed.
    apron = next(r for r in rows if r["id"] == "JC_Apron")
    faces = site.geometry()[apron["mesh"]][public.FORMED]
    local = np.array([p for p, _, _ in faces], dtype="<f4")
    surface = (local + apron["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
    mesh = Surface(
        "Amenity_JC_Enclosure",
        "pool fence",
        site.DATA["source"] + " Enclosed pool and deck at 2306409 and 2306419."
        " Metalwork, height and open gate opposite the pool house are estimates.",
        site.GROUND,
    )
    deck = site.DATA["pools"]["JC_Basin"]["deck"]
    mesh.origin = np.r_[np.mean(COURT, axis=0) @ GRID, deck]
    band = cemetery.sections(mesh)
    # The axis of the door at 2306420 crosses this side 9.29 m from the corner.
    corners = np.array(COURT)
    along = corners[1] - corners[0]
    along /= np.linalg.norm(along)
    gate = corners[0] + 9.29 * along
    path = [gate + along, *corners[1:], corners[0], gate - along]
    for i, (a, b) in enumerate(pairwise(path)):
        length = np.linalg.norm(b - a)
        axis = (b - a) / length
        normal = np.array([-axis[1], axis[0]])
        posts = np.linspace(a, b, int(np.ceil(length / 2.1)) + 1)
        z = public.central._heights(surface, posts @ GRID)
        if not np.isfinite(z).all():
            raise ValueError("Pool fence post outside JC apron")

        def upright(p, h, width, bottom, top, material=STEEL):
            ends = p + np.outer([-width / 2, width / 2], axis)
            band(ends, np.full(2, h), normal, width, bottom, top, material)

        for j, point in enumerate(posts):
            if i and not j:  # One post per corner.
                continue
            jamb = (i == 0 and j == 0) or (i == len(path) - 2 and j == len(posts) - 1)
            w, h = (0.106, 1.34) if jamb else (0.069, 1.25)
            upright(point, z[j], w, -0.025, h)
            upright(point, z[j], w + 0.018, h - 0.006, h + 0.026, CAP)
        band(posts, z, normal, 0.042, 0.096, 0.136, STEEL)
        band(posts, z, normal, 0.052, 1.156, 1.211, STEEL)
        # The vertical bars enter both rails, interpolating the same slope.
        count = int(np.ceil(length / (len(posts) - 1) / 0.128))
        for j, (start, end) in enumerate(pairwise(posts)):
            for tick in range(1, count):
                t = tick / count
                point = start + (end - start) * t
                height = z[j] + (z[j + 1] - z[j]) * t
                upright(point, height, 0.017, 0.128, 1.164)
    return mesh


def _table(site, name, owner, center, axis):
    """Slatted top and seats with two splayed steel trestles."""
    mesh = Surface(
        name,
        "picnic table",
        site.DATA["source"] + f" Open park shelter at {owner}."
        " Picnic tables, finish and placement proposed for this preview.",
        site.GROUND,
    )
    across = np.array([-axis[1], axis[0]])

    def floor(p):
        # Match decks.concrete_floor, including the fall towards the river.
        return site.surface(p @ GRID)[0] + 0.044

    z = floor(center)
    mesh.origin = np.r_[center @ GRID, z]
    band = cemetery.sections(mesh)
    level = np.full(2, z)
    for y in (-0.69, -0.54, 0.54, 0.69, -0.30, -0.15, 0, 0.15, 0.30):
        top = 0.456 if abs(y) > 0.4 else 0.754
        ends = center + y * across + np.outer([-0.97, 0.97], axis)
        band(ends, level, across, 0.142, top - 0.045, top, WOOD)
    for x in (-0.63, 0.63):
        hub = center + x * axis
        for extent, bottom, top in ((0.742, 0.33, 0.411), (0.36, 0.643, 0.709)):
            ends = hub + np.outer([-extent, extent], across)
            band(ends, level, -axis, 0.084, bottom, top, STEEL)
        for sign in (-1, 1):
            leg = hub + np.outer([0.55, 0.194], sign * across)
            base = np.array([floor(leg[0]) - 0.018, z + 0.555])
            band(leg, base, sign * axis, 0.071, 0, 0.115, STEEL)
        brace = center + np.outer([x, 0.035 * np.sign(x)], axis)
        datum = z + np.array([0.355, 0.63])
        band(brace, datum, -np.sign(x) * across, 0.046, 0, 0.052, STEEL)
    spine = center + np.outer([-0.68, 0.68], axis)
    band(spine, level, across, 0.062, 0.653, 0.709, STEEL)
    return mesh


def _tables(code, site):
    from . import jqfronts, jrfronts

    if code == "JQ":
        # As in jqfronts, the overlapping records describe only one roof.
        plot = jqfronts.group.site
        area = plot(2322066).union(plot(2322067)).minimum_rotated_rectangle
        owner = "2322066/2322067"
    else:
        area = jrfronts.group.site(2322208)
        owner = "2322208"
    center = np.array(area.centroid.coords[0]) @ GRID.T
    edges = np.diff(np.array(area.exterior.coords), axis=0) @ GRID.T
    length = np.linalg.norm(edges, axis=1)
    axis = edges[length.argmax()] / length.max()
    cross = np.array([-axis[1], axis[0]])
    # Two pairs flanking a clear central aisle, inside the outer post lines.
    for i, (u, v) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)), start=1):
        at = center + axis * u * length.max() * 0.23 + cross * v * length.min() * 0.22
        yield _table(site, f"Amenity_{code}_Table{i}", owner, at, axis)


def apply(code: str, site, plants, rows: list[dict]):
    added, shapes = [], {}
    if code == "JC":
        _fence(site, rows).emit(added, shapes)
    elif code in ("JQ", "JR"):
        for table in _tables(code, site):
            table.emit(added, shapes)
    return added, shapes, set()
