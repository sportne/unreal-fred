"""Fit a street-facing return, an upper bay or a complete cross-gabled room.

All dimensions are estimates in the surveyed frame. A linked outline only
changes owner when the observation, footprint, height and saved kit geometry
agree. The original near owner is checked again before cutting any batch.
"""

from copy import deepcopy

from automatic import generate_plan as plan, roofs
from rehearsal import residual
from residential import roof_planes as planes
from storefronts import form_parts, sites
from storefronts.form import edges, require
from urban import massing, urban_roofs
from urban.urban_sites import grade

sh = plan.sh
RETURN = "porch_return_right"
ROOM = "cross_gable_right"
UPPER = "upper_right"


def _host(cfg):
    houses = [v for v in cfg["volumes"] if v["id"] == "house"]
    require(len(houses) == 1 and houses[0].get("levels") == 2,
            "Need one two-story street block")
    return houses[0]


def _linked(site, cfg, cue):
    """Match the *occupied* L or the projecting room, including its corner.

    Use the actual polygon, not just its bounds. A short spike along the
    edge of a skewed wall may remain after snapping the common jamb.
    """
    house = _host(cfg)
    l, y, right, _ = house["box"]
    obs = cfg["evidence"]["observed"]
    decisions = cfg["decisions"]
    require(not decisions.get("porch_id") and not decisions.get("consumed_ids"),
            "Preserve the earlier part assignment")
    parts = [p for p in site["auxiliary"] + site["neighbors"]
             if p.get("linked") and min(v for _, v in p["footprint"]) < -0.25]
    require(len(parts) == 1, "Need one unambiguous linked front part")
    part, = parts
    require(part.get("has_owner") and part.get("addressed") is False
            and part.get("inventory_parent") == site["id"] and part["id"] != site["id"],
            "Part has no independent mesh, another parent or a separate address")
    shape = sh.Polygon(part["footprint"])
    x, front, r, back = shape.bounds
    require(shape.is_valid and x > l + 0.34 * (right - l)
            and x < right - 1.8 and front > site["walk"][1] + 0.18,
            "Need a right-hand projection clear of the walk")
    if cue == RETURN:
        require(obs.get("porch") == decisions["porch"] == "full"
                and decisions.get("low_front_m") == y and 1.7 < y < 4.2
                and 2.3 <= (part.get("eave") or 0) < min(4.2, house["top"] - 1.25),
                "Need an observed full porch and a low front strip and return")
        require(-1.15 < front < -0.35 and 0.6 < r - right < 2.1
                and 1.3 < back < y - 0.12 and r - x < 5.1,
                "Need a short L around the covered deck")
        fit = sh.box(x, front, right, 0) | sh.box(right, front, r, back)
        threshold = 0.88
    else:
        require(cue == ROOM and obs.get("roof") == "side_gable"
                and cfg["evidence"].get("supplemental", {}).get("projection") == "right"
                and abs((part.get("eave") or 0) - house["top"]) < 1.05,
                "Need an observed right projection and a two-story part")
        require(abs(y) < 0.25 and 0.9 < y - front < 3.8
                and 2.8 < right - x < 5.6 and abs(r - right) < 0.5,
                "Projection is not aligned to the right wall")
        fit = sh.box(x, front, right, y)
        threshold = 0.80
    iou = shape.intersection(fit).area / shape.union(fit).area
    require(iou >= threshold, "Linked outline does not fit the proposed use")
    require(shape.distance(sh.Polygon(site["envelope"])) < 0.15,
            "Detached structure in front of the house")
    return part, fit, round(iou, 4)


def _clear(site, cfg, shape, omit=None):
    obstacles = plan.obstacles(site, omit)
    require(not obstacles.intersects(shape), "New wing would enter another outline")
    require(all(shape.intersection(sh.box(*v["box"])).area < 1e-6 for v in cfg["volumes"]),
            "Existing room in the proposed wing")
    for x, y in cfg["decisions"]["entrance_centers"]:
        path = sh.LineString([(x, y), (x, site["walk"][1])])
        require(shape.distance(path) > 0.95, "Front part crowds the entrance or stair")


def _deck(cfg, site, fit):
    """Extend the solid apron around the corner without filling the stair."""
    house = _host(cfg)
    _, y, right, _ = house["box"]
    courses = cfg["courses"]
    porch = cfg["attachments"].pop("porch", {})
    require(porch.get("kind") == "canopy" and porch["at"][1] == y
            and abs(porch["at"][0] + porch["width"] - right) < 0.05
            and all(k in courses for k in ("beam", "posts", "collars", "deck")),
            "Need a supported canopy terminating at the right wall")
    x, a, r, b = fit.bounds
    l, front = porch["at"][0], y - porch["depth"]
    decks = courses["deck"]["boxes"]
    edge = next((box for box in decks if box[3:5] == [right, y]), None)
    require(edge and edge[0] < x and abs(front) < 0.12 and edge[1] < b - 0.5,
            "No connected right deck beside the entrance")
    require(not any(s["kind"] == "rail" for s in cfg["attachments"].values()),
            "Keep the existing porch guard on the edge")
    base, sill = edge[2], edge[5]
    extension = [[x + 0.12, a + 0.12, base, right, edge[1], sill],
                 [right, a + 0.12, base, r - 0.12, b - 0.12, sill]]
    for left, near, _, end, far, _ in extension:
        for u, v in sh.get_coordinates(sh.box(left, near, end, far).segmentize(0.18)):
            require(base < grade(site, u, v) < sill - 0.01,
                    "Added porch foot or deck misses grade")
    decks.extend(extension)
    # The old and new covers share a single pitched sheet and soffit. Keep
    # the original junction at the house and cut the two outer steps in plan.
    pitch = porch["rise"] / porch["depth"]
    low = porch["z"]
    outline = [[l, front], [x, front], [x, a], [r, a],
               [r, b], [right, b], [right, y], [l, y]]
    cfg["wing_canopy"] = dict(outline=outline, z=low, front=front, pitch=pitch,
                              skin=porch["skin"], trim=porch["fascia"])
    beams = courses["beam"]["boxes"]
    require(len(beams) == 1, "Existing porch has an independent beam layout")
    beams[0][5] = low + (beams[0][4] - front) * pitch + 0.008
    u, v = x + 0.27, r - 0.27
    for left, end, at in ((u, v, a + 0.28), (v, v, b - 0.28)):
        top = low + (at - front) * pitch + 0.026
        seat = top - 0.20
        require(seat - sill > 2.18, "Low porch return")
        beams.append([left - 0.09, at - 0.08, seat, end + 0.09, at + 0.08, top])
        for center in sorted({left, end}):
            courses["posts"]["boxes"].append(
                [center - 0.06, at - 0.06, sill, center + 0.06, at + 0.06, seat])
            for h, t in ((sill, sill + 0.155), (seat - 0.089, seat)):
                courses["collars"]["boxes"].append(
                    [center - 0.084, at - 0.084, h, center + 0.084, at + 0.084, t])


def _trim(cfg, room):
    """Terminate the host's horizontal courses at the inside corner."""
    x, a, r, y = room["box"]
    h = room["top"]
    for name in ("trim", "foundation"):
        course = cfg["courses"].get(name)
        if not course:
            continue
        kept = []
        for box in course["boxes"]:
            l, front, low, right, back, top = box
            if back == y and front < y and right > x and top > room["z"]:
                if l < x:
                    kept.append([l, front, low, x, back, top])
            else:
                kept.append(box)
        course["boxes"] = kept
    cfg["courses"]["bay_trim"] = {
        "finish": cfg["finishes"]["trim"],
        "boxes": [[x, a - 0.034, h - 0.112, r, a, h],
                  [x, a - 0.025, max(room["z"], -0.068), x + 0.097, a, h - 0.112],
                  [r - 0.097, a - 0.025, max(room["z"], -0.068), r, a, h - 0.112]],
    }


def _room(site, cfg, fit):
    house = _host(cfg)
    x, a, r, y = fit.bounds
    top = house["top"]
    porch = cfg["attachments"].get("porch")
    require(not porch or porch["at"][0] + porch["width"] < x - 0.1,
            "Keep the porch clear of the new wing")
    cuts = massing.expand(house["walls"]["front"], cfg["patterns"])
    require(all(c["station"] + c["width"] / 2 + 0.16 < x for c in cuts.values()),
            "Wing would obscure an existing opening")
    require(all(house["z"] < grade(site, u, v) < 0.46
                for u, v in sh.get_coordinates(fit.segmentize(0.2))),
            "New wall foot or sill misses grade")
    center = (x + r) / 2
    windows = [
        dict(id="lower", use="sash", at=[center], z=0.68,
             set=dict(width=1.10, height=1.55, pattern="two_over_two")),
        dict(id="pair", use="sash", at=[center - 0.52, center + 0.52],
             z=top / 2 + 0.68, set=dict(width=0.82, height=1.54, pattern="two_over_two")),
    ]
    room = dict(id="front_bay", box=[x, a, r, y], z=house["z"], top=top,
                levels=2, walls={"front": windows})
    cfg["attachments"]["bay_hood"] = dict(
        kind="canopy", at=[center - 0.92, a], width=1.84, depth=0.58,
        z=2.55, rise=0.21, skin=cfg["finishes"]["roof"], fascia=cfg["finishes"]["trim"],
        brackets=True)
    cfg["decisions"]["bays"] += 1
    _trim(cfg, room)
    cfg["courses"]["bay_base"] = dict(
        finish="cast", boxes=[[x, a - 0.022, room["z"], r, a, -0.068],
                              [x - 0.022, a, room["z"], x, y, -0.068],
                              [r, a, room["z"], r + 0.022, y, -0.068]])
    cfg["volumes"].append(room)


def _upper(site, cfg):
    """Project just the upper window and its shutters, leaving the door below."""
    house = _host(cfg)
    left, y, r, _ = house["box"]
    x = (left + r) / 2
    porch = cfg["attachments"].pop("porch", {})
    require(cfg["evidence"].get("supplemental", {}).get("projection") == "right"
            and cfg["evidence"]["observed"].get("porch") == "full"
            and porch.get("kind") == "canopy" and porch["at"][1] == y
            and porch["depth"] >= 2.1 and abs(porch["at"][0] + porch["width"] - r) < 0.05,
            "Need an observed right bay and a deep full-width cover")
    l, front = porch["at"][0], y - porch["depth"]
    a = round(y - min(0.76, porch["depth"] * 0.19), 3)
    _clear(site, cfg, sh.box(x, a, r, y))
    pitch = porch["rise"] / porch["depth"]
    bottom = round(porch["z"] + pitch * (a - front), 4)
    cfg["wing_canopy"] = dict(
        outline=[[l, front], [r, front], [r, a], [x, a], [x, y], [l, y]],
        z=porch["z"], front=front, pitch=pitch, skin=porch["skin"], trim=porch["fascia"])
    beams = cfg["courses"].get("beam", {}).get("boxes", [])
    require(len(beams) == 1, "Need a single porch beam")
    beams[0][5] = porch["z"] + (beams[0][4] - front) * pitch + 0.008
    rows = house["walls"]["front"]
    upper = [row for row in rows if row["use"] == "sash" and row["z"] > bottom
             and min(massing.stations(row)) > x]
    require(len(upper) == 1 and upper[0]["z"] > bottom + 0.26,
            "Need one clear upper window or window group above the porch")
    rows.remove(upper[0])
    require(all(c["station"] + c["width"] / 2 + 0.12 < x or c["top"] < bottom - 0.24
                for c in massing.expand(rows, cfg["patterns"]).values()),
            "Bay would cover an existing opening")
    require(all(x + 0.20 < c["station"] - c["width"] / 2 and
                c["station"] + c["width"] / 2 < r - 0.20
                for c in massing.expand(upper, cfg["patterns"]).values()),
            "Opening would crowd a corner of the projecting bay")
    for s in cfg["attachments"].values():
        if s["kind"] == "board_shutter" and s["at"][1] == y and s["z"] > bottom:
            if s["at"][0] > x:
                require(s["at"][0] + s["width"] < r, "Shutter outside upper bay")
                s["at"][1] = a
            else:
                require(s["at"][0] + s["width"] < x, "Shutter crosses the bay")
    room = dict(id="front_bay", box=[x, a, r, y], z=bottom, top=house["top"],
                levels=1, walls={"front": upper})
    cfg["courses"]["bay_soffit"] = dict(
        finish=cfg["finishes"]["trim"], boxes=[[x, a, bottom - 0.105, r, y, bottom]])
    _trim(cfg, room)
    cfg["volumes"].append(room)


def _compound(site, cfg, cue, omit):
    house = _host(cfg)
    roof = cfg["roofs"]["house"]
    spec = roof["shape"]
    require(roof["box"] == house["box"] and house["top"] == roof["eave"]
            and not cfg.get("peaks") and "front_peak" not in cfg["attachments"]
            and set(spec) <= {"kind", "rise", "axis", "ridge", "flush", "overhang"},
            "Preserve the existing roof and roof features")
    room = cfg["volumes"][-1]
    x, a, r, y = room["box"]
    l, _, _, b = house["box"]
    walls = [[l, y], [x, y], [x, a], [r, a], [r, b], [l, b]]
    obstacles = plan.obstacles(site, omit)
    if cue == ROOM:
        require(spec["kind"] == "gable" and spec["axis"] == "x",
                "A cross gable needs a transverse ridge")
        # streetside.canopy projects farther than the gable overhang. Its
        # fascia also extends past both ends of the sheet at the leading edge.
        hood = cfg["attachments"]["bay_hood"]
        left, back = hood["at"]
        right, front = left + hood["width"], back - hood["depth"]
        cover = sh.box(left, front, right, back)
        lip = sh.box(left - 0.025, front - 0.024, right + 0.025, front + 0.045)
        require(not (cover | lip).intersects(obstacles),
                "Bay hood would enter a neighboring outline")
        spec["flush"] = [k for k in spec.get("flush", []) if k not in ("front", "right")]
        # The wing's scan falls outside the main survey. Estimate the
        # crest from high samples where it meets the front pitch.
        levels = sorted(z - house["top"] for u, v, z in site.get("roof_points", ())
                        if x < u < r and y <= v < y + 2.5
                        and 0.2 < z - house["top"] < spec["rise"])
        rise = levels[round(0.9 * (len(levels) - 1))] if len(levels) >= 7 else 0.66 * (r - x)
        rise = round(min(spec["rise"] - 0.14, 0.82 * (r - x), rise), 3)
        require(rise > 0.43 * (r - x), "Too little rise for a steep cross gable")
    else:
        require(spec["kind"] == "hip", "Need a matching hip above the upper bay")
        rise = None
    ring = planes.outline(walls, spec["overhang"], set(spec["flush"]))
    require(not sh.Polygon(ring).intersects(obstacles),
            "Joined roof would enter a neighboring outline")
    cfg["wing_roof"] = dict(outline=walls, cross_rise=rise)


def adjust(site, record, hints):
    """Leave inherited choices intact on a declined or repeated request."""
    cfg = deepcopy(record)
    if cfg.get("hold") or "front_wing" not in hints:
        return cfg
    require(cfg["evidence"]["id"] == site["id"], "Survey and description differ")
    choices = cfg["decisions"].setdefault("combinations", {})
    if "front_wing" in choices:
        return cfg
    cue = hints["front_wing"]
    outcome = dict(cue=cue, applied=True, consumed_ids=[])
    try:
        require(cue in (RETURN, ROOM, UPPER), "Unknown front wing combination")
        require(cfg["decisions"].get("entrance_side") == "front",
                "Need a resolved front approach")
        if cue == UPPER:
            _upper(site, cfg)
            outcome["estimate"] = "Upper bay and stepped hip over a recessed porch"
        else:
            part, fit, iou = _linked(site, cfg, cue)
            _clear(site, cfg, fit, part["id"])
            outcome.update(consumed_ids=[part["id"]], outline_iou=iou,
                           linked_eave_m=part["eave"])
            if cue == RETURN:
                _deck(cfg, site, fit)
                outcome["estimate"] = "Open porch return from low strip and linked L"
            else:
                _room(site, cfg, fit)
                outcome["estimate"] = "Two-story bay with a paired upper sash and hood"
        if cue != RETURN:
            massing.check(cfg["volumes"])
            _compound(site, cfg, cue, next(iter(outcome["consumed_ids"]), None))
        choices["front_wing"] = outcome
    except (ValueError, sh.errors.GEOSException) as exc:
        cfg = deepcopy(record)
        cfg["decisions"].setdefault("combinations", {})["front_wing"] = dict(
            cue=cue, applied=False, reason=str(exc))
    return cfg


def ownership(site, record, principals, sources):
    """Apply all existing parent, address, fallback and protected-batch guards."""
    owners = residual.ownership(site, record, principals, sources)
    decision = record["decisions"].get("combinations", {}).get("front_wing", {})
    claimed = decision.get("consumed_ids", [])
    cue = decision.get("cue")
    if not decision.get("applied") or cue not in (ROOM, RETURN):
        require(not claimed, "Unfitted wing cannot consume a part")
        return owners
    part, fit, iou = _linked(site, record, cue)
    require(claimed == [part["id"]] and decision.get("outline_iou") == iou
            and decision.get("linked_eave_m") == part["eave"],
            "Linked wing differs from fitted evidence")
    if cue == ROOM:
        matches = [v for v in record["volumes"] if v["id"] == "front_bay"]
        require(len(matches) == 1 and tuple(matches[0]["box"]) == fit.bounds
                and matches[0].get("walls", {}).get("front") and "wing_roof" in record,
                "Missing replacement room or roof")
    else:
        outline = record.get("wing_canopy", {}).get("outline", [])
        decks = sh.union_all([sh.box(x, y, r, b)
                              for x, y, _, r, b, _ in record["courses"]["deck"]["boxes"]])
        require(outline and sh.Polygon(outline).covers(fit)
                and decks.intersection(fit).area >= 0.68 * fit.area,
                "Missing replacement deck or roof")
    owners.update(residual.ownership(site, {"decisions": {"porch_id": part["id"]}},
                                     principals, sources))
    return owners


def roof(f, cfg, name):
    """Intersect both pitches on a single L footprint before building the rim."""
    if name != "house" or "wing_roof" not in cfg:
        return False
    extra = cfg["wing_roof"]
    host = cfg["roofs"][name]
    box, eave, spec = host["box"], host["eave"], host["shape"].copy()
    walls, flush = extra["outline"], set(spec["flush"])
    ring = planes.outline(walls, spec["overhang"], flush)
    if spec["kind"] == "gable":
        _, _, groups, _, _ = urban_roofs._slopes(box, spec, flush)
        center = (walls[2][0] + walls[3][0]) / 2
        cross = [urban_roofs._line(0, ring[i][0], center, extra["cross_rise"]) for i in (2, 3)]
        # The shared far pitch prevents the wing reappearing behind the ridge.
        groups.append([*cross, groups[0][1]])
    else:
        host_ring = planes.outline(roofs._bounds(box), spec["overhang"], flush)
        main = roofs._hip(host_ring, spec)
        slope = main[0][1]
        # Both hips share a right eave, pitch and rear limit.
        groups = [main, [planes._x(ring[2][0], planes.SEAT, slope), main[1],
                         planes._y(ring[2][1], planes.SEAT, slope), main[3]]]
    cells = [(tri, (planes.SEAT, 0, 0)) for tri in sites._triangles(ring)]
    for group in groups:
        cells = list(planes.overlay(cells, group))
    tag = "roof/" + name
    urban_roofs._rim(f, tag, eave, spec, flush, walls, ring, groups, cells)
    finish = f.mat["roof"]
    faces = [form_parts.roof_face([(*p, eave + planes.value(slope, p)) for p in poly], finish)
             for poly, slope in cells]
    urban_roofs._mesh(f, tag + "/skin", faces, {"iron": finish}, True)
    crest = eave + spec["rise"]
    spec.update(tag=tag, box=box, eave=eave, top=crest, peak=crest, **extra)
    f.design.setdefault("roofs", []).append(spec)
    return True


def add(f, cfg):
    """Close the stepped canopy with a continuous slope, underside and fascia."""
    sheet = cfg.get("wing_canopy")
    if not sheet:
        return
    outline, skin = sheet["outline"], sheet["skin"]

    def point(p, dz=0):
        return (*p, sheet["z"] + (p[1] - sheet["front"]) * sheet["pitch"] + dz)

    faces = []
    for tri in sites._triangles(outline):
        faces.append(form_parts.roof_face([point(p, 0.12) for p in tri], skin))
        faces.append(form_parts.face("trim", [point(p) for p in reversed(tri)]))
    for a, b in edges(outline):
        faces.append(form_parts.face("trim", [point(a), point(b), point(b, 0.12), point(a, 0.12)]))
    urban_roofs._mesh(f, "attachment/porch/cover", faces, {"iron": skin, "trim": sheet["trim"]})
