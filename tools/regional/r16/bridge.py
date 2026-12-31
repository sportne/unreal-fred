"""Trim the original C3 Cambridge parapets to the continuous US 1 deck.

Read the pinned C3 source only. Emit per-mesh, zero-based triangle
replacements in original east/north/NAVD88 metres for the R16 installer.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh

TILES = ROOT / "Saved/phase4c/c3/geo/final/tiles"
HASHES = {
    "C320": "9fb1fff081cd2f1cc82de92aca0ee8f0d4e1f2cddc1ec1851f273d07146412af",
    "C326": "6b39ea0afcc5922e7725483c0b4f3cf7bc91f517918cdb5ad2855a4f0371d75b",
    "C399": "11148c7b0c5f33a288405399ad2f36f68e6094d828749dac35d3e91466a96849",
}


def source(tile):
    data = (TILES / f"T_{tile}.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != HASHES[tile]:
        raise ValueError(f"Changed C3 tile {tile}")
    kind = "barrier" if tile == "C399" else "bridge_structure"
    mesh, = (m for m in json.loads(data)["meshes"] if m["kind"] == kind)
    return mesh, np.asarray(mesh["vertices"])[mesh["faces"]]


def build():
    meshes, triangles = {}, {}
    for tile in HASHES:
        meshes[tile], triangles[tile] = source(tile)
    rails = {o["id"]: o["face_start"] for o in meshes["C399"]["objects"]
             if o["kind"] == "deck_parapet" and o["face_count"] == 2}
    plan = {tile: dict(remove=[], add=[]) for tile in HASHES}

    def panel(link, edge, visual):
        # C399 collision and double-sided fascia + parapet use the same
        # two base points. Validate each pair before trimming anything.
        tile = "C320" if link == 823755 else "C326"
        index = rails[f"parapet:VGIN_RCL:{link}:{edge}"]
        guard = triangles["C399"][index:index+2].reshape(-1, 3)
        faces = triangles[tile][visual:visual+8].reshape(-1, 3)
        pts = np.unique(guard[:, :2], axis=0)
        assert pts.shape == (2, 2) and np.array_equal(pts, np.unique(faces[:, :2], axis=0))
        base = np.array([guard[(guard[:, :2] == p).all(1), 2].min() for p in pts])
        return tile, visual, index, np.column_stack([pts, base])

    def intersection(a, b):
        # Each pair actually intersects on both original segments.
        hit = sh.LineString(a[3][:, :2]).intersection(sh.LineString(b[3][:, :2]))
        assert hit.geom_type == "Point" and not hit.is_empty
        return np.array([hit.x, hit.y, np.mean([a[3][:, 2].mean(), b[3][:, 2].mean()])])

    def trim(record, tip=None, *, keep_short=False):
        tile, visual, guard, pts = record
        if tip is not None:
            old = pts[np.argmin(np.linalg.norm(pts[:, :2] - tip[:2], axis=1))]
            # Keep the short return at each shoulder and the median nose.
            if keep_short:
                old = pts[np.argmax(np.linalg.norm(pts[:, :2] - tip[:2], axis=1))]
        for key, start, count in ((tile, visual, 8), ("C399", guard, 2)):
            for j in range(start, start + count):
                src = triangles[key][j]
                plan[key]["remove"].append(j)
                if tip is None:
                    continue
                dst = src.copy()
                dst[(src[:, :2] == old[:2]).all(1)] += tip - old
                def normal(t):
                    return np.cross(t[1] - t[0], t[2] - t[0])
                assert normal(dst) @ normal(src) > .01
                plan[key]["add"].append(dict(source=j, xyz=dst.round(7).tolist()))

    # Retain the short returns only over the exposed shoulder widening.
    for cap, outer in ((panel(823755, 138, 1208), panel(757386, 42, 112)),
                       (panel(823755, 141, 1216), panel(757387, 31, 312))):
        corner = intersection(cap, outer)
        trim(cap, corner, keep_short=True)
        trim(outer, corner)

    # The two medians meet upstream of the record boundary. End both
    # at that point. Drop the crossed continuations and interior caps.
    a, b = panel(757386, 35, 72), panel(757387, 38, 352)
    nose = intersection(a, b)
    trim(a, nose, keep_short=True)
    trim(b, nose, keep_short=True)
    for spec in ((757386, 36, 80), (757386, 37, 88), (757386, 38, 96),
                 (757386, 41, 104), (757387, 32, 320), (757387, 35, 328),
                 (757387, 36, 336), (757387, 37, 344)):
        trim(panel(*spec))

    # At the bend on each outside rail an omitted short segment left
    # a visible slit. Extend to the existing neighboring endpoint.
    for outer, neighbor in ((panel(757386, 44, 128), panel(757386, 46, 136)),
                            (panel(757387, 29, 296), panel(757387, 27, 288))):
        gap = np.linalg.norm(outer[3][:, None] - neighbor[3][None], axis=2)
        assert .25 < gap.min() < .30
        trim(outer, neighbor[3][gap.min(0).argmin()])
    # At the far landing the old parapets end several metres short.
    # Extend the three exposed runs along the supported straight edges
    # to the existing exit wall. The fourth is outside the play boundary.
    # End grades (NAVD88) follow the original C326 deck at the wall.
    gate = next(o for o in meshes["C399"]["objects"] if o["id"] == "X-MAIN-VGIN-757386")
    assert gate["face_start"] == 4502 and gate["face_count"] == 12
    for record, wall, elevation in ((panel(757386, 28, 16), 4510, 15.71),
                                    (panel(757387, 17, 216), 4512, 15.85),
                                    (panel(757387, 46, 416), 4510, 15.88)):
        a, b = record[3][:, :2]
        line = sh.LineString([a + 2 * (a - b), b + 2 * (b - a)])
        stop = sh.LineString(triangles["C399"][wall, :2, :2])
        tip = line.intersection(stop)
        assert tip.geom_type == "Point" and not tip.is_empty
        assert 4 < tip.distance(sh.LineString([a, b])) < 8.2
        trim(record, np.array([tip.x, tip.y, elevation]))

    for record in plan.values():
        record["remove"].sort()
        record["add"].sort(key=lambda v: v["source"])
        assert len(set(record["remove"])) == len(record["remove"])
    return plan


if __name__ == "__main__":
    path = ROOT / "Saved/R16/bridge/repair.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(build(), indent=2) + "\n")
