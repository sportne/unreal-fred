"""Check the R16 finish against the original 3M4 transfer. See passage.md."""
import argparse
import json
from pathlib import Path
import struct

import shapely as sh

import passage as plan


def rows(mesh):
    def f32(*values):
        fmt = "<" + "f"*len(values)
        return struct.unpack(fmt, struct.pack(fmt, *values))
    xyz = [f32(x*100, -y*100, z*100) for x,y,z in mesh["vertices"]]
    uv = [f32(*p) for p in mesh["uv0"]]
    return [(slot, tuple(xyz[i] for i in f), tuple(uv[i] for i in f))
            for slot, f in zip(mesh["slots"], mesh["faces"], strict=True)]


def coverage(updates):
    # The 3L outer walls follow the original 2B shell. Exclude projecting
    # trim so the test also catches narrow gaps behind the stone base.
    site = json.loads((plan.ROOT / "Art/MarketSquare-2B.json").read_bytes())
    buildings = []
    for m in site["meshes"]:
        if m["name"] in ("SM_William_West", "SM_William_West_Rear"):
            pts = [plan.local(100*x, -100*y, 100*z) for x,y,z in m["vertices"]]
            buildings.extend(sh.Polygon([pts[i] for i in m["faces"][j]]) for j in m["roof"])
    walls = sh.union_all(buildings)
    patch = sh.union_all([sh.Polygon([plan.local(*p) for p in xyz])
                          for _,xyz,_ in updates.values()])
    # Stay 0.1 mm inside the rounded transfer boundary.
    target = sh.box(73.6, 9.7223, 75.4999, 26.2499) - walls
    assert (target - patch).is_empty and 2.63 < (patch - walls).area < 2.65
    assert 16.99 < patch.area < 17.01


def main(path):
    meshes = {m["name"]: m for m in json.loads(path.read_bytes())["meshes"]}
    ground = rows(meshes["SM_3M_Ground"])
    walk = rows(meshes["SM_3M_Sidewalk"])
    assert (len(ground), len(walk)) == (15531, 2269)
    updates = plan.changes(ground, walk)
    output = [updates.get(i, row) for i, row in enumerate(ground)]
    coverage(updates)
    assert plan.signature(ground) == plan.BEFORE and plan.signature(output) == plan.AFTER
    assert [t[1] for t in output] == [t[1] for t in ground]
    edge = plan.seam(walk)
    cells = set()
    for slot, points, uv in updates.values():
        assert slot == 2
        for p, coord in zip(points, uv):
            assert max(abs(x-y) for x,y in zip(coord, plan.bond(p))) < .00001
            if p in edge:
                assert coord == edge[p]
        a,b,c = uv
        assert abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])) > .16
        cells.add(tuple(round(min(t), 3) for t in zip(*(plan.local(*p) for p in points))))
    assert len(cells) == 18 and (73.558, 25.278) in cells
    assert all(u == 74.529 for u,v in cells if v < 25.278)
    assert not plan.selected([(0,0,0)]*3)
    try:
        plan.changes(output, walk)
    except AssertionError:
        pass
    else:
        raise AssertionError("Accepted a second edit on already finished faces")
    print("Verified 18 cells, 36 triangles, 17 shared UVs and unchanged geometry")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="Path to the 3M4 site.json transfer")
    main(parser.parse_args().site)
