"""Build a continuous terrain mesh for Market Square from cached USGS ground returns."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
LIDAR = ROOT / "Saved/research/lidar"
OUT = ROOT / "Saved/phase2a"
sys.path[:0] = [str(LIDAR / "packages"), str(OUT / "packages")]

import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter

# u increases toward Princess Anne, v toward George. The frame preserves winding.
AXES = np.array([[-2, -1], [1, -2]]) / np.sqrt(5)


def axis(*breaks):
    """Retain the street and passage edges and split each band at most every meter."""
    steps = [np.linspace(a, b, int(np.ceil(b-a)), endpoint=False)
             for a, b in zip(breaks, breaks[1:])]
    return np.concatenate([*steps, [breaks[-1]]])


U = axis(-11, -9, -5.5, 0, 5.25, 9.25, 50.25, 75.5, 79.5, 90.5, 94.75,
         100.6, 105.85, 110, 111.6)
V = axis(-11, -9.5, -6.25, 0, 5.75, 8.75, 26.25, 37.5, 44.6, 55.3,
         58.8, 111.5, 115, 120.9, 127.15, 130.5, 132)
GRID = np.stack(np.meshgrid(U, V), axis=-1).reshape(-1, 2)


def classify(uv):
    """Partition the ground into material regions without overlapping geometry."""
    u, v = uv.T
    def band(q, low, high):
        return (q >= low) & (q < high)

    road = (band(u, -5.5, 5.25) | band(u, 94.75, 105.85) |
            band(v, -6.25, 5.75) | band(v, 115, 127.15))
    sidewalk = (band(u, -9, 9.25) | band(u, 90.5, 110) |
                band(v, -9.5, 8.75) | band(v, 111.5, 130.5))
    alley = band(u, 9.25, 50.25) & band(v, 37.5, 44.6)
    square = (band(u, 50.25, 79.5) & band(v, 26.25, 58.8))
    # Continue the walking surface beside the museum and through the upper plaza.
    sidewalk |= ((band(u, 75.5, 90.5) & band(v, 8.75, 26.25)) |
                 (band(u, 79.5, 90.5) & band(v, 55.3, 58.8)))
    return np.select([road, sidewalk, alley, square],
                     ["road", "sidewalk", "alley", "square"], default="ground")


def interpolate(uv, heights):
    distances, ids = cKDTree(uv).query(GRID, k=16)
    # Use nearby points preferentially, broadening the kernel in sparse areas.
    sigma = np.maximum(0.65, distances[:, -1:] / 2.5)
    weights = np.exp(-0.5 * (distances/sigma)**2)
    estimate = (weights * heights[ids]).sum(axis=1) / weights.sum(axis=1)
    # Relax unsupported areas under roofs to avoid nearest-neighbor ridges.
    unsupported = distances[:, 0] > 1.5
    grid = estimate.reshape(len(V), len(U))
    for _ in range(90):
        smooth = gaussian_filter(grid, 1, mode="nearest").ravel()
        estimate[unsupported] = smooth[unsupported]
    return estimate, unsupported


def surface(uv, height):
    """Evaluate the actual two triangles in each grid cell by barycentric weights."""
    u, v = uv.T
    i = np.searchsorted(U, u, side="right").clip(1, len(U)-1) - 1
    j = np.searchsorted(V, v, side="right").clip(1, len(V)-1) - 1
    a = (u-U[i])/(U[i+1]-U[i])
    b = (v-V[j])/(V[j+1]-V[j])
    k = j*len(U)+i
    return ((1-np.maximum(a, b))*height[k] + np.minimum(a, b)*height[k+len(U)+1]
            + np.maximum(a-b, 0)*height[k+1] + np.maximum(b-a, 0)*height[k+len(U)])


def validate(uv, z, height):
    # Exclude complete 2 m cells from the fit rather than isolated returns.
    cells = np.floor(uv / 2).astype(int)
    test = (cells[:, 0] + 3*cells[:, 1]) % 5 == 0
    inside = test & ((uv >= [U[0], V[0]]) & (uv <= [U[-1], V[-1]])).all(axis=1)
    fit, _ = interpolate(uv[~test], z[~test])
    error = surface(uv[inside], fit) - z[inside]
    classes = classify(uv[inside])
    for group in ["all", *np.unique(classes)]:
        e = error if group == "all" else error[classes == group]
        print(f"{group:10} n={len(e):5} MAE={abs(e).mean():.3f} m "
              f"p95={np.percentile(abs(e), 95):.3f} m max={abs(e).max():.3f} m")

    # Reuse the source review's sample centers, including its rounded axis vectors.
    line = np.arange(8, 65, 4)[:, None] * [-0.894, -0.447] + [18.774, -37.548]
    centers = line @ AXES.T
    medians = np.array([np.median(z[index]) for index in cKDTree(uv).query_ball_point(centers, 1.5)])
    predicted = surface(centers, height)
    print("Alley endpoints", predicted[[0, -1]], "source medians", medians[[0, -1]],
          "max deviation", abs(predicted-medians).max())


def write(height):
    vertices = np.round(np.column_stack((GRID @ AXES, height)), 4)
    corners = np.arange(len(GRID)).reshape(len(V), len(U))[:-1, :-1].ravel()
    n = len(U)
    faces = (corners[:, None, None] + np.array([[0, 1, n+1], [0, n+1, n]])).reshape(-1, 3)
    classes = classify(GRID[faces].mean(axis=1))
    meshes = []
    for kind in ("ground", "road", "sidewalk", "alley", "square"):
        indices, local = np.unique(faces[classes == kind], return_inverse=True)
        meshes.append(dict(name="SM_" + kind.title(), kind=kind,
                           vertices=vertices[indices].tolist(), faces=local.reshape(-1, 3).tolist()))
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "ground.json").write_text(json.dumps({"meshes": meshes}, separators=(",", ":")),
                                     encoding="utf-8")
    print(len(vertices), "unique vertices", len(faces), "faces")


def main():
    points = np.load(LIDAR / "returns.npy")
    keep = (points[:, 3] == 2) & (points[:, 4] == 0) & ((points[:, 6].astype(int) & 4) == 0)
    uv, z = points[keep, :2] @ AXES.T, points[keep, 2]
    height, unsupported = interpolate(uv, z)
    print(len(z), "ground returns", unsupported.sum(), "unsupported grid points")
    validate(uv, z, height)
    write(height)


if __name__ == "__main__":
    main()
