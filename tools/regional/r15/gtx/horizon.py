"""Run or rescore the two-factor horizon screen with the checked GTX launcher."""

import argparse
import json
import math
import re
from collections import defaultdict

import canopy
import measure as m
import rhi


BRACKET = ("control", "woodland", "ground", "both", "control")
ORDERS = {"long": BRACKET + BRACKET[-2::-1], "street": BRACKET}
ROUTES = {"long": ("Lafayette", "Glide"), "street": ("WilliamWalk", "Square")}


def commands(plan, mode):
    yield 60, "Fred.Horizon " + mode
    for start, end in plan["score"]:
        yield start - 16, "Fred.Horizon.Status"
        # Lafayette and WilliamWalk continue moving for several ticks after scoring.
        yield min(end + 12, plan["frames"] - 5), "Fred.Horizon.Status"


def plans():
    day = rhi.launcher_plans(canopy.PROFILE, canopy.EFFECT, woodland=False)
    originals = dict(Lafayette=day["citya"]["Lafayette"], Glide=day["first"]["Glide"],
                     WilliamWalk=day["walka"]["WilliamWalk"], Square=day["citya"]["Square"])
    batches = {}
    for batch, order in ORDERS.items():
        recipes = batches[batch] = {}
        for i, mode in enumerate(order):
            for route in ROUTES[batch]:
                p = originals[route]
                full = p["commands"] + "".join(f",{t}:{cmd}" for t, cmd in commands(p, mode))
                ticks = [int(x.partition(":")[0]) for x in full.split(",")]
                if len(set(ticks)) != len(ticks) or len(full) + len(p["startup"]) > 15500:
                    raise ValueError(f"Command collision or length limit on {route}")
                recipes[f"r{i}{route}"] = dict(p, commands=full)
    return batches


def evidence(text, plan, mode):
    events = re.findall(r'CSVEvent "CsvExecCommand : (Fred\.Horizon[^"]*)" \[Frame (\d+)\]', text)
    expected = [(cmd, str(t)) for t, cmd in commands(plan, mode)]
    if events != expected:
        raise ValueError(f"Missing or mistimed horizon command: {events}")
    checks = re.findall(r"LogFredHorizon: Display: (applied|status) ([^\r\n]+)", text)
    if [phase for phase, _ in checks] != ["applied"] + ["status"] * (len(expected) - 1):
        raise ValueError(f"Unexpected horizon responses: {checks}")
    if any(fields != f"mode={mode} wood=1 ground=1" for _, fields in checks):
        raise ValueError(f"Expected intact {mode} state, got {checks}")
    return [int(tick) for _, tick in events]


def coverage(text, mode, samples):
    """Check independent component readbacks, including disabled treatments."""
    def records(prefix):
        lines = re.findall(re.escape(prefix) + r"([a-zA-Z]+=[^\r\n]+)", text)
        return [dict(item.split("=", 1) for item in line.split()) for line in lines]

    woodland = mode in ("woodland", "both")
    ground = mode in ("ground", "both")
    # Archived trials used the production category but never reported a reason.
    shared = records("LogFredWoodland: Display: ")
    production = [row for row in shared if "reason" in row]
    if production:
        baseline, = production
        if (baseline["reason"] != "disabled" or baseline["enabled"] != "0" or baseline["ok"] != "1"
                or baseline["components"] != "0" or baseline["instances"] != "0"):
            raise ValueError(f"Unexpected production woodland during horizon trial: {baseline}")
    trials = records("LogFredHorizonWoodland: Display: ")
    trials.extend(row for row in shared if "reason" not in row)
    wood, = trials
    if (int(wood["enabled"]) != woodland or wood["ok"] != "1" or wood["instances"] != "337813"
            or wood["components"] != "1597" or not 0 <= float(wood["setup_ms"]) < math.inf
            or any((int(wood[key]) > 0) != woodland for key in ("far", "overlap_cm", "batches"))):
        raise ValueError(f"Unexpected {mode} woodland coverage: {wood}")
    setup = records("LogFredGround: Display: ground prepared ")
    snapshots = records("LogFredGround: Display: ground ")
    if len(setup) != int(ground) or len(snapshots) != samples:
        raise ValueError(f"Incomplete {mode} ground readbacks")
    if ground and (int(setup[0]["assets"]) <= 0 or not 0 <= float(setup[0]["setupMS"]) < math.inf):
        raise ValueError(f"Invalid ground preload: {setup}")
    for state in snapshots:
        before, after = int(state["before"]), int(state["after"])
        counts = [tuple(map(int, state[key].split("/"))) for key in ("terrain", "roads", "city")]
        if (int(state["enabled"]) != ground or state["errors"] != "0"
                or any(not 0 <= changed <= loaded for changed, loaded in counts)
                or bool(sum(changed for changed, loaded in counts)) != ground
                or any(int(state[k]) < 0 for k in ("added", "removed", "switches"))
                or not (before > after > 0 if ground else before == after == 0)):
            raise ValueError(f"Unexpected {mode} ground coverage: {state}")
    return dict(woodland=wood, ground=setup[0] if setup else None, snapshots=snapshots)


def score(label, batches):
    root = m.SCRATCH / label
    manifest, inputs = m.verify(root)
    reader = rhi.reader_for("D3D11", "SM5", canopy.PROFILE)
    reader.OUT = root
    reader.COLUMNS.update(prim="RHI/PrimitivesDrawn", velocityCalls="DrawCall/RenderVelocities",
                          **{k: "GPU/" + k for k in canopy.EXTRA})
    reader.OPTIONAL |= {"shadow", "velocityCalls", *canopy.EXTRA}
    seen, versions, groups, runs = set(), set(), defaultdict(list), {}
    for batch, recipes in batches.items():
        tag = label + batch
        if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + manifest:
            raise ValueError(f"Wrong package in {tag}")
        saved = json.loads((root / (tag + ".json")).read_bytes())
        if list(saved.items()) != list(recipes.items()):
            raise ValueError(f"Schedule changed for {tag}")
        for name, plan in recipes.items():
            mode = ORDERS[batch][int(name[1])]
            route = name[2:]
            log = root / tag / (name + ".log")
            canopy.verify_mode(log, plan, "original", probe=False)
            text = log.read_text(encoding="utf-8-sig")
            checks = evidence(text, plan, mode)
            counts = coverage(text, mode, len(checks))
            data, changes, version = reader.read(tag, name, plan, seen)
            versions.add(version)
            spans = [data[a:b] for a, b in plan["score"]]
            rows = sum(spans, [])
            if any("shadow" not in r or not 0 < r.get("vram", 0) < min(4096, r.get("budget", 0)) for r in rows):
                raise ValueError(f"Missing shadow or video memory budget failure in {tag}/{name}")
            views = dict(zip(canopy.SQUARE[:7], spans, strict=True)) if route == "Square" else {route: rows}
            if route == "Square":
                views["Square6"] = sum(spans[:6], [])
            results = {}
            for view, section in views.items():
                groups[f"{view}/{mode}"].extend(section)
                results[view] = canopy.metrics(section)
                if not view.startswith("MS"):
                    print(name, mode, view, *(round(results[view][k], 2) for k in ("fps", "p95", "late70")),
                          round(results[view]["means"]["gpu"]["ms"], 3), flush=True)
            runs[name] = dict(mode=mode, checks=checks, coverage=counts, stateChanges=changes, views=results)
    if len(versions) != 1 or len(seen) != sum(map(len, batches.values())):
        raise ValueError("Mixed engine or driver versions or incomplete captures")
    return dict(inputs=inputs, version=versions.pop(), captures=len(seen), runs=runs,
                totals={k: canopy.metrics(rows) for k, rows in groups.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--host", help="Run on the dedicated GTX SSH alias, starting with an empty FredPlaytest")
    args = parser.parse_args()
    if not re.fullmatch("[a-z][a-z0-9]{0,4}", args.label):
        parser.error("Use a short lowercase alphanumeric label (five characters maximum)")
    batches = plans()
    if args.host:
        canopy.transfer(args.label, batches, args.host, None, False)
    report = score(args.label, batches)
    (m.SCRATCH / args.label / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False),
                                                       encoding="utf-8")


if __name__ == "__main__":
    main()
