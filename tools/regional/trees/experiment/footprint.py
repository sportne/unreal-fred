"""Offline geometry estimates, not measurements of visibility or GPU cost.

Run python -B tools/regional/trees/experiment/footprint.py with NumPy, the R5a
placements, the R8a meshes.json from intermediate.py --mature
Saved/regional-rollout/R5a/assets and the sprites.json from sprites.py.
Writes aggregate.json and overlap.json under Saved/Canopy/Geometry.
"""
import json
import math
from pathlib import Path
import sys

import numpy as np

import capture
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distant

OUT = distant.ROOT / "Saved/Canopy/Geometry"
HEATMAPS = ("LafayetteMiddle", "Skyline", "GlideMiddle")
CAMERAS = (*HEATMAPS, "WilliamWalk", "High", "Lafayette", "LafayetteEnd")
# UE 5.9 CameraStackTypes.cpp, MaintainYFOV. The locked FOV applies at the
# player camera manager's reference aspect, then the viewport widens to 16:9.
TAN_Y = math.tan(math.radians(39)) / 1.33333
TAN_X = TAN_Y * 16 / 9
FOCAL = 960 / TAN_X
FACTOR = 78 / 90  # LocalPlayer.cpp, default camera FOV 90
W, H = 1536, 864  # 80% input, 1920 x 1080 output


def read(path):
    return json.loads(path.read_bytes())


def placements(names):
    rows = read(distant.ROOT / "Saved/regional-rollout/R5a/trees/placements.json")["placements"]
    # R5a install_ue.handle and landscape_tree_ue.groups, here in UE axes and meters.
    pos = np.array([[r["x"], -r["y"], r["z"] - r["sink_m"] - 10] for r in rows])
    scale = np.array([r["scale"] for r in rows])
    yaw = np.deg2rad([r["yaw_deg"] for r in rows])
    species = np.array([names.index(r["mesh"]) for r in rows])
    x, y, z = np.cos(yaw), np.sin(yaw), np.zeros_like(yaw)
    rotation = np.stack([x, y, z, -y, x, z, z, z, z+1], 1).reshape(-1, 3, 3)
    matrix = rotation * scale[:, :, None]
    boxes = [distant.ADOPTED[k.replace("Fred", "Mid")][1] for k in names]
    offset = np.array([box["origin"] for box in boxes])[species] * .01
    center = pos + np.einsum("ij,ijk->ik", offset, matrix)
    # UE 5.9 BuildInstanceDrawCommands.usf calls NaniteCullingCommon.ush ScreenSize.
    # Use the scaled box half-diagonal and SceneVisibility.cpp projection multiple.
    radius = np.linalg.norm(np.array([b["extent"] for b in boxes])[species] * scale, axis=1) * .01
    switch = radius / TAN_Y / distant.SCREEN / FACTOR
    return pos, matrix, species, center, switch


def camera(pose):
    x, y, z, pitch, yaw, roll = map(float, pose.split())
    assert roll == 0
    eye = np.array([x, y, z+64]) * .01
    sp, sy = np.sin(np.deg2rad([pitch, yaw]))
    cp, cy = np.cos(np.deg2rad([pitch, yaw]))
    view = np.array([[cp*cy, cp*sy, sp], [-sy, cy, 0], [-sp*cy, -sp*sy, cp]]).T
    return eye, view


def sprite(local_eye, shape):
    """Reproduce sprites_shader.vertex and geometry('Sprite') before projection."""
    height, width, length = np.array(shape) * .01
    ray = local_eye - [0, 0, height]
    radial = np.linalg.norm(ray[:, :2], axis=1)
    axis = ray[:, :2] / np.maximum(radial[:, None], .0001)
    axis[radial <= .0001] = [0, 1]
    x, y = axis.T
    pitch = np.arctan2(np.maximum(ray[:, 2], 0), np.maximum(radial, .0001))
    sine, cosine = np.sin(pitch), np.cos(pitch)
    u = np.clip((sine - .35) / .65, 0, 1)
    squash = 1 + u*u*(3-2*u) * (np.clip(width / (.61*length), .56, 1.12) - 1)
    right = np.stack([y, -x, x*0], axis=1)
    down = np.stack([x*sine, y*sine, -cosine], axis=1)
    corners = []
    for v in (-1, 1):
        shift = ((v+.16)*squash - .16*cosine) * length
        for u in (-1, 1):
            corners.append([0, 0, height] + u*width*right + shift[:, None]*down)
    return np.stack(corners, axis=1)


def clipped_area(poly):
    """Clip an edge-crossing triangle against each viewport side, then use shoelace."""
    for axis, limit, side in [(0, 960, 1), (0, 960, -1), (1, 540, 1), (1, 540, -1)]:
        if not len(poly):
            return 0.
        out = []
        a = poly[-1]
        da = limit - side*a[axis]
        for b in poly:
            db = limit - side*b[axis]
            if (da < 0) != (db < 0):
                out.append(a + (b-a)*(da/(da-db)))
            if db >= 0:
                out.append(b)
            a, da = b, db
        poly = out
    return .5 * abs(sum(a[0]*b[1] - a[1]*b[0] for a, b in zip(poly, poly[1:]+poly[:1])))


def raster(target, triangles):
    """Accumulate row differences for half-open spans at input sample centers."""
    for start in range(0, len(triangles), 24000):
        tri = triangles[start:start+24000]
        tri = np.take_along_axis(tri, np.argsort(tri[:, :, 1])[:, :, None], axis=1)
        y = np.clip(np.ceil(tri[:, :, 1] - .5), 0, H).astype(int)
        lengths = y[:, 2] - y[:, 0]
        idx = np.repeat(np.arange(len(y)), lengths)
        rows = np.arange(len(idx)) + (y[:, 0] - np.cumsum(lengths) + lengths)[idx]

        def edge(a, b):
            return a[:, 0] + (rows+.5-a[:, 1]) * (b[:, 0]-a[:, 0]) / (b[:, 1]-a[:, 1])

        long = edge(tri[idx, 0], tri[idx, 2])
        j = (rows >= y[idx, 1]).astype(int)
        short = edge(tri[idx, j], tri[idx, j+1])
        x = np.clip(np.ceil(np.stack([long, short]) - .5), 0, W).astype(int)
        np.add.at(target, (rows, x.min(axis=0)), 1)
        np.add.at(target, (rows, x.max(axis=0)), -1)


def project(points, faces, matrix, delta, view, target=None):
    xyz = (points @ matrix + delta[:, None, :]) @ view
    assert np.isfinite(xyz).all() and (xyz[:, :, 0] > 0).all()
    xy = xyz[:, :, 1:] * FOCAL / xyz[:, :, :1]
    a, b, c = (xy[:, i] for i in np.array(faces).T)
    e, g = b-a, c-a
    area = .5 * np.abs(e[:, :, 0]*g[:, :, 1] - e[:, :, 1]*g[:, :, 0])
    edge = (np.abs(xy) > [960, 540]).any(axis=(1, 2))
    for j in np.flatnonzero(edge):
        for i, tri in enumerate(faces):
            area[j, i] = clipped_area(xy[j, tri])
    if target is not None:
        screen = xy * [.8, -.8] + [W/2, H/2]
        raster(target, screen[:, faces].reshape(-1, 3, 2))
    return area.sum(axis=1), np.ptp(xy, axis=1).max(axis=1)


def coverage(buffer, area_mpx):
    hits = buffer.cumsum(axis=1)
    assert hits.min() >= 0 and not hits[:, -1].any()
    hits = hits[:, :-1]
    bins = hits.reshape(H//16, 16, W//16, 16).sum(axis=(1, 3))
    mask = hits > 0
    total = int(hits.sum())
    error = 100 * (total / (area_mpx * 640000) - 1)
    assert bins.sum() == total and abs(error) < 1
    rows = np.r_[0, hits.sum(axis=1).cumsum()]
    limits = np.searchsorted(rows, np.array([.05, .95])*total) - 1
    densest = np.sort(bins.ravel())[-round(.05*bins.size):]
    return dict(hits=total, covered=int(mask.sum()), coverage_pct=100*mask.mean(),
                avg_layers_covered=hits[mask].mean(), p95_layers_covered=np.percentile(hits[mask], 95),
                max_layers=int(hits.max()), central90_rows=limits.tolist(),
                pct_hits_in_top10pct_screen=100*hits[:round(H*.1)].sum()/total,
                pct_hits_in_densest_5pct_bins=100*densest.sum()/total,
                pct_error_vs_clipped_area=error, bins=bins.tolist())


def summarize(distance, stem, lod, area, plane, span, detailed):
    bands = [(70, 250), (250, 500), (500, 1000), (1000, np.inf)] if detailed else []
    table = {}
    for lo, hi in bands + [(70, np.inf)]:
        band = (distance >= lo) & (distance < hi)
        mid, far = band & ~lod, band & lod
        sums = area[mid].sum(), area[far].sum(), plane[far].sum()
        sizes = span[far & stem]
        table[f"{lo}-{hi}"] = [
            int((stem & mid).sum()), int((stem & far).sum()),
            *[round(float(q/1e6), 5) for q in sums],
            round(float(np.median(sizes)), 2) if len(sizes) else None,
            round(float(100*(sizes <= 10).mean()), 2) if len(sizes) else None]
    return table


def measure(pose, trees, meshes, shapes, heatmap):
    pos, matrix, species, center, switch = trees
    eye, view = camera(pose)
    delta = pos - eye
    depth, right, up = (delta @ view).T
    stem = (abs(right) <= depth*TAN_X) & (abs(up) <= depth*TAN_Y)
    distance = np.linalg.norm(delta, axis=1)
    center_distance = np.linalg.norm(center-eye, axis=1)
    # Broad margin around the frustum for partial trees and shader displacement.
    radius = switch * TAN_Y * distant.SCREEN * FACTOR
    margin = 1.4 * (np.linalg.norm(center-pos, axis=1) + 2*radius)
    candidates = ((distance >= 70) & (abs(right) <= depth*TAN_X + margin)
                  & (abs(up) <= depth*TAN_Y + margin))
    report = dict(eye_m=eye.tolist(), forward=view[:, 0].tolist(),
                  stems_lt70=int(np.count_nonzero(stem & (distance < 70))))
    layers = {}
    for label, factor in (("78/90", FACTOR), ("unit", 1.)):
        lod = center_distance > switch*FACTOR/factor
        area, plane, span = np.zeros((3, len(pos)))
        detailed = label == "78/90"
        buffers = [np.zeros((H, W+1), np.int32) for _ in range(2)] if heatmap and detailed else [None, None]
        for i, (key, mesh) in enumerate(meshes.items()):
            selected = candidates & (species == i)
            mid = selected & ~lod
            area[mid], span[mid] = project(np.asarray(mesh["verts"])*.01, mesh["faces"],
                                           matrix[mid], delta[mid], view)
            far = selected & lod
            if not far.any():
                continue
            transform, offset = matrix[far], delta[far]
            points, _, faces = distant.cards(mesh["verts"], mesh["uv"])
            area[far], span[far] = project(np.asarray(points)*.01, faces, transform, offset, view, buffers[0])
            local_eye = -(offset[:, None, :] @ np.linalg.inv(transform))[:, 0, :]
            vertices = sprite(local_eye, shapes[key.removeprefix("SM_Fred_")])
            plane[far], _ = project(vertices, [[0, 1, 3], [0, 3, 2]], transform, offset, view, buffers[1])
        report[label] = summarize(distance, stem, lod, area, plane, span, detailed)
        if heatmap and detailed:
            for i, kind in enumerate(("original", "plane")):
                layers[kind] = coverage(buffers[i], report[label]["70-inf"][3+i])
    return report, layers


def main(out=OUT):
    assert distant.digest(distant.ART) == distant.ART_SHA
    meshes = read(distant.ART)
    shapes = read(OUT.parent / "Sprites/sprites.json")["shapes"]
    trees = placements(list(meshes))
    species, _, switch = trees[2:]
    poses = dict(capture.POSES, GlideMiddle=capture.views.poses(capture.views.routes.legacy()["Glide"])[180])
    # The observed Lafayette horizon is near input row 182. Treating 78 degrees
    # as the final horizontal FOV incorrectly puts it near row 98.
    pitch = math.radians(float(poses["LafayetteMiddle"].split()[3]))
    assert abs(H/2 * (1 + math.tan(pitch)/TAN_Y) - 182) < 1

    def percent(values):
        return np.percentile(values, [10, 50, 90]).round(2).tolist()

    report = dict(
        assumptions=('Unoccluded, full output dimensions 1920x1080. Internal 80% linear. Triangle areas summed '
                     'incl overlap and edge crossings before alpha, depth, visibility and shadow passes. No '
                     'timing inference. Stem counts use in-frame pivots. LOD selection uses 3D bounds-center '
                     'distance. Bands use pivot range. Not runtime stats.'),
        columns=["stems14", "stems6", "area14_Mpx", "area6_Mpx", "replacement_plane_Mpx",
                 "median_longer_span6_px", "pct_span6_le10px"],
        switch_m_p10_50_90=percent(switch),
        species={k: [int((species == i).sum()), percent(switch[species == i])] for i, k in enumerate(meshes)},
        cameras={})
    overlap = dict(size=[W, H], cameras={},
                   bin_description=('bins[y][x] = sum of projected triangle hits at 16x16 input centers, origin upper left. '
                     'Divide by 256 for layers per sample incl blank. Last LOD only. Unjittered, before alpha, '
                     'occlusion and depth. Includes overlap within individual trees. No GPU cost '
                     'inference.'))
    for name in CAMERAS:
        summary, layers = measure(poses[name], trees, meshes, shapes, name in HEATMAPS)
        report["cameras"][name] = summary
        if layers:
            overlap["cameras"][name] = layers
    out.mkdir(parents=True, exist_ok=True)
    (out / "aggregate.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    (out / "overlap.json").write_text(json.dumps(overlap, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
