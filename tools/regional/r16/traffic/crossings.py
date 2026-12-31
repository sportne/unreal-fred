"""R16C. Fit observed pedestrian crossings and control bars to installed pavement."""
import argparse
import json
from collections import Counter
from pathlib import Path

from network import ADAMS_SKEW, ADAMS_STATION, OUT, np, sh, roads
from cross_geometry import OLD_BARS, Paint, frame, ladder, parallel, stop_line
from shapely.ops import substring


def maury(paint):
    """Follow the observed divider up to either side of Green Street."""
    stops = {r["arm"]: r["station"] for r in paint.rows if r["role"] == "stop"}
    for aid, gap in (("353485s", 6.), ("353486e", 8.5)):
        if aid not in stops:
            continue
        axis, _, _ = paint.approach(aid)
        start, end = stops[aid] + .45, axis.length - gap
        segment = substring(axis, start, end)
        shape = sh.union_all([segment.offset_curve(t).buffer(.055, cap_style="flat")
                              for t in (-.112, .112)])
        faces, issue = paint.fit(aid, shape)
        if issue:
            raise ValueError(f"Maury {aid} divider blocked by {issue}")
        paint.add(aid, "divider", shape, faces, "yellow", station=start, end=end)


def stafford(paint):
    """2025 VGIN. Three lanes in the 10.973 m model leave a narrower hatch."""
    aid = "353324s"
    axis, _, _ = paint.approach(aid)
    # Station west from Stafford. Positive lateral points southeast.
    # Keep 3.0 m on either side of the dash and at least 3.1 m eastbound.
    stations = [14, 25, 37, 50, 77, 86, 94, 105]
    left = [1.23, 1.23, 1.13, .93, .93, .98, 1.12, 1.23]
    right = [1.46, 1.46, 1.74, 2.30, 2.30, 1.96, 1.65, 1.46]

    def point(s, lateral):
        center, _, normal = frame(axis, s)
        return center + lateral * normal

    def stripe(offsets):
        # Include short bends in the road axis through both tapers.
        vertices = np.cumsum(np.linalg.norm(np.diff(axis.coords, axis=0), axis=1))
        samples = sorted(stations + [s for s in vertices if stations[0] < s < stations[-1]])
        points = [point(s, np.interp(s, stations, offsets)) for s in samples]
        return sh.LineString(points).buffer(.064, cap_style="flat")

    lines = [stripe(left), stripe(right)]
    for s in np.arange(41, 87, 6.1):
        a = point(s, np.interp(s, stations, left))
        b = point(s + 1.15, np.interp(s + 1.15, stations, right))
        lines.append(sh.LineString([a, b]).buffer(.17, cap_style="flat"))
    yellow = sh.union_all(lines)
    divider = sh.LineString([point(s, -2.30) for s in np.arange(13., 108.)])
    white = sh.union_all(list(roads.dashes(divider)))
    for role, shape, color in (("island", yellow, "yellow"), ("dashes", white, "white")):
        faces, issue = paint.fit(aid, shape)
        if issue:
            raise ValueError(f"Stafford {role} blocked by {issue}")
        paint.add(aid, role, shape, faces, color)


def crossing(paint, arm, target, pair):
    aid = arm["id"]
    axis = paint.approach(aid)[0]
    skew = ADAMS_SKEW if aid == "353117s" else 0
    proposals = [ADAMS_STATION] if skew else target + np.array([0, .5, -.5, 1., -1., 1.5, -1.5])
    # Keep the two halves aligned across the median and use the reviewed
    # flared and oblique footprint at Amaret.
    if aid in ("353010s", "353123s", "353683e"):
        proposals = [target]
    # Washington's canal trail crosses just before the road splits.
    # Both 2025 crops show the ladder on the south bank. Keep 15 cm
    # beyond its last rung, then require matching grades on both sides.
    setback = 1.25 if aid == "353011e" else 4.
    candidates, reasons = [], Counter()
    for s in proposals:
        if s < 5.5 or s + setback > axis.length:
            reasons["short connector"] += 1
            continue
        if aid in OLD_BARS and s + 2.0 > OLD_BARS[aid]:
            reasons["retained stop line"] += 1
            continue
        shape = (parallel(axis, s, arm["width"]) if pair else
                 ladder(axis, s, arm["width"], skew, split=aid == "353338e", aid=aid))
        faces, issue = paint.fit(aid, shape)
        if issue:
            reasons[issue] += 1
            continue
        access = paint.transitions(aid, s, skew)
        if aid == "353011e" and any(t["step"] is None or abs(t["step"]) > .05 or
                                    t["status"] == "steep verge" for t in access.values()):
            reasons["separated deck, no landing"] += 1
            continue
        if any(abs(t["step"] or 0) > 1 for t in access.values()):
            reasons["separated deck, no landing"] += 1
            continue
        penalties = {"missing landing": 16, "no confirmed walk": 3, "steep verge": 14,
                     "raised curb": 1, "grade change": 1, "driveway": 12, "near flush": 0}
        cost = abs(s - target) + sum(penalties[t["status"]] for t in access.values())
        candidates.append((cost, s, access, shape, faces))
    if not candidates:
        return None, reasons.most_common(1)[0][0]
    cost, station, access, shape, faces = min(candidates, key=lambda r: r[0])
    return paint.add(aid, "crossing", shape, faces, station=station, skew=skew, access=access,
                     style="parallel" if pair else "ladder"), None


def bar(paint, arm, target, after):
    """Keep the bar on the approach side of any old or new crossing."""
    aid = arm["id"]
    axis = paint.approach(aid)[0]
    # VGIN 2025, Prince Edward at Kenmore. The skew puts the right
    # curb well upstream of the node. The line projects to 21.9–22.3 m.
    station = 22.0 if aid == "353082s" else target - .8
    start = max(station, after + 2.25)
    reasons = Counter()
    for s in start + np.array([0, .4, -.4, .8, 1.2, 1.6, 2., 2.4, 2.8, 3.2]):
        if s < 5.5 or s < after + 1.8 or s + 4 > axis.length:
            reasons["short connector"] += 1
            continue
        shape = stop_line(axis, s, arm)
        faces, issue = paint.fit(aid, shape)
        if issue:
            reasons[issue] += 1
            continue
        return paint.add(aid, "stop", shape, faces, station=s), None
    return None, reasons.most_common(1)[0][0]


def inventory(junctions, controls):
    jobs = {}
    lookup = {j["id"]: j for j in junctions}
    for jid, ctl in controls.items():
        j = lookup[jid]
        arms = {a["id"]: a for a in j["arms"]}
        roles = ("crossings", "bars") if "bars" in ctl else ("crossings", "stops", "signals")
        extra = set(ctl.get("stations", {})) | set(ctl.get("parallel", []))
        if not extra <= set(ctl.get("crossings", [])):
            raise ValueError(f"Unrequested crossing overrides at {jid}: {extra}")
        for role in roles:
            for aid in ctl.get(role, []):
                if aid not in arms:
                    raise ValueError(f"Unknown approach {aid} at {jid}")
                jobs.setdefault(aid, set()).add(role)
    for j in junctions:
        for a in j["arms"]:
            aid = a["id"]
            if aid in jobs:
                other = max(b["width"] for b in j["arms"] if b["id"] != aid)
                target = max(7., other / 2 + 2.9)
                yield j, a, target, jobs[aid]


def build(data, controls):
    assert data["fitted"]
    items = data["junctions"]
    paint = Paint(items, roads.sources())
    stafford(paint)
    requests = list(inventory(items, controls))
    previous, skipped = {}, {}
    for j in items:
        for a in j["arms"]:
            old = a["existing_crossings"]
            if old and j["hold"] != "Market Square":
                previous[a["id"]] = [dict(station=s, access=paint.transitions(a["id"], s)) for s in old]
    after = {}
    for j, a, target, roles in requests:
        if "crossings" not in roles:
            continue
        aid = a["id"]
        if j["hold"]:
            issue = j["hold"]
        elif a["existing_crossings"]:
            issue = "retained crossing"
        elif aid == "353117e":
            issue = "shared connector, use 353117s"
        else:
            ctl = controls[j["id"]]
            station = float(ctl.get("stations", {}).get(aid, target))
            pair = aid in ctl.get("parallel", []) and aid != "353117s"
            # Divider stripes on divided roads restart as close as 9 m.
            # Leave space for the stop line ahead of the first dash.
            if "bars" in roles and a["divided"] and aid not in ctl.get("stations", {}):
                station -= 1.1
            row, issue = crossing(paint, a, station, pair)
            if row:
                after[aid] = row["station"] + abs(row["skew"]) * a["width"] / 2
        if issue:
            skipped["crossing_" + aid] = issue
    for j, a, target, roles in requests:
        if not roles.intersection({"stops", "signals", "bars"}):
            continue
        aid = a["id"]
        if j["hold"]:
            issue = j["hold"]
        elif not a["incoming"]:
            issue = "outbound"
        elif aid in OLD_BARS:
            issue = "retained stop line"
        elif a["ramp"] and "bars" not in roles:
            issue = "ramp"
        elif "crossings" in roles and aid not in after and not a["existing_crossings"]:
            issue = "unresolved crossing"
        else:
            last = max([after.get(aid, 0), *a["existing_crossings"]])
            row, issue = bar(paint, a, target, last)
        if issue:
            skipped["stop_" + aid] = issue
    maury(paint)
    report = dict(markings=paint.rows, skipped=skipped, prior=previous,
                  unassigned=data["unassigned_crossings"])
    return report, {color: np.concatenate(t) for color, t in paint.parts.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", type=Path, default=OUT.parent / "controls.json")
    parser.add_argument("--trial", action="store_true", help="write separately from release inputs")
    args = parser.parse_args()
    items = json.loads((OUT / "junctions.json").read_bytes())
    controls = json.loads(args.controls.read_bytes())
    report, meshes = build(items, controls)
    folder = OUT / "trial" if args.trial else OUT
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "paint.npz", **meshes)
    (folder / "markings.json").write_text(json.dumps(report, allow_nan=False, indent=2))
    print(Counter(r["role"] for r in report["markings"]), Counter(report["skipped"].values()))
    print("Triangles", {k: len(v) for k,v in meshes.items()})


if __name__ == "__main__":
    main()
