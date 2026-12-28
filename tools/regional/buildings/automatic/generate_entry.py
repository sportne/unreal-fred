"""Bay positions, separate entrance pads and a cover attached to the chosen wall."""

from itertools import pairwise
from typing import NamedTuple

from automatic import generate_plan as plan
from storefronts.form import Assembly, require
from urban import massing, streetside
from urban.urban_sites import grade


class Bay(NamedTuple):
    room: int
    side: str
    left: float
    right: float
    plane: float
    station: float | None = None

    @property
    def center(self):
        return (
            self.station
            if self.station is not None
            else round((self.left + self.right) / 2, 4)
        )

    @property
    def span(self):
        return self.right - self.left

    @property
    def clearance(self):
        return min(self.center - self.left, self.right - self.center)

    @property
    def point(self):
        if self.side in ("left", "right"):
            return [self.plane, self.center]
        return [self.center, self.plane]


def bays(site, volumes, blocked, reading, strip=None):
    """Keep bays inside exposed runs, even when a duplex has a recessed center."""
    runs = []
    first = min(v["box"][1] for v in volumes)
    for i in range(len(volumes)):
        for l, r, y in plan.exposed(volumes, i, blocked, "front", 1.25):
            if r - l >= 1.35 and y <= first + 4:
                if strip and y < 0.25:
                    # A mapped partial porch owns a run of its own so a
                    # centered door cannot slide past the end of its deck.
                    _, left, right = strip
                    a, b = max(l, left + 0.06), min(r, right - 0.06)
                    if b - a >= 1.35:
                        for u, v in ((l, a), (a, b), (b, r)):
                            if v - u >= 1.35:
                                runs.append(Bay(i, "front", u, v, y))
                        continue
                runs.append(Bay(i, "front", l, r, y))
    runs.sort(key=lambda b: b.left)
    width = sum(b.span for b in runs)
    requested = reading.get("bays")
    count = requested or max(2, round(width / 2.37))
    if not requested and count == 2 and width >= 5.85:
        count = 3
    if not requested and reading.get("entry") == "center" and count % 2 == 0:
        count += 1
    if reading.get("entry") == "paired":
        count = max(2, count)
    counts = [1] * len(runs)
    while sum(counts) < min(count, 16):
        candidates = [i for i, b in enumerate(runs) if b.span / (counts[i] + 1) >= 1.46]
        if not candidates:
            break
        i = max(candidates, key=lambda i: runs[i].span / counts[i])
        counts[i] += 1
    result = []
    for b, n in zip(runs, counts):
        for j in range(n):
            left = b.left + j * b.span / n
            result.append(b._replace(left=left, right=left + b.span / n))
    if reading.get("entry") == "paired" and len(runs) == 1 and len(result) >= 2:
        j = len(result) // 2
        split = result[j].left
        for i, sign in [(j - 1, -1), (j, 1)]:
            b = result[i]
            if 1.73 < b.span < 3.15:
                result[i] = b._replace(station=round(split + sign * 0.86, 4))
    # A narrow gap near the end of the sidewalk can often be avoided
    # without moving the opening out of its own bay.
    for i, b in enumerate(result):
        if not _walk(site, b, 1.16):
            for l, r in site.get("walk_gaps", []):
                x = min((l - 0.61, r + 0.61), key=lambda x: abs(x - b.center))
                moved = b._replace(station=round(x, 4))
                if (
                    abs(x - b.center) < 0.62
                    and moved.clearance > 0.81
                    and _walk(site, moved, 1.16)
                ):
                    result[i] = moved
                    break
    return result


def _walk(site, b, width):
    return (
        b.side == "front"
        and site.get("approach") != "yard"
        and not any(
            l < b.center + width / 2 and r > b.center - width / 2
            for l, r in site.get("walk_gaps", ())
        )
    )


def _landing(site, b, width, depth, z):
    """Run the actual kit stair. Check across its toe and the back of the deck."""
    yaw = 90 * massing.FACES.index(b.side)
    pad = {
        "depth": depth,
        "extra": round(width - 1.02, 4),
        "tread": 0.29,
        "finish": "cast",
        "nose": "step_edge",
    }
    door = {
        "loc": [*b.point, z],
        "yaw": yaw,
        "landing": pad,
        "width": 1.02,
        "id": "trial",
    }
    f = Assembly(site, {}, "economy")
    try:
        streetside.stoop(f, door)
    except ValueError:
        return
    landing = f.design["landings"][0]
    run = streetside.Run(f, "", b.point, yaw)
    length = depth + pad["tread"] * (landing["steps"] - 1)
    first = landing["first"]
    samples = [run.level((i / 16 - 0.5) * width, -length) for i in range(17)]
    if first - max(samples) < 0.018 or first - min(samples) > 0.218:
        return
    for j in range(landing["steps"]):
        top = z - 0.012 - j * landing["step"]
        for v in (
            -depth - j * pad["tread"],
            0 if not j else -depth - (j - 1) * pad["tread"],
        ):
            if max(run.level(i * width / 2, v) for i in (-1, 0, 1)) > top - 0.015:
                return
    return pad, landing, length


def _fit(site, doors, cover, setback, blocked):
    porch = cover in ("full", "partial")
    desired = min(3.25, max(1.65, setback - 0.19)) if porch else 0.87
    if any(b.side != "front" for b in doors):
        desired = 0.78
    widths = [
        round(min(b.clearance * 2 - 0.1, 1.48 if porch else 1.38), 4) for b in doors
    ]
    if min(widths) < 1.1:
        return
    depths = [desired, 1.26, 1.02] if porch else [desired, 0.65, 0.46, 0.32]
    # Retain the survey datum wherever possible. A small adjustment is safer
    # than a buried first step on the high side of a sloping street.
    for d in dict.fromkeys(round(x, 3) for x in depths):
        for z in (0, -0.04, 0.04, -0.09, 0.09, -0.16, 0.16, -0.25, 0.25):
            fitted = []
            for b, w in zip(doors, widths):
                step = _landing(site, b, w, d, z)
                if not step:
                    break
                pad, landing, length = step
                edge = (
                    site["walk"][1]
                    if site.get("walk_measured", True)
                    else site["curb_y"] + 0.15
                )
                if b.side == "front" and landing["toe"][1] < edge + site.get("min_walk_run", -0.06):
                    break
                if b.side != "front" and length > 1.2:
                    break
                if blocked.intersects(
                    plan.strip(
                        b.side,
                        b.plane,
                        b.center - w / 2 - 0.02,
                        b.center + w / 2 + 0.02,
                        length + 0.05,
                    )
                ):
                    break
                fitted.append((pad, landing))
            if len(fitted) == len(doors):
                return {"z": z, "depth": d, "pads": fitted}


def _choices(bays, entry, site, volumes, blocked):
    if entry == "paired":
        if len(bays) >= 2:
            # Two protruding wings usually each have their own entrance.
            # On one flat porch, group the two doors beside each other.
            if bays[0].room != bays[-1].room:
                yield [bays[0], bays[-1]]
            mid = len(bays) // 2
            yield bays[mid - 1 : mid + 1]
            yield [bays[0], bays[-1]]
        return
    target = {"left": 0, "right": len(bays) - 1}.get(entry, (len(bays) - 1) / 2)
    if entry in (None, "unknown") and len(bays) <= 3:
        target = (
            len(bays) - 1
            if site.get("clearances", {}).get("right", 0)
            > site.get("clearances", {}).get("left", 0)
            else 0
        )
    for j in sorted(
        range(len(bays)),
        key=lambda i: (
            not _walk(site, bays[i], 0.99) if entry in (None, "unknown") else False,
            abs(i - target),
        ),
    ):
        yield [bays[j]]
    if entry not in (None, "unknown"):
        return
    # A concealed entrance can face the yard. Never cut a party wall to
    # satisfy a door count if all the street bays are obstructed.
    for side in sorted(
        ("right", "left", "rear"), key=lambda s: -site.get("clearances", {}).get(s, 0)
    ):
        if side not in site.get("eligible_sides", massing.FACES):
            continue
        for i in range(len(volumes)):
            for a, b, y in plan.exposed(volumes, i, blocked, side, 1.25):
                if b - a >= 1.65:
                    yield [Bay(i, side, a, min(b, a + 3), y)]


def _cover_trials(site, reading, target, options, doors):
    if doors[0].side != "front" or target == "none":
        yield doors, "none"
        return
    if target in ("full", "partial") and len({b.room for b in doors}) == 1:
        if target == "full":
            yield doors, "full"
        yield doors, "partial"
        # Keep measured walks and observed doors fixed. In a yard, try the
        # same wall's other bays before reducing an observed porch to a hood.
        if (
            doors is options[0]
            and site.get("approach") == "yard"
            and reading.get("entry") in (None, "unknown")
            and reading.get("porch") == target == "full"
        ):
            for other in options[1:]:
                if other[0].side == "front" and other[0].room == doors[0].room:
                    yield other, "full"
    yield doors, "canopy"


def entry(site, profile, blocked, bays, reading, decisions):
    choice = reading.get("entry")
    volumes = profile["volumes"]
    options = []
    candidates_bays = bays
    if "porch_strip" in decisions:
        _, left, right = decisions["porch_strip"]
        candidates_bays = [
            b
            for b in bays
            if left + 0.64 < b.center < right - 0.64 and abs(b.plane) < 0.25
        ]
        require(candidates_bays, "No doorway fits the linked porch strip")
    for candidates in _choices(candidates_bays, choice, site, volumes, blocked):
        if "porch_strip" in decisions and candidates[0].side != "front":
            continue
        if candidates not in options:
            options.append(candidates)
    occupied = plan.sh.union_all([blocked, *(plan.sh.box(*v["box"]) for v in volumes)])
    target = decisions["porch"]
    tried = 0
    for preferred in options:
        rejected = []
        for doors, kind in _cover_trials(site, reading, target, options, preferred):
            tried += 1
            inset = decisions.get("porch_strip", [decisions["setback_m"]])[0]
            fitted = _fit(site, doors, kind, inset, occupied)
            if not fitted:
                continue
            z = fitted["z"]
            test = dict(profile, attachments={}, courses={})
            trial = dict(decisions, porch=kind, fallbacks=[])
            try:
                cover(site, test, bays, doors, fitted, trial)
            except ValueError as exc:
                rejected.append(str(exc))
                continue
            profile["attachments"].update(test["attachments"])
            profile["courses"].update(test["courses"])
            decisions["fallbacks"].extend([*rejected, *trial["fallbacks"]])
            if kind == "canopy" and not test["attachments"]:
                kind = "none"
            known = choice not in ("unknown", None)
            decisions.update(
                entrance_side=doors[0].side,
                entry_estimated=not known,
                entrance_centers=[b.point for b in doors],
                entry_shift_m=z,
                porch=kind,
                entrance_trials=tried,
                paths=[],
            )
            if doors != options[0]:
                decisions["fallbacks"].append("Moved entrance to a clear bay")
            if kind != target:
                decisions["fallbacks"].append("Changed cover to fit the approach")
            for b, (pad, landing) in zip(doors, fitted["pads"]):
                width = min(1.16, landing["extent"] - 0.16)
                path = plan.sh.box(
                    b.center - width / 2,
                    site["walk"][1],
                    b.center + width / 2,
                    landing["toe"][1],
                )
                if _walk(site, b, width) and not occupied.intersects(path):
                    y = site["walk"][1]
                    if landing["toe"][1] > y:
                        profile["surround"].setdefault("paving", []).append(
                            [
                                b.center - width / 2,
                                y,
                                b.center + width / 2,
                                landing["toe"][1] + 0.04,
                            ]
                        )
                    decisions["paths"].append("walk")
                else:
                    decisions["paths"].append("yard")
                walls = volumes[b.room]["walls"]
                rows = walls.setdefault(b.side, [])
                rows.append(
                    {
                        "use": "entry",
                        "id": "entry" if not rows else "entry2",
                        "at": [b.center],
                        "z": z,
                        "set": {"landing": pad},
                    }
                )
            return doors, fitted
    raise ValueError("No clear entrance and supported grade across the stair")


def cover(site, profile, bays, doors, fitted, decisions):
    """Place the deck around each pad. Keep posts out of the projected openings."""
    kind = decisions["porch"]
    if kind == "none":
        return
    z, depth = fitted["z"], fitted["depth"]
    parts = profile["attachments"]
    trim = profile["finishes"]["trim"]
    color = profile["finishes"]["roof"]
    skin = "lead" if color in ("slate", "membrane") else color
    main = profile["volumes"][doors[0].room]
    limit = (
        main["top"] - 0.19
        if main["levels"] == 1
        else main["top"] / main["levels"] + 0.43
    )
    if kind == "canopy":
        for i, b in enumerate(doors):
            base = z + 2.39
            if base + 0.2 > limit:
                decisions["fallbacks"].append("Low eave excludes entry hood")
                continue
            w = min(1.81, b.clearance * 2 - 0.09)
            pitch = limit - base > 0.55 and w >= 1.63
            parts[f"hood{i}"] = {
                "kind": "pediment" if pitch else "canopy",
                "at": [b.center - w / 2, b.plane],
                "width": w,
                "depth": min(0.86, max(0.41, depth)),
                "z": base,
                "rise": 0.399 if pitch else 0.10,
                "fascia": trim,
                "skin": skin,
                "brackets": w > 1.74,
            }
        return
    y = doors[0].plane
    same = [b for b in bays if b.room == doors[0].room]
    l, r = min(b.left for b in same), max(b.right for b in same)
    # A front obstruction can leave two separate runs on the same wall.
    # End the deck at the nearest break on either side of the door.
    for u, v in pairwise(same):
        if v.left - u.right > 0.001:
            if doors[0].center > u.right:
                l = v.left
            else:
                r = u.right
                break
    if "porch_strip" in decisions:
        _, left, right = decisions["porch_strip"]
        l, r = max(l, left + 0.06), min(r, right - 0.06)
    if kind == "partial" and (
        "porch_strip" not in decisions or decisions.get("porch_requested") == "full"
    ):
        selected = [
            b for b in same if min(abs(b.center - d.center) for d in doors) < 2.35
        ]
        l, r = (
            max(l, min(b.left for b in selected)),
            min(r, max(b.right for b in selected)),
        )
        if r - l > 5.5 and len(doors) == 1:
            l, r = max(l, doors[0].center - 1.81), min(r, doors[0].center + 1.81)
    require(
        all(l < b.center < r for b in doors), "Porch split by a neighboring structure"
    )
    height = min(z + 2.54, limit - 0.16)
    require(height >= z + 2.34, "Insufficient headroom below the porch")
    rise = min(0.22 * depth, limit - height - 0.09)
    parts["porch"] = {
        "kind": "canopy",
        "width": r - l + 0.06,
        "depth": depth + 0.18,
        "z": height,
        "rise": rise,
        "at": [l - 0.03, y],
        "skin": skin,
        "fascia": trim,
    }
    deck, beam = z - 0.012, height - 0.128
    front = y - depth
    blocked = plan.sh.union_all(
        [
            plan.obstacles(site, decisions.get("porch_id")),
            *(plan.sh.box(*v["box"]) for v in profile["volumes"] if v != main),
        ]
    )
    require(
        blocked.intersection(plan.strip("front", y, l, r, depth + 0.18)).area < 1e-6,
        "Porch extends into a neighboring outline",
    )
    require(
        max(
            grade(site, l + (r - l) * i / 12, v)
            for v in (y, front, (front + y) / 2)
            for i in range(13)
        )
        < deck - 0.01,
        "Grade would bury one side of the porch",
    )
    ypost = front + 0.157
    bases = []
    cursor = l
    for b, (_, landing) in zip(doors, fitted["pads"]):
        half = landing["extent"] / 2
        bases.append((cursor, b.center - half))
        cursor = b.center + half
    bases.append((cursor, r))
    courses = profile["courses"]
    courses["deck"] = {
        "finish": "cast",
        "solid": True,
        "boxes": [[a, front, main["z"], b, y, deck] for a, b in bases if b - a > 0.001],
    }
    margin = 0.094 if min(b.span for b in same) < 1.65 else 0.145
    supports = (
        [l + margin]
        + [b.right for b in same if l + 0.85 < b.right < r - 0.85]
        + [r - margin]
    )
    posts = []
    for x in supports:
        # Based on the full projected casing plus a 12 cm square post.
        if min(abs(b.center - x) - (0.51 if b in doors else 0.5) for b in same) > 0.13:
            posts.append(x)
    require(len(posts) >= 2, "No clear post bays for the porch")
    courses["beam"] = {
        "finish": trim,
        "boxes": [[l, ypost - 0.08, beam, r, ypost + 0.08, height + 0.055]],
    }
    courses["posts"] = {
        "finish": trim,
        "solid": True,
        "boxes": [
            [x - 0.06, ypost - 0.06, deck, x + 0.06, ypost + 0.06, beam] for x in posts
        ],
    }
    courses["collars"] = {
        "finish": trim,
        "boxes": [
            [x - 0.084, ypost - 0.084, a, x + 0.084, ypost + 0.084, b]
            for x in posts
            for a, b in [(deck, deck + 0.155), (beam - 0.089, beam)]
        ],
    }
    if deck - grade(site, (l + r) / 2, front) > 0.43:
        for i, (a, b) in enumerate(pairwise(posts)):
            if not any(a < d.center < b for d in doors):
                parts[f"guard{i}"] = {
                    "kind": "rail",
                    "at": [a + 0.06, ypost],
                    "width": b - a - 0.12,
                    "z": deck,
                    "finish": trim,
                }
