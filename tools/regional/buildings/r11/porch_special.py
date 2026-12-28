"""Three observed R11 entrance covers. Dimensions are estimates in local metres."""

import math

from experiment import grade, local_site, np, require, sh, shape
from fit import Fit, transform
from inspect_fit import OPENINGS, axes, inspect_fit, stock

# isort: split
from assembly import frontage

# fresh_evidence.json identifies the covers on these particular street faces.
# The fresh_cues porch flag controls full decks only.
POST = "VGIN:2317019"
PRINCE = "VGIN:2321587"
CAROLINE = "VGIN:2317086"
CASES = {
    POST: ("Princess Anne St", "canopy", True, "cantilever"),
    PRINCE: ("Prince Edward St", "roof", "keep", "bracketed gable"),
    CAROLINE: ("Caroline St", "dark_door", True, "columned portico"),
}


def _cover(h, u, y, span):
    z = h.deck
    if h.site == POST:
        # Retain a shadow line below the deep cream fascia and a metal drip edge.
        require(18 < span < 22, "unexpected hall width")
        width = span - 0.36
        a = u - width / 2
        h.box("canopy/soffit", (a + 0.09, y - 2.12, z + 2.94), (width - 0.18, 2.13, 0.10), "iron")
        h.box("canopy/band", (a, y - 2.24, z + 3.04), (width, 2.25, 0.62), "cream")
        h.box("canopy/cap", (a - 0.04, y - 2.28, z + 3.66), (width + 0.08, 2.29, 0.07), "iron")
        return []
    if h.site == PRINCE:
        # Follow the existing inferred door despite its offset from facade center.
        h.gable(
            "canopy/gable",
            (u - 0.95, y - 1),
            0,
            1.90,
            1,
            z + 2.73,
            z + 3.29,
            vent=False,
            overhang=0.12,
        )
        h.box("canopy/tie", (u - 0.95, y - 1, z + 2.55), (1.90, 1.01, 0.18))
        for j, x in enumerate((u - 0.83, u + 0.83)):
            h.box(f"canopy/bracket/{j}", (x - 0.08, y - 0.30, z + 2.12), (0.16, 0.31, 0.43))
            h.box(f"canopy/knee/{j}", (x - 0.085, y - 0.62, z + 2.39), (0.17, 0.32, 0.16))
        return []
    # Separate stone feet flank the existing landing. The post capitals reach
    # the underside of the stock beam 21 cm below the roof origin.
    h.place("porch/roof", "r9_porch_roof", (u - 1.38, y - 1.28, z + 2.91), (2.76, 1.29, 1))
    posts = [u - 1.05, u + 1.05]
    for j, x in enumerate(posts):
        h.base(f"porch/pier/{j}", x - 0.18, y - 1.36, 0.36, 0.36)
        h.place(f"porch/post/{j}", "r9_post", (x, y - 1.18, z), (1.20, 1.20, 2.70 / 2.4))
    return posts


def _fit(record, result, rows, street):
    plan, entry = record["plan"], result["entry"]
    access = plan["access"]
    dest = frontage(plan)[1]
    require(
        access["mode"] == "road"
        and access.get("road") == street
        and dest is not None
        and plan["front"] not in plan.get("suppress", []),
        "unverified street face",
    )
    u, y = entry["door_u"], entry["door_y"]
    h = Fit(plan, plan["front"], entry["finish"], entry["deck"], entry["footing"], [], ())
    doors = [p for p in rows if p["mesh"] == "fitted_door"]
    require(len(doors) == 1, "expected one street door")
    door = doors[0]
    anchor = transform((u, y, entry["threshold"]), h.origin, h.angle)
    require(
        math.dist(anchor, door["loc"]) < 0.001
        and abs(math.remainder(h.angle - door["yaw"], 360)) < 0.001,
        "door off frontage",
    )
    root = door["id"].split("/opening/")[0]
    wall = next((p for p in rows if p["id"] == root + "/panel/0/0"), None)
    require(wall is not None, "missing wall")
    if h.site == POST:
        require(
            sum(p["mesh"] == "r9_display" and p["id"].startswith(root + "/opening/") for p in rows)
            == 4,
            "expected five hall bays",
        )
    posts = _cover(h, u, y, wall["scale"][0])
    kept = [p for p in rows if p["id"] != h.site + "/entry/hood"]

    def bounds(p):
        points = stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"]
        local = ((points - door["loc"]) @ axes(door).T).reshape(-1, 3)
        return local.min(0), local.max(0)

    pieces = [bounds(p) for p in h.items.values()]
    lo, hi = np.min([a for a, b in pieces], 0), np.max([b for a, b in pieces], 0)
    start = bounds(wall)[0][0]
    require(start < lo[0] and hi[0] < start + wall["scale"][0], "outside wall")
    _, neighbors = local_site(record)
    blocked = sh.Polygon(result["mass"]["outline"]).union(neighbors)
    reach = sh.box(u + lo[0] - 0.03, y + lo[1] - 0.03, u + hi[0] + 0.03, y - 0.001)
    require(reach.bounds[1] - dest[1] >= 2.5 and blocked.disjoint(reach), "obstructed projection")
    # Include the whole casing, capital and upper sill in elevation, even
    # outside the two-metre aperture sweep used by inspect_fit.
    for p in kept:
        if p["mesh"] not in OPENINGS and "/roof/" not in p["id"]:
            continue
        a, b = bounds(p)
        dims = [0, 2] if p["id"].startswith(root + "/opening/") else [0, 1, 2]
        for left, right in pieces:
            require(
                np.any(b[dims] + 0.025 < left[dims]) or np.any(right[dims] + 0.025 < a[dims]),
                "cover meets casing or roof",
            )
    proposal = kept + list(h.items.values())
    checks = inspect_fit(proposal, shape(record["neighbors"]), grade)
    flags = checks["issues"] + checks["warnings"]
    require(not flags, ", ".join(flags))
    return proposal, posts, round(float(-lo[1]), 3)


def add_special(record, result, rows, cue):
    """Return the unmodified draft whenever a cover is unsupported or blocked."""
    entry = result.get("entry", {})
    case = CASES.get(record["plan"]["id"])
    if not case or cue.get("porch") or cue.get(case[1]) != case[2]:
        return rows, entry, {"status": "no cue"}
    if entry.get("porch") or entry.get("canopy"):
        return rows, entry, {"status": "existing"}
    street, _, _, kind = case
    try:
        require(entry and rows and not result.get("issues"), "held input")
        proposal, posts, depth = _fit(record, result, rows, street)
    except ValueError as exc:
        return rows, entry, {"status": "held", "reason": str(exc)}
    updated = dict(
        entry,
        canopy=True,
        canopy_depth=depth,
        posts=posts,
        porch_basis=f"observed {kind}, estimated extent over retained stoop",
    )
    return (
        proposal,
        updated,
        {
            "status": "added",
            "kind": kind,
            "depth": depth,
            "posts": len(posts),
            "route": "check in scene",
        },
    )
