"""Offline review of street-facing roll-ups. Run python -B garage_check.py GZ HA.

Use --all to scan earlier two-letter blocks. A warning means a service
opening faces a street within the requested distance and the first 2.5 m
cross at least 0.5 m of planted lawn. Check angled drives and gravel before
changing a site. This does not test vehicle routing.
"""

import argparse
import re
import sys
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from expansion.public import GRID, np, sh


def bays(fronts):
    for owner, design in fronts.PLANS.items():
        if not (getattr(design, "garage", False) or getattr(design, "service_bays", ())):
            continue
        for panel in fronts.panels(f"VGIN:{owner}"):
            edge, bay, floor = panel.indices
            selected = (design.garage and edge == design.front) or (
                edge, bay
            ) in design.service_bays
            # fronts.Block.facade emits service leaves as 2.62 m HousePanes.
            if selected and not floor and panel.mat == "HousePane" and abs(panel.h - 2.62) < 0.001:
                yield owner, panel


def screen(code, reach=22):
    prefix = "expansion." + code.lower()
    fronts = import_module(prefix + "fronts")
    public = import_module(prefix + "public")
    boundary = sh.transform(public.district().boundary, lambda xy: xy @ GRID.T)
    hard = sh.union_all([*public.yards().values(), *public.walks().values()]).buffer(0.2)
    lawn = None
    for owner, panel in bays(fronts):
        start = panel.pt(0, 0, panel.depth)[:2] @ GRID.T
        normal = panel.n @ GRID.T
        ray = sh.LineString([start, start + normal * reach])
        street = ray.intersection(boundary)
        if street.is_empty:
            continue
        distance = sh.Point(start).distance(street)
        approach = sh.LineString([start + normal * d for d in (0.2, 1.0, 2.5)])
        if hard.covers(approach):
            continue
        if lawn is None:
            planting = import_module(prefix + "plants")
            lawn = sh.union_all([a for _, a, *_ in planting.group.lawns()])
        grass = approach.intersection(lawn).length
        if grass < 0.5:
            continue
        rise = max(
            panel.origin[2] - fronts.group.grade(panel, side * panel.w, panel.depth + 0.06)
            for side in (-0.45, 0.45)
        )
        yield (
            f"{code} {owner} {panel.indices[:2]} at {start.round(2).tolist()} "
            f"street {distance:.1f} m, turf {grass:.2f} m, high sill {rise:.2f} m"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blocks", nargs="*", type=str.upper)
    parser.add_argument("--reach", type=float, default=22, help="maximum metres to street centerline")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    codes = args.blocks
    if args.all:
        codes = sorted(
            path.stem[:-6].upper()
            for path in HERE.glob("??fronts.py")
            if re.search(r"garage\s*=\s*True|service_bays\s*=", path.read_text(encoding="utf8"))
        )
    if not codes:
        parser.error("Provide block codes or --all")
    for code in codes:
        for warning in screen(code, args.reach):
            print(warning, flush=True)
