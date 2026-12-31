"""Offline test of final single-precision coordinates and collision. No UE imports."""
from collections import Counter
import unittest
from unittest.mock import patch
if __package__:
    from . import bridge_plan as p
else:
    import bridge_plan as p

def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):
    x,y,z=a
    i,j,k=b
    return y*k-z*j,z*i-x*k,x*j-y*i

def intersects(a,b,t):
    # Two-sided segment / triangle test. C399 is double-sided complex collision.
    v,w=minus(t[1],t[0]),minus(t[2],t[0])
    d=minus(b,a)
    n=cross(d,w)
    det=dot(v,n)
    if abs(det)<1e-9:return False
    s=minus(a,t[0])
    u=dot(s,n)/det
    if u<0 or u>1:return False
    q=cross(s,v)
    f=dot(d,q)/det
    return f>=0 and u+f<=1 and 0<=dot(w,q)/det<=1

def hits(tris,probe):
    a,b=(p.cm(probe[k]) for k in ("start","end"))
    return any(intersects(a,b,t) for t in tris)

class Bridge(unittest.TestCase):
    def test_successor_requires_the_installed_cambridge_mesh(self):
        tile = "C320"
        pin = p.PINS[tile]
        original = pin["installed"]
        part = dict(actor=pin["actor"], before_sha=original["actor_sha"],
                    original=pin["derived"], original_sha=original["mesh_sha"],
                    mesh="/Game/World/Regional/Bridges/SM_Test", mesh_sha="art",
                    actor_sha="updated")
        def receipt(_):
            return p.json.dumps({"actors": {tile: part}}).encode()
        with patch.object(p.Path, "is_file", return_value=True), \
             patch.object(p.Path, "read_bytes", receipt), \
             patch.object(p, "check_package", return_value="art"):
            state = p.installed(tile)
            self.assertEqual(state["actor_sha"], "updated")
            self.assertEqual(state["successor"], part["mesh"])
            self.assertEqual(state["identity"], original["identity"])
            for key in ("before_sha", "original", "original_sha", "actor", "mesh", "mesh_sha"):
                with patch.dict(part, {key: "other"}), self.assertRaises(AssertionError):
                    p.installed(tile)

    def test_pins(self):
        p.check_layout()
        probes=p.probes()
        self.assertEqual(len(probes),23)
        if (p.SHAPE/"probes.json").exists():
            self.assertEqual(p.read(p.SHAPE/"probes.json",p.PROBES_RAW),probes)
        if (p.SHAPE/"repair.json").exists():
            p.shape()  # Reject a stale generated file even without the C3 sources.
        for tile,r in p.PINS.items():
            self.assertNotEqual(r["derived"], r["mesh"])
            self.assertTrue(r["mesh"].endswith(r["settings"]["tags"]["WP_Fingerprint"][:16]))
            self.assertTrue(r["derived"].endswith(r["target_shape"][:12]))
            actor_sha=p.installed(tile)["actor_sha"] if "installed" in r else r["actor_hash"]
            self.assertEqual(p.digest(p.file(r["actor"])),actor_sha)
            if "installed" in r:
                self.assertEqual(p.digest(p.file(r["derived"])),r["installed"]["mesh_sha"])

    def test_restore_guards(self):
        # Simulate a failed second actor save with only the first actor changed.
        pins={k:{a:b for a,b in r.items() if a!="installed"} for k,r in p.PINS.items()}
        hashes,receipts={},{}
        for tile,r in pins.items():
            actor=p.file(r["actor"])
            hashes[actor]=r["actor_hash"]
            hashes[p.OUT/"before"/actor.name]=r["actor_hash"]
            hashes[p.file(r["derived"])]=tile+" mesh"
            receipts[tile+"_mesh.json"]=dict(path=r["derived"],sha=tile+" mesh")
        a=p.file(pins["C320"]["actor"])
        hashes[a]="saved"
        receipts["C320_actor.json"]=dict(path=pins["C320"]["actor"],sha="saved")
        def read(path):
            return p.json.dumps(receipts[path.name]).encode()
        with patch.multiple(p,PINS=pins,check_layout=lambda:None,
                            digest=hashes.__getitem__,check_package=hashes.__getitem__), \
             patch.object(p.Path,"read_bytes",read), \
             patch.object(p.Path,"exists",lambda path:path in hashes):
            actors,meshes=p.rollback_plan()
            self.assertEqual([r[0] for r in actors],[a])
            self.assertEqual(len(meshes),3)
            for path in (a,p.OUT/"before"/a.name,p.file(pins["C399"]["derived"])):
                orig=hashes[path]
                hashes[path]="unexpected"
                with self.assertRaises(AssertionError):
                    p.rollback_plan()
                hashes[path]=orig

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not p.C3.exists():
            raise unittest.SkipTest(f"Original C3 tiles and Blender exports absent from {p.C3}")
        if (p.SHAPE/"repair.json").exists():
            repair=p.shape()
        else:
            if __package__:
                from . import bridge
            else:
                import bridge
            repair=bridge.build()
            # Match the pinned Windows write_text output without writing to Saved.
            raw=(p.json.dumps(repair,indent=2)+"\n").replace("\n","\r\n").encode()
            assert p.sha256(raw).hexdigest()==p.REPAIR, "Generated Cambridge repair changed"
        with patch.object(p,"shape",return_value=repair):
            cls.plans={tile:p.plan(tile) for tile in p.PINS}

    def test_collision(self):
        _,old,new=self.plans["C399"]
        for q in p.probes():
            with self.subTest(probe=q["id"]):
                self.assertEqual(hits(new,q),q["expect"]=="hit")
                self.assertEqual(hits(old,q),not q["id"].startswith("Far"))

    def test_unchanged(self):
        for tile,(_,old,new) in self.plans.items():
            n,r,a=p.COUNTS[tile]
            self.assertEqual(len(new),n-r+a)
            self.assertEqual(sum((Counter(old)-Counter(new)).values()),r)
            for t in Counter(new)-Counter(old):
                x=cross(minus(t[1],t[0]),minus(t[2],t[0]))
                self.assertGreater(dot(x,x),1.)
            if tile!="C399":
                added=Counter(p.key(t) for t in (Counter(new)-Counter(old)).elements())
                for tri,count in added.items():
                    rev=tuple(reversed(tri))
                    self.assertEqual(count,added[min(rev[i:]+rev[:i] for i in range(3))])

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    unittest.main()
