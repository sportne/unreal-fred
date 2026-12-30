"""Offline camera warnings. Run python -B sightline.py DQ DR DS.

Low cameras also use the citywide original footprint inventory. Include
adjacent blocks to test their meshes too. An open porch can trigger a
warning. This does not test foliage or distant subjects.
"""

import argparse
import json
import sys
from functools import cache
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import pair
from expansion.public import GRID, ROOT, np, sh
from expansion.southfronts import TILES
from hanover.building_check import intersections


@cache
def inventory():
    path = ROOT / "Saved/phase4c/references/inventory/buildings.json"
    units = json.loads(path.read_bytes())["units"]
    # Include parts even if their parent belongs to another mesh or block.
    footprints = {
        u["id"]: sh.Polygon(u["footprint_local"])
        for u in units if u["kind"] in ("building", "part")
    }
    return sh.STRtree(list(footprints.values())), list(footprints)


def floor_warnings(code):
    tree, owners = inventory()
    for name, _, x, y, *_, height in pair.ROUTES[code]:
        if height < 10:
            point = sh.Point([x, y] @ GRID)
            for i in tree.query(point, predicate="intersects"):
                yield f"{name} original footprint ({owners[i]})"


def cameras(code):
    ground = import_module("expansion." + pair.groups(code)[1])
    for name, _, x, y, a, b, pitch, height in pair.ROUTES[code]:
        xy = [x, y] @ GRID
        eye = np.r_[xy, ground.surface(xy)[0] + height]
        direction = [a - x, b - y] @ GRID
        axis = np.r_[direction / np.linalg.norm(direction), np.tan(np.radians(pitch))]
        yield name, eye, axis / np.linalg.norm(axis)


def buildings(code):
    block = import_module("expansion." + pair.groups(code)[0])
    for owner, (name, faces) in block.sources().items():
        _, dx, dy = TILES.get(name, (None, 0, 0))
        yield "before", owner, np.asarray([t for _, t, _ in faces]) + [dx, dy, 0]
    for name, mesh in block.geometry().items():
        faces = [t for group in mesh.values() for t, _, _ in group]
        yield "after", name, np.asarray(faces) / [100, -100, 100]


def warning(mesh, eye, axis):
    above = intersections(mesh, eye, [0, 0, 1])
    if (above > 0).any():
        return "inside or under cover"
    ahead = intersections(mesh, eye, axis)
    near = ahead[(ahead > 0) & (ahead < 8)]
    if near.size:
        return f"building {near.min():.2f} m ahead"
    for direction in ([1, 0, 0], [0, 1, 0]):
        if (abs(intersections(mesh, eye, direction)) < 1).any():
            return "within 1 m of wall"


def screen(codes):
    views = [(code, *shot) for code in codes for shot in cameras(code)]
    eyes = np.array([eye for _, _, eye, _ in views])
    results = {code: list(floor_warnings(code)) for code in codes}
    for source in codes:
        for side, owner, mesh in buildings(source):
            # Cull by bounds before tracing. Keep roofs at any height above eye.
            lo, hi = mesh.min((0, 1)), mesh.max((0, 1))
            close = (eyes[:, :2] >= lo[:2] - 8) & (eyes[:, :2] <= hi[:2] + 8)
            for i in np.flatnonzero(close.all(1) & (eyes[:, 2] <= hi[2] + 8)):
                code, name, eye, axis = views[i]
                issue = warning(mesh, eye, axis)
                if issue:
                    results[code].append(f"{name} {side}: {issue} ({source} {owner})")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blocks", nargs="+", choices=pair.ROUTES)
    for code, issues in screen(parser.parse_args().blocks).items():
        print(code, len(pair.ROUTES[code]), "views,", len(issues), "warnings")
        for issue in issues:
            print(" ", issue)
