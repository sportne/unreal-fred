"""Check the staged Rocky Lane additions before running ue_connections.py."""
import json

from network_ground import block_data
from ramp_cut import rim
from rocky import (BRICK, CM, COBBLE, CURB, GRASS, INPUT, IRON, OUTPUT, PINS, SLAB, STONE,
                   WALLS, Surface, lane, load, local, np, sh)


def readback(key, folder):
    old, source = load(key, INPUT)
    spec, faces = load(key, folder)
    assert spec["input_sha256"] == old["sha256"] == PINS[key]
    assert spec["origin_cm"] == old["origin_cm"]
    drop = np.fromfile(folder/(key+".drop"), dtype="<i4")
    assert len(drop) == len(set(drop)) == spec["drop_count"]
    xyz = local((faces["xyz"] + spec["origin_cm"]) / CM)
    labels = np.array(spec["labels"])[faces["slot"]]
    assert np.isfinite(xyz).all() and np.isfinite(faces["uv"]).all()
    assert np.allclose(np.linalg.norm(faces["normal"], axis=2), 1)
    if key != "C315":
        # The visual overlays must still cover the same support. Only the
        # parallel slabs and the small lawn seam at the lower walk can change.
        assert np.isin(source["slot"][drop],[old["labels"].index(m) for m in (SLAB,GRASS)]).all()
        lawn = drop[source["slot"][drop] == old["labels"].index(GRASS)]
        if len(lawn):
            bounds = local((source["xyz"][lawn] + spec["origin_cm"]) / CM)
            assert key=="X101Y103" and len(lawn)==8
            assert np.all((bounds[:,:,1] > -6.721) & (bounds[:,:,1] < -6.609))
        assert (faces["normal"][:,:,2] > 0).all()
        before, after = (sh.union_all(sh.polygons(p["xyz"][:,:,:2].astype(float)/100))
                         for p in (source[drop], faces))
        assert before.symmetric_difference(after).area < .001
    else:
        assert not len(drop)
    return xyz, labels


def check_barrier(iron, walls, ground):
    # Measure the five closed members in the actual float32 export.
    assert len(iron)==140 and not rim(iron)
    members = iron.reshape(5,-1,3)
    low, high = members.min(1), members.max(1)
    assert np.allclose((high-low)[2:], [.042,2.31,.072], atol=.0001)
    assert np.allclose(low[3:,2]-high[2:4,2], .24, atol=.0001)
    floor, finish = ground.probe((low[:2,:2]+high[:2,:2])/2)
    assert (finish==COBBLE).all() and np.allclose(low[:2,2],floor-.10,atol=.001)
    assert np.allclose(high[:2,2]-floor,.82,atol=.01)
    assert .09 < low[2,2]-floor.max() < .13
    assert high[2:,0].min() > low[:2,0].max() and high[4,2] < high[:2,2].min()
    footprint = sh.union_all(sh.polygons(iron[:,:,:2]))
    assert footprint.bounds[0]>8.45  # Entirely behind the Caroline walk.
    for side in (-1,1):
        wall = sh.union_all(sh.polygons(walls[side*walls[:,0,1]>0,:,:2]))
        assert wall.distance(footprint)>1.25
        route = np.array([[7.1,side*3.21],[10.1,side*.63]])
        line = sh.LineString(route)
        assert min(line.distance(obstacle) for obstacle in (footprint,wall))>.625
        z,_ = ground.probe(np.linspace(*route,201))
        assert np.isfinite(z).all() and abs(np.diff(z)).max()<.01


def check_joins(xyz, labels, overlays):
    # Both south paths, including the former grass break at -6.61 to -6.72.
    groups = [(label,points[names==label]) for points,names in [(xyz,labels),*overlays]
              for label in set(names)]
    combined = Surface(groups,np.array([[50.,0.]]),51)
    for center, edge in ((21.6,-6.6),(66.2,-6.71)):
        for x in np.linspace(center-.6,center+.6,7):
            y = np.arange(edge,0,.004)
            z,names = combined.probe(np.column_stack([np.full_like(y,x),y]))
            assert np.isfinite(z).all() and abs(np.diff(z)).max()<.008
            assert set(names)=={SLAB,COBBLE}
    # Count exposed crowns independently from the mesh. Each must have
    # eight buried edge points below the original grass collision surface.
    turf = Surface([("turf",xyz[labels==GRASS])],np.array([[72.,0.]]),14)
    patches = xyz[(labels==COBBLE)&(xyz[:,:,0].mean(1)>59)&(abs(xyz[:,:,1]).max(1)<1.6)]
    vertices = np.unique(patches.reshape(-1,3),axis=0)
    delta = vertices[:,2]-turf.probe(vertices[:,:2])[0]
    finite = delta[np.isfinite(delta)]
    assert finite.min()>-.0041 and finite.max()<.0151
    assert (finite>.009).sum()==216 and (finite<-.003).sum()==8*216


def test_rocky(folder=OUTPUT):
    inventory = json.loads((INPUT.parent/"inventory.json").read_bytes())
    for key in PINS:
        assert inventory[key]["owner"]["profile"] == ("BlockAll" if key=="C315" else "NoCollision")
    base = Surface([("road",lane())], np.array([[50.,0.]]), 51)
    xyz, labels = readback("C315",folder)
    ground = Surface([(name,xyz[labels==name]) for name in set(labels)-{IRON}], np.array([[50.,0.]]), 51)
    # Deliberate gaps for both side entrances. The wall bodies and their
    # overhanging caps must be closed even when viewed from below.
    walls = (labels == STONE) | ((labels == COBBLE) & (abs(xyz[:,:,1]).min(1)>1.65))
    assert not rim(xyz[walls])
    check_barrier(xyz[labels==IRON],xyz[walls],ground)
    assert abs(xyz[walls,:,1]).min()>1.8 and abs(xyz[walls,:,1]).max()<2.8
    fixtures = local(block_data()[0])
    gap = sh.distance(sh.union_all(sh.polygons(xyz[walls,:,:2])), sh.points(fixtures))
    assert gap.min() > 1.3
    for side, profile in WALLS:
        s,h = np.asarray(profile).T
        x = np.linspace(s[0]+.05, s[-1]-.05, 201)
        points = np.column_stack([x,np.full_like(x,side*2.28)])
        height = ground.probe(points)[0] - base.probe(points)[0]
        assert np.allclose(height, np.interp(x,s,h), atol=.21)
    # Quantized support beneath the barrier and down the full length of the lane.
    x = np.linspace(5.45,94.53,4455)
    for t in np.linspace(-1.5,1.5,13):
        points = np.column_stack([x,np.full_like(x,t)])
        z, names = ground.probe(points)
        assert np.isfinite(z).all() and abs(np.diff(z)).max()<.02
        assert ((z-base.probe(points)[0])>.013).all()
        assert (names[(x>5.65)&(x<8.38)]==BRICK).all()
        assert (names[(x>82)&(x<94.38)]==GRASS).all()
        assert names[0]==names[-1]==CURB
        if abs(t)<.5:
            assert (names[(x>8.45)&(x<60)]==COBBLE).all()
    check_joins(xyz,labels,[readback(key,folder) for key in ("X101Y103","X102Y103")])
    print("Rocky Lane grade, materials, fixtures, barrier, both passages and four wall sections passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    test_rocky()
