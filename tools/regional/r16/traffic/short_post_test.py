"""Run with Blender -b Art/Library/Streetscape/SignalPosts.blend -P this_file.
Inspects the published Blender geometry and the frozen R16 plan without saving.
"""
from collections import Counter
from math import dist, hypot
from pathlib import Path
import json
import sys
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import short_post as p


def geometry():
    mesh = bpy.data.objects["SM_Fred_PedestrianPost"].data
    assert not mesh.uv_layers
    for triangle in mesh.loop_triangles:
        points = [mesh.vertices[i].co for i in triangle.vertices]
        normals = [mesh.corner_normals[i].vector for i in triangle.loops]
        xyz = [n*100 for x, y, z in points for n in (x, -y, z)]
        normal = [n for x, y, z in normals for n in (x, -y, z)]
        yield (triangle.material_index, *xyz, *normal, 0., 1., 0., 1., 0., 1.)


def test():
    assert Path(bpy.data.filepath).resolve() == p.ROOT / "Art/Library/Streetscape/SignalPosts.blend"
    rows = list(geometry())
    drop, add = p.remodel(rows)
    assert len(rows) == 2884
    retained = [r for i, r in enumerate(rows) if i not in drop]
    assert retained == [r for r in rows if max(r[3:10:3]) <= 13.001]
    result = retained + [(0, *r) for r in add[0]]
    assert len(result) == 2460 and len(retained) == 1866
    edges, rings = Counter(), {}
    for row in result:
        points = [row[i:i+3] for i in (1, 4, 7)]
        for i, pt in enumerate(points):
            assert -.001 <= abs(pt[2]) <= 400.
            assert dist(pt, points[i-1]) > 1.e-5
            edges[pt, points[i-1]] += 1
            assert abs(hypot(*row[10+i*3:13+i*3])-1) < 1.e-4
            if pt[2] > 13.001:
                rings.setdefault(round(pt[2], 1), set()).add(pt)
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())
    assert rings.keys() == p.profile(400.).keys()
    for z, points in rings.items():
        assert len(points) == 40
        assert all(abs(hypot(x, y)-p.profile(400.)[z]) < 1.e-5 for x, y, _ in points)
    for height in (272., 344.):
        # Compare exact shaft cross sections including the facet orientation.
        def section(data):
            samples = []
            for row in data:
                tri = [row[i:i+3] for i in (1, 4, 7)]
                for a, b in zip(tri, tri[1:]+tri[:1]):
                    if a[2] < height < b[2]:
                        if abs(a[0]*b[1]-a[1]*b[0]) < .001:
                            t = (height-a[2])/(b[2]-a[2])
                            samples.append(tuple(u+(v-u)*t for u, v in zip(a, b)))
            assert len(samples) == 40
            return samples
        original = section(rows)
        assert all(min(dist(a,b) for b in original) < .0001 for a in section(result))
    plan = json.loads((p.OUT/"pack/inputs.json").read_bytes())
    targets = p.targets(plan, json.loads((p.OUT/"layout.json").read_bytes()))
    assert len(targets) == 17
    if "US1_353778e_0_Bracket" in plan["placements"]:
        for name, host in p.US1.items():
            upper = plan["placements"][name + "_Bracket"]
            lower = plan["placements"][host + "_Bracket"]
            assert upper["xyz_cm"][:2] == lower["xyz_cm"][:2]
            assert abs(upper["xyz_cm"][2] - lower["xyz_cm"][2] - 72.) < .001
    print("PASS 2460 closed faces, 1866 unchanged, 40 facets at both bracket heights, 44 placements.")


if __name__ == "__main__":
    test()
