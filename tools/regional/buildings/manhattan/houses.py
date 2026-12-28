"""Street-side residential assemblies for screened R11 estimates, in metres.

The caller identifies houses. This module never selects addresses, moves
entrances, omits neighbors, changes storey count or overrides a failed fit.
Supply only supported cues. Empty cues permit a low stoop hood and eave
trim inferred from the existing geometry, never a new porch or paint.
"""

import math
import sys
from copy import deepcopy
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r11"))
import experiment as exp

# isort: split
# experiment locates the pinned R9 dependencies.
from facade_parts import TILE, _at, _clearance, _local, _paint, _panels, adapt
from inspect_fit import axes, inspect_fit, intersects, stock
from inventory import require
from porch_retry import check_approach
from shape_dormer import add_dormer
from shape_porch import add_porch
from split_study import Draft

sh = exp.sh


def _detail(anchor, key, mesh, loc, scale, paint=None):
    return {
        "site": anchor["site"],
        "id": anchor["site"] + "/house/" + key,
        "mesh": mesh,
        "loc": _at(anchor, *loc),
        "scale": list(scale),
        "yaw": anchor["yaw"],
        "overrides": paint or {},
        "solid": False,
    }


def _front(rows):
    (door,) = (p for p in rows if p["mesh"] == "fitted_door")
    root = door["id"].split("/opening/")[0]
    wall = next(p for p in rows if p["id"] == root + "/panel/0/0")
    return root, wall, door


def _bounds(anchor, row):
    verts = stock()[row["mesh"]] * row["scale"] @ axes(row) + row["loc"]
    local = (verts - anchor["loc"]) @ axes(anchor).T
    return local.min((0, 1)), local.max((0, 1))


def _clear_detail(piece, rows):
    """Triangle test in the detail's frame, including projecting trim and sills."""
    frame = axes(piece).T
    shape = stock()[piece["mesh"]] * piece["scale"]
    for p in rows:
        if p["mesh"] == "wall_unit":
            continue
        lo, hi = _bounds(piece, p)
        if not intersects(shape, lo - 0.003, hi + 0.003).any():
            continue
        # A sloped roof can share an envelope with a bracket without touching it.
        other = (stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"] - piece["loc"]) @ frame
        if intersects(other, shape.min((0, 1)) - 0.003, shape.max((0, 1)) + 0.003).any():
            return False
    return True


def _rhythm(record, rows, count=None, pair_side=None):
    """Divide the clear spans *around* the fitted entrance. Never slide the stoop."""
    root, wall, door = _front(rows)
    panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
    old = [p for p in rows if p["id"].startswith(root + "/opening/")]
    clear = _clearance(record["plan"], rows, exp.shape(record["neighbors"]))
    width, u = wall["scale"][0], _local(wall, door)[0]
    if pair_side:
        require(pair_side in ("left", "right"), "unknown side of group")
        side = -1 if pair_side == "left" else 1
        choices = [
            p
            for p in old
            if p["mesh"] == "r9_sash"
            and p["id"].endswith("_l1")
            and side * _local(door, p)[0] > 0.1
        ]
        require(choices, "no upper sash on requested side")
        target = max(choices, key=lambda p: abs(_local(door, p)[0]))
        x, _, z = _local(wall, target)
        require(clear(wall, x - 1.15, x + 1.15), "paired sash clearance")
        new = [p for p in old if p != target]
        for j, offset in enumerate((-0.58, 0.58)):
            new.append(
                dict(
                    target,
                    id=f"{root}/opening/pair{j}_l1",
                    loc=_at(wall, x + offset, 0, z),
                    scale=[0.94 / 1.12, 1, target["scale"][2]],
                )
            )
    else:
        require(type(count) is int and 2 <= count <= 8, "unsupported number of bays")
        if sum(p["id"].endswith("_l0") for p in old) == count:
            return rows
        # End margins take half a bay. Minimize the difference in pitch either
        # side of the real door, allowing an end entrance on a narrow frontage.
        options = []
        for left in range(count):
            right = count - 1 - left
            a, b = u / (left + 0.5), (width - u) / (right + 0.5)
            if 1.75 <= min(a, b) and max(a, b) <= 4.8:
                options.append((abs(a - b), left, right, a, b))
        require(options, "bay pitch incompatible with door")
        _, left, right, a, b = min(options)
        centers = [u + i * (a if i < 0 else b) for i in range(-left, right + 1)]
        new = [door]
        templates = {p["id"].rsplit("_l", 1)[-1]: p for p in old if p["mesh"] == "r9_sash"}
        require("0" in templates, "missing ground sash datum")
        for level, template in templates.items():
            z = _local(wall, template)[2]
            for j, x in enumerate(centers):
                if j == left and level == "0":
                    continue
                require(clear(wall, x - 0.68, x + 0.68), "new bay faces an obstacle")
                new.append(
                    dict(template, id=f"{root}/opening/bay{j}_l{level}", loc=_at(wall, x, 0, z))
                )
    height = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
    finish = wall["overrides"]["cream"].removeprefix("d_")
    cut = [_paint(p, finish) for p in _panels(root, wall, new, height)]
    return [p for p in rows if p not in old + panels] + new + cut


def _hood(result, rows):
    """Fit the stock bracket feet around the casing and the crest below the sill."""
    _, wall, door = _front(rows)
    u = _local(wall, door)[0]
    require(min(u, wall["scale"][0] - u) >= 1.15, "hood wider than door bay")
    entry = result["entry"]
    x, y = entry["door_u"], entry["door_y"]
    body = sh.Polygon(entry.get("enclosed_outline", result["mass"]["outline"]))
    require(body.disjoint(sh.box(x - 1.08, y - 1.03, x + 1.08, y - 0.001)), "hood meets wing")
    for scale in (1.0, 0.85, 0.7):
        hood = _detail(door, "hood", "r9_hood", (0, 0, 2.40), (1, scale, scale))
        # The empty space between brackets is intentional. Test their actual
        # triangles against the full casing, not the bounding box of the hood.
        if _clear_detail(hood, rows):
            return rows + [hood]
    raise ValueError("hood conflicts with existing trim or roof")


def _porch(record, result, rows, span):
    require(span in (None, "full", "partial"), "wrap needs independent return geometry")
    plan = record["plan"]
    require((plan.get("access") or {}).get("mode") == "road", "unconfirmed street approach")
    cue = {"porch": True, "flexible_posts": True}
    if span == "partial":
        _, wall, door = _front(rows)
        u = result["entry"]["door_u"]
        start = u - _local(wall, door)[0]
        left, right = start + 0.12, start + wall["scale"][0] - 0.12
        require(right - left >= 4.2, "no room for a distinct partial porch")
        length = min(4.2, max(2.9, (right - left) * 0.48))
        x = min(max(left, u - length / 2), right - length)
        cue.update(silhouette=[x, x + length], porch_depth=1.45)
    new, entry, info = add_porch(record, result, rows, cue)
    require(info["status"] == "added", info.get("reason", info["status"]))
    check_approach(Draft(record, result["mass"], entry, new, result["checks"]))
    return new, entry


def _shutters(rows):
    """Size each complete pair to the available pier, including other pairs."""
    root, wall, _ = _front(rows)
    sashes = [p for p in rows if p["id"].startswith(root + "/opening/") and p["mesh"] == "r9_sash"]
    added = []
    for i, sash in enumerate(sashes):
        x = _local(wall, sash)[0]
        half = 0.66 * sash["scale"][0] + 0.025
        space = min(x, wall["scale"][0] - x) - half - 0.11
        for other in sashes:
            dx, _, dz = _local(sash, other)
            if other != sash and abs(dz) < 1.7:
                space = min(space, (abs(dx) - half - 0.66 * other["scale"][0] - 0.06) / 2)
        width = min(0.41, space)
        if width < 0.28:
            continue
        pair = [
            _detail(
                sash,
                f"shutters/{i}/{side}",
                "r9_shutter",
                (offset, 0, 0),
                (width / 0.39, 1, sash["scale"][2]),
            )
            for side, offset in enumerate((-half - width, half))
        ]
        if all(_clear_detail(p, rows + added) for p in pair):
            added.extend(pair)
    require(added, "no room for paired shutters")
    return rows + added


def _porch_trim(rows, entry, piers, railing):
    """Keep a clear stair bay. Stop rail caps below the lowest projected sill."""
    root, _, door = _front(rows)
    posts = sorted((_local(door, p) for p in rows if p["mesh"] == "r9_post"), key=lambda pt: pt[0])
    require(posts and entry.get("porch"), "missing porch posts")
    front = entry["landing_y"] - entry["door_y"]
    half = entry.get("stair_width", 1.1) / 2
    run = [(x, y, z) for x, y, z in posts if abs(y - front) < 0.25]
    require(len(run) >= 2, "no front post run")
    added = []
    if piers:
        for i, (x, y, z) in enumerate(run):
            radius = min(0.17, y - front - 0.005, abs(x) - half - 0.015)
            require(radius >= 0.125, "pier exceeds deck or stair margin")
            for key, r, offset, height, paint in (
                ("base", radius - 0.012, 0, 0.51, {"trim": "stone"}),
                ("cap", radius, 0.51, 0.065, {}),
            ):
                added.append(
                    _detail(
                        door,
                        f"pier/{i}/{key}",
                        "molding",
                        (x - r, y - r, z + offset),
                        (2 * r, 2 * r, height),
                        paint,
                    )
                )
    if railing:
        limits = [
            _bounds(door, p)
            for p in rows
            if p["id"].startswith(root + "/opening/") and p["mesh"] == "r9_sash"
        ]
        for i, ((a, y, z), (b, _, _)) in enumerate(pairwise(run)):
            if a < half and b > -half:
                continue
            top = min([0.90] + [lo[2] - z - 0.025 for lo, hi in limits if lo[0] < b and hi[0] > a])
            require(top > 0.55 and not (piers and top < 0.68), "low sill over porch rail")
            for name, height in (("upper", top - 0.065), ("lower", 0.09)):
                added.append(
                    _detail(
                        door,
                        f"rail/{i}/{name}",
                        "molding",
                        (a, y - 0.042, z + height),
                        (b - a, 0.084, 0.065),
                    )
                )
            count = math.ceil((b - a) / 0.19)
            for j in range(1, count):
                x = a + (b - a) * j / count
                added.append(
                    _detail(
                        door,
                        f"rail/{i}/{j}",
                        "molding",
                        (x - 0.022, y - 0.022, z + 0.155),
                        (0.044, 0.044, top - 0.22),
                    )
                )
    require(added, "no clear side of stair")
    return rows + added


def _skirt(rows, entry):
    """Dress the actual front and returns. Exclude shared edges and the full stair."""
    _, _, door = _front(rows)
    bases = []
    for p in rows:
        if "/base/" in p["id"] or "/porch/deck/" in p["id"] or p["id"].endswith("/landing"):
            lo, hi = _bounds(door, p)
            bases.append(sh.box(*lo[:2], *hi[:2]))
    # Offset the union once. Offsetting each edge separately leaves open
    # corners and reveals the old base at every turn.
    shell = sh.orient_polygons(
        sh.union_all(bases, grid_size=0.001).buffer(0.012, join_style="mitre")
    )
    require(shell.geom_type == "Polygon", "disjoint base")
    half = entry.get("stair_width", 1.1) / 2
    front = entry["landing_y"] - entry["door_y"]
    steps = sh.box(-half - 0.005, front - 0.04, half + 0.005, front + 0.04)
    bottom = entry["footing"] - entry["threshold"]
    height = entry["deck"] - entry["footing"] - 0.09
    require(height > 0.09, "shallow base")
    added = []
    for a, b in pairwise(shell.exterior.coords):
        # Continue the veneer round just the visible porch return, stopping
        # where it joins a side wall. No rear finish is inferred.
        if b[0] < a[0] or min(a[1], b[1]) > 0.015:
            continue
        if max(a[1], b[1]) > 0.001 and (min(a[1], b[1]) >= -0.001 or not entry.get("porch_return")):
            continue
        for edge in sh.get_parts(sh.LineString([a, b]).difference(steps)):
            if edge.length < 0.04:
                continue
            (x, y), (u, v) = edge.coords
            dx, dy = (u - x) / edge.length, (v - y) / edge.length
            anchor = _detail(
                door, f"base/{len(added)}", "wall_unit", (x, y, bottom), (edge.length, 1, height)
            )
            anchor["yaw"] = (door["yaw"] + math.degrees(math.atan2(dy, dx))) % 360
            added.append(_paint(anchor, "brick"))
            added.append(
                _detail(
                    anchor,
                    f"band/{len(added)}",
                    "molding",
                    (0, -0.008, height),
                    (edge.length, 0.022, 0.087),
                    {"trim": "stone"},
                )
            )
    require(added, "no exposed street base")
    return rows + added


def _eave(rows, ornamental):
    """Reuse the boxed eave as a cadence of short bays, never stretch one frieze."""
    root, wall, _ = _front(rows)
    old = next((p for p in rows if p["id"] == root + "/cornice"), None)
    require(old and old["mesh"] == "molding", "no clear eave")
    width = wall["scale"][0]
    require(width >= 3, "narrow eave")
    top = _local(wall, old)[2] + old["scale"][2]
    openings = [p for p in rows if p["id"].startswith(root + "/opening/")]
    free = min(top - _bounds(wall, p)[1][2] for p in openings)
    require(free > 0.22, "eave crowded by heads")
    # A hood may clear the door and still run into the dentils. Shorten its
    # depth and rise together before sizing a frieze above the actual crest.
    covers = [p for p in rows if p["mesh"] in {"r9_hood", "r9_porch_roof"}]
    for cover in covers:
        gap = top - _bounds(wall, cover)[1][2]
        if gap < 0.20 and cover["mesh"] == "r9_hood":
            sx, sy, sz = cover["scale"]
            small = dict(cover, scale=[sx, sy * 0.80, sz * 0.80])
            require(
                _clear_detail(small, [p for p in rows if p not in (cover, old)]),
                "short hood conflicts with casing",
            )
            gap = top - _bounds(wall, small)[1][2]
            rows = [small if p == cover else p for p in rows]
        free = min(free, gap)
    require(free >= 0.20, "cover leaves no room for fascia")
    if ornamental:
        depth = min(0.288, free - 0.02)
        n = max(1, round(width / 3))
        run = width / n
        sections = [
            _detail(
                wall,
                f"frieze/{i}",
                "r9_cornice",
                (i * run, 0, top - depth),
                (run / 3, 1, depth / 0.288),
                {"stone": "trim"},
            )
            for i in range(n)
        ]
        return [p for p in rows if p != old] + sections
    # A simple stepped fascia below a low eave or the foot of a gable.
    return rows + [
        _detail(wall, "fascia", "molding", (0, -0.138, top - 0.092), (width, 0.084, 0.07)),
        _detail(wall, "bed", "molding", (0, -0.09, top - 0.18), (width, 0.095, 0.04)),
    ]


def _rakes(rows, pediment):
    """Follow the existing slope and overhang, including an off-center wing."""
    _, _, door = _front(rows)
    by_id = {p["id"]: p for p in rows}
    added = []
    for face in rows:
        if face["mesh"] != "gable" or face["yaw"] != door["yaw"] or _local(door, face)[1] > 0.01:
            continue
        root = face["id"].split("/end/")[0]
        if pediment:
            require(pediment in TILE, "unsupported pediment finish")
            by_id[face["id"]] = _paint(face, pediment)
        for i in (0, 1):
            plane = by_id.get(f"{root}/plane/{i}")
            require(plane and plane["mesh"] == "roof_slate", "no matching roof plane")
            if _bounds(face, plane)[0][1] > -0.12:
                continue
            length, run, rise = plane["scale"]
            x = 0.012 if i == 0 else length * 10 - 0.112
            added.append(_detail(plane, f"rake/{len(added)}", "barge", (x, 0, 0), (1, run, rise)))
    require(added or list(by_id.values()) != rows, "no exposed street rake")
    return list(by_id.values()) + added


def _materials(rows, wall, trim):
    require(not wall or wall in TILE and wall != "slate", "unsupported wall finish")
    require(not trim or trim in {"trim", "cream", "stone", "iron"}, "unsupported trim finish")
    new = []
    for p in rows:
        if wall and p["mesh"] in ("wall_unit", "gable"):
            p = _paint(p, wall)
        if (
            trim
            and trim != "trim"
            and "trim" not in p["overrides"]
            and p["mesh"]
            in {
                "molding",
                "r9_sash",
                "fitted_door",
                "r9_hood",
                "r9_post",
                "r9_porch_roof",
                "barge",
                "r9_vent",
                "r9_cornice",
            }
        ):
            p = dict(p, overrides={**p["overrides"], "trim": trim})
        new.append(p)
    return new


def apply(record, result, cues=None):
    """Return independent placement rows and an audit. Failed edits are local."""
    rows = deepcopy(result.get("placements", []))
    notes = {"applied": [], "declined": {}, "inferred": []}
    declined = notes["declined"]
    if result.get("issues") or result.get("stage") == "held" or not rows or not result.get("entry"):
        declined["input"] = "held or missing R11 draft"
        return rows, notes
    if any(p["site"] != record["plan"]["id"] or "/house/" in p["id"] for p in rows):
        declined["input"] = "mixed ownership or already detailed"
        return rows, notes
    cues = cues or {}
    entry = deepcopy(result["entry"])
    checks = result["checks"]
    road = (record["plan"].get("access") or {}).get("mode") == "road"
    _, _, door = _front(rows)

    def try_edit(name, build, inferred=False):
        nonlocal rows, entry, checks
        try:
            proposal = build()
            new, updated = proposal if isinstance(proposal, tuple) else (proposal, entry)
            if new == rows:
                return
            require(
                door in new
                or any(
                    p["mesh"] == "fitted_door"
                    and p["loc"] == door["loc"]
                    and p["yaw"] == door["yaw"]
                    for p in new
                ),
                "door moved",
            )
            report = inspect_fit(new, exp.shape(record["neighbors"]), exp.grade)
            flags = report["issues"] + sorted(set(report["warnings"]) - set(checks["warnings"]))
            require(not flags, ", ".join(flags))
            rows, entry, checks = new, updated, report
            notes["applied"].append(name)
            if inferred:
                notes["inferred"].append(name)
        except ValueError as exc:
            declined[name] = str(exc)

    def group():
        count, side = cues["group"], cues.get("group_side")
        require(type(count) is int and count in (2, 3), "unsupported group size")
        if side:
            require(count == 2, "a side group needs two lights")
            return _rhythm(record, rows, pair_side=side)
        new, info = adapt(record, result, rows, {"type": "house", "group": count})
        require(not info["fallback"], ", ".join(info["fallback"]))
        return new

    def attic():
        new, info = add_dormer(record, dict(result, entry=entry), rows, cues)
        require(info["status"] == "added", info.get("reason", info["status"]))
        return new

    if cues.get("bays") is not None:
        try_edit("bays", lambda: _rhythm(record, rows, cues["bays"]))
    if cues.get("group") is not None:
        try_edit("group", group)
    span = cues.get("span")
    if entry.get("porch"):
        if cues.get("porch") is False or (span == "wrap" and not entry.get("porch_return")):
            declined["porch"] = "retained existing porch geometry"
    elif cues.get("porch") is True and span != "hood":
        try_edit("porch", lambda: _porch(record, dict(result, checks=checks), rows, span))
    elif not any(p["mesh"] == "r9_hood" for p in rows):
        requested = span == "hood" or cues.get("awning") is True
        low = road and entry["levels"] == 2 and entry["storey"] < 3.12
        if requested or (low and not span and cues.get("awning") is not False):
            try_edit("hood", lambda: _hood(result, rows), inferred=not requested)
    if cues.get("piers") or cues.get("railing"):
        try_edit(
            "porch trim", lambda: _porch_trim(rows, entry, cues.get("piers"), cues.get("railing"))
        )
    if cues.get("shutters") is True:
        try_edit("shutters", lambda: _shutters(rows))
    if cues.get("wall"):
        try_edit("finish", lambda: _materials(rows, cues["wall"], None))
        if "finish" not in declined:
            entry["finish"] = cues["wall"]
    if road:
        try_edit("eave", lambda: _eave(rows, cues.get("shutters")), inferred=True)
        if any(
            p["mesh"] == "gable" and p["yaw"] == door["yaw"] and _local(door, p)[1] < 0.01
            for p in rows
        ):
            try_edit("rakes", lambda: _rakes(rows, cues.get("pediment")), inferred=True)
    if cues.get("attic_pair") or cues.get("dormer"):
        try_edit("attic", attic)
    if cues.get("trim"):
        try_edit("trim", lambda: _materials(rows, None, cues["trim"]))
    if cues.get("brick_base") is True:
        try_edit("brick base", lambda: _skirt(rows, entry))
    entry["windows"] = checks["windows"]
    notes.update(checks=deepcopy(checks), entry=entry)
    return rows, notes
