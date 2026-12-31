"""Check the serialized X95Y94 finish against ground, walk and signs."""
import json

from network_ground import Surface
from race import (KEY, INPUT, OUTPUT, LAWN, KERB, DRAIN, SLAB,
                  build, load, np, sh, support, world)
from ramp_build import clearance
from ramp_cut import rim


def test_race():
    inventory = json.loads((INPUT.parent / "inventory.json").read_bytes())
    assert inventory[KEY]["owner"]["profile"] == "NoCollision"
    spec, faces = load(KEY, OUTPUT)
    old, generated = build()
    assert spec["input_sha256"] == old["sha256"] and spec["labels"] == old["labels"]
    assert not spec["drop_count"] and not (OUTPUT / (KEY+".drop")).read_bytes()
    assert faces.tobytes() == generated.tobytes()
    origin, axes, base, _ = support()
    assert np.isfinite(faces["uv"]).all()
    all_xyz = world(faces, spec)
    faces = faces[faces["normal"][:, 0, 2] > 0]
    xyz = world(faces, spec)
    st = (xyz[:, :, :2] - origin) @ axes.T
    triangles = sh.polygons(st)
    patch = sh.union_all(triangles)
    assert isinstance(patch, sh.Polygon) and not patch.interiors
    assert abs(patch.area - sh.area(triangles).sum()) < 1.e-8
    assert len(rim(xyz)) == len(patch.exterior.coords)-1
    # The only open 3D edges must be the buried bottoms of the skirts.
    bottom = rim(all_xyz)
    assert len(bottom) == len(rim(xyz))
    for a, b in rim(xyz):
        assert any(np.allclose([a, b], [c, d] + np.array([0., 0., .02]), rtol=0, atol=.00001)
                   for c, d in bottom)
    areas = {k: sh.area(triangles[faces["slot"] == k]).sum() for k in (LAWN, KERB, DRAIN, SLAB)}
    assert np.allclose(list(areas.values()), [76.43, 5.32, 9.84, 45.92], atol=.01)
    # Independent outline from the four old corners. Check both mouths
    # and track US 1 along the true skewed edge of its retained pavement.
    outline = sh.Polygon([(6.216, -5.1), (4.231, 5.1), (11.295, 5.1), (15.763, -5.1)])
    assert patch.buffer(.015).covers(outline)
    assert (st[..., 0]+.438*st[..., 1]).max() < 13.533
    lo, hi = clearance(base, xyz)
    assert .0139 < lo < .0141 and .0409 < hi < .0411
    for key in (KEY, KEY+"_Apron"):
        before, rows = load(key, INPUT)
        near = world(rows, before)
        overlap = sh.intersects(patch, sh.polygons((near[:, :, :2]-origin) @ axes.T))
        if key == KEY:
            assert set(rows["slot"][overlap]) == {SLAB}
            assert clearance(near[overlap], xyz)[0] > .0059
        else:
            assert not overlap.any()
    # Sample a 1.50 m wide run down Amaret. At each old return, ensure
    # the through slab covers both the old curb and its gutter.
    ground = Surface([("ground", base)], origin[None])
    finish = Surface([("walk", xyz[faces["slot"] == SLAB])], origin[None])
    across = np.arange(-8.84, 7.38, .01)
    x = np.linspace(.62, 2.12, 31)[:, None] + 5.234 - .1946*across
    xy = np.stack((x, np.broadcast_to(across, x.shape)), axis=2) @ axes + origin
    heights, _ = finish.probe(xy.reshape(-1, 2))
    below, _ = ground.probe(xy.reshape(-1, 2))
    assert np.isfinite(heights).all() and np.isfinite(below).all()
    assert abs(np.diff(heights.reshape(x.shape), axis=1)).max() < .006
    assert abs(np.diff(below.reshape(x.shape), axis=1)).max() < .014
    for point in [(-1221.9315, 1347.0159), (-1201.9199, 1346.7730)]:
        assert patch.distance(sh.Point((point-origin) @ axes.T)) > 1.75
    print(f"{len(all_xyz)} faces, {patch.area:.2f} m², {lo*1000:.2f} to {hi*1000:.2f} mm above collision")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    test_race()
