"""Rescore matched DX11 day captures under Saved/R15/gtx and write Saved/R185/paired.*."""
import argparse
import csv
import json
import re
from collections import defaultdict
from statistics import median

from still import PROFILE, EFFECTS, NAMES, m, rhi, schedules

FIELDS = "n fps p95 p99 worst late gt rt gpu peakVRAM missingVRAM".split()


def matched_plans():
    plans = schedules(False), schedules(True)
    for batch, routes in plans[0].items():
        for name, plan in routes.items():
            native = plans[1][batch][name]
            cuts = [[cmd for cmd in p["commands"].split(",") if ":BugItGo " in cmd]
                    for p in (plan, native)]
            if cuts[0] != cuts[1] or any(plan[k] != native[k] for k in ("frames", "score")):
                raise ValueError(f"Unmatched holds in {batch}/{name}")
    return plans


def evidence(path, plan, seen):
    """Follow read_flight's convention. The elapsed sample follows the CSV event."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        _, *rows, header, footer = (row for row in csv.reader(stream) if row)
    meta = {}
    for key, value in zip(footer[::2], footer[1::2]):
        if key == "[commandline]":
            break
        meta[key.strip("[]")] = value
    identity = meta["csvid"]
    if identity in seen:
        raise ValueError(f"Duplicate capture in {path}")
    seen.add(identity)
    hardware = dict(cpu=meta.get("cpu") or meta.get("cpubrand") or "CPU unreported", gpu=meta["gpu"])
    events = {i: float(rows[i][header.index("FrameTime")])
              for a, b in plan["score"] for i in range(max(1, a), b)
              if "FlushAsyncLoading##" in rows[i-1][0]}
    return hardware, events


def launch_times(path):
    """Engine times on each new process. OS and driver caches remain intact."""
    text = path.read_text(encoding="utf-8-sig")
    (init,) = re.findall(r"LogLoad: \(Engine Initialization\) Total time: ([\d.]+) seconds", text)
    (city,) = re.findall(
        r"LogLoad: Took ([\d.]+) seconds to LoadMap\(/Game/World/Regional/L_RegionalStream\)", text
    )
    return dict(init=float(init), city=float(city))


def score(label, plans, launcher, reference, seen, holds=None):
    reader = (rhi.reader_for("D3D11", "SM5", PROFILE, reference_4090=reference)
              if launcher else m.capture_reader(reference))
    reader.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    groups = defaultdict(list)
    events, stalls, launches = {}, {}, {}
    packages, versions, hosts = set(), set(), []
    for batch, routes in plans.items():
        source = holds if launcher and holds and batch != "static" else label
        reader.OUT = root = m.SCRATCH / source
        expected, inputs = m.verify(root)
        packages.add(inputs["package"])
        tag = source + batch
        if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
            raise ValueError(f"Wrong build in {tag}")
        stored = json.loads((root / (tag + ".json")).read_bytes())
        for name, plan in routes.items():
            if stored[name] != plan:
                raise ValueError(f"Changed stationary schedule in {tag}/{name}")
            key = f"{tag}/{name}"
            log = root / tag / (name + ".log")
            if launcher:
                text = log.read_text(encoding="utf-8-sig")
                rhi.screen.check(text, PROFILE, startup=True)
                rhi.screen.check_effects(text, EFFECTS)
                rhi.check_woodland(text)
                if plan["startup"] not in text:
                    raise ValueError(f"Missing launcher settings in {key}")
            m.check_cascade(log, 0, cells=8)
            data, _, version, confirmed = m.read_flight(tag, plan, set(), reader, launcher, name=name)
            host, flushes = evidence(log.with_suffix(".csv"), plan, seen)
            hosts.append(host)
            versions.add(version)
            launches[key] = launch_times(log)
            if flushes:
                events[key] = flushes
            if confirmed:
                stalls[key] = confirmed
            for site, (a, b) in zip(NAMES[batch], plan["score"], strict=True):
                groups[site].extend(data[a:b])
                groups[name].extend(data[a:b])
                if site.startswith("MS"):
                    groups["Square6"].extend(data[a:b])
                if name != "Outside":
                    groups["Core"].extend(data[a:b])
    if len(packages) != 1 or len(versions) != 1 or any(h != hosts[0] for h in hosts):
        raise ValueError("Mixed packages, drivers, engines or hardware")
    totals = {}
    for key, rows in groups.items():
        pooled = m.score.pool(rows)
        totals[key] = {f: pooled[f] for f in FIELDS}
    return dict(label=label, package=packages.pop(), version=versions.pop(), hardware=hosts[0],
                totals=totals, confirmedStalls=stalls, afterFlushMS=events, launches=launches,
                medianStartup={k: median(v[k] for v in launches.values()) for k in ("init", "city")})


def compare(runs):
    first = next(iter(runs.values()))
    counts = {key: val["n"] for key, val in first["totals"].items()}
    for key, run in runs.items():
        if run["package"] != first["package"] or run["version"][0] != first["version"][0]:
            raise ValueError(f"Package or engine mismatch in {key}")
        if counts != {k: val["n"] for k, val in run["totals"].items()}:
            raise ValueError(f"Unmatched route counts in {key}")
        control = runs[key.split()[0] + " launcher"]
        if any(run[k] != control[k] for k in ("version", "hardware")):
            raise ValueError(f"Hardware or driver changed in {key}")

    lines = ["# Matched stationary DX11 day views", "", f"Package `{first['package']}`", "",
             "Launcher uses GTX settings at 80%. Native uses the day control at 100%. "
             "Both output 1080p. These are whole-system and profile comparisons.", "",
             "FPS uses total elapsed time. Frame percentiles use nearest ranks. Late counts "
             "frames over 1/60 s. Game, render and GPU are medians in ms. Local video memory "
             "peaks use scored samples with positive budgets. Missing counts excluded samples.", ""]
    for name, run in runs.items():
        lines.append(f"- {name} (`{run['label']}`) {run['hardware']['cpu']} / "
                     f"{run['hardware']['gpu']} / {' / '.join(run['version'])}")
        times = run["medianStartup"]
        lines.append(f"  Median process initialization {times['init']:.3f} s, city map load "
                     f"{times['city']:.3f} s across five processes with caches intact.")
    outward = ["Outside", *m.TOURS["outa"]]
    core = ["Core", "Square6"]
    core += [k for k in counts if k not in core + outward]
    for title, routes in (("Stationary core and overlapping subsets", core), ("Separate outward holds", outward)):
        lines += ["", f"## {title}", "",
                  "| Route | Run | Frames | FPS | p95 ms | p99 ms | Worst ms | Late | Game | Render | GPU | MiB | Missing |",
                  "|---|---|" + "---:|" * len(FIELDS)]
        for route in routes:
            for name, run in runs.items():
                row = run["totals"][route]
                values = ["—" if v is None else f"{v:.2f}" if isinstance(v, float) else str(v)
                          for v in (row[k] for k in FIELDS)]
                lines.append("| " + " | ".join([route, name, *values]) + " |")
    lines += ["", "## Streaming evidence", "",
              "All timings retain stalls. Confirmed stalls have matching log and counter evidence. "
              "Other flush events show timing association only. The absence of a marker does not "
              "exclude streaming work. The table includes scored samples only.", "",
              "| Run | Capture | Confirmed stalls | Total ms | Worst ms | Other flush events |",
              "|---|---|---:|---:|---:|---:|"]
    for name, run in runs.items():
        routes = sorted(run["confirmedStalls"].keys() | run["afterFlushMS"].keys())
        if not routes:
            lines.append(f"| {name} | All | 0 | — | — | 0 |")
        for route in routes:
            rows = run["confirmedStalls"].get(route, {})
            other = run["afterFlushMS"].get(route, {}).keys() - rows.keys()
            times = f"{sum(rows.values()):.2f} | {max(rows.values()):.2f}" if rows else "— | —"
            lines.append(f"| {name} | {route} | {len(rows)} | {times} | {len(other)} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("launcher")
    parser.add_argument("native")
    parser.add_argument("--rtx", nargs=2, metavar=("LAUNCHER", "NATIVE"))
    parser.add_argument("--reuse-holds", nargs="+", metavar="LABEL",
                        help="Use earlier Square and Outside launcher holds, one label per system in GTX, RTX order")
    args = parser.parse_args()
    pairs = {"GTX": (args.launcher, args.native)}
    if args.rtx:
        pairs["RTX"] = args.rtx
    if args.reuse_holds and (len(args.reuse_holds) != len(pairs) or
                             not all(re.fullmatch("[a-z][a-z0-9]{0,15}", k) for k in args.reuse_holds)):
        parser.error("Supply one previous launcher label per system")
    holds = dict(zip(pairs, args.reuse_holds or []))
    plans = matched_plans()
    runs, seen = {}, set()
    for host, labels in pairs.items():
        for i, mode in enumerate(("launcher", "native")):
            if not re.fullmatch("[a-z][a-z0-9]{0,15}", labels[i]):
                parser.error("Use run labels, not paths")
            runs[f"{host} {mode}"] = score(labels[i], plans[i], i == 0, host == "RTX", seen, holds.get(host))
    report = compare(runs)
    output = m.SCRATCH.parents[1] / "R185"
    output.mkdir(parents=True, exist_ok=True)
    (output / "paired.json").write_text(json.dumps(runs, indent=2, allow_nan=False), encoding="utf8")
    (output / "paired.md").write_text(report, encoding="utf8")
    print(output)
