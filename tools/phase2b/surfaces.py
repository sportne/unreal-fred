"""Adapt Phase 2A terrain for walking and replace two visible strips with steps."""
from dataclasses import dataclass
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Saved/research/lidar/packages"))
import numpy as np
import wall_grade

AXES = np.array([[-2, -1], [1, -2]]) / np.sqrt(5)
OUTPUT = ROOT / "Saved/phase2b/surfaces.json"


@dataclass(frozen=True)
class Flight:
    name: str
    landing_start: float
    start: float
    end: float
    landing_end: float
    left: float
    right: float
    lower: float
    upper: float
    count: int


# Approximate horizontal limits snap to the nearest existing row or column.
FLIGHTS = [
    Flight("Terrace", 67.73, 69.67, 73.56, 76.5, 38.39, 43.71, 14.72, 16.16, 9),
    Flight("North", 84.5, 86.5, 90.5, 93.05, 20.42, 24.31, 16.86, 18.62, 11),
]


def terrain():
    meshes = json.loads((ROOT / "Saved/phase2a/ground.json").read_bytes())["meshes"]
    xyz, ids = np.unique(np.vstack([m["vertices"] for m in meshes]), axis=0, return_inverse=True)
    faces, groups = [], []
    offset = 0
    for m in meshes:
        faces.append(ids.ravel()[np.asarray(m["faces"]) + offset])
        groups.extend([m["kind"]] * len(m["faces"]))
        offset += len(m["vertices"])
    return xyz, np.vstack(faces), np.array(groups)


def gradients(xy, faces):
    """Linear map from the three heights of a face to its horizontal gradient."""
    t = xy[faces]
    inverse = np.linalg.inv(t[:, 1:] - t[:, :1])
    return np.concatenate((-inverse.sum(axis=2, keepdims=True), inverse), axis=2)


def limit_slopes(xyz, faces, fixed, sparse=None):
    # Project offending triangles toward a maximum 56% grade. Average proposed
    # vertex corrections across shared edges without moving the fixed landings.
    jac = gradients(xyz[:, :2], faces)
    z = xyz[:, 2]
    cap = np.full(len(faces), .56)
    if sparse is not None:
        # Don't introduce sharp kinks between entirely inferred exterior
        # vertices. A surveyed step or a distinct grade break takes priority.
        cap[sparse[faces].all(axis=1)] = .30
    for iteration in range(250):
        slope = np.einsum("ijk,ik->ij", jac, z[faces])
        magnitude = np.linalg.norm(slope, axis=1)
        bad = magnitude > cap + .0001
        if not bad.any():
            print(f"Maximum grade outside break {magnitude.max():.3f} after {iteration} passes")
            return
        tri = faces[bad]
        direction = slope[bad] / magnitude[bad, None]
        g = np.einsum("ij,ijk->ik", direction, jac[bad]) * ~fixed[tri]
        delta = (cap[bad]-magnitude[bad]) / np.sum(g*g, axis=1)
        changes = np.bincount(tri.ravel(), (delta[:, None]*g).ravel(), minlength=len(z))
        z += changes / np.maximum(1, np.bincount(tri.ravel(), minlength=len(z)))
    raise ValueError("Collision grade did not converge")


def visible_steps(f, a, b, lo, hi):
    """Centered risers keep each tread within one half rise of the walk surface."""
    vertices, faces = [], []
    lookup = {}

    def polygon(*corners):
        ids = []
        for u, v, h in corners:
            key = tuple(np.round([*([u, v] @ AXES), h], 5))
            if key not in lookup:
                lookup[key] = len(vertices)
                vertices.append(key)
            ids.append(lookup[key])
        for i in range(1, len(ids)-1):
            faces.append([ids[0], ids[i], ids[i+1]])

    def tread(x, y, h):
        polygon((x, lo, h), (y, lo, h), (y, hi, h), (x, hi, h))

    run = np.linspace(a, b, f.count+1)
    levels = np.linspace(f.lower, f.upper, f.count+1)
    for x, y, low, high in zip(run, run[1:], levels, levels[1:]):
        mid, z = (x+y)/2, (low+high)/2
        tread(x, mid, low)
        tread(mid, y, high)
        polygon((mid, lo, low), (mid, lo, high), (mid, hi, high), (mid, hi, low))
        # The adjoining terrain meets the ramp line. Close both half-step gaps.
        for v in (lo, hi):
            for tri in [((x, v, low), (mid, v, z), (mid, v, low)),
                        ((mid, v, z), (y, v, high), (mid, v, high))]:
                polygon(*(tri if v == lo else tri[::-1]))
    return dict(name=f"SM_Stairs_{f.name}", kind="stairs", vertices=vertices,
                faces=faces, collision=False, visible=True)


def build(original=False):
    xyz, faces, groups = terrain()
    before = xyz[:, 2].copy()
    uv = xyz[:, :2] @ AXES.T
    if not original:
        ground, solid = wall_grade.samples()
        sparse = wall_grade.repair(uv, xyz[:, 2], ground, solid)
    # Phase 2A saves coordinates at 0.1 mm. Recover shared straight grid lines.
    u, v = uv.T
    fixed = np.zeros(len(xyz), dtype=bool)
    ramp = np.zeros(len(faces), dtype=bool)
    steps = []

    def snap(axis, target):
        near = axis[abs(axis-target) < 0.01]
        if not len(near):
            raise ValueError(f"Missing grid line at {target}")
        return near.mean()

    for f in FLIGHTS:
        a, b = snap(u, f.start), snap(u, f.end)
        lo, hi = snap(v, f.left), snap(v, f.right)
        lock = ((u >= f.landing_start-.01) & (u <= f.landing_end+.01) &
                (v >= lo-.001) & (v <= hi+.001))
        xyz[lock, 2] = np.interp(u[lock], [a, b], [f.lower, f.upper])
        fixed |= lock
        flight = lock & (u >= a-.001) & (u <= b+.001)
        ramp |= flight[faces].all(axis=1)
        steps.append(visible_steps(f, a, b, lo, hi))
        print(f"{f.name} run {b-a:.3f} m, width {hi-lo:.3f} m, rise {f.upper-f.lower:.2f} m")

    if original:
        limit_slopes(xyz, faces, fixed)
    else:
        constrained = wall_grade.constrained_faces(uv, faces, solid)
        limit_slopes(xyz, faces[constrained], fixed, sparse & ~fixed)
    change = abs(xyz[:, 2] - before)
    print(f"Changed > 1 cm at {(change > .01).sum()} vertices, maximum {change.max():.3f} m")
    meshes = []
    for kind in ("ground", "road", "sidewalk", "alley", "square", "stairs"):
        include = ramp if kind == "stairs" else (groups == kind) & ~ramp
        indices, local = np.unique(faces[include], return_inverse=True)
        name = "SM_StairRamps" if kind == "stairs" else "SM_" + kind.title()
        meshes.append(dict(name=name, kind=kind, vertices=np.round(xyz[indices], 5).tolist(),
                           faces=local.reshape(-1, 3).tolist(), collision=True, visible=kind != "stairs"))
    return {"meshes": meshes + steps}


if __name__ == "__main__":
    result = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False), encoding="utf-8")
