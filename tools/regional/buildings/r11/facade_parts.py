"""Adapt already screened R11 drafts. All dimensions are estimates in metres.

Only recut a street wall carrying existing openings. Fit the complete stock
returns and recheck the assembled proposal before replacing any draft.
"""

import math
from itertools import pairwise

from experiment import grade, sh, shape
from fit import transform, wall_uv
from inspect_fit import inspect_fit

# isort: split
# fit locates the shared D kit.
from finishes import TILE

# Clear opening sizes from the D and R9 parts, excluding trim.
SIZE = {"fitted_door": (1, 2.2), "r9_sash": (1.12, 1.65), "r9_display": (2.4, 2.18)}


def _at(wall, x, y=0, z=0):
    return transform((x, y, z), wall["loc"], wall["yaw"])


def _local(wall, p):
    delta = [b - a for a, b in zip(wall["loc"], p["loc"])]
    return transform(delta, (0, 0, 0), -wall["yaw"])


def _strip(wall, l, r, a, b):
    return sh.Polygon([_at(wall, x, y)[:2] for x, y in ((l, a), (r, a), (r, b), (l, b))])


def _clearance(plan, rows, neighbors):
    """Include full post capitals and keep the inherited suppressed edges."""
    ring = plan["footprint"]
    blocked = [
        sh.LineString([ring[i], ring[(i + 1) % len(ring)]]) for i in plan.get("suppress", [])
    ]
    bases, obstacles = [], [neighbors]
    for p in rows:
        if "/base/" in p["id"]:
            w, d, _ = p["scale"]
            bases.append(_strip(p, 0, w, 0, d))
        if p["mesh"] == "r9_post":
            obstacles.append(_strip(p, -0.12, 0.12, -0.12, 0.12))
    body = sh.union_all(bases).buffer(0.0001)
    obstacles.append(body)

    def clear(wall, l, r):
        reach = _strip(wall, l, r, -3, -0.001)
        band = _strip(wall, l, r, -0.15, 0.15)
        return (
            body.covers(_strip(wall, l, r, 0.001, 0.24))
            and all(reach.disjoint(part) for part in obstacles)
            and all(band.disjoint(edge) for edge in blocked)
        )

    return clear


def _paint(p, finish):
    if p["mesh"] not in ("wall_unit", "gable"):
        return p
    uv = wall_uv(p["loc"], p["yaw"], p["scale"], TILE[finish])
    return dict(p, overrides={"cream": "d_" + finish}, wall_uv=uv)


def _panels(root, wall, openings, height):
    """Cut disjoint strips between the actual jambs, sill and head of each insert."""
    marks = {0, height}
    holes = []
    length = wall["scale"][0]
    for p in openings:
        u, _, z = _local(wall, p)
        w, h = SIZE[p["mesh"]]
        half, top = w * p["scale"][0] / 2, z + h * p["scale"][2]
        if not (0.15 < u - half < u + half < length - 0.15 and 0 < z < top < height):
            raise ValueError("opening outside wall")
        holes.append((u - half, u + half, z, top))
        marks.update((z, top))
    for i, (a, b) in enumerate(pairwise(sorted(marks))):
        cursor = 0
        cuts = sorted((l, r) for l, r, z, top in holes if z <= a and b <= top)
        for j, (l, r) in enumerate(cuts + [(length, length)]):
            if l - cursor < 0.15:
                raise ValueError("narrow pier")
            yield dict(
                wall,
                id=f"{root}/panel/{i}/{j}",
                loc=_at(wall, cursor, 0, a),
                scale=[l - cursor, 1, b - a],
            )
            cursor = r


def _group(root, wall, openings, choice, entry, clear):
    count = choice["group"]
    levels = choice.get("group_levels") or list(range(entry["levels"]))
    if count not in (2, 3) or not set(levels) <= set(range(entry["levels"])):
        raise ValueError("unsupported group")
    # Leave 22 cm between adjacent openings, enough for both projecting sills.
    width = 0.83 if count == 3 else 0.94
    pitch = width + 0.22
    half = (count - 1) * pitch / 2 + width / 2 + 0.10
    middle = wall["scale"][0] / 2
    for step in sorted(range(-9, 10), key=abs):
        center = middle + step * 0.05
        if abs(center - middle) + half < middle - 0.15 and clear(
            wall, center - half, center + half
        ):
            break
    else:
        raise ValueError("no clear group")
    new = list(openings)
    for level in levels:
        old = [p for p in openings if p["id"].endswith(f"_l{level}")]
        if not old or any(p["mesh"] != "r9_sash" for p in old):
            raise ValueError("missing sash level")
        new = [p for p in new if p not in old]
        _, _, z = _local(wall, old[0])
        for j in range(count):
            u = center + (j - (count - 1) / 2) * pitch
            new.append(
                dict(
                    old[0],
                    id=f"{root}/opening/group{j}_l{level}",
                    loc=_at(wall, u, 0, z),
                    scale=[width / 1.12, 1, old[0]["scale"][2]],
                )
            )
    return new, levels


def _display(wall, openings, clear):
    new = []
    for p in openings:
        if p["mesh"] != "r9_sash" or not p["id"].endswith("_l0"):
            new.append(p)
            continue
        x, _, z = _local(wall, p)
        w = min(2.25, 2 * min(x, wall["scale"][0] - x) - 0.56)
        if w < 1.60 or not clear(wall, x - w / 2 - 0.10, x + w / 2 + 0.10):
            raise ValueError("no clear display")
        # Keep the existing head datum and lower the sill for the display light.
        height = 1.65 * p["scale"][2] + 0.24
        new.append(
            dict(
                p,
                mesh="r9_display",
                loc=_at(wall, x, 0, z - 0.24),
                scale=[w / 2.4, 1, height / 2.18],
            )
        )
    return new


def _proposal(record, entry, rows, choice, info):
    kind = choice["type"]
    (door,) = [p for p in rows if p["mesh"] == "fitted_door"]
    clear = _clearance(record["plan"], rows, shape(record["neighbors"]))
    by_id = {p["id"]: p for p in rows}
    upper = []
    for wall in rows:
        # The first strip is uninterrupted below the lowest opening.
        if not wall["id"].endswith("/panel/0/0") or wall["yaw"] != door["yaw"]:
            continue
        if abs(_local(door, wall)[1]) > 2.0:
            continue
        root = wall["id"].split("/panel/")[0]
        inserts = [p for p in rows if p["id"].startswith(root + "/opening/")]
        if not inserts:
            continue
        if any(
            p["id"].endswith("_l0") and p["loc"][2] >= entry["deck"] + entry["storey"]
            for p in inserts
        ):
            raise ValueError("ground bay omitted for grade")
        panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
        height = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
        if kind == "house":
            if door in inserts or not any(
                p["mesh"] == "gable"
                and p["yaw"] == wall["yaw"]
                and math.dist(p["loc"][:2], wall["loc"][:2]) < 0.01
                and abs(p["scale"][0] - wall["scale"][0]) < 0.01
                for p in rows
            ):
                continue
            if info["group"]:
                raise ValueError("ambiguous projecting gables")
            changed, levels = _group(root, wall, inserts, choice, entry, clear)
            info.update(group=choice["group"], group_levels=levels, group_wall=root)
        else:
            key = root + "/cornice"
            if key in by_id:
                by_id[key] = dict(
                    by_id[key],
                    mesh="r9_cornice",
                    loc=_at(wall, 0, 0, height - 0.288),
                    scale=[wall["scale"][0] / 3, 1, 1],
                )
                info["cornices"] += 1
            if kind == "row":
                continue
            changed = _display(wall, inserts, clear)
            if choice.get("upper_count") == 2 and entry["levels"] == 2:
                # Keep the two flanking windows only when the center bay
                # actually sits over the entrance. Validate the pair below.
                changed = [
                    p
                    for p in changed
                    if not (
                        p["id"].endswith("_l1") and math.dist(p["loc"][:2], door["loc"][:2]) < 0.01
                    )
                ]
                upper.extend(_local(door, p)[0] for p in changed if p["id"].endswith("_l1"))
            if changed == inserts:
                continue
            info["displays"] += sum(p["mesh"] == "r9_display" for p in changed)
        for p in panels + inserts:
            del by_id[p["id"]]
        for p in [*changed, *_panels(root, wall, changed, height)]:
            by_id[p["id"]] = p
    if kind == "house" and not info["group"]:
        raise ValueError("no eligible front gable")
    if kind == "shop" and not info["displays"]:
        raise ValueError("no existing front window")
    if kind == "shop" and choice.get("upper_count") is not None:
        if choice["upper_count"] != 2 or len(upper) != 2 or not min(upper) < 0 < max(upper):
            raise ValueError("no flanking upper pair")
        info["upper_count"] = 2
    return list(by_id.values())


def adapt(record, result, rows, choice):
    """Return a draft and audit data. Holds and rejected geometry retain the input."""
    baseline = {
        "group": None,
        "group_levels": [],
        "group_wall": None,
        "displays": 0,
        "cornices": 0,
        "upper_count": None,
    }
    if result["issues"] or not rows:
        return rows, dict(
            **baseline, fallback=["held input"], checks=result.get("checks"), finish=None
        )
    entry = result["entry"]
    finish = choice.get("finish") or entry["finish"]
    if finish not in TILE or choice["type"] not in ("house", "row", "shop", "unknown"):
        raise ValueError("unsupported facade choice")
    info = dict(baseline, fallback=[], finish=finish, checks=result["checks"])
    proposal = rows
    if choice["type"] in ("row", "shop") or (choice["type"] == "house" and choice.get("group")):
        try:
            proposal = _proposal(record, entry, rows, choice, info)
            checks = inspect_fit(proposal, shape(record["neighbors"]), grade)
            flags = checks["issues"] + sorted(
                set(checks["warnings"]) - set(result["checks"]["warnings"])
            )
            if flags:
                raise ValueError(", ".join(flags))
            info["checks"] = checks
        except ValueError as exc:
            proposal = rows
            info.update(baseline, fallback=[str(exc)])
    if proposal is rows and finish == entry["finish"]:
        return rows, info
    return [_paint(p, finish) for p in proposal], info
