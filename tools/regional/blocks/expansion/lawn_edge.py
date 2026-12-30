"""Soften selected preview lawns and the two station lots on their existing grade."""

from functools import cache

from . import public
from .plants import kit, low, np, sh

# BK–BM retain sod over obsolete hardscape on the original ground pages.
# Keep its close-up grain on the small GZ and HB residential lawns too.
LAWNS = frozenset(
    "BI HS HT HU HV IL IR IV IZ JA JD JE JF JH JI JJ JQ JR JS".split()
)
STATION = {"BL", "BM"}
PRIVET = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Privet"


@cache
def _pages():
    return kit.load(public.ROLL / "R4a/ground/textures.json")


@cache
def _ground():
    """R4a appearance only. The underlying placement and clearance masks stand."""
    info = _pages()
    finish = np.load(public.ROLL / "R4a/ground/finish.npy", mmap_mode="r")
    left, bottom, right, top = info["world"]
    if info["pitch"] != 1 or finish.shape != (top - bottom, right - left):
        raise ValueError("Recheck the regional ground grid")
    # The page palette is sRGB. M7 takes linear RGB in UV1 and UV2.
    rgb = np.asarray(info["palette"]) / 255
    return finish, [left, bottom], ((rgb + 0.055) / 1.055) ** 2.4


def _substrate(xy):
    """Interpolate between metre-cell centers to approximate the ground page."""
    finish, origin, palette = _ground()
    points = xy - origin - 0.5
    base = np.floor(points).astype(int)
    if np.any(base < 0) or np.any(base + 1 >= finish.shape[::-1]):
        raise ValueError("Lawn outside the regional ground grid")
    x, y = base.T
    dx, dy = (points - base).T
    return sum(
        (wx * wy)[:, None] * palette[finish[y + j, x + i]]
        for i, wx in enumerate((1 - dx, dx))
        for j, wy in enumerate((1 - dy, dy))
    )


def _grass_page(patch):
    """Use world-aligned grain only where the whole patch is already grass."""
    info = _pages()
    finish, origin, _ = _ground()
    left, bottom, right, top = patch.bounds
    # M_GroundPage samples up to mip 3. Keep its full filter footprint on
    # one page, including on the shared borders of adjacent terrain tiles.
    for name, (x0, y0, x1, y1) in info["bounds"].items():
        if x0 + 8 <= left and bottom >= y0 + 8 and right <= x1 - 8 and top <= y1 - 8:
            break
    else:
        return None
    x = np.arange(np.floor(left), np.ceil(right), dtype=int)
    y = np.arange(np.floor(bottom), np.ceil(top), dtype=int)
    sh.prepare(patch)
    j, i = np.where(sh.contains_xy(patch, x[None, :] + 0.5, y[:, None] + 0.5))
    cells = finish[y[j] - origin[1], x[i] - origin[0]]
    grass = [info["classes"].index(k) for k in ("turf", "rough")]
    if cells.size and np.isin(cells, grass).all():
        return "/Game/RegionalGround/MI_Ground_" + name
    return None


def _textured(code, plants, row, faces):
    """Change finishes at a connected lawn boundary, never a terrain diagonal."""
    # The two park clearings each run from the shelter to the surrounding
    # grove. Privet shares the Sod grain and normal maps with a darker tint.
    if code in {"JQ", "JR"}:
        return dict.fromkeys(range(len(faces)), PRIVET)
    if code not in {"HS", "HU", "HV", "JA", "JD"}:
        return {}
    name = row["id"].removeprefix("Plant_")
    lawn = next(area for key, area, *_ in plants.lawns() if key == name)
    if code == "HS":
        # Pick the university commons containing the quad. The other two
        # commons, including the school track and infield, retain their fades.
        commons = map(sh.Polygon, plants.group.data["commons"])
        campus = next(p for p in commons if sh.contains_xy(p, -1294, 456))
    local = np.asarray([p for p, _, _ in faces])[:, :, :2].mean(axis=1)
    centers = (local + row["xyz_cm"][:2]) / [100, -100]
    result = {}
    for patch in sh.get_parts(lawn):
        # Buckner's lawn continues around the pool. Neither that lawn nor
        # the campus and Greenbrier plots are entirely grass on the old page.
        textured = (
            (code == "HS" and campus.contains(patch.representative_point()))
            or (code == "HU" and sh.contains_xy(patch, -1851, -25))
            or (code == "JD" and sh.contains_xy(patch, -2340, -508))
        )
        if not textured and code != "JA" and patch.area < 300:
            continue
        world = sh.transform(patch, lambda xy: xy @ public.GRID)
        material = PRIVET if textured else _grass_page(world)
        # Even the narrow Gilmore verges can meet existing R4a grass. Where
        # the old page crosses paving or woods, keep grain on the mown side.
        if code == "JA" and not material:
            material = PRIVET
        if material:
            inside = sh.contains_xy(world, *centers.T)
            result.update(dict.fromkeys(np.flatnonzero(inside), material))
    return result


def _turf(site, group, row, faces):
    local = np.asarray([p for p, _, _ in faces])[:, :, :2]
    xy = (local.reshape(-1, 2) + row["xyz_cm"][:2]) / [100, -100]
    x, y = xy.T
    # Mown grass between the existing regional turf and rough grass tones.
    # Use world metres so every shared corner gets the same gentle variation.
    shade = 1 + 0.064 * np.sin(x * 0.42 + y * 0.17) + 0.048 * np.cos(y * 0.61 - x * 0.28)
    grass = shade[:, None] * [0.112, 0.165, 0.066]
    # Only feather the artificial limits of a clearing.
    # A walk, building cut or planting island still needs a distinct margin.
    if group.data.get("managed") or group.data.get("garden_depth"):
        edge = group.clearing.boundary
    elif rail := site.DATA.get("rail_clearance"):
        # Same exclusion used by street_group.green().
        edge = sh.LineString(rail).buffer(7.12).boundary
    else:
        return grass.reshape(-1, 3, 3)
    points = sh.points(xy @ site.GRID.T)
    tree = sh.STRtree(sh.get_parts(edge))
    pairs, distance = tree.query_nearest(
        points, max_distance=4, all_matches=False, return_distance=True
    )
    indices = pairs[0]
    if len(indices):
        fade = (1 - distance[:, None] / 4) ** 2
        grass[indices] += fade * (_substrate(xy[indices]) - grass[indices])
    return grass.reshape(-1, 3, 3)


def apply(code: str, site, plants, rows: list[dict], shapes: dict) -> None:
    """Replace material slots by copy. Do not edit cached surface or planting data."""
    if code not in LAWNS and code not in STATION:
        return
    for index, row in enumerate(rows):
        path = row["mesh"]
        textured = {}
        if code in LAWNS and row["id"] == f"Plant_{code}Green":
            material = kit.SOD
            faces = shapes[path][material]
            textured = _textured(code, plants, row, faces)
            if len(textured) == len(faces):
                colors = [None] * len(faces)
                if code == "JA":
                    note = " Regional grass where continuous, darker turf elsewhere on Gilmore."
                else:
                    note = " Estimated darker textured grass around the shelter."
            else:
                colors = _turf(site, plants.group, row, faces).tolist()
                note = " Estimated muted lawn tones, following R4a at open edges."
                if textured:
                    note += " Textured grass on selected connected lawn areas."
        elif code in STATION and row["id"] == f"YD_{code}_Lot_Stalls":
            # The transverse stripes project below a pixel in the walking views.
            # Lower contrast while retaining the full 14 mm drape and stall plan.
            material = public.kit.STRIPE
            faces = shapes[path][material]
            colors = [[(0.35, 0.35, 0.31)] * 3] * len(faces)
            note = " Faded off-white parking paint estimated for the station preview."
        else:
            continue
        # MI_3L_Sod and MI_3M_Stripe use fixed tints, ignoring transfer RGB.
        slots = shapes[path].copy()
        del slots[material]
        groups = {}
        for i, (face, color) in enumerate(zip(faces, colors, strict=True)):
            if i in textured:
                groups.setdefault(textured[i], []).append(face)
            else:
                groups.setdefault(low.PALETTE, []).append((face[0], face[1], color))
        for finish, selected in groups.items():
            slots[finish] = slots.get(finish, []) + selected
        shapes[path] = slots
        rows[index] = dict(row, evidence=row["evidence"] + note)
