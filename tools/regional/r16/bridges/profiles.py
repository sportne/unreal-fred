"""Read the pinned C1-C3 published fascia sheets, including R16's repaired join.

Input and all geometric work are east/north/NAVD88 metres. Preserve unaffected
triangles from the original local mesh, including both faces and original UV0.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R16/Bridges"
GEO = ROOT / "Saved/phase4c"
sys.path[:0] = [str(HERE.parent), str(ROOT / "Saved/regional-rollout/R9/sites/lib")]
import bridge_plan as cambridge
import numpy as np

PUBLISH = {
    "C1": "37c5d5efe28232d21d810cc388b6b1ef941aff89c2af2abf937d127e67ec575c",
    "C2": "adc0fefbd9afa551927a0d4039875919b2e5e0bc0b34f4cee5677cd67cb60864",
    "C315": "d1f01b14b8c5d8a42bcaca8572a25b917c027880db7f6430672bf27f2ed2ce7e",
    "C321": "df6ecf8bf719a86c7c29af0c257e084a0889f145f96dc549b7ac7e845abb81d9",
    **{k: cambridge.PINS[k]["publish"] for k in ("C320", "C326")},
}
PIVOT = {k: np.asarray(x) for k, x in {
    "C1": (0,0,0), "C2": (0,0,0), "C315": (1000,-1000,0),
    "C321": (1000,1000,0), "C320": (-1000,1000,0), "C326": (-1000,3000,0)
}.items()}
SCALE = np.array([100, -100, 100])


def read(tile):
    folder = GEO / tile[:2].lower() / "blender/publish" / (tile if len(tile) > 2 else "")
    data = cambridge.read(folder / "current.json", PUBLISH[tile])
    name = f"SM_WP_{tile}_bridge_structure_pass"
    mesh, = [m for m in data["meshes"] if m["name"] == name]
    original = np.array(mesh["vertices"])[mesh["faces"]]
    if tile in cambridge.PINS:
        # Use the proven source order, corner matching and shape hashes.
        _, _, faces = cambridge.plan(tile)
        vertices = np.array(faces, dtype="<f4")
        package = cambridge.PINS[tile]["derived"]
    else:
        vertices = (original * SCALE).astype("<f4")
        file, = (ROOT / "Content/World").glob(f"**/{name}_*.uasset")
        package = "/Game/" + file.relative_to(ROOT / "Content").with_suffix("").as_posix()
    source = dict(label=name, original=package,
                  original_sha=cambridge.digest(cambridge.file(package)),
                  origin=((PIVOT[tile] - [0,0,10]) * SCALE).tolist(),
                  triangles=len(vertices), shape=sha256(vertices.tobytes()).hexdigest())
    if tile in cambridge.PINS:
        assert source["shape"] == cambridge.PINS[tile]["target_shape"]
    return source, vertices


def panels(tile, vertices):
    """Every clipped sheet has two endpoints with a known 1.0 m parapet."""
    faces = vertices / SCALE + PIVOT[tile]
    groups = defaultdict(list)
    for i, tri in enumerate(faces):
        key = tuple(sorted(set(tuple(x[:2]) for x in tri)))
        assert len(key) == 2
        groups[key].append(i)
    for key, indices in groups.items():
        assert len(indices) in (8, 12) or (tile == "C315" and len(indices) == 16)
        corners = faces[indices].reshape(-1,3)
        points = []
        for xy in key:
            z = corners[(corners[:,:2] == xy).all(1), 2]
            assert abs(z.max() - z.min() - 2.5) < .0002
            points.append([*xy, z.max() - 1])
        yield indices, np.array(points)


def piers(tile):
    data = json.loads((GEO / "c3/geo/final/tiles" / f"T_{tile}.json").read_bytes())
    mesh, = [m for m in data["meshes"] if m["kind"] == "bridge_structure" and m["collision"]]
    tri = np.array(mesh["vertices"])[mesh["faces"]]
    for o in mesh["objects"]:
        i, n = o["face_start"], o["face_count"]
        yield o["id"], tri[i:i+n].reshape(-1,3)
