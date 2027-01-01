"""Collect stationary benchmarks on the verified R18.5 installation."""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r15/gtx"))
import rhi
import measure as m

PROFILE = "minimal80"
EFFECTS = "both"
SITES = [("citya", "Lafayette", 300), ("citya", "Lafayette", 410),
         ("first", "Glide", 220), ("first", "Glide", 400),
         ("citya", "City", 384), ("walka", "WilliamWalk", 354)]
NAMES = {"citya": [f"MS0{i}" for i in range(1, 7)] + ["Skyline"],
         "static": [f"{route}-{tick}" for _, route, tick in SITES], **m.TOURS}
NAMES["cityb"] = NAMES["citya"]


def schedules(native):
    source = m.schedules(False, 0, r16="day")
    base = source if native else rhi.launcher_plans(PROFILE, EFFECTS)
    plans = {k: {"Square": base[k]["Square"]} for k in ("citya", "cityb")}
    plans.update({k: {"Outside": base[k]["Outside"]} for k in m.TOURS})
    square = base["citya"]["Square"]
    prefix, _ = square["commands"].split(",44:BugItGo ", 1)
    cuts = []
    for i, (batch, route, tick) in enumerate(SITES):
        (pose,) = [cmd.split(":", 1)[1] for cmd in source[batch][route]["commands"].split(",")
                   if cmd.startswith(f"{tick}:BugItGo ")]
        cuts.append(f"{44 + 180*i}:{pose}")
    spans = square["score"][:len(cuts)]
    plans["static"] = {"Static": dict(square, commands=",".join([prefix, *cuts]),
                                      score=spans, frames=spans[-1][1]+16)}
    return plans


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--host", required=True)
    parser.add_argument("--replace", help="Reuse the installation from this verified launcher label")
    parser.add_argument("--static-only", action="store_true", help="Only collect the six additional launcher poses")
    parser.add_argument("--reference-4090", action="store_true")
    args = parser.parse_args(argv)
    if not all(re.fullmatch("[a-z][a-z0-9]{0,4}", k) for k in (args.label, args.replace or "empty")):
        parser.error("Use short lowercase run labels")
    if args.native and (args.static_only or not args.replace):
        parser.error("Native requires --replace with a launcher installation and all five batches")
    plans = schedules(args.native)
    if args.static_only:
        plans = {"static": plans["static"]}
    root = m.SCRATCH / args.label
    options = {} if args.replace else dict(prepare=rhi.prepare, bench=root / "bench.ps1")
    m.launch(root, args.label, args.host, args.replace, plans, bool(args.replace),
             reference_4090=args.reference_4090, native_day=args.native, **options)


if __name__ == "__main__":
    main()
