"""Fall Hill at US 1. Finish the two exposed median tips under the walk heads.

The VBMP aerial at J353552s and J353778e shows paved tips. The slab finish
and depth are estimates fitted to the existing split carriageways and R16
landings. Reuse the Blocks04 slab material and 8 mm overlay convention.
Extend each incoming ladder across the opposite outbound lanes. The
continuations use the same ladder artwork on both sides for visibility.
Both are finish changes only, leaving collision intact.
"""
import json

from network import OUT, roads, np, sh
from network_ground import Surface, surfaces
from cross_geometry import pavement, regular

SLAB = "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab"
ARMS = {"626135e": 1, "626133s": -1}


def paint():
    """Return UE world cm and UV0 for the existing non-colliding stripe batch."""
    index = json.loads((OUT / "junctions.json").read_bytes())
    nodes = {j["id"]: j["xy"] for j in index["junctions"]}
    a, b = np.array([nodes["J353552s"], nodes["J353778e"]])
    center = (a+b)/2
    x, y = (b-a)/np.linalg.norm(b-a)
    # Local X follows Fall Hill. The two median tips point along +/- Y.
    frame = np.array([[x,-y], [y,x]])
    _, _, mesh, ext = roads.sources()
    asphalt = Surface([(key, tri) for key, (tri, _) in mesh.items()] +
                      [("ext", ext)], center[None], 15).xyz
    paved = sh.union_all(sh.polygons(asphalt[:, :, :2]))
    surface = Surface(surfaces(), center[None], 15)
    ground = surface.xyz[surface.labels == "ground"] - [0,0,10]
    support = sh.polygons(ground[:, :, :2])
    marks = json.loads((OUT / "markings.json").read_bytes())
    poles = json.loads((OUT.parent / "layout.json").read_bytes())["poles"]
    result = []
    for arm, sign in ARMS.items():
        landing, = [m["access"]["left"] for m in marks["markings"]
                    if m["role"] == "crossing" and m["arm"] == arm]
        assert landing["finish"] == "ground" and abs(landing["step"]) < .01
        # The 10.2 m crossing street sets the inboard limit. Stop the
        # overlay 60–65 cm beyond the walk post, perpendicular to the median.
        window = sh.transform(sh.box(-5, sign*5, 5, sign*9.2),
                              lambda xy: xy @ frame.T + center)
        pad, = [g for g in sh.get_parts(window - paved) if g.area > 1.]
        assert 21 < pad.area < 26
        post = poles["P_" + arm + "_0_1"]["xyz"]
        assert pad.contains(sh.Point(post[:2]).buffer(.4))
        assert pad.contains(sh.Point(landing["xy"]).buffer(.55))
        # Interpolate every clipped corner on its own R3 parent triangle.
        tri = roads.fit(ground, support, pad, .008)
        xy = tri[:, :, :2] / [100, -100]
        pieces = sh.polygons(xy)
        assert abs(pad.area - sh.area(pieces).sum()) < .00005
        assert sh.symmetric_difference(sh.union_all(pieces), pad).area < .00005
        # Match the 4.5 m by 3.5 m repeat in blocks/expansion/public.py,
        # aligned to this street and centered per triangle for half UVs.
        uv = (xy-center) @ frame / [-4.5,3.5]
        tri[:, :, 3:] = uv - np.rint(uv.mean(1, keepdims=True))
        result.append(tri)
    return np.concatenate(result)


def links():
    """Straight across the refuge to the far sidewalk, on the live road triangles."""
    source, _, mesh, ext = roads.sources()
    rows = json.loads((OUT / "markings.json").read_bytes())["markings"]
    old = []
    for file in ("paint.npz", "retained/surfaces.npz"):
        with np.load(OUT / file) as data:
            for tri in data.values():
                old.append(tri[:, :, :2] / [100, -100])
    protected = sh.STRtree(sh.polygons(np.concatenate(old)))
    surface = Surface(surfaces(), np.array([[-1324.,1172.]]), 20)
    result = []
    for original, other, count in (("626135e","353778e",8), ("626133s","353552s",7)):
        row, = [r for r in rows if r["arm"] == original and r["role"] == "crossing"]
        assert row["style"] == "ladder" and row["skew"] == 0
        left, right = [np.array(row["access"][k]["xy"]) for k in ("left","right")]
        direction = (left-right)/np.linalg.norm(left-right)
        side = np.array([-direction[1], direction[0]])
        tri = pavement(other, source, mesh, ext)
        polys = sh.polygons(tri[:, :, :2])
        axis = sh.LineString([left, left+16*direction])
        span = axis & sh.union_all(polys)
        assert span.geom_type == "LineString" and 6.7 < span.length < 7.4
        near, far = sorted(axis.project(sh.Point(p)) for p in span.coords)
        center = left + .5*(near+far)*direction
        shape = sh.union_all([regular(center + .85*i*direction, direction, side, .20, -1.10, 1.10)
                              for i in np.arange(count)-(count-1)/2])
        assert not protected.query(shape, predicate="dwithin", distance=.1).size
        faces = roads.fit(tri, polys, shape, .006)
        pieces = sh.polygons(faces[:, :, :2]/[100, -100])
        assert abs(sh.area(pieces).sum() - .88*count) < .00001
        assert sh.symmetric_difference(sh.union_all(pieces), shape).area < .00001
        result.append(faces)

        # Check the full route and both sides of the capsule at 2 cm
        # intervals, including the transitions off and onto road support.
        start, end = right-.44*direction, left+(far+1.14)*direction
        heights, labels = surface.probe(np.array([start,end]))
        assert list(labels) == ["SiteSlab","SiteSlab"]
        first = pavement(original, source, mesh, ext)
        support = Surface([("ground",surface.xyz-[0,0,10]), ("in",first), ("out",tri)],
                          center[None], 25)
        length = np.linalg.norm(end-start)
        for offset in (0, -.34, .34):
            samples = start + np.arange(0, length, .02)[:,None]*direction + offset*side
            z, _ = support.probe(samples)
            assert np.isfinite(z).all() and np.max(np.abs(np.diff(z))) < .04
            assert np.max(np.abs(z[50:]-z[:-50])) < .08
        if __name__ == "__main__":
            print(other, "UE start", np.r_[start*[100,-100], (heights[0]-10)*100+155],
                  "yaw", np.degrees(np.arctan2(-direction[1],direction[0])), "cm", length*100)
    return np.concatenate(result)


if __name__ == "__main__":
    faces = np.concatenate([paint(), links()])
    packed = (faces[:, :, :3] - [-135000,-105000,0]).astype("<f4")
    normals = np.cross(packed[:,1]-packed[:,0], packed[:,2]-packed[:,0])
    assert np.all(normals[:,2] < -.001)
    assert np.all(np.floor(faces[:,:,:2] / 30000) == [-5,-4])
    print("Fall Hill X95Y96:", len(faces), "triangles,", -normals[:,2].sum()/20000, "m²")
