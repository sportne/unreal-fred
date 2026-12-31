"""Native TSR instance occlusion comparison on six existing daytime schedules."""

import argparse
import json
import re

import distance
import measure as m


ROUTES = {
    "Fast": "flight", "Square": "citya", "WilliamWalk": "walka",
    "TerraceWalk": "walka", "LeeWalk": "walka", "Lafayette": "citya",
}


def plans():
    original = m.schedules(False, 0, r16="day")
    result = {}
    for value, name in enumerate(("off", "on")):
        result[name] = {}
        for route, source in ROUTES.items():
            plan = original[source][route].copy()
            plan["commands"] += (f",10:{distance.OCCLUSION} {value},27:{distance.OCCLUSION}"
                                 f",29:r.CullInstances,30:{distance.GPU_LOD}")
            result[name][route] = plan
    return result


def analyze(root, prefix, batches):
    expected, inputs = m.verify(root)
    seen, versions = set(), set()
    m.score.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    m.score.OUT = root
    results = {}
    for batch, routes in batches.items():
        tag = prefix + batch
        if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
            raise ValueError("Unverified game")
        if json.loads((root / (tag + ".json")).read_bytes()) != routes:
            raise ValueError("Schedule changed")
        core, runs = [], {}
        for name, plan in routes.items():
            log = root / tag / (name + ".log")
            m.check_cascade(log, 0, cells=8)
            distance.check_occlusion(log.read_text(encoding="utf-8-sig"), int(batch == "on"), True)
            if "Fred.Distance" in plan["commands"]:
                distance.verify_status(log.read_text(encoding="utf-8-sig"), plan, "control", 250)
            stalls = {}
            if name == "Fast":
                data, changes, version, stalls = m.read_flight(tag, plan, seen)
            else:
                data, changes, version = m.score.read(tag, name, plan, seen)
            versions.add(version)
            scored = [row for a, b in plan["score"] for row in data[a:b]]
            core.extend(scored)
            runs[name] = dict(m.summarize(scored), stateChanges=changes, stalls=stalls)
            if name == "Square":
                runs["Square6"] = m.summarize(scored[:480])
                runs["Skyline"] = m.summarize(scored[480:])
        runs["Core"] = m.summarize(core)
        for k, run in runs.items():
            print(batch, k, *(round(run[key], 3) for key in ("n", "fps", "gpu", "depth", "p95", "late")))
        results[batch] = runs
    if len(versions) != 1:
        raise ValueError("Mixed versions")
    return dict(inputs=inputs, version=versions.pop(), runs=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--host")
    parser.add_argument("--replace")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--motion-on", action="store_true",
                        help="Only the two 90 m/s routes, enabled, for a staged follow-up")
    args = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,15}", x) for x in (args.label, args.replace or "empty")):
        parser.error("Choose short lowercase alphanumeric labels")
    if args.reuse and not args.replace or args.replace and not args.host:
        parser.error("Reuse requires a previous verified run and host")
    root = m.SCRATCH / args.label
    batches = plans()
    if args.motion_on:
        batches = {"on": {k: batches["on"][k] for k in ("Fast", "Lafayette")}}
        batches["on"]["Lafayette"]["commands"] += (
            ",60:Fred.Distance control 250,215:Fred.Distance.Status,475:Fred.Distance.Status")
    if args.host:
        m.launch(root, args.label, args.host, args.replace, batches, args.reuse)
    report = analyze(root, args.label, batches)
    (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    main()
