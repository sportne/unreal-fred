"""One real-time 30 Hz camera pass on each of two existing 12 m walk schedules."""
import argparse
import csv
import json
import math
import re

from metrics import EFFECTS, PROFILE, m, rhi

WALKS = ("WilliamWalk", "TerraceWalk")


def plans():
    base = rhi.launcher_plans(PROFILE, EFFECTS)["walka"]
    walks = {}
    for name in WALKS:
        plan = base[name]
        startup = plan["startup"].replace("t.MaxFPS 0", "t.MaxFPS 30")
        if startup == plan["startup"] or plan["score"] != [[235, 475]]:
            raise ValueError("Review walk timing")
        walks[name] = dict(plan, paced=True, startup=startup)
    return walks


def timing(path, plan, data):
    # Same latency convention as the uncapped walks. The first moving CSV view
    # is at index 234. Its elapsed time is scored at 235, through 474 inclusive.
    (a, b), = plan["score"]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        _, *rows, header, _ = (row for row in csv.reader(stream) if row)
    xyz = [header.index("View/Pos" + axis) for axis in "XYZ"]
    start, end = [[float(rows[i][j]) for j in xyz] for i in (a-2, b-2)]
    distance = math.dist(start[:2], end[:2]) / 100
    if not math.isclose(distance, 12, abs_tol=0.1):
        raise ValueError("Unexpected horizontal walk distance")
    times = sorted(row["ms"] for row in data[a:b])
    seconds = math.fsum(times) / 1000
    return dict(startViewCm=start, endViewCm=end, horizontalM=distance,
                frames=len(times), seconds=seconds, horizontalMPS=distance / seconds,
                p95MS=times[math.ceil(.95 * len(times))-1], worstMS=times[-1],
                over30HzBudget=sum(t > 1000 / 30 for t in times),
                over50MS=sum(t > 50 for t in times), over100MS=sum(t > 100 for t in times))


def score(root, label, walks, reference):
    expected, inputs = m.verify(root)
    tag = label + "walk"
    folder = root / tag
    if (folder / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
        raise ValueError("Wrong package")
    if json.loads((root / (tag + ".json")).read_bytes()) != walks:
        raise ValueError("Schedule changed")
    reader = rhi.reader_for("D3D11", "SM5", PROFILE, paced=True, reference_4090=reference)
    reader.OUT = root
    reader.OPTIONAL = reader.OPTIONAL | {"shadow"}
    seen, versions, results = set(), set(), {}
    for name, plan in walks.items():
        log = folder / (name + ".log")
        text = log.read_text(encoding="utf-8-sig")
        if plan["startup"] not in text or re.findall(r't\.MaxFPS = "([^"]+)"\s+LastSetBy:', text) != ["30"]:
            raise ValueError("Missing launcher profile or limiter")
        rhi.screen.check(text, PROFILE, startup=True)
        rhi.screen.check_effects(text, EFFECTS)
        rhi.check_woodland(text)
        m.check_cascade(log, 0, cells=8)
        data, changes, version = reader.read(tag, name, plan, seen)
        versions.add(version)
        results[name] = dict(timing(folder / (name + ".csv"), plan, data), stateChanges=changes)
    if len(versions) != 1:
        raise ValueError("Engine or driver changed")
    return dict(package=inputs["package"], gpu=reader.SETTINGS["gpu"], version=versions.pop(),
                targetHz=30, targetMPS=1.5, walks=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--host")
    parser.add_argument("--replace", help="Previous launcher label for installed game reuse")
    parser.add_argument("--reference-4090", action="store_true")
    args = parser.parse_args()
    if bool(args.host) != bool(args.replace) or not all(
        re.fullmatch("[a-z][a-z0-9]{0,4}", k) for k in (args.label, args.replace or "local")
    ):
        parser.error("Use short lowercase run labels and supply --host and --replace together")
    root = m.SCRATCH / args.label
    walks = plans()
    if args.host:
        runner = (m.SCRATCH / args.replace / "bench.ps1").read_text(encoding="ascii")
        if any(name not in runner for name in WALKS):
            parser.error("Previous launcher runner lacks paced walk support")
        m.launch(root, args.label, args.host, args.replace, {"walk": walks}, True,
                 reference_4090=args.reference_4090)
    result = json.dumps(score(root, args.label, walks, args.reference_4090), indent=2, allow_nan=False)
    (root / "report.json").write_text(result, encoding="utf8")
    print(result)
