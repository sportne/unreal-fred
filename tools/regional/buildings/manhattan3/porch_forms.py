"""Evidence-led porch estimates in the existing R11 street frame, in metres.

Keep the Manhattan house details and the screened doorway. Replace only a
generated cover, landing and steps, subject to a complete second inspection.
An existing recess, wrap or canopy in the seed is never reinterpreted.
"""

import json
import math
from copy import deepcopy
from itertools import pairwise
from pathlib import Path

import houses
import narrow

# isort: split
# houses loads the pinned R11 dependencies.
import shape_porch
from assembly import frontage
from batch_fit import DATA_ERRORS
from experiment import np, require, sh
from fit import Fit, transform
from inspect_fit import OPENINGS, axes, inspect_fit, intersects, stock
from porch_retry import check_approach
from split_study import Draft

LIBRARY = json.loads(Path(__file__).with_name("porch_shapes.json").read_bytes())


def _front(rows, entry):
    """Locate the complete casings in the street frame, including D inserts."""
    root, wall, door = houses._front(rows)
    u = entry["door_u"]
    start = u - houses._local(wall, door)[0]
    openings = []
    for p in rows:
        if p["mesh"] in OPENINGS and p["id"].startswith(root + "/opening/"):
            lo, hi = houses._bounds(door, p)
            if lo[2] < 2.5:
                openings.append(
                    (
                        float(lo[0] + u),
                        float(hi[0] + u),
                        float(lo[2] + entry["threshold"]),
                        float(hi[2] + entry["threshold"]),
                    )
                )
    return door, start, start + wall["scale"][0], sorted(openings)


def _span(cues, u, start, end, openings):
    """Use piers between the requested bays. A partial roof ends before the next opening."""
    span = cues.get("span")
    require(span in ("full", "partial", "hood"), "porch extent unresolved")
    a, b = start + 0.10, end - 0.10
    if span == "full":
        require(2.0 <= b - a <= 14, "unsupported full porch width")
        return span, a, b
    if span == "hood":
        half = min(1.04, u - a, b - u)
        require(half >= 0.87, "hood exceeds door bay")
        return span, u - half, u + half
    count = cues.get("porch_bays")
    if count is None:
        count = 2 if (cues.get("posts") or 0) >= 3 else 1
    require(type(count) is int and count in (1, 2), "unsupported partial porch")
    centers = [(x + y) / 2 for x, y, *_ in openings]
    i = min(range(len(centers)), key=lambda j: abs(centers[j] - u))
    j = i
    if count == 2:
        # Use the adjacent light toward the wider side of an offset entrance.
        require(len(centers) > 2, "two bays would cover the entire front")
        require(abs(u - (a + b) / 2) > 0.15, "unknown side of second covered bay")
        j = i + (1 if u < (a + b) / 2 else -1)
        require(0 <= j < len(centers), "no adjacent bay")
    i, j = sorted((i, j))
    left = (centers[i - 1] + centers[i]) / 2 if i else a
    right = (centers[j + 1] + centers[j]) / 2 if j + 1 < len(centers) else b
    left = max(left, centers[i] - 1.38)
    right = min(right, centers[j] + 1.38)
    require(
        1.85 <= right - left <= min(7, (end - start) * 0.85), "no distinct partial span"
    )
    return ("one" if count == 1 else "two"), left, right


def _positions(left, right, spans, radius, count):
    """Find a balanced run using the exact limits of each clear interval.

    Include the larger of capital and pier cap, 10 mm of deck border and
    15 mm of clear daylight to a casing or stair. The width available for an
    end post can be smaller than the old 50 mm sampling interval.
    """
    start, end = left + radius + 0.010, right - radius - 0.010
    limits = [(a - radius - 0.015, b + radius + 0.015) for a, b in spans]
    edges = {start, end, *(x for pair in limits for x in pair)}
    inset = max(0.20, radius + 0.04)
    targets = [
        left + inset + (right - left - 2 * inset) * i / (count - 1)
        for i in range(count)
    ]
    points = sorted(
        x
        for x in edges.union(targets)
        if start <= x <= end and all(x <= a or x >= b for a, b in limits)
    )
    paths = {}
    for index, target in enumerate(targets):
        next_paths = {}
        for x in points:
            if index == 0:
                if x > spans[0][0] or x - left > 0.48:
                    continue
                cost, path = 0, []
            else:
                options = [v for prev, v in paths.items() if 1.42 <= x - prev <= 4.0]
                if not options:
                    continue
                cost, path = min(options)
            next_paths[x] = (cost + (x - target) ** 2, path + [x])
        paths = next_paths
    choices = [v for x, v in paths.items() if x > spans[0][1] and right - x <= 0.48]
    return min(choices)[1] if choices else None


def _landing(record, entry, mass, cues, left, right, openings, kind):
    plan = record["plan"]
    u = entry["door_u"]
    width = right - left
    wanted = cues.get("posts")
    # Prefer a post at each pier between bays, including both sides of a
    # central stair. A nominal 2.46 m pitch alone can leave the door and a
    # nearby window in one long span, with the other window in a short bay.
    bays = sum(a >= left and b <= right for a, b, *_ in openings)
    counts = (
        [wanted]
        if wanted
        else sorted(
            range(2, 9),
            key=lambda n: (n != bays + 1, abs((width - 0.4) / (n - 1) - 2.46)),
        )
    )
    design = LIBRARY["spans"][kind]
    depth = (
        design["narrow_depth"] if kind == "full" and width < 6.7 else design["depth"]
    )
    if cues.get("porch_depth_m") is not None:
        depth = cues["porch_depth_m"]
        require(
            type(depth) in (float, int) and 1.15 <= depth <= 3,
            "unsupported porch depth",
        )
    dest = frontage(plan)[1]
    grade_at, obstacles = shape_porch.local_site(record)
    blocked = sh.Polygon(mass["outline"]).union(obstacles)
    spans = [(a, b) for a, b, *_ in openings]
    # Retain a generous stair where it fits. The narrow section is still
    # larger than the 1 m opening, and the casing is checked independently.
    errors = []
    for half in (0.75, 0.60):
        for radius in (
            (0.175, 0.145, 0.125, 0.105) if cues.get("piers") else (0.119, 0.105, 0.09)
        ):
            for count in counts:
                points = _positions(
                    left, right, [(u - half, u + half), *spans], radius, count
                )
                if not points:
                    continue
                try:
                    landing = shape_porch._steps(
                        entry, left, right, dest, grade_at, blocked, half, depth
                    )
                except ValueError as exc:
                    errors.append(str(exc))
                    break
                landing.update(
                    porch=True,
                    posts=points,
                    porch_basis="observed cover, estimated geometry",
                )
                return landing, radius
            else:
                continue
            break
    raise ValueError(
        errors[0] if errors else "no clear post run around the fitted entrance"
    )


def _cover(h, kind, bounds, beam, rise, bearing, light, overhang):
    """The underside of the timber header is the post datum for every roof."""
    left, front, right, back = bounds
    a, b, f = left - overhang, right + overhang, front - 0.025
    width, depth = b - a, back + 0.01 - f
    height = 0.18
    if kind in ("shed", "flat"):
        scale = rise / 0.30
        # Let the recessed stock fascia sit just above the new beam. The
        # timber extends to the sloping underside at its innermost edge.
        base = max(0.125, 0.21 * scale + 0.012)
        height = base - 0.1 * scale + rise * (bearing + 0.1 - f) / depth
        h.place(
            "porch/roof",
            "r9_porch_roof",
            (a, f, beam + base),
            (width, depth, scale),
            paint={"iron": "cream"} if light else None,
        )
        if kind == "flat":
            h.box(
                "porch/fascia",
                (a + 0.02, f - 0.014, beam + 0.016),
                (width - 0.04, bearing - f + 0.02, base - 0.026),
            )
            h.box(
                "porch/crown",
                (a + 0.008, f - 0.031, beam + base - 0.037),
                (width - 0.016, 0.062, 0.052),
                "stone",
            )
    elif kind == "hip":
        scale = rise / 2.45
        h.place(
            "porch/hip",
            "r9_hip",
            (a, f, beam + height + 0.09 * scale),
            (width / 12, depth / 8, scale),
            paint={"slate": "cream"} if light else None,
        )
    else:
        # Two closed shed ends form a triangular pediment, with a barge on
        # each slope. Keep this small roof independent from main gable cuts.
        mid = (a + b) / 2
        scale = rise / 0.72
        # The kit origin is vertically at the low eave even though its local
        # Y=0 edge is the ridge. Adding the rise twice detaches both slopes.
        eave = beam + height + 0.12 * scale
        for i, (x, y, yaw, rake_y) in enumerate(
            ((a, f, 90, f + 0.065), (b, back + 0.01, -90, f - 0.035))
        ):
            h.place(
                f"porch/slope/{i}",
                "r9_shed",
                (mid, y, eave),
                (depth / 5, width / 8, scale),
                yaw,
                {"stone": "trim"},
            )
            h.place(
                f"porch/rake/{i}",
                "barge",
                (x, rake_y, eave - 0.045),
                (1, width / 10, rise / 2.5),
                -yaw,
                solid=False,
            )
        h.box(
            "porch/ridge",
            (mid - 0.036, f - 0.012, eave + rise - 0.03),
            (0.072, depth + 0.012, 0.047),
            "iron",
        )
        h.box(
            "porch/bed",
            (a + 0.012, f - 0.018, beam + height - 0.055),
            (width - 0.024, bearing - f, 0.075),
        )
    h.box(
        "porch/header",
        (left + 0.025, bearing - 0.1, beam),
        (right - left - 0.05, 0.2, height),
    )
    if kind in ("gable", "hip", "flat"):
        for i, x in enumerate((left + 0.025, right - 0.165)):
            h.box(
                f"porch/return/{i}",
                (x, bearing + 0.1, beam + 0.012),
                (0.14, back - bearing - 0.1, height - 0.012),
            )
    _bearing_check(h.items, h.site, kind)


def _bearing_check(items, site, kind):
    """Test actual canopy triangles. inspect_fit samples only main roof eaves."""

    def touches(part, block):
        roof = items[f"{site}/porch/{part}"]
        box = items[f"{site}/porch/{block}"]
        triangles = stock()[roof["mesh"]] * roof["scale"] @ axes(roof) + roof["loc"]
        local = (triangles - box["loc"]) @ axes(box).T
        require(
            intersects(
                local, np.full(3, -0.002), np.asarray(box["scale"]) + 0.002
            ).any(),
            f"porch {part} detached from {block}",
        )

    if kind == "gable":
        for i in (0, 1):
            touches(f"slope/{i}", "ridge")
            touches(f"slope/{i}", "bed")
        touches("bed", "header")
    else:
        touches("hip" if kind == "hip" else "roof", "header")


def _shaft(h, tag, x, y, beam, radius, style, piers):
    """Keep a continuous solid core. Sleeve it with stock trim where specified."""
    r = radius * (0.76 if piers else 0.8 if style == "turned" else 1)
    scale = (beam - h.deck) / 2.4
    h.place(
        f"porch/post/{tag}", "r9_post", (x, y, h.deck), (r / 0.119, r / 0.119, scale)
    )
    low = h.deck + (0.555 if piers else 0.4 * scale)
    high = beam - 0.15 * scale
    root = f"porch/shaft/{tag}"
    if style in ("turned", "round", "tuscan"):
        # Four inscribed rectangles give one regular octagonal section.
        a = r * (0.91 if style == "tuscan" else 0.86)
        b = a * math.tan(math.pi / 8)
        for yaw in (0, 45, 90, 135):
            pos = transform((-b, -a, 0), (x, y, low), yaw)
            h.box(f"{root}/facet/{yaw}", pos, (2 * b, 2 * a, high - low), yaw=yaw)
        if style in ("turned", "tuscan"):
            for i, z in enumerate((low + 0.07, high - 0.11)):
                h.box(f"{root}/ring/{i}", (x - r, y - r, z), (2 * r, 2 * r, 0.044))
    if style == "tapered":
        # The kit only rotates about Z. Approximate taper with eight small
        # offsets inside the cap, keeping the seam steps below 5 mm.
        step = (high - low) / 8
        for i in range(8):
            side = radius * (0.90 - 0.035 * i)
            h.box(
                f"{root}/lift/{i}",
                (x - side, y - side, low + step * i),
                (2 * side, 2 * side, step),
            )


def _pier(h, tag, x, y, radius, finish):
    r = radius - 0.012
    h.box(f"porch/pier/{tag}", (x - r, y - r, h.deck), (r * 2, r * 2, 0.49), "stone")
    if finish == "brick":
        r += 0.003
        for yaw in (0, 90, 180, 270):
            key = f"porch/brick/{tag}/{yaw}"
            loc = transform((-r, -r, 0), (x, y, h.deck), yaw)
            h.place(key, "wall_unit", loc, (2 * r, 1, 0.49), yaw, solid=False)
            h.items[h.site + "/" + key] = houses._paint(
                h.items[h.site + "/" + key], "brick"
            )
    h.box(
        f"porch/cap/{tag}",
        (x - radius, y - radius, h.deck + 0.49),
        (radius * 2, radius * 2, 0.065),
    )


def _supports(h, entry, cues, beam, bearing, radius, openings):
    """All shafts are solid from deck to beam, including inside the plinth."""
    posts = entry["posts"]
    piers = cues.get("piers")
    style = cues.get("post_style") or "square"
    require(style in LIBRARY["posts"], "unknown post treatment")
    for i, x in enumerate(posts):
        _shaft(h, i, x, bearing, beam, radius, style, piers)
        if piers:
            _pier(h, i, x, bearing, radius, cues.get("pier_finish"))
        if cues.get("brackets"):
            for sign in (-1, 1):
                if 0 <= i + sign < len(posts):
                    h.place(
                        f"porch/bracket/{i}/{sign}",
                        "barge",
                        (x, bearing + sign * 0.035, beam - 0.3),
                        (0.70, 0.32 / 5, 0.30 / 2.5),
                        -90 * sign,
                        solid=False,
                    )
    if cues.get("dentils"):
        # One continuous relief under the fascia, split to preserve tooth size.
        left, right = entry["left"], entry["right"]
        n = max(1, round((right - left) / 2.4))
        run = (right - left) / n
        for j in range(n):
            h.place(
                f"porch/dentils/{j}",
                "r9_cornice",
                (left + run * j, bearing - 0.04, beam + 0.015),
                (run / 3, 0.90, 0.43),
                paint={"stone": "trim"},
                solid=False,
            )
    if not cues.get("railing"):
        return
    # Keep all rails below the projected sills. Leave the entire stair bay
    # open. A one-bay porch can instead have returns beside the stair.
    u = entry["door_u"]
    runs = [(a, b) for a, b in pairwise(posts) if not a < u < b]
    side = not runs
    if side:
        runs = [(x, x) for x in (posts[0], posts[-1])]
    for i, (a, b) in enumerate(runs):
        limit = [lo - h.deck - 0.025 for l, r, lo, _ in openings if a < r and b > l]
        top = min([0.86] + limit)
        require(top >= 0.56, "low sill above rail")
        length = entry["door_y"] - bearing if side else b - a
        yaw = 90 if side else 0

        def rail(key, x, z, width, thick, height, a=a, yaw=yaw, i=i):
            loc = transform((x, -thick / 2, z), (a, bearing, h.deck), yaw)
            h.box(f"porch/rail/{i}/{key}", loc, (width, thick, height), yaw=yaw)

        rail("cap", 0, top - 0.054, length, 0.078, 0.054)
        rail("foot", 0, 0.09, length, 0.056, 0.046)
        n = math.ceil((length - radius * 2) / 0.165)
        for j in range(n):
            x = radius + (length - radius * 2) * (j + 0.5) / n
            rail(j, x - 0.018, 0.136, 0.036, 0.036, top - 0.19)


def _brackets(h, left, right, back, bearing, beam):
    """Wall-supported gabled or shallow hood. Never add a landing here."""
    for i, x in enumerate((left + 0.105, right - 0.105)):
        h.box(
            f"porch/block/{i}",
            (x - 0.062, back - 0.13, beam - 0.51),
            (0.124, 0.14, 0.53),
        )
        h.box(
            f"porch/arm/{i}",
            (x - 0.058, bearing - 0.055, beam - 0.068),
            (0.116, back - bearing + 0.055, 0.068),
        )
        h.place(
            f"porch/brace/{i}",
            "barge",
            (x + 0.044, back - 0.11, beam - 0.45),
            (0.88, (back - bearing - 0.13) / 5, 0.40 / 2.5),
            180,
            solid=False,
        )


def _route(record, entry, grade, near, body, hood):
    """Retain the original R11 plan check and recheck the new stair toe.

    For an unchanged entrance the road can be beyond the terrain block.
    The floor fitting pass requires a full grade trace for a moved door.
    Repeat that stricter test after moving its stair, too.
    """
    if entry.get("entrance") == "side cue, estimated station":
        return narrow._route(record, entry, grade, near, body)
    check_approach(Draft(record, {}, entry, [], {}))
    if hood:
        # No change to the landing, stair or toe. inspect_fit rechecks
        # contact at all three. The apron test below is for relocated toes.
        return {
            "status": "Existing stoop and stair retained. Grade beyond toe unverified."
        }
    u, toe = entry["door_u"], entry["toe_y"]
    half = entry.get("stair_width", 1.1) / 2
    apron = sh.box(u - half, toe - 0.55, u + half, toe)
    require(near.disjoint(apron) and body.disjoint(apron), "obstacle at foot of stairs")
    points = [
        (x, y) for y in np.linspace(toe, toe - 0.55, 4) for x in (u - half, u, u + half)
    ]
    heights = np.asarray(grade(points)).reshape(4, 3)
    slope = abs(np.diff(heights, axis=0)).max() / (0.55 / 3)
    cross = np.ptp(heights, axis=1).max()
    require(slope <= 0.25 and cross <= 0.11, "steep or uneven stair approach")
    return {
        "status": "Inherited approach checked in plan. Grade beyond 0.55 m from toe unverified.",
        "samples": len(points),
        "max_slope": round(float(slope), 4),
        "max_crossfall_m": round(float(cross), 4),
    }


def _fit(record, seed, rows, info, cues):
    plan, mass = record["plan"], seed["mass"]
    old = seed["entry"]
    require(
        not any(old.get(k) for k in ("porch", "porch_return", "canopy")),
        "existing porch retained",
    )
    require(
        (plan.get("access") or {}).get("mode") == "road"
        and frontage(plan)[1]
        and plan["front"] not in plan.get("suppress", []),
        "unconfirmed street approach",
    )
    roof = cues.get("porch_roof") or "shed"
    require(roof in LIBRARY["roofs"], "unknown porch roof")
    count = cues.get("posts")
    require(
        count is None
        or type(count) is int
        and (2 <= count <= 8 or count == 0 and cues.get("span") == "hood"),
        "unsupported post count",
    )
    door, start, end, openings = _front(rows, old)
    u, y, deck = old["door_u"], old["door_y"], old["deck"]
    kind, left, right = _span(cues, u, start, end, openings)
    if kind in ("one", "two") and cues.get("porch_side") in ("left", "right"):
        sign = 1 if cues["porch_side"] == "right" else -1
        require(
            sign * (left + right - start - end) > 0.2, "porch side conflicts with door"
        )
    hood = kind == "hood"
    body = sh.Polygon(mass["outline"])
    grade, near = shape_porch.local_site(record)
    if hood:
        require(
            not (count or cues.get("railing") or cues.get("piers")),
            "a bracketed hood has no posts or rail",
        )
        entry, radius = deepcopy(old), 0
        front = y - LIBRARY["spans"][kind]["depth"]
        require(
            front >= frontage(plan)[1][1] + 2.5
            and body.union(near).disjoint(
                sh.box(left - 0.09, front - 0.06, right + 0.09, y - 0.001)
            ),
            "hood over wing, obstacle or street",
        )
    else:
        entry, radius = _landing(record, old, mass, cues, left, right, openings, kind)
        front = entry["landing_y"]
    entry["finish"] = info["entry"]["finish"]
    route = _route(record, entry, grade, near, body, hood)
    # Drop only the generated entry pieces. Keep every original wall, insert,
    # dormer and piece of main roof trim. Regenerate any base veneer last.
    host = [
        p
        for p in rows
        if p["mesh"] != "r9_hood"
        and (
            hood
            or not (
                p["id"].endswith("/landing")
                or any(
                    tag in p["id"]
                    for tag in (
                        "/steps/",
                        "/porch/",
                        "/house/pier/",
                        "/house/rail/",
                        "/house/base/",
                        "/house/band/",
                    )
                )
            )
        )
    ]
    h = Fit(
        plan,
        plan["front"],
        entry["finish"],
        deck,
        entry.get("porch_footing", entry["footing"]),
        [],
        (),
    )
    require(
        math.dist(door["loc"], transform((u, y, entry["threshold"]), h.origin, h.angle))
        < 0.001
        and abs(math.remainder(door["yaw"] - h.angle, 360)) < 0.001,
        "door off frontage",
    )
    # Retain 40 mm over the tallest complete casing under this cover. The
    # pitch can be reduced, but never lower the beam through a casing.
    heads = [hi for a, b, _, hi in openings if b > left - 0.08 and a < right + 0.08]
    # The optional recessed transom added by narrow.details brings its
    # scaled casing to 2.79 m above deck.
    beam = max(deck + (2.84 if cues.get("transom") else 2.48), max(heads) + 0.04)
    bearing = front + max(0.16, radius + 0.025)
    if hood:
        _brackets(h, left, right, y, bearing, beam)
    else:
        h.base("landing", left, front, right - left, y - front)
        h.stairs(u, front, entry["stair_width"], entry["risers"], entry["rise"])
        _supports(h, entry, cues, beam, bearing, radius, openings)
    obstacles = []
    for p in host:
        if p["mesh"] == "wall_unit":
            continue
        lo, hi = houses._bounds(door, p)
        if (
            hi[2] > 1.65
            and lo[1] < 0.02
            and lo[0] < right - u + 0.1
            and hi[0] > left - u - 0.1
        ):
            obstacles.append(p)
    if hood:
        require(
            all(houses._clear_detail(p, obstacles) for p in h.items.values()),
            "bracket meets casing or trim",
        )
    bare = h.items.copy()
    rise = LIBRARY["roofs"][roof]["rise"]
    if hood:
        rise *= 0.74
    # Finish just inside the 65 mm corner boards on an end bay.
    overhang = min(0.08, left - start - 0.075, end - right - 0.075)
    for factor in (1.0, 0.82, 0.65):
        h.items = bare.copy()
        _cover(
            h,
            roof,
            (left, front, right, y),
            beam,
            rise * factor,
            bearing,
            cues.get("light_porch"),
            overhang,
        )
        if all(
            houses._clear_detail(p, obstacles)
            for key, p in h.items.items()
            if key not in bare
        ):
            break
    else:
        raise ValueError("porch roof meets house trim, opening or main roof")
    if (
        hood
        and roof == "gable"
        and cues.get("porch_roof_inferred") is True
        and any(p["mesh"] == "r9_hood" for p in rows)
    ):
        # Keep a fitted shed hood if the borrowed pediment loses over a
        # fifth of its rise or leaves less than 40 mm below projecting trim.
        ridge = h.items[h.site + "/porch/ridge"]
        sx, sy, sz = ridge["scale"]
        clearance = dict(ridge, scale=(sx, sy, sz + 0.04))
        require(
            factor >= 0.80 and houses._clear_detail(clearance, obstacles),
            "inferred gable crowded by upper trim, retained shed hood",
        )
    added = list(h.items.values())
    if cues.get("trim") in ("cream", "stone", "iron"):
        added = houses._materials(added, None, cues["trim"])
    new = host + added
    if not hood and "brick base" in info["applied"]:
        new = houses._skirt(new, entry)
    checks = inspect_fit(new, houses.exp.shape(record["neighbors"]), houses.exp.grade)
    require(
        not checks["issues"] and not checks["warnings"],
        ", ".join(checks["issues"] + checks["warnings"]),
    )
    entry["windows"] = checks["windows"]
    sources = LIBRARY["spans"][kind]["sources"] + LIBRARY["roofs"][roof]["sources"]
    style = cues.get("post_style")
    if not hood and style:
        sources.extend(LIBRARY["posts"][style]["sources"])
    for name, ids in LIBRARY["details"].items():
        if not hood and cues.get(name):
            sources.extend(ids)
    description = {
        "status": "applied",
        "family": f"{kind} {roof}",
        "sources": list(dict.fromkeys(sources)),
        "span": kind,
        "roof": roof,
        "roof_defaulted": not cues.get("porch_roof"),
        "depth_m": round(y - front, 3),
        "depth_hint_m": cues.get("porch_depth_m"),
        "width_m": round(right - left, 3),
        "beam_m": round(beam - deck, 3),
        "rise_m": round(rise * factor, 3),
        "posts": len(entry["posts"]),
        "post_style": None if hood else style or "square",
        "post_radius_m": radius,
        "route": route,
        "estimate": "Deck, pitch, positions and sections are estimates. Check the approach in scene.",
    }
    return new, entry, checks, description


def apply(record, seed, cues, obs):
    """Return Manhattan house rows and audit. A failed fit retains that entire baseline."""
    cues, obs = dict(cues or {}), obs or {}
    if not (
        obs.get("identified") is True
        and obs.get("confidence") in ("high", "moderate")
        and obs.get("id") == record["plan"]["id"]
        and obs.get("front_type") in ("house", "house or mixed use")
    ):
        return deepcopy(seed["placements"]), {
            "applied": [],
            "declined": {"input": "unconfirmed house"},
            "inferred": [],
        }
    # A negative observation overrides a conflicting positive hint. Never
    # create a porch or inferred hood in that case. Preserve existing solids.
    exposed = obs.get("porch") is False and cues.get("porch") is False
    negative = obs.get("porch") is False or cues.get("porch") is False
    if negative or obs.get("front_visible", "yes") not in ("yes", "partial"):
        cues.update(porch=False, awning=False, span=None, railing=False, piers=False)
    elif obs.get("porch") is True:
        cues["porch"] = True
    rows, info = houses.apply(record, seed, cues)
    if (
        exposed
        and obs.get("front_visible") == "yes"
        and "entry" in info
        and not seed["entry"].get("porch")
    ):
        # Only the R11 non-solid procedural hood is disposable. Keep a
        # surveyed porch, a solid canopy and all steps or rails intact.
        key = record["plan"]["id"] + "/entry/hood"
        bare = [
            p
            for p in rows
            if not (p["id"] == key and p["mesh"] == "r9_hood" and p["solid"] is False)
        ]
        if len(bare) != len(rows):
            check = inspect_fit(
                bare, houses.exp.shape(record["neighbors"]), houses.exp.grade
            )
            if not check["issues"] and not check["warnings"]:
                rows = bare
                info["checks"] = check
                info["applied"].append("exposed stoop")
    # If only the roof is known, retain a full-span estimate already accepted
    # by the previous fitter. A roof shape alone cannot authorize a new deck.
    inferred_span = (
        not cues.get("span")
        and bool(cues.get("porch_roof"))
        and "porch" in info["applied"]
    )
    if inferred_span:
        cues["span"] = "full"
    if (
        "entry" not in info
        or cues.get("porch") is not True
        or not cues.get("span")
        or cues.get("span") == "hood"
        and not cues.get("porch_roof")
    ):
        return rows, info
    try:
        proposed, entry, checks, form = _fit(record, seed, rows, info, cues)
    except (*DATA_ERRORS, StopIteration) as exc:
        info["porch_form"] = {"status": "held", "reason": str(exc)}
        return rows, info
    form["span_inferred"] = inferred_span
    edits = ["hood" if cues["span"] == "hood" else "porch"]
    if cues.get("piers") or cues.get("railing"):
        edits.append("porch trim")
    for name in edits:
        info["declined"].pop(name, None)
        if name not in info["applied"]:
            info["applied"].append(name)
    info.update(entry=entry, checks=checks, porch_form=form)
    return proposed, info
