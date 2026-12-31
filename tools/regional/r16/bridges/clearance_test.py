"""Offline intersection proof from retained R8i and C3 source products.

Run python -B tools/regional/r16/bridges/clearance_test.py with numpy and
shapely 2. The Unreal commandlet uses only the adopted packages and pins.
"""
import json
from math import floor

import numpy as np
import shapely as sh

import clearance as p


def rail_mesh(tile):
    source = p.ROOT/f"Saved/phase4c/c3/blender/publish/{tile}/current.json"
    m, = [m for m in json.loads(source.read_bytes())["meshes"] if m["kind"] == "rail"]
    # Match the precision of the packaged local-cm vertex buffers.
    v = (np.asarray(m["vertices"])*100).astype("<f4").astype(float)/100
    v += [-1000,-3000 if tile=="C308" else -1000,0]
    return v[m["faces"]]


def elevation(triangles,xy):
    a = triangles[:,0]
    normal = np.cross(triangles[:,1]-a,triangles[:,2]-a)
    assert np.all(normal[:,2] != 0)
    return a[:,2]-np.sum((xy-a[:,:2])*normal[:,:2],axis=1)/normal[:,2]


def crossing():
    q = np.fromfile(p.ROOT/"Saved/regional-rollout/R8i/C314.heights","<f4").reshape(201,201)
    old = {k:float(q[k]) for k in p.GRID}
    assert p.signature(old) == p.BEFORE
    z,n = old.copy(),{}
    p.correct(z,n)
    assert len(p.HEIGHTS) == 21 and len(p.FACES) == 5000
    assert all(z[k] <= old[k] for k in p.GRID)
    assert all(150<i<200 and 150<j<200 for i,j in set(n)|set(p.HEIGHTS))
    for i,j in p.GRID:
        if 150<i<200 and 150<j<200:
            assert n.get((i,j),p.normal(old,i,j)) == p.normal(z,i,j)
    # Check both the C308 track bed and its C314 shoulders.
    rails = np.vstack([rail_mesh("C314"),rail_mesh("C308")])
    polygons = sh.polygons(rails[:,:,:2])
    tree = sh.STRtree(polygons)
    expected = {}
    for i in range(183,186):
        for j in range(154,163):
            xy = [i*10-2000,-j*10]
            idx = tree.query(sh.Point(*xy),predicate="intersects")
            if len(idx):
                grade = min(elevation(rails[idx],xy))
                # Move only nodes without allowance for interpolation. A
                # 40 cm setback leaves 12 cm through the change of slope.
                if old[i,j]/100 > grade-.125:
                    expected[i,j] = floor((grade-.40)*1000)/10
    assert expected == p.HEIGHTS
    faces = [face for face in p.FACES if all(182<=i<=186 and 153<=j<=163 for i,j in face)]
    assert len(faces) == 80
    assert all(not set(face).intersection(expected) or face in faces for face in p.FACES)

    def triangles(h):
        return np.asarray([[(i*10-2000,-j*10,float(np.float32(h[i,j]))/100)
                            for i,j in face] for face in faces])
    before,after = triangles(old),triangles(z)
    coarse = sh.polygons(before[:,:,:2])
    i,j = tree.query(coarse,predicate="intersects")
    cuts = sh.intersection(coarse[i],polygons[j])
    xy,r = sh.get_coordinates(cuts,return_index=True)
    # The difference between two planes is affine on each overlap. Its
    # minimum is attained at a vertex of the clipped polygon.
    grade = elevation(rails[j[r]],xy)
    worst = [min(grade-elevation(mesh[i[r]],xy)) for mesh in (before,after)]
    assert -8.82 < worst[0] < -8.81 and worst[1] > .11998, worst
    print(f"{len(xy)} intersections, minimum rail clearance {worst[0]:.4f} -> {worst[1]:.4f} m")


if __name__ == "__main__":
    assert __debug__
    crossing()
