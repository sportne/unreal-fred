"""Check US 1 stripe spacing, registration and seams on the serialized finish."""
import json

from race_paint import WORK, KEY, asphalt, build, load, np, sh, world
from ramp_build import clearance


def test_paint():
    inventory = json.loads((WORK/"inventory.json").read_bytes())[KEY]
    assert inventory["owner"]["profile"] == "NoCollision"
    spec, old = load(KEY, WORK/"input")
    receipt, faces = load(KEY, WORK/"output")
    assert receipt["input_sha256"] == spec["sha256"] and receipt["labels"] == spec["labels"]
    assert not receipt["drop_count"] and not (WORK/"output"/(KEY+".drop")).read_bytes()
    assert faces.tobytes() == build()[1].tobytes()
    origin, axes, base = asphalt()
    xyz = world(faces, receipt)
    lo, hi = clearance(base+[0, 0, 10], xyz)
    assert .00599 < lo <= hi < .00601 and faces["normal"][:, :, 2].min() > .99
    # R16 uses world UVs wrapped at each face's first vertex.
    uv = xyz[:, :, :2]/1.5 - faces["uv"][:, 0]
    assert abs(uv - np.rint(uv[:, :1])).max() < .00001
    assert np.allclose(faces["uv"][:, 1:], np.array([[[0., 0.]], [[0., .84]]]))

    st = (xyz[:, :, :2]-origin) @ axes.T
    assert (abs(st) < [10.706, 3.415]).all()
    before = (world(old, spec)[:, :, :2]-origin) @ axes.T
    added = sh.polygons(st)
    previous = sh.polygons(before)
    patch = sh.union_all(added)
    assert abs(patch.area - sh.area(added).sum()) < 1.e-9
    assert patch.intersection(sh.union_all(previous)).area == 0
    for slot in (0, 1):
        paint = sh.union_all(added[faces["slot"] == slot])
        clipped = sh.union_all(previous[old["slot"] == slot]).intersection(sh.box(-16, -4, 16, 4))
        merged = paint.union(clipped)
        for side in (-1, 1):
            if slot:
                # A single connected strip on each side through both joins.
                stripe = merged.intersection(sh.box(-16, min(0, side), 16, max(0, side)))
                assert isinstance(stripe, sh.Polygon) and not stripe.interiors
                assert stripe.covers(sh.LineString([(-15, side*.112), (15, side*.112)]))
                assert abs(stripe.area - 32*.11) < .0003
            else:
                line = sh.LineString([(-16, side*3.353), (16, side*3.353)])
                dashes = sorted(p.bounds[::2] for p in sh.get_parts(merged.intersection(line)))
                assert len(dashes) == 4
                assert all(abs(b-a-3.05) < .0001 for a, b in dashes[1:3])
                assert all(7.35 < c-b < 7.36 for (_, b), (c, _) in zip(dashes, dashes[1:]))
                assert abs(paint.area - 4*3.05*.12) < .0001
    print(f"{len(faces)} faces, {patch.area:.4f} m², lift {lo*1000:.4f}–{hi*1000:.4f} mm")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    test_paint()
