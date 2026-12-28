"""Matched, offline local renders of changes only. Keep original frames for identical pairs."""

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "manhattan2"))
import views

views.OUT = views.r.M = views.r.ROLL / "Manhattan3"

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=("test", "extra", "studies", "transfer"))
    parser.add_argument(
        "angles", nargs="+", choices=("front", "angle", "entry", "roof")
    )
    parser.add_argument("--sites", nargs="+")
    parser.add_argument("--folder", default="frames")
    parser.add_argument("--new-only", action="store_true")
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--width", type=int, default=1080)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not args.sites and args.group == "test":
        args.sites = [
            p.stem
            for p in (views.OUT / args.group).glob("*.json")
            if views.r.load(p)["audit"]["changed"]
        ]
        if not args.sites:
            raise SystemExit("No changed comparisons to draw")
    views.make(args)
