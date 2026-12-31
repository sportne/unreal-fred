"""Check the station solids, Caroline lanes and walks after bridge generation."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r16/bridges"))
from profiles import ROOT, OUT, SCALE, PIVOT, GEO, np
from alignment import RR
import shapely as sh


def heights(tri, xy, upper):
    n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    keep = abs(n[:, 2]) > 1e-8
    tree = sh.STRtree(sh.polygons(tri[keep, :, :2]))
    i, j = tree.query(sh.points(xy), predicate="intersects")
    a, normal = tri[keep][j, 0], n[keep][j]
    hits = a[:, 2] - ((xy[i]-a[:, :2])*normal[:, :2]).sum(1)/normal[:, 2]
    height = np.full(len(xy), -np.inf if upper else np.inf)
    (np.maximum if upper else np.minimum).at(height, i, hits)
    assert np.isfinite(height).all()
    return height


def main():
    solids = np.array(json.loads((ROOT / "Saved/R17/collision.json").read_bytes()))
    raw = np.fromfile(OUT / "Bridge_C315.bin", dtype="<f4").reshape(-1, 3, 8)
    visible = raw[:, :, :3]/SCALE + PIVOT["C315"]
    local = RR.local(solids.reshape(-1, 3)).reshape(-1, 3, 3)
    assert local[:, :, 0].min() > -335 and local[:, :, 0].max() < -213
    # Only the stair and two landings extend beyond the parapets.
    s, y = local[:, :, 0], local[:, :, 1]
    south = (s >= -248.31) & (s <= -235.29) & (y >= -9.62) & (y < 0)
    north = (s >= -306.81) & (s <= -304.59) & (y <= 9.63) & (y > 0)
    assert ((abs(y) < 7.1) | south | north).all()
    data = json.loads((GEO / "c3/geo/final/tiles/T_C315.json").read_bytes())
    mesh, = [m for m in data["meshes"] if m["kind"] == "road"]
    road = np.array(mesh["vertices"])[mesh["faces"]]
    # Only crossings must be clear of the whole station footprint. Elevator
    # approaches end inside that footprint. Check them with elevators_check
    # and run the complete set (including the campus) with the game character.
    walks = json.loads((HERE / "walks.json").read_bytes())
    for name in ("AnneWest", "AnneEast", "CarolineWest", "CarolineEast",
                 "CarolineFromSouth", "CarolineFromNorth", "SouthLane", "NorthLane"):
        a, b, _ = walks[name]
        lane = name.endswith("Lane")
        # Plan-view exclusion at pedestrian height, including all pier feet.
        path = sh.buffer(sh.LineString([a, b]), 1.6 if lane else .45)
        for tri in (solids, visible):
            low = tri[tri[:, :, 2].min(1) < 14.9]
            assert not sh.intersects(path, sh.polygons(low[:, :, :2])).any(), name
        if lane:
            xy = np.linspace(a, b, 201)[37:-37]
            head = heights(visible, xy, False) - heights(road, xy, True)
            print(name, "minimum modeled clearance on centerline (m)", round(min(head), 3))
            assert min(head) > 3.9
    print("Station footprint and route checks passed")


if __name__ == "__main__":
    main()
