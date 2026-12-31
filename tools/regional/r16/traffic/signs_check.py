"""Offline sign tests against R16 roads. No changes to the installed or staged kit."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import signs as s
from signs import np
sys.path.insert(0, str(HERE.parent))
import roads


def check_mesh(mesh):
    assert mesh.shape[1:] == (3, 5) and np.isfinite(mesh).all()
    assert mesh[:, :, 3:].min() > 0 and mesh[:, :, 3:].max() < 1
    # Stress half the largest R16 tile, after the same conversion as a .bin.
    xyz = (mesh[:, :, :3] + [15000, -15000, 0]).astype("<f4")
    area = -np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0])
    assert np.linalg.norm(area, axis=1).min() > .05
    uv = mesh[:, :, 3:].astype("<f4")
    a, b = uv[:,1]-uv[:,0], uv[:,2]-uv[:,0]
    assert np.abs(a[:,0]*b[:,1] - b[:,0]*a[:,1]).min() > 1e-10
    # Each edge is closed and traversed once in each direction.
    edges = Counter((tuple(a), tuple(b)) for face in xyz for a, b in zip(face, face[[1,2,0]]))
    assert all(n == 1 and edges[b,a] == 1 for (a,b), n in edges.items())
    return area


def check_plate(mesh, key, slot):
    area = check_mesh(mesh)
    xyz = mesh[:, :, :3]
    assert np.allclose(np.ptp(xyz, axis=(0,1)), [s.dimensions(key)[0], .6, s.dimensions(key)[1]])
    assert ((xyz.mean(axis=1)*area).sum(axis=1) > 0).all()
    # Read a face in the viewer's frame. Top-left maps to the smaller UV pair.
    for sign in (-1, 1):
        face = mesh[area[:,1]*sign > 0]
        assert (face[:, :, 1] == sign*.3).all()
        width, height = s.dimensions(key)
        u = .5 + sign*face[:, :, 0]/width
        v = .5 - face[:, :, 2]/height
        rect = s.ALUMINUM if sign == 1 and key.startswith("@") else slot
        expected = np.stack(s._uv(u,v,rect), axis=-1)
        assert np.allclose(expected, face[:,:,3:])
    assert np.allclose(np.sum(area, axis=0), 0, atol=.015)


def check_mount(kit):
    post = s.post(270)
    check_mesh(post)
    assert np.allclose([post[:,:,2].min(), post[:,:,2].max()], [-8, 270])
    base = [0, 0, 117]
    for e, n in [(1,0), (0,1), (-1,0), (0,-1), (.8,-.6)]:
        for key, side, radius in (("@stop", 0, 3.2), ("@ped", 0, 10), ("@closed", 0, 3.2),
                                  ("Charles St", 1, 10), ("Charles St", -1, 10)):
            shape = s.place(kit, key, base, (e,n), 250, side=side, radius_cm=radius)
            area = check_mesh(shape)
            plate = shape[:len(kit[key])]
            facing = np.array([e, -n, 0])
            right = np.array([-n, -e, 0])
            assert area[0] @ facing > 0
            assert np.isclose((plate[:,:,2].min()+plate[:,:,2].max())/2, 367)
            station = plate[:,:,:3] @ (right * side if side else facing)
            assert np.isclose(station.min(), radius + (4 if side else 2))
            # Check both ends of the bracket engage the host and plate.
            bracket = shape[len(plate):,:,:3] @ (right * side if side else facing)
            assert bracket.min() < radius < station.min() < bracket.max()
    low = s.place(kit, "Charles St", base, (0,1), 270+s.FIRST_CENTER)
    high = s.place(kit, "US 1", base, (1,0), 270+s.FIRST_CENTER+s.PITCH)
    assert low[:,:,2].min() < base[2]+270 < low[:,:,2].min()+1
    assert high[:,:,2].min() < low[:,:,2].max() < high[:,:,2].min()+1


def check_shared_posts(kit):
    assert s.blade_post_height(217, []) == 217
    assert s.blade_post_height(350, [("@stop", 251)]) == 350
    for stack, gap in (
        ([("@stop", 251)], 15),
        ([("@stop", 271), ("@allway", 222)], 15),
        ([("@stop", 251), ("@closed", 251)], 24),
        ([("@yield", 251)], 24),
        ([("@oneway_left", 234)], 24),
        ([("@stop", 251), ("@oneway_right", 311), ("@closed", 251)], 24),
    ):
        cap = s.blade_post_height(217, stack)
        assert cap == s.blade_post_height(217, reversed(stack))
        base = [0, 0, 0]
        shaft = s.post(cap)
        low = s.place(kit, "Charles St", base, (1,0), cap+s.FIRST_CENTER)
        high = s.place(kit, "US 1", base, (0,1), cap+s.FIRST_CENTER+s.PITCH+s.SHARED_EXTENSION,
                       extension_cm=s.SHARED_EXTENSION)
        check_mesh(high)
        bottom = low[:len(kit["Charles St"]),:,2].min()
        assert np.isclose(high[:len(kit["US 1"]),:,2].min() - low[:,:,2].max(), 6)
        # Both connectors bite 6 mm into their support and the blade above.
        for key, shape, seat in (("Charles St", low, shaft), ("US 1", high, low)):
            plate, bracket = np.split(shape[:,:,2], [len(kit[key])])
            assert np.isclose(seat[:,:,2].max() - bracket.min(), .6)
            assert np.isclose(bracket.max() - plate.min(), .6)
        traffic = np.concatenate([s.place(kit, key, base, (0,1), center)
                                  for key, center in stack])[:,:,:3]
        assert gap <= bottom - traffic[:,:,2].max() < gap+1
        # Bound the projection onto either face at any blade orientation by
        # treating each traffic vertex as if directly in front of the blade.
        # Eye at 1.60 m, 45 degrees off normal at 2.5 m (STOP) or 5 m.
        distance = (250 if gap == 15 else 500) / np.sqrt(2)
        reach = np.linalg.norm(traffic[:,:,:2], axis=2)
        projected = 160 + (traffic[:,:,2]-160)*(distance-s.HALF_DEPTH)/(distance-reach)
        assert projected.max() < bottom, stack


def test_kit():
    links, fields, *_ = roads.sources()
    names = {p["name"] for p in links.values() if p["playable_m"] and " To " not in p["name"]}
    assert len(names) == 136
    speeds = {fields[i]["SPEED_MPH"] for i, p in links.items() if p["playable_m"]}
    assert speeds == {25, 35, 45}
    assert s.legend("William Street") == s.legend("William St")
    assert s.legend("Washington Avenue") == s.legend("Washington Ave")
    assert s.legend("US 1")["name"] == "US 1"
    assert s.legend("brown:Princess Anne St") == dict(face="brown", name="PRINCESS ANNE", suffix="ST")
    assert s.legend("Lafayette Blvd")["suffix"] == "BLVD"
    for name in ["Unnamed", "", "Emancipation Hwy To William St", " : ", "bad:William St"]:
        try:
            s.legend(name)
        except ValueError:
            continue
        raise AssertionError(name)

    keys = names | {"US 1", "Washington Avenue", "William Street"} | {"brown:"+n for n in names}
    s.OUT.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=s.OUT) as tmp:
        out = Path(tmp)
        kit = s.build(keys, out=out)
        receipt = json.loads((out / "atlas.json").read_bytes())
        assert s._layout(sorted(kit)) == s._layout(sorted(kit, reverse=True))
        assert set(kit) == keys.union(s.SIZES)
        with Image.open(out / s.PNG.name) as atlas:
            assert atlas.size == (s.WIDTH, s.HEIGHT)
            pixels = np.asarray(atlas)
            cells = np.zeros((s.HEIGHT, s.WIDTH), dtype=bool)
            cells[:80] = True
            for key, mesh in kit.items():
                slot = receipt["slots"][key]
                x, y, w, h = slot
                check_plate(mesh, key, slot)
                target = cells[y-s.PAD:y+h+s.PAD, x-s.PAD:x+w+s.PAD]
                assert target.shape == (h+2*s.PAD, w+2*s.PAD) and not target.any()
                target[:] = True
                art = pixels[y:y+h,x:x+w]
                if key == "@closed":
                    assert s.dimensions(key) == (76.2, 76.2)
                    # White perimeter, red disk, rectangular bar and separate lines of type.
                    assert (art[1, w//2] > 220).all()
                    assert (art[h//2, w//8:7*w//8] > 220).all()
                    assert art[h//2, w//12, 1] < 50
                    for row in (.291, .71):
                        text = art[int(row*h), w//6:5*w//6, 1]
                        assert (text > 210).sum() > w*.05 and (text < 50).sum() > w*.1
                assert np.all(pixels[y-1,x:x+w] == art[0])
                assert np.all(pixels[y+h,x:x+w] == art[-1])
                assert np.all(pixels[y:y+h,x-1] == art[:,0])
                assert np.all(pixels[y:y+h,x+w] == art[:,-1])
                assert np.ptp(art) > 140
        check_mount(kit)
        check_shared_posts(kit)
    print(f"Passed {len(kit)} signs, {len(names)} playable street names in both colors")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    test_kit()
