"""Narrow street elevations for the third offline study. Distances in metres.

Run apply before storeys, align immediately after storeys, then details after
the porch. All three return independent copies and a JSON-safe decision log.
Entry side is read left to right from the street. Only a supplied door cue can
change its station. A porch shape or a stair location alone is insufficient.
"""

import json
import math
from copy import deepcopy
from pathlib import Path

from apron import paved_end, run_grade
from sites import batch_fit, exp, np, require, sh

# isort: split
# sites adds the pinned R11 and D kits to the path.
import assembly
import houses
import storeys
from facade_parts import _at, _clearance, _local, _paint, _panels
from fit import Fit
from inspect_fit import inspect_fit, stock
from massing import _front_frame
from porch_front import check_coverage
from porch_retry import check_approach
from split_study import Draft

ERRORS = (*batch_fit.DATA_ERRORS, StopIteration)
SASH = {"r9_sash", "fitted_window"}
LIBRARY = json.loads(Path(__file__).with_name("narrow_examples.json").read_bytes())


def _inspect(record, rows):
    checks = inspect_fit(rows, exp.shape(record["neighbors"]), exp.grade)
    failures = checks["issues"] + checks["warnings"]
    require(not failures, ", ".join(failures))
    return checks


def _front(rows):
    root, wall, door = houses._front(rows)
    holes = [p for p in rows if p["id"].startswith(root + "/opening/")]
    return root, wall, door, holes


def _level(wall, holes, level):
    parts = [p for p in holes if p["id"].endswith(f"_l{level}")]
    return sorted(parts, key=lambda p: _local(wall, p)[0])


def _axes(width, old, u, count, side):
    """Use a regular row for a new entrance, otherwise retain its exact axis.

    Spaces on a narrow end-entry front can often take a third opening halfway
    between the existing two. Keep both old axes when the trim will fit.
    """
    require(type(count) is int and 2 <= count <= 5, "Unsupported house bay count")
    require(1.55 <= width / count <= 4.5, "Bay width outside the local study")
    prior = "left" if u < width * 0.4 else "right" if u > width * 0.6 else "center"
    if side != "unknown" and side != prior:
        require(side != "center" or count % 2, "No centre bay in an even row")
        slot = {"left": 0, "center": count // 2, "right": count - 1}[side]
        margin = max(0.91, width / (2 * count))
        centers = [
            margin + j * (width - 2 * margin) / (count - 1) for j in range(count)
        ]
        return centers, slot
    if count == len(old):
        return old, old.index(u)
    if count == 3 and len(old) == 2 and side == "unknown" and old[1] - old[0] >= 3.12:
        return [old[0], sum(old) / 2, old[1]], 2 * old.index(u)
    if side in ("left", "right"):
        # Keep the existing end door. Share the remaining wall between the
        # lights, leaving a useful outer pier for the end pair of shutters.
        span = width - u if side == "left" else u
        step = (span - max(1.10, width / (2 * count))) / (count - 1)
        require(1.55 <= step <= 4.8, "End bay too tight at existing entrance")
        sign = 1 if side == "left" else -1
        centers = sorted(u + sign * step * j for j in range(count))
        return centers, centers.index(u)
    options = []
    for j in range(count):
        before, after = u / (j + 0.5), (width - u) / (count - j - 0.5)
        if min(before, after) < 1.55 or max(before, after) > 4.8:
            continue
        centers = [u + (k - j) * (before if k < j else after) for k in range(count)]
        options.append((abs(before - after), centers, j))
    require(options, "Door incompatible with requested bay count")
    _, centers, slot = min(options)
    return centers, slot


def _route(record, entry, grade, obstacles, body):
    """Check the inherited destination and a short straight exit off the toe.

    Sample centre and both shoulders. The 25% run and 11 cm crossfall limits
    screen proposals only. A terrain sample cannot establish walkability.
    """
    plan = record["plan"]
    check_approach(Draft(record, {}, entry, [], {}))
    _, dest, _ = assembly.frontage(plan)
    origin, frame, _, source = _front_frame(plan)
    toe = np.array([entry["door_u"], entry["toe_y"]])
    start = toe - [0, 0.55]
    run = sh.LineString([toe, start, dest])
    path = run.buffer(0.55, cap_style="flat")
    check_coverage(record, sh.transform(path, lambda xy: xy @ frame.T + origin))
    for solid in (source, body, obstacles):
        require(solid.disjoint(path), "Blocked stair approach")
    slope = cross = 0.0
    samples = 0
    finishes = set()
    lip = None
    for segment, (a, b) in enumerate(((toe, start), (start, np.asarray(dest)))):
        distance = math.dist(a, b)
        n = math.ceil(distance / 0.25)
        require(n, "Missing approach run")
        normal = np.array([a[1] - b[1], b[0] - a[0]]) * 0.55 / distance
        strip = np.linspace(a, b, n + 1)[:, None, :] + np.array(
            [-normal, [0, 0], normal]
        )
        materials = None
        try:
            elevations = grade(strip.reshape(-1, 2))
        except ValueError as error:
            if not segment or str(error) != "terrain gap":
                raise
            b, sample = paved_end(plan, a, b, origin, frame, grade)
            distance = math.dist(a, b)
            n = math.ceil(distance / 0.25)
            strip = np.linspace(a, b, n + 1)[:, None, :] + np.array(
                [-normal, [0, 0], normal]
            )
            elevations, labels = zip(*(sample(p) for p in strip.reshape(-1, 2)))
            materials = np.asarray(labels).reshape(n + 1, 3)
            finishes.update(set(labels) - {"Terrain"})
        heights = np.asarray(elevations).reshape(n + 1, 3)
        require(np.isfinite(heights).all(), "Incomplete approach grade")
        run_slope, lip = run_grade(heights, materials, distance)
        slope = max(slope, run_slope)
        cross = max(cross, np.ptp(heights, axis=1).max())
        samples += int(heights.size)
    require(slope <= 0.25 and cross <= 0.11, "Steep or uneven approach")
    return {
        "destination": plan["access"]["destination"],
        "checked_to_xy": (b @ frame.T + origin).tolist(),
        "paving": sorted(finishes),
        "road_edge_rise_m": lip,
        "samples": samples,
        "max_slope": round(float(slope), 4),
        "max_crossfall_m": round(float(cross), 4),
        "status": "Screened in plan and on sampled terrain. Verify in scene.",
    }


def _move(record, draft, wall, door, x):
    """Reassemble one checked slot. Never snap a blocked request to another.

    Keep all mass, roof, foundation and floor datums. Adapt only the last
    rise to the existing deck and reject the move if local grade forbids it.
    """
    plan, mass, old = record["plan"], draft["mass"], draft["entry"]
    access = plan["access"]
    require(
        access["mode"] == "road" and access["door"] and access["destination"],
        "Missing known street approach",
    )
    require(
        not old["porch"] and not old.get("porch_return"), "Existing porch would change"
    )
    grade, near = exp.local_site(record)
    y = old["door_y"]
    left = old["door_u"] - _local(wall, door)[0]
    right, u = left + wall["scale"][0], left + x
    body = sh.Polygon(mass["outline"])
    _, _, ring, _ = _front_frame(plan)
    j = plan["front"]
    end = ring[(j + 1) % len(ring), 0]
    require(abs(y) <= 0.25 and 0.70 <= u <= end - 0.70, "Outside mapped street edge")
    require(u - left >= 0.85 and right - u >= 0.85, "Stoop extends past wall")
    edge = assembly.Edge((left, y), (right, y))
    _, dest, _ = assembly.frontage(plan)
    proposed = assembly.entrance(edge, [u], u, dest, mass, grade, body, near, 0)
    deck = old["deck"]
    require(deck >= proposed["landing_grade"][1] + 0.04, "Buried landing at fixed deck")
    rise = None
    if proposed["risers"] == 2:
        rise = proposed["rise"] + deck - proposed["deck"]
        require(0.09 <= rise <= 0.21, "Step too high at fixed deck")
    tread = deck - (rise or 0)
    first = [tread - op(proposed["toe_grade"]) for op in (max, min)]
    require(0.07 <= first[0] <= first[1] <= 0.22, "Toe rise at fixed deck")
    entry = dict(old, **proposed)
    entry.update(
        deck=deck,
        threshold=old["threshold"],
        storey=old["storey"],
        rise=rise,
        first_rise=first,
        entrance="side cue, estimated station",
    )
    route = _route(record, entry, grade, near, body)
    h = Fit(plan, j, old["finish"], deck, old["footing"], [], None)
    assembly.steps(h, entry, body, near)
    rows = draft["placements"]
    previous_hood = any(p["mesh"] == "r9_hood" for p in rows)
    if not previous_hood:
        h.items.pop(plan["id"] + "/entry/hood", None)
    require(
        not previous_hood or any(p["mesh"] == "r9_hood" for p in h.items.values()),
        "Would lose existing hood",
    )
    draft["placements"] = [
        p
        for p in rows
        if "/steps/" not in p["id"]
        and not p["id"].endswith(("/landing", "/entry/hood"))
    ] + list(h.items.values())
    draft["entry"] = entry
    return route


def _cut(record, draft, centers, slot, *, paired=False, upper=None):
    """Cut all levels around the same axes with their own sill and sash sizes."""
    rows, entry = draft["placements"], draft["entry"]
    root, wall, door, holes = _front(rows)
    levels = range(entry["levels"])
    originals = [_level(wall, holes, k) for k in levels]
    require(sum(map(len, originals)) == len(holes), "Unrecognized front opening")
    require(
        all(p["mesh"] in SASH or p == door for p in holes), "Nonresidential inserts"
    )
    axes = [centers for _ in levels]
    if upper is not None:
        require(
            len(axes) == 2 and type(upper) is int and 1 <= upper <= 5,
            "Unsupported upper row",
        )
        if upper != len(centers):
            axes[1] = [wall["scale"][0] * (j + 0.5) / upper for j in range(upper)]
    if paired:
        require(
            len(centers) == 2 or (len(centers) == 3 and slot == 1),
            "No supported paired window arrangement",
        )
        design = LIBRARY["paired_ground"]
        offset = (design["sash_m"] + design["pier_m"]) / 2
        axes[0] = [
            mid + dx
            for j, mid in enumerate(centers)
            for dx in ((0,) if j == slot else (-offset, offset))
        ]
    if abs(_local(wall, door)[0] - centers[slot]) < 1e-5 and all(
        len(row) == len(xs)
        and all(abs(_local(wall, p)[0] - x) < 1e-5 for p, x in zip(row, xs))
        for row, xs in zip(originals, axes)
    ):
        return False

    openings = []
    clear = _clearance(record["plan"], rows, exp.shape(record["neighbors"]))
    for k, row in enumerate(originals):
        sashes = [p for p in row if p != door]
        if k == 0 and row == [door] and len(originals) == 2 and len(originals[1]) == 1:
            # A one-bay R11 draft has only a door below its sole upper sash.
            # Borrow the insert, then apply the ordinary R11 uphill sill checks
            # at the proposed windows, never at the old central door.
            (template,) = originals[1]
            require(
                template["mesh"] == "r9_sash" and "storey_heights_m" not in entry,
                "No plain upper sash to borrow",
            )
            grade = exp.grade(
                [
                    _at(wall, x + dx, dy)[:2]
                    for x in axes[0]
                    if x != centers[slot]
                    for dx in (-0.66, 0, 0.66)
                    for dy in (-0.12, 0)
                ]
            )
            sill = max(
                _local(wall, template)[2] - entry["storey"],
                max(grade) - wall["loc"][2] + 0.29,
            )
            require(
                sill >= 0.50
                and sill + 1.65 * template["scale"][2] <= entry["storey"] - 0.34,
                "Borrowed sash cannot clear local grade",
            )
            sashes = [
                dict(
                    template,
                    id=root + "/opening/borrowed_l0",
                    loc=_at(wall, 0, 0, sill),
                )
            ]
        require(sashes, "No sash datum for floor")
        last = 0.08
        for j, x in enumerate(axes[k]):
            if not k and x == centers[slot]:
                p = door
                if abs(x - _local(wall, p)[0]) > 1e-5:
                    p = dict(p, loc=_at(wall, x, 0, _local(wall, p)[2]))
            else:
                p = min(sashes, key=lambda v: abs(_local(wall, v)[0] - x))
                if abs(x - _local(wall, p)[0]) > 1e-5:
                    p = dict(
                        p,
                        id=f"{root}/opening/axis{j}_l{k}",
                        loc=_at(wall, x, 0, _local(wall, p)[2]),
                    )
                if not k and paired:
                    p = dict(p, scale=[design["sash_m"] / 1.12, 1, p["scale"][2]])
            half = float(abs(stock()[p["mesh"]][..., 0]).max()) * p["scale"][0]
            require(
                x - half >= last + 0.03 and x + half <= wall["scale"][0] - 0.11,
                "Front casing clearance",
            )
            require(clear(wall, x - half - 0.015, x + half + 0.015), "Blocked bay")
            last = x + half
            openings.append(p)
    rebuilt = _rebuild(rows, root, wall, openings)
    checks = _inspect(record, rebuilt)
    draft.update(placements=rebuilt, checks=checks)
    entry["windows"] = checks["windows"]
    audit = draft.setdefault("audit", {})
    audit.pop("baseline_sha256", None)
    audit["grade"] = batch_fit._grade(checks)
    return True


def _rebuild(rows, root, wall, openings):
    panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
    height = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
    # D and R9 use identical clear apertures, with different projecting trim.
    cutters = [
        dict(p, mesh="r9_sash") if p["mesh"] == "fitted_window" else p for p in openings
    ]
    finish = wall["overrides"]["cream"].removeprefix("d_")
    strips = [_paint(p, finish) for p in _panels(root, wall, cutters, height)]
    keep = [
        p
        for p in rows
        if not p["id"].startswith((root + "/panel/", root + "/opening/"))
    ]
    return keep + openings + strips


def apply(record, raw, obs, cues):
    """Keep the road target, foundation, deck, roof and inactive walls fixed."""
    info = {"applied": [], "declined": {}, "notes": [], "sources": [], "moved": False}
    try:
        plan = record["plan"]
        require(
            obs["id"] == plan["id"]
            and obs["identified"] is True
            and obs["confidence"] in ("moderate", "high"),
            "Unconfirmed building",
        )
        require(
            obs["front_type"] in ("house", "house or mixed use")
            and obs.get("front_visible", "yes") in ("yes", "partial"),
            "Unconfirmed house front",
        )
        require(
            raw["stage"] == "visual review"
            and not raw["issues"]
            and not raw["checks"]["issues"]
            and "storey_heights_m" not in raw["entry"]
            and raw.get("plan", plan) == plan,
            "Need a clean R11 draft",
        )
        rows = raw["placements"]
        require(plan["front"] not in plan.get("suppress", []), "Suppressed frontage")
        require(
            all(
                p["site"] == plan["id"]
                and "/house/" not in p["id"]
                and "/shop/" not in p["id"]
                for p in rows
            ),
            "Mixed or detailed draft",
        )
        _, wall, door, holes = _front(rows)
        width, u = wall["scale"][0], _local(wall, door)[0]
        side = cues.get("entry_side") or "unknown"
        count = cues.get("bays")
        require(
            cues.get("entry_count", 1) == 1 and not cues.get("passage"),
            "A shared entrance or passage needs its own design",
        )
        require(side in ("left", "center", "right", "unknown"), "Unknown entrance side")
        old = [_local(wall, p)[0] for p in _level(wall, holes, 0)]
        if side != "unknown":
            uncertainty = obs.get("uncertain") or []
            if not isinstance(uncertainty, str):
                uncertainty = " ".join(uncertainty)
            require(
                obs["front_type"] == "house"
                and not any(
                    word in uncertainty.lower()
                    for word in ("door", "entry", "entrance", "street edge")
                ),
                "Door or street position uncertain",
            )
        if count is None:
            # The narrow two-storey rule in pilot 2 often adds an upper light.
            # Bring the same three axes down only on a supported porch front.
            if (
                6.25 <= width < 8
                and obs.get("stories") == 2
                and obs.get("porch") is True
                and len(old) == 2
                and raw["entry"]["levels"] == 2
            ):
                pitch = (
                    2.18
                    if "regular small windows" in storeys._description(obs)
                    else storeys.FAMILIES["Narrow two-storey house"]["upper_pitch"]
                )
                if round(width / pitch) == 3:
                    count = 3
                    info["notes"].append(
                        "Three aligned porch bays inferred from width and sash pitch."
                    )
            if count is None and side == "unknown":
                return deepcopy(raw), info
            if count is None:
                count = 3 if side == "center" and len(old) % 2 == 0 else len(old)

        centers, slot = _axes(width, old, u, count, side)
        draft = deepcopy(raw)
        moved = abs(centers[slot] - u) > 1e-5
        if moved:
            require(side != "unknown", "Would move uncertain entry")
            # Move only the exposed stoop when both readings exclude a cover.
            # A generated hood carried to an end bay may cross the party line.
            if obs.get("porch") is False and cues.get("porch") is False:
                draft["placements"] = [
                    p
                    for p in draft["placements"]
                    if not (
                        p["id"] == plan["id"] + "/entry/hood"
                        and p["mesh"] == "r9_hood"
                        and not p["solid"]
                    )
                ]
            route = _move(record, draft, wall, door, centers[slot])
        changed = _cut(record, draft, centers, slot)
        if moved:
            info.update(moved=True, route=route, prior_station_m=u)
            info["applied"].append("entrance")
            if len(old) == 1 and count > 1:
                info["notes"].append(
                    "Lower sash estimated from the upper insert and local grade."
                )
            log = draft["audit"].setdefault("entrance", {})
            log.update(unchanged=False, route=route["status"])
        if changed:
            info["applied"].append("bays")
        info.update(
            site=plan["id"],
            family=f"{count}-bay house",
            width_m=width,
            paired_ground=cues.get("paired_ground") is True,
            upper_bays=cues.get("upper_bays"),
            sources=LIBRARY["bays"][str(count)]["sources"].copy(),
            centers_m=centers,
            slot=slot,
            side=side,
            station_m=centers[slot],
        )
        return draft, info
    except ERRORS as exc:
        info["declined"]["front"] = str(exc) or "Missing front panel"
        return deepcopy(raw), info


def align(record, after_storeys, info):
    """Restore only verified axes when the general floor rule respaces an upper row."""
    draft, info = deepcopy((after_storeys, info))
    if "centers_m" not in info:
        return draft, info
    try:
        _, wall, door, _ = _front(draft["placements"])
        require(
            info["site"] == wall["site"] == record["plan"]["id"]
            and abs(info["width_m"] - wall["scale"][0]) < 1e-5
            and abs(info["station_m"] - _local(wall, door)[0]) < 1e-5
            and not draft["issues"],
            "Front changed between passes",
        )
        if _cut(
            record, draft, info["centers_m"], info["slot"], upper=info["upper_bays"]
        ):
            info["applied"].append("alignment")
        if info["paired_ground"]:
            try:
                # Keep the approved doorway and upper row if this pair is too wide.
                _cut(
                    record,
                    draft,
                    info["centers_m"],
                    info["slot"],
                    upper=info["upper_bays"],
                    paired=True,
                )
                info["applied"].append("paired windows")
                info["sources"].extend(LIBRARY["paired_ground"]["sources"])
            except ERRORS as exc:
                info["declined"]["paired windows"] = str(exc)
        return draft, info
    except ERRORS as exc:
        info["declined"]["alignment"] = str(exc) or "Missing front panel"
        return deepcopy(after_storeys), info


def _shutters(rows, paired=False):
    """Size a complete pair beside each sash from its actual casing and pier."""
    _, wall, _, holes = _front(rows)
    span = wall["scale"][0]
    boxes = [(p, *houses._bounds(wall, p)) for p in holes]
    if paired:
        lower = [
            part
            for part in boxes
            if part[0]["id"].endswith("_l0") and part[0]["mesh"] in SASH
        ]
        if len(lower) == 2:
            (p, lo, hi), (q, a, b) = sorted(lower, key=lambda part: part[1][0])
            if 0 < a[0] - hi[0] < 0.16:
                boxes = [part for part in boxes if part[0] not in (p, q)] + [(p, lo, b)]
    additions = []
    for i, (p, lo, hi) in enumerate(boxes):
        if p["mesh"] not in SASH:
            continue
        width = min(0.41, lo[0] - 0.12, span - hi[0] - 0.12)
        for other, a, b in boxes:
            if other == p or b[2] <= lo[2] or a[2] >= hi[2]:
                continue
            free = max(a[0] - hi[0], lo[0] - b[0])
            width = min(width, (free - 0.08) / (2 if other["mesh"] in SASH else 1))
        require(width >= 0.245, "No room for paired leaves on every bay")
        x0 = _local(wall, p)[0]
        pair = [
            houses._detail(
                p,
                f"shutters/{i}/{j}",
                "r9_shutter",
                (x, 0, 0),
                (width / 0.39, 1, p["scale"][2]),
            )
            for j, x in enumerate((lo[0] - x0 - 0.018 - width, hi[0] - x0 + 0.018))
        ]
        require(
            all(houses._clear_detail(leaf, rows + additions) for leaf in pair),
            "Shutter conflicts with existing trim",
        )
        additions.extend(pair)
    require(additions, "No street sashes")
    return rows + additions


def _attic(record, rows):
    """Adapt the Winchester pair to a smaller symmetric gable with real returns.

    The two stock wing triangles follow the main roof, as in R11 shape_dormer.
    Their hidden halves stop outside the full sash trim. A shallow raised
    centre panel closes the intervening slope, with battens at the two seams.
    """
    _, wall, _, _ = _front(rows)
    plan = record["plan"]
    key = plan["id"] + "/roof/0/"
    roof = {p["id"][len(key) :]: p for p in rows if p["id"].startswith(key)}
    face = roof["end/0"]
    left, y, _ = _local(wall, face)
    width, _, rise = face["scale"]
    require(
        face["mesh"] == "gable"
        and face["yaw"] == wall["yaw"]
        and abs(y) < 1e-5
        and abs(left) < 1e-5
        and abs(width - wall["scale"][0]) < 1e-5,
        "Need one street gable",
    )
    require(4.1 <= width <= 12, "Gable outside the study range")
    for j in (0, 1):
        plane = roof[f"plane/{j}"]
        lo, hi = houses._bounds(face, plane)
        require(
            plane["mesh"] == "roof_slate"
            and lo[1] <= -0.12
            and hi[1] > 0.22
            and abs(plane["scale"][1] * 5 - (hi[0] - lo[0])) < 1e-5,
            "Need two overhanging slopes",
        )
    # Shrink both lights together. Reserve the full projecting sill width
    # and keep the actual casing top below the central panel seam.
    sx = min(0.63, width * 0.088)
    pitch = sx + 0.22
    inner = pitch / 2 + sx * 0.66 / 1.12 + 0.055
    wing = width / 2 - inner
    height = rise * wing / width
    sill = 0.215
    size = min(sx * 1.36, height - sill - 0.235)
    require(
        sx >= 0.44 and size >= 0.58, "Insufficient gable height for two small sashes"
    )
    clear = _clearance(plan, rows, exp.shape(record["neighbors"]))
    require(clear(wall, width / 2 - inner, width / 2 + inner), "Blocked attic pair")
    origin, frame, _, _ = _front_frame(plan)
    x, y = (np.asarray(face["loc"][:2]) - origin) @ frame
    finish = face["overrides"]["cream"].removeprefix("d_")
    base = face["loc"][2]
    h = Fit(plan, plan["front"], finish, base, 0, [], None)
    require(abs((h.angle - face["yaw"] + 180) % 360 - 180) < 1e-5, "Gable faces away")
    mid, top = x + width / 2, base + height
    a, b = x + wing / 2, x + width - wing / 2
    for side, u in (("left", x), ("right", x + width - wing)):
        h.place("attic/" + side, "gable", (u, y, base), (wing, 1, height))
    h.wall(
        "attic/front",
        (a, y - 0.015),
        (b, y - 0.015),
        top,
        [mid - pitch / 2, mid + pitch / 2],
        sills=[base + sill],
        cornice=False,
        size=(sx, size),
    )
    h.place("attic/peak", "gable", (a, y - 0.015, top), (b - a, 1, rise - height))
    for side, u in (("left", a), ("right", b - 0.045)):
        h.box("attic/trim/" + side, (u, y - 0.03, base), (0.045, 0.035, height))
    kept = [p for p in rows if p["id"] not in (key + "end/0", key + "vent/0")]
    return kept + [_paint(p, finish) for p in h.items.values()]


def _louvers(rows):
    """Split a single screened vent into a smaller pair on the same gable."""
    _, wall, _, _ = _front(rows)
    prefix = wall["site"] + "/roof/0/"
    vent = next(
        p for p in rows if p["id"] == prefix + "vent/0" and p["mesh"] == "r9_vent"
    )
    face = next(p for p in rows if p["id"] == prefix + "end/0" and p["mesh"] == "gable")
    width, _, rise = face["scale"]
    require(
        face["yaw"] == wall["yaw"] and abs(_local(wall, face)[1]) < 1e-5,
        "Street gable not over entry wall",
    )
    w = min(0.49, width * 0.085)
    h = w * 0.86
    delta = (w + 0.10) / 2
    high = rise * (1 - 2 * (w + 0.05) / width)
    base = min(0.52, 0.35 * high)
    require(w >= 0.36 and high > base + h + 0.20, "Insufficient attic vent clearance")
    kept = [p for p in rows if p != vent]
    pair = [
        dict(
            vent,
            id=f"{prefix}louvers/{j}",
            scale=[w / 0.694, 1, h / 0.55],
            loc=_at(face, width / 2 + u, 0, base),
        )
        for j, u in enumerate((-delta, delta))
    ]
    require(
        all(houses._clear_detail(p, [q for q in kept if q != face]) for p in pair),
        "Vent interferes with existing trim",
    )
    return kept + pair


def _transom(record, rows):
    """A short, separately recessed two-light sash above the door casing."""
    root, wall, door, holes = _front(rows)
    require(not any(p["mesh"] == "r9_hood" for p in rows), "Transom blocked by hood")
    x = _local(wall, door)[0]
    clear = _clearance(record["plan"], rows, exp.shape(record["neighbors"]))
    require(clear(wall, x - 0.65, x + 0.65), "Blocked transom")
    head = houses._bounds(wall, door)[1][2]
    light = dict(
        door,
        id=root + "/opening/transom",
        mesh="r9_sash",
        loc=_at(wall, x, 0, head + 0.045),
        scale=[1.04 / 1.12, 1, 0.32 / 1.65],
        overrides={k: v for k, v in door["overrides"].items() if k == "trim"},
    )
    if any("/porch/" in p["id"] for p in rows):
        header = next((p for p in rows if p["id"].endswith("/porch/header")), None)
        top = houses._bounds(wall, light)[1][2]
        require(
            header and houses._bounds(wall, header)[0][2] >= top + 0.04,
            "No clearance above the transom casing",
        )
    require(houses._clear_detail(light, rows), "Transom meets casing or cover")
    return _rebuild(rows, root, wall, holes + [light])


def details(record, rows, cues):
    """Complete missing stock details only. Keep accepted trim and roof shapes."""
    rows = deepcopy(rows)
    info = {"applied": [], "declined": {}, "sources": []}
    existing = any("/attic/" in p["id"] or "/dormer/" in p["id"] for p in rows)
    pending = {}
    if cues.get("shutters") is True and not any(
        p["mesh"] == "r9_shutter" for p in rows
    ):
        pending["shutters"] = lambda: _shutters(rows, cues.get("paired_ground"))
    if (
        cues.get("transom") is True
        and not any(p["id"].endswith("/transom") for p in rows)
        and cues.get("entry_count", 1) == 1
        and not cues.get("passage")
    ):
        pending["transom"] = lambda: _transom(record, rows)
    if (
        not existing
        and not cues.get("dormer")
        and not any("/louvers/" in p["id"] for p in rows)
    ):
        if cues.get("attic") == "paired_louvers":
            pending["louvers"] = lambda: _louvers(rows)
        elif cues.get("attic_pair") is True:
            pending["attic"] = lambda: _attic(record, rows)
    for kind, build in pending.items():
        try:
            require(
                all(p["site"] == record["plan"]["id"] for p in rows), "Mixed ownership"
            )
            proposal = build()
            info["checks"] = _inspect(record, proposal)
            rows = batch_fit.loadable(proposal)
            info["applied"].append(kind)
            feature = "paired_ground" if kind == "louvers" else kind
            info["sources"].extend(LIBRARY[feature]["sources"])
        except ERRORS as exc:
            info["declined"][kind] = str(exc) or "Missing front panel"
    info["sources"] = list(dict.fromkeys(info["sources"]))
    return rows, info


def compact_hip(record, body, roof_info, obs):
    """Try a shallower three-light dormer only where the standard hip fit failed."""
    import roof_forms

    draft, info = deepcopy((body, roof_info))
    cue = info.get("controls") or {}
    if (
        info.get("dormers")
        or cue.get("kind") != "hip"
        or cue.get("dormers") != 1
        or cue.get("lights") != 3
    ):
        return draft, info
    try:
        plan = record["plan"]
        entry, rows = draft["entry"], draft["placements"]
        require(
            obs["identified"] is True
            and obs["id"] == plan["id"]
            and obs["confidence"] in ("moderate", "high")
            and obs["front_type"] == "house"
            and not draft["issues"]
            and draft["stage"] == "visual review",
            "Unconfirmed hip",
        )
        require(
            not any("/dormer/" in p["id"] or "/attic/" in p["id"] for p in rows),
            "Existing attic treatment",
        )
        (box,) = entry["roof_boxes"]
        left, y, right, depth = box
        width = right - left
        require(abs(y) < 1e-5 and 5.0 <= width < 8, "Need a narrow street hip")
        hip = next(p for p in rows if p["id"] == plan["id"] + "/roof/0/hip")
        sx, sy, sz = hip["scale"]
        lip = (12 * sx - depth) / 2
        h = Fit(plan, plan["front"], entry["finish"], 0, 0, [], None)
        require(
            hip["mesh"] == "r9_hip"
            and abs(math.remainder(hip["yaw"] - h.angle - 90, 360)) < 1e-5
            and abs(8 * sy - width - 2 * lip) < 1e-5
            and math.dist(
                _at(hip, lip, 4 * sy)[:2],
                _at({"loc": h.origin, "yaw": h.angle}, (left + right) / 2)[:2],
            )
            < 1e-5,
            "Hip axis or position differs from the street box",
        )
        # R9's end plane rises 2.45 m over 3.8 m. Each side rises over 4 m.
        # Measure both. The low side at a back corner can expose the cap
        # even with ample height on the central section through the dormer.
        run, rise = 3.8 * sx, 2.45 * sz
        slope = rise / run
        require(0.24 <= slope <= 0.85, "Unsupported hip pitch")
        front, half, overhang, crown = 0.60, 1.11, 0.08, 0.28
        mid = (left + right) / 2
        surface = hip["loc"][2] + (front + lip) * slope
        top = surface + 1.12
        back = front + (1.12 + crown + 0.12) / slope
        corner = hip["loc"][2] + rise * (1 - (half + overhang) / (4 * sy))
        require(
            back + lip < run and corner >= top + 0.075, "Back edge outside main hip"
        )
        h.deck = surface - 0.04
        a, b = mid - half, mid + half
        h.wall(
            "dormer/front",
            (a, front),
            (b, front),
            top,
            [mid - 0.68, mid, mid + 0.68],
            sills=[surface + max(0.22, slope * 0.22 + 0.055)],
            size=(0.50, 0.64),
            cornice=False,
        )
        h.wall("dormer/left", (a, back), (a, front), top, cornice=False)
        h.wall("dormer/right", (b, front), (b, back), top, cornice=False)
        h.box(
            "dormer/fascia",
            (a - overhang, front - overhang, top - 0.09),
            (
                2 * (half + overhang),
                back - front + overhang,
                0.09 - 0.09 * crown / 2.45,
            ),
        )
        h.hip(
            "dormer/hip",
            a - overhang,
            front - overhang,
            b + overhang,
            back,
            top,
            top + crown,
        )
        proposed = batch_fit.loadable(rows + list(h.items.values()))
        checks, fit = roof_forms._check(record, rows, proposed)
        require(not checks["warnings"], ", ".join(checks["warnings"]))
        draft.update(placements=proposed, checks=checks)
        entry["windows"] = checks["windows"]
        audit = draft.setdefault("audit", {})
        audit.pop("baseline_sha256", None)
        audit["roof"] = dict(fit, total=fit["samples"], status="checked")
        report = {
            "face": "front",
            "lights": 3,
            "width_m": 2 * half,
            "setback_m": front,
            "back_corner_cover_m": round(corner - top, 3),
        }
        info.update(
            family="hip with compact front dormer",
            dormers=[report],
            applied=True,
            shape_changed=True,
            finish_only=False,
            fit=fit,
        )
        info["sources"] = sorted(
            set(info.get("sources", []) + roof_forms._feature("hip dormer"))
        )
        info["notes"] = [
            line.replace("Dormer held.", "Standard-size dormer declined.")
            for line in info.get("notes", [])
        ]
        info["notes"].append(
            "Smaller hip cap fitted. Three 0.50 by 0.64 m lights are estimates."
        )
        return draft, info
    except ERRORS as exc:
        info.setdefault("notes", []).append(
            f"Compact hip held. {exc or 'Missing street hip'}"
        )
        return deepcopy(body), info
