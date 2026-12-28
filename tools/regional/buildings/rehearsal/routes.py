"""M9 matched UE stills and GTX routes, derived from the locked block and R2 grades.

The 5 names consumed by the M7 scorer are slot names. See ROUTES below.
All 34 sites get a camera even if they keep the existing R8i model.
"""
from pathlib import Path
import json
import math
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from automatic import survey
from automatic.survey import np, sh, world

ROOT = survey.ROLLOUT
WORK = ROOT / "M9"
ROUTES = ("Sidewalk", "West Lafayette", "East Lafayette", "Above the block", "90 m/s approach")


def read(p):
    return json.loads(p.read_bytes())


def look(eye, target):
    # East, north and elevation in metres. BugItGo sets capsule center, not eye.
    x, y, z = eye
    dx, dy, dz = np.array(target) - eye
    yaw = math.degrees(math.atan2(-dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return f"{round(x*100)} {round(-y*100)} {round((z-10)*100)-64} {pitch:.2f} {yaw:.2f} 0"


def elevations(xy):
    pts = np.array(xy)
    frame = {"tiles": [], "frame": {"origin": [0, 0, 0], "right": [1, 0]}}
    bounds = [*(pts.min(0) - 1), *(pts.max(0) + 1)]
    layers = survey._layers(frame, bounds)
    z = survey._heights(np.concatenate(list(layers.values())), pts)
    if not np.isfinite(z).all():
        raise ValueError("Camera outside terrain")
    return z


def plan():
    sites = {s["ref"]: s for s in read(WORK / "sites.json").values()}
    assert set(sites) == {row["ref"] for row in read(HERE / "block.json")["sites"]}
    plans = survey._sources()[0]
    survey_views, pavement, targets = {}, {}, {}
    for ref, s in sites.items():
        if s.get("hold"):
            pt = survey._outline(plans[s["id"]]).centroid
            targets[ref] = (pt.x, pt.y)
            continue
        cx = sum(s["front_span"]) / 2
        z = min(4.45, 0.44 * s["height"])
        aim = world(s, (cx, 0.4, z))
        targets[ref] = aim[:2]
        eye_y = min(s["curb_y"] - 2, -12.8, -0.90 * (s["front_span"][1] + 2))
        survey_views[ref] = (world(s, (cx + 1.8, eye_y, 0))[:2], 1.72, aim)
        pavement[ref] = (world(s, (cx - 5.4, sum(s["walk"]) / 2, 0))[:2],
                         1.66, world(s, (cx, -0.2, 2.2)))
    for group in (survey_views, pavement):
        z = elevations([v[0] for v in group.values()])
        for ref, ground in zip(group, z, strict=True):
            eye, height, target = group[ref]
            group[ref] = look([*eye, ground + height], target)
    for ref in sites.keys() - survey_views.keys():
        x, y = targets[ref]
        z = elevations([(x, y)])[0]
        survey_views[ref] = look([x - 3, y - 14, z + 15], [x, y, z + 2])
    fronts = {ref: survey_views[ref] for ref in sorted(sites)}
    context = {
        "District": look([-531, -807, 227], [-405, -1030, 20]),
        "Willis": look([-563, -1105, 51], [-534, -1165, 19]),
        "Western": look([-547, -1040, 49], [-510, -1077, 23]),
        "Central": look([-459, -969, 58], [-411, -1028, 22]),
        "Eastern": look([-331, -913, 54], [-292, -970, 22]),
        "Behind": look([-348, -1167, 102], [-393, -1016, 20]),
    }
    for ref in ("B05", "B08", "B12", "B15", "B22", "B27", "B29", "B31", "B33", "B34"):
        s = sites[ref]
        cx = sum(s["front_span"]) / 2
        context["Roof" + ref] = look(world(s, (cx+3, -11, 15)), world(s, (cx, 5, 5)))
    ref_cmd = read(ROOT / "R8i/bench/ViewsI.json")["commands"]
    control = {key: pose for pose, key in re.findall(r"BugItGo (.*?),\d+:shot [^,]*?/I(MS\d+)\.png", ref_cmd)}
    if len(control) != 6:
        raise ValueError("Missing Market Square controls")

    # Follow the named public frontage. No inferred turn at the overpass.
    refs = [k for k in sorted(pavement) if sites[k]["street"] == "Lafayette Blvd"]
    def mid(s):
        return world(s, (sum(s["front_span"]) / 2, sum(s["walk"]) / 2, 0))[:2]
    way = np.array([mid(sites[k]) for k in refs])
    along = sh.LineString(way)
    def trail(start, end, setback, advance, inset, height, rise, n=240):
        # Linear interpolation stays on each segment at every grade change.
        station = np.linspace(start, end, n)
        a = sh.get_coordinates(sh.line_interpolate_point(along, station))
        forward = sh.get_coordinates(sh.line_interpolate_point(along, station + 4))
        back = sh.get_coordinates(sh.line_interpolate_point(along, np.maximum(0, station - 4)))
        direction = forward - back
        direction /= np.linalg.norm(direction, axis=1)[:,None]
        toward = direction[:, [1, 0]] * [1, -1]
        eye = a - setback * toward
        aims = a + advance * direction + inset * toward
        z = elevations(eye)
        return [look([*xy, v+height], [*target, v+rise])
                for xy, target, v in zip(eye, aims, z, strict=True)]

    foot = along.project(sh.Point(mid(sites["B14"])))
    runs = [
        trail(foot, foot+12, 0, 8.5, 4, 1.66, 2.56),
        trail(121, 2, 4, -16, 8, 1.85, 3.3),
        trail(along.length-124, along.length-5, 5, 16, 8, 1.85, 3.3),
        trail(6, along.length-6, 23, 32, 12, 39, 4),
    ]
    # From the SE back toward the block, 3 m per simulated tick.
    inbound = []
    for i in range(240):
        x = -390 + (239-i)*1.80
        y = -1020 - (239-i)*2.40
        inbound.append(look([x, y, 104], [x-172, y+230, 3]))
    runs.append(inbound)
    walker = trail(0, along.length-5, 0, 8.4, 5, 1.65, 2.65, 17)
    walk = {f"Look{i:02d}": v for i, v in enumerate(walker, 1)}
    walk.update({f"Entry{k}": pavement[k] for k in ("B02","B03","B05","B09","B13","B18","B24","B25","B28","B31","B32","B33","B34")})
    # The blind sequence never sees these targeted join and stair checks.
    close = {}
    for key, ref, eye, aim in (
        ("PorchEnd", "B05", (11, -4, 3.75), (7.21, 0, 2.6)),
        ("Return", "B05", (8.9, 4.5, 7.3), (7.52, 0, 2.8)),
        ("Eaves", "B33", (-0.2, -4, 8.4), (-0.15, 4.5, 5.6)),
        ("Valley", "B33", (-0.3, 7.3, 14), (-0.3, 5, 5.6)),
        ("FirstPost", "B15", (0.6, -4.7, 1.2), (2, -1, 1)),
        ("LastPost", "B34", (0.2, -4.4, 1.2), (2, -1.6, 1)),
    ):
        close[key] = look(world(sites[ref], eye), world(sites[ref], aim))
    return {"views": {"runtime": True, "poses": fronts, "paths": runs},
            "detail": {"poses": close},
            "street": {"poses": walk}, "pavement": {"poses": pavement},
            "context": {"poses": context}, "control": {"poses": control}}


if __name__ == "__main__":
    data = plan()
    for label, content in data.items():
        for line in content["paths"] if "paths" in content else ():
            if len(line) != 240 or len(set(line)) != 240:
                raise ValueError("Invalid camera motion")
        (WORK / f"{label}.json").write_text(json.dumps(content, indent=2) + "\n")
        print(label, len(content["poses"]), "poses")
