"""Try one lower side or rear addition in the offline R11 kit study."""

from itertools import pairwise

from experiment import np, residuals, sh

# isort: split
# The preceding import locates the project-local R9 dependencies.
import assembly
import massing
from fit import Fit


def _edges(poly):
    return pairwise(sh.orient_polygons(poly).exterior.coords)


def _additions(boxes):
    """Keep only rectangular ends joined to the higher body along one whole side."""
    pieces = [sh.box(*r) for r in boxes]
    for i in range(1, len(pieces)):
        high = sh.union_all(pieces[:i] + pieces[i + 1 :])
        wing = pieces[i].difference(high)
        if wing.is_empty or not wing.equals(wing.envelope):
            continue
        wing = wing.envelope
        l, b, r, t = wing.bounds
        if b <= 0.25 or min(r - l, t - b) < 2 or not isinstance(high, sh.Polygon):
            continue
        seam = wing.intersection(high)
        for a, end in _edges(wing):
            if seam.equals(sh.LineString([a, end])):
                yield i, high, wing, (a, end)


def _build(plan, mass, grade, obstacles, original, info, addition, spec):
    """Keep the base, entry, higher roofs and unaffected walls in place."""
    i, high, wing, (a, b) = addition
    deck = info["deck"]
    height = spec["eave"] - deck
    levels = min(mass["levels"] - 1, max(1, round(height / 3.2)), int(height / 2.55))
    if levels < 1 or height / levels > 4.2:
        raise ValueError("unsupported addition storey height")

    def shell(count, storey):
        sills = [deck + j * storey + 0.69 for j in range(count)]
        size = (1.04, min(1.65, storey - 1.09))
        return Fit(plan, plan["front"], info["finish"], deck, info["footing"], sills, size)

    main = shell(info["levels"], info["storey"])
    low = shell(levels, height / levels)
    body = sh.Polygon(mass["outline"])
    blocked = assembly.frontage(plan)[2]
    replace = [f"{main.site}/roof/{i}/"]
    old_corners = set()
    ring = mass["outline"]
    for j, (start, end) in enumerate(pairwise(ring + ring[:1])):
        side = sh.LineString([start, end])
        lower = side.intersection(wing)
        if not lower.length:
            continue
        # Split any continuous exterior at the change of height. Re-run the
        # full bay and sill tests on each shortened wall, in perimeter order.
        replace.append(f"{main.site}/wall/{j}/")
        for h, part, top, storey in (
            (main, side.difference(wing), mass["eave"], info["storey"]),
            (low, lower, spec["eave"], height / levels),
        ):
            if part.is_empty:
                continue
            if part.geom_type != "LineString" or len(part.coords) != 2:
                raise ValueError("disconnected wall")
            u, v = part.coords
            edge = assembly.Edge(u, v)
            bays = assembly.bays(edge, False, body, obstacles, blocked)
            tag = f"wall/{j}" if h is main else f"wing/wall/{j}"
            assembly.exterior(h, tag, edge, top, bays, None, grade, obstacles, storey)

    # The higher body's complete wall closes the space above the new roof.
    # Reverse the wing's CCW edge so this face looks out toward the addition.
    seam = assembly.Edge(b, a)
    clear = obstacles.disjoint(seam.strip(*seam.span, 0, 0.06))
    main.wall("wing/junction", b, a, mass["eave"], cornice=clear)
    for index, (pt, _) in enumerate(_edges(wing)):
        if list(pt) in ring:
            old_corners.add(f"{main.site}/corner/{ring.index(list(pt))}")
        x, y = pt
        if obstacles.disjoint(sh.box(x - 0.07, y - 0.07, x + 0.07, y + 0.07)):
            main.corner(f"wing/{index}", x, y, mass["eave"] if pt in (a, b) else spec["eave"])

    # Suppress the stock overhang at the abutment. All other roof boxes
    # retain their original extents, including previously joined gables.
    assembly.roof(low, i, wing.bounds, spec, obstacles.union(high), body)
    rows = [
        p for p in original if p["id"] not in old_corners and not p["id"].startswith(tuple(replace))
    ]
    rows.extend(main.items.values())
    rows.extend(low.items.values())
    return rows, levels


def try_wings(plan, xyz, mass, grade, obstacles):
    """Return a supported alternative or None. Leave ordinary holds in force."""
    if mass["levels"] < 2 or len(mass["boxes"]) < 2:
        return None
    try:
        original, info = assembly.assemble(plan, mass, grade, obstacles)
    except ValueError:
        return None
    if info["porch"]:
        return None
    origin, frame, _, source = massing._front_frame(plan)
    points = np.asarray(xyz, dtype=float)
    xy = (points[:, :2] - origin) @ frame
    z = points[:, 2]
    for addition in _additions(info["roof_boxes"]):
        i, _, wing, _ = addition
        core = source.intersection(wing).buffer(-0.35)
        mask = sh.contains_xy(core, *xy.T) & (z > plan["ground"] + 2.2)
        if mask.sum() < 8:
            continue
        try:
            (spec,), _ = massing._roofs([wing.bounds], xy[mask], z[mask], plan["ground"])
            if spec["peak"] > mass["eave"] - 0.25:
                continue
            rows, levels = _build(plan, mass, grade, obstacles, original, info, addition, spec)
        except ValueError:
            continue
        # Require distributed support and a useful gain on common samples
        # under the actual transformed stock meshes, including intersections.
        # These two variants are compared directly, without the fixed flat baseline.
        record = {"plan": dict(plan, model=None), "xyz": points[mask]}
        variants = {"shared": original, "lower": rows}
        errors, total = residuals(record, variants)
        hits = errors["lower"] <= 0.45
        if len(hits) != total or total != mask.sum() or hits.sum() < max(8, total / 3):
            continue
        coverage = sh.MultiPoint(xy[mask][hits]).convex_hull.area / wing.area
        before, after = (float(np.median(errors[k])) for k in ("shared", "lower"))
        if coverage < 0.2 or before - after < 0.45:
            continue
        # The former, larger roof could also have covered some of the main
        # block. Reject gains bought at the expense of the whole building.
        whole, n = residuals(dict(record, xyz=points), variants)
        if len(whole["lower"]) != n or np.median(whole["lower"]) > np.median(whole["shared"]):
            continue
        boxes = info["roof_boxes"].copy()
        boxes[i] = list(wing.bounds)
        specs = mass["roofs"].copy()
        specs[i] = spec
        detail = {
            "index": i,
            "levels": levels,
            "roof": spec,
            "samples": total,
            "hits": int(hits.sum()),
            "support_area_fraction": round(coverage, 3),
            "shared_median_m": round(before, 3),
            "lower_median_m": round(after, 3),
        }
        windows = sum(p["mesh"] == "r9_sash" for p in rows)
        if not windows:
            continue
        return rows, dict(info, wing=detail, roof_specs=specs, roof_boxes=boxes, windows=windows)
    return None
