"""Check the transferred capture set and pool elapsed frame times by route."""

import csv
import hashlib
import json
import math
import re
import sys
from statistics import median

from routes import OUT, REGIONAL, batches

sys.path.insert(0, str(REGIONAL / "buildings"))
from runtime.results import SETTINGS, check_log

BUDGET = 1000 / 60
LIMIT = 1000 / 30
COLUMNS = {
    "ms": "FrameTime",
    "gpu": "GPUTime",
    "tsr": "GPU/TemporalSuperResolution",
    "ram": "PhysicalUsedMB",
    "vram": "GPUMem/LocalUsedMB",
    "budget": "GPUMem/LocalBudgetMB",
    "gt": "GameThreadTime",
    "rt": "RenderThreadTime",
    "calls": "RHI/DrawCalls",
    "base": "GPU/Basepass",
    "depth": "GPU/Prepass",
    "shadow": "GPU/ShadowDepths",
    "adds": "LevelStreamingDetail/AddToWorldLevelCompleteCount",
    "removes": "LevelStreamingDetail/RemoveFromWorldLevelCompleteCount",
}
OPTIONAL = {"adds", "removes", "vram", "budget"}


def check_camera(rows, header, plan):
    """View is on the row after the command. Validate turns, holds and warm-up too."""
    if (
        "CsvExecCommand : FOV 78#" not in rows[27][0]
        or "CsvExecCommand : Ghost#" not in rows[32][0]
    ):
        raise ValueError("Missing FOV or camera mode")
    moves = {
        int(s.split(":")[0]): list(map(float, s.split()[1:]))
        for s in plan.get("timeline", plan["commands"]).split(",")
        if ":BugItGo " in s
    }
    idx = [
        header.index("View/" + v + a) for v in ("Pos", "Forward", "Up") for a in "XYZ"
    ]
    for i in range(min(moves), len(rows)):
        if i in moves:
            x, y, z, pitch, yaw, roll = moves[i]
            p, a = math.radians(pitch), math.radians(yaw)
            fwd = (math.cos(p) * math.cos(a), math.cos(p) * math.sin(a), math.sin(p))
            up = (-math.sin(p) * math.cos(a), -math.sin(p) * math.sin(a), math.cos(p))
        v = [float(rows[i][j]) for j in idx]
        if not (
            math.dist(v[:3], (x, y, z + 64)) < 5
            and math.dist(v[3:6], fwd) < 0.001
            and math.dist(v[6:], up) < 0.001
            and roll == 0
        ):
            raise ValueError(f"camera mismatch at row {i}")


def read(batch, name, plan, seen):
    path = OUT / batch / name
    with path.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as stream:
        initial, *rows, header, footer = [row for row in csv.reader(stream) if row]
    if not (
        len(rows) == plan["frames"]
        and initial[0] == "EVENTS"
        and initial == header[: len(initial)]
        and footer[:2] == ["[HasHeaderRowAtEnd]", "1"]
        and all(len(initial) <= len(r) <= len(header) for r in rows)
    ):
        raise ValueError(f"Incomplete capture or inconsistent headers in {path}")
    meta = {}
    for key, value in zip(footer[::2], footer[1::2]):
        if key == "[commandline]":
            break
        meta[key.strip("[]")] = value
    for key, value in SETTINGS.items():
        if meta.get(key) != value:
            raise ValueError(f"Unexpected {key} in {path}")
    if (
        meta.get("csvmaxfilebytesreached", "0") != "0"
        or not meta["csvid"]
        or meta["csvid"] in seen
    ):
        raise ValueError(f"Bad capture id or truncated file in {path}")
    seen.add(meta["csvid"])
    log = path.with_suffix(".log").read_text(encoding="utf-8-sig")
    check_log(log, f"{batch}_{name}", meta["csvid"])
    if re.search(
        r"Couldn.t find file for package|Missing dependency|Failed to load /Game/",
        log,
        re.IGNORECASE,
    ):
        raise ValueError(f"Missing dependencies in {path}")
    check_camera(rows, header, plan)
    data = []
    for key, label in COLUMNS.items():
        if header.count(label) != 1 and not (label not in header and key in OPTIONAL):
            raise ValueError(f"Missing or ambiguous {label}")
    indices = {k: header.index(v) for k, v in COLUMNS.items() if v in header}
    for i, row in enumerate(rows):
        record = {
            k: float(row[j]) for k, j in indices.items() if j < len(row) and row[j]
        }
        if any(not math.isfinite(x) or x < 0 for x in record.values()):
            raise ValueError(f"Invalid number in {path}")
        if any(a <= i < b for a, b in plan["score"]):
            for key in COLUMNS.keys() - OPTIONAL:
                if record.get(key, 0) <= 0:
                    raise ValueError(f"Missing or zero {key} in {path}, row {i}")
        data.append(record)
    return (
        data,
        log.count("Streaming performance changed:"),
        (meta["engineversion"], meta["gpudriver"]),
    )


def pool(data):
    def samples(k):
        return [r[k] for r in data if k in r]

    ms = sorted(samples("ms"))
    n = len(ms)
    if n != len(data):
        raise ValueError("Missing frame timing")
    usage = [r["vram"] for r in data if r.get("budget", 0) > 0 and r.get("vram", 0) > 0]
    adds = samples("adds")
    return dict(
        n=n,
        fps=1000 * n / math.fsum(ms),
        median=median(ms),
        p95=ms[math.ceil(0.95 * n) - 1],
        p99=ms[math.ceil(0.99 * n) - 1],
        worst=ms[-1],
        late=sum(t > BUDGET for t in ms),
        excess=sum(max(0, t - BUDGET) for t in ms),
        over25=sum(t > 25 for t in ms),
        over33=sum(t > LIMIT for t in ms),
        adds=sum(adds) if len(adds) == n else None,
        addSamples=len(adds),
        removeSamples=len(samples("removes")),
        peakRAM=max(samples("ram")),
        peakVRAM=max(usage, default=None),
        missingVRAM=n - len(usage),
        **{
            key: median(samples(key))
            for key in ("gpu", "gt", "rt", "tsr", "calls", "base", "depth", "shadow")
        },
    )


def analyze(picks):
    seen, versions, aggregate, total = set(), set(), {}, []
    manifest = (OUT / "package_files.json").read_bytes()
    expected = hashlib.sha256(manifest).hexdigest().upper()
    digest = hashlib.sha256(
        json.dumps(json.loads(manifest), sort_keys=True, separators=(",", ":")).encode()
    )
    if digest.hexdigest() != json.loads((OUT / "inputs.json").read_bytes())["package"]:
        raise ValueError("Package and verified inputs differ")
    recipes = batches()
    for batch in picks or recipes:
        receipt = (OUT / batch / "verified.txt").read_text(encoding="utf-16").strip()
        if receipt != "Verified " + expected:
            raise ValueError("Wrong package receipt")
        for name, plan in recipes[batch].items():
            data, changes, version = read(batch, name, plan, seen)
            versions.add(version)
            total.extend(data)
            scored = [r for a, b in plan["score"] for r in data[a:b]]
            aggregate.setdefault(name, []).extend(scored)
            if name == "Square":
                for index, (a, b) in enumerate(plan["score"], 1):
                    key = f"MS0{index}" if index < 7 else "Skyline"
                    aggregate.setdefault(key, []).extend(data[a:b])
            result = pool(scored)
            print(
                batch,
                name,
                round(result["fps"], 2),
                result["late"],
                "state changes",
                changes,
            )
    if len(versions) != 1:
        raise ValueError("Inconsistent engine or driver")
    print("Engine and driver", versions, "runs", len(seen), "frames", len(total))
    print(
        "Including warm-up",
        max(r.get("ram", 0) for r in total),
        max(r.get("vram", 0) for r in total if r.get("budget", 0) > 0),
        min(r["budget"] for r in total if r.get("budget", 0) > 0),
        "missing memory pairs",
        sum(min(r.get("vram", 0), r.get("budget", 0)) <= 0 for r in total),
    )
    # Count the combined Square capture once. Its seven individual views overlap it.
    aggregate["All"] = [
        r
        for k, rows in aggregate.items()
        if k != "Skyline" and not k.startswith("MS")
        for r in rows
    ]
    for label, names in {
        "Legacy": recipes["first"],
        "Fronts": ["North", "West", "South", "William", "Lee"],
        "Walks": recipes["walka"],
        "Square6": [f"MS0{i}" for i in range(1, 7)],
    }.items():
        if all(k in aggregate for k in names):
            aggregate[label] = [r for k in names for r in aggregate[k]]
    return {k: pool(v) for k, v in aggregate.items()}


if __name__ == "__main__":
    report = analyze(sys.argv[1:])
    print("route", *next(iter(report.values())).keys())
    for k, row in report.items():
        print(k, *(round(n, 2) if n is not None else "-" for n in row.values()))
    (OUT / "scores.json").write_text(json.dumps(report, indent=2, allow_nan=False))
