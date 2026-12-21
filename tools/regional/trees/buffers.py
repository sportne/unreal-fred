"""Build R5a near and far buffers from build.py exports with NumPy and SciPy."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "Art/World/R5a/assets"
LIBRARY = ROOT / "Art/MarketSquare/3I/Planting.blend"
OUT = ROOT / "Saved/regional/trees"
CM = np.array([100., -100., 100.])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_faces(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    assert np.isfinite(triangles).all()
    assert (np.linalg.norm(np.cross(b - a, c - a), axis=1) > 0).all()


def near_buffer(mesh, points, faces):
    # Reflect north to Unreal Y and reverse corner order to preserve winding.
    corners = faces[:, [0, 2, 1]]
    xyz = (points[corners] * CM).astype("<f4")
    uv = np.asarray(mesh["uv0"], dtype="<f4")[corners]
    slots = np.asarray(mesh["slots"], dtype="<i4")
    normals = (np.array(mesh["normals"])[corners] * [1, -1, 1]).astype("<f4")
    check_faces(xyz)
    assert set(slots) == {0, 1} and len(slots) == len(faces)
    assert np.allclose(np.linalg.norm(normals, axis=2), 1, atol=.0001)
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    assert np.isfinite(uv).all() and (abs(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]) > 0).all()
    return b"".join(part.tobytes() for part in (xyz, uv, slots, normals))


def shell(points):
    hull = ConvexHull(points)
    triangles = points[hull.simplices].copy()
    a, b, c = triangles.transpose(1, 0, 2)
    reverse = (np.cross(b - a, c - a) * hull.equations[:, :3]).sum(axis=1) < 0
    triangles[reverse] = triangles[reverse, ::-1]
    return triangles


def far_mesh(points, leaves, wide):
    # Directional support points per scaffold retain gaps between crown lobes.
    count = 16 if wide else 19
    crowns, colors = [], []
    for i, faces in enumerate(np.split(leaves, count)):
        pts = points[faces].reshape(-1, 3)
        angles = np.arange(5) * 2 * np.pi / 5 + i * 2.39996
        dirs = [(np.cos(a), np.sin(a), z) for a in angles for z in (-.68, .55)]
        dirs.extend([(0, 0, -1), (0, 0, 1)])
        hull = pts[(pts @ np.array(dirs).T).argmax(axis=0)]
        center = pts.mean(axis=0)
        tri = shell(center + (hull - center) * .91)
        crowns.append(tri)
        variation = [1.03, .92, 1.1, .99, 1.05][i % 5]
        colors.append(np.tile(np.array([.066, .145, .036]) * variation, (len(tri), 1)))

    stem, bark = [], []

    def bole(p, q, r0, r1):
        axis = (q - p) / np.linalg.norm(q - p)
        u = np.cross(axis, [1., 0., 0.])
        u /= np.linalg.norm(u)
        w = np.cross(axis, u)
        angles = np.arange(5) * 2 * np.pi / 5
        ring = np.cos(angles)[:, None] * u + np.sin(angles)[:, None] * w
        tri = shell(np.vstack([p + r0 * ring, q + r1 * ring]))
        stem.append(tri)
        bark.append(np.tile([.085, .052, .031], (len(tri), 1)))

    height = points[:, 2].max()
    bole(np.array([0, 0, -.06]), np.array([.13, -.06, height * .76]), .51 if wide else .44, .075)
    for cluster in crowns[::4 if wide else 5]:
        target = np.mean(cluster.reshape(-1, 3), axis=0)
        p = np.array([0, 0, target[2] * (.45 if wide else .74)])
        bole(p, target, .21 if wide else .13, .045)
    return np.concatenate(stem + crowns), np.concatenate(bark + colors)


def build(tag):
    src = OUT / f"{tag}.json"
    data = json.loads(src.read_text())
    editable = ART / f"{tag}.blend"
    if data["files"] != dict(editable=sha(editable), linked_materials=sha(LIBRARY)):
        raise ValueError(f"Stale {src}. Rerun build.py in Blender.")
    mesh, = data["meshes"]
    name = "SM_Fred_" + tag
    assert mesh["name"] == name and mesh["materials"] == ["MSG_Bark", "MSG_Leaf"]
    points, faces = np.array(mesh["vertices"]), np.array(mesh["faces"])
    near = OUT / f"{name}.near"
    near.write_bytes(near_buffer(mesh, points, faces))
    leaves = faces[np.array(mesh["slots"]) == 1]
    triangles, colors = far_mesh(points, leaves, tag == "MatureShade")
    xyz = (triangles * CM).astype("<f4")
    check_faces(xyz)
    far = OUT / f"{name}.far"
    far.write_bytes(xyz.tobytes() + colors.astype("<f4").tobytes())
    print(name, len(faces), "near triangles,", len(triangles), "far triangles")
    return dict(
        mesh=name, tri=len(triangles), full=len(faces), sha=sha(far), source=sha(src),
        near_sha=sha(near),
        far_EN_bounds=[triangles.min(axis=(0, 1)).tolist(), triangles.max(axis=(0, 1)).tolist()],
        far_radius_m=float(np.linalg.norm(triangles[:, :, :2], axis=2).max()),
        near_bounds_EN=[points.min(0).tolist(), points.max(0).tolist()],
        radius_m=mesh["max_near_radius_m"], trunk_m=mesh["trunk_radius_m"],
        base_flare_m=mesh["root_radius_m"], leaf_z_m=mesh["leaf_z_m"],
        materials=mesh["materials"], editable_sha=data["files"]["editable"],
    )


if __name__ == "__main__":
    meshes = {"SM_Fred_" + tag: build(tag) for tag in ("MatureShade", "TallWood")}
    (OUT / "meshes.json").write_text(json.dumps(meshes, indent=2, allow_nan=False))
