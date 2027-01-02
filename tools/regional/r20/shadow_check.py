"""R20H isolated dual-target build and short reference-host shadow checks."""
import argparse
import json
from pathlib import Path

import queue_study as q
from queue_study import dx12, features
import cook_sm6 as cook


def configure():
    root = cook.stage.REPO / "Saved/R20/ShadowTrial"
    cook.ROOT, cook.PROJECT, cook.OUTPUT = root, root/"Project", root/"Stage"
    cook.RECEIPT = root/"verification.json"
    dx12.OUT = root/"Measure"
    dx12.RUNNER = Path(__file__).with_name("renderer.ps1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["cook", "launch", "report"])
    parser.add_argument("--cases", nargs="+", choices=list(q.CASES), default=["vsm"])
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    configure()
    if args.mode == "cook":
        cook.prepare()
        cook.cook()
        return
    if args.mode == "launch":
        features.CASES.update(q.CASES)
        dx12.run(q.trial.HOST, args.cases, args.install, "g",
                 make_plan=lambda case, tag, digest: q.plan(case.name, tag, digest))
    for name in args.cases:
        tag = f"fx{name}g"
        p = json.loads((dx12.OUT/(tag+".json")).read_text())
        print(tag, q.verify(dx12.OUT/tag, p))


if __name__ == "__main__":
    main()
