"""Self-contained future-area example and geometry tests. No C1 source required."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from divisions import OUT, ROT, area, audit, candidate, dump, inspect, np, read, sh


def example():
    """Three simple boxes, two adjacent parcels each, and two sampled roofs."""
    mesh = dict(name="demo", kind="building", objects=[], vertices=[], faces=[])
    scene = dict(meshes=[mesh], instances=[dict(mesh="demo", position=[0,0,0], yaw=0)])
    evidence = dict(sources="Synthetic example only", vgin_parcels={}, nad=[], usgs_xyz=[])
    for number,x in enumerate([0,30,60],1):
        key = f"VGIN:{number}"
        first = len(mesh["faces"])
        offset = len(mesh["vertices"])
        for z in (0,8):
            for uv in [(x,0),(x+20,0),(x+20,12),(x,12)]:
                mesh["vertices"].append([*(np.array(uv) @ ROT.T),z])
        faces = [(4,5,6),(4,6,7),(0,2,1),(0,3,2)]
        for a in range(4):
            b = (a+1)%4
            faces.extend([(a,b,b+4),(a,b+4,a+4)])
        mesh["faces"].extend([[i+offset for i in face] for face in faces])
        mesh["objects"].append(dict(id=key, source="vgin_city", start=first, count=len(faces),
                                    parts=[dict(id=key+"/body",start=first,count=len(faces))]))
        for j in (0,10):
            evidence["vgin_parcels"][str(x+j)] = sh.geometry.mapping(sh.box(x+j,0,x+j+10,12))
        evidence["nad"].extend([[x+4,6,"Example",1],[x+16,6,"Example",2]])
        for u in range(1,20):
            for v in range(1,12):
                evidence["usgs_xyz"].append([x+u,v,7 if u<10 else 11])
    return scene,evidence


class TestDivisions(unittest.TestCase):
    def test_preseed(self):
        source,_ = example()
        source.pop("instances")
        source.update(tile="+01_-01",frame="local tmerc m, z NAVD88")
        for o in source["meshes"][0]["objects"]:
            o["face_start"] = o.pop("start")
            o["face_count"] = o.pop("count")
            del o["parts"]
        source["meshes"][0]["objects"][0]["height_src"] = "ODbL ref"
        bodies,_,skip = inspect(source)
        self.assertEqual(set(skip),{"VGIN:1"})
        self.assertEqual(len(bodies),2)

    def test_tile_translation(self):
        source,_ = example()
        old = inspect(source)[0]
        pivot = np.array([750.,-250.,0.])
        source["instances"][0]["position"] = pivot.tolist()
        source["meshes"][0]["vertices"] = (np.array(source["meshes"][0]["vertices"])-pivot).tolist()
        parents,_,skipped = inspect(source)
        self.assertFalse(skipped)
        for key,(shape,base,top) in parents.items():
            self.assertLess(shape.symmetric_difference(old[key][0]).area,1e-8)
        source["instances"][0]["yaw"] = 45
        self.assertEqual(len(inspect(source)[2]),3)

    def test_subsequent_area(self):
        OUT.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUT) as temp:
            base = Path(temp)
            seed,live,evidence,review = [base/(name+".json") for name in ("seed","live","evidence","decision")]
            demo,data = example()
            dump(seed,demo)
            dump(evidence,data)
            first = area(seed,seed,evidence,base/"before")
            self.assertEqual(len(first["rows"]),3)
            approved = {}
            for key,row in first["rows"].items():
                self.assertTrue(row["review"])
                x = (int(key[5:])-1)*30
                approved[key] = dict(pin=row["pin"],reason="Synthetic roof jump",
                    lines=[[(x+10,-1),(x+10,13)]],
                    regions=[[1,1,[x+4,6],7,"front"],[2,2,[x+16,6],11,"front"]])
            plan = dict(approved=approved,seed_sha256=first["seed_sha256"],evidence_sha256=first["evidence_sha256"])
            dump(review,plan)
            mesh = demo["meshes"][0]
            mesh["objects"][0]["parts"].append(dict(id="VGIN:1/C0001"))
            mesh["vertices"][4][2] = 12
            # A horizontal edit to the second body preserves both height levels.
            mesh["vertices"][8][0] += .1
            mesh["vertices"][12][0] += .1
            dump(live,demo)
            after = area(seed,live,evidence,base/"after",review)
            self.assertEqual(set(after["skipped"]),{"VGIN:1","VGIN:2"})
            self.assertEqual(set(after["exports"]),{"VGIN:3"})
            result = read(base/"after/3.json")
            g,low,_ = inspect(demo)[0]["VGIN:3"]
            self.assertAlmostEqual(audit(g,low,result["children"])["volume_m3"],2160.,places=3)
            self.assertEqual(after["source_sha256"],result["source_sha256"])
            plan["approved"]["VGIN:3"]["pin"] = "stale"
            dump(base/"stale.json",plan)
            stale = area(seed,live,evidence,base/"stale",base/"stale.json")
            self.assertFalse(stale["exports"])
            plan["seed_sha256"] = "different"
            dump(base/"other.json",plan)
            with self.assertRaises(ValueError):
                area(seed,live,evidence,base/"other",base/"other.json")
            with self.assertRaises(FileExistsError):
                dump(base/"after/3.json",{})

    def test_hole_and_junction(self):
        g = sh.box(0,0,30,24).difference(sh.box(3,4,7,9))
        cuts = [[(11,-1),(11,25)],[(11,8),(31,8)]]
        regions = [(1,1,(8,10),15,"roof"),(2,2,(20,4),19,"roof"),(3,2,(20,14),22,"setback")]
        value = candidate("VGIN:4",(g,1,10),np.empty((0,3)),cuts,regions,"example",None,"demo")
        self.assertEqual(value["checks"]["groups"],2)
        self.assertLess(value["checks"]["coverage_delta_m2"],.0001)
        damaged = deepcopy(value["children"])
        damaged[0]["triangles"].pop()
        with self.assertRaises(AssertionError):
            audit(g,1,damaged)
        with self.assertRaises(ValueError):
            candidate("VGIN:4",(g,1,10),np.empty((0,3)),cuts,regions[:-1],"example",None,"demo")


if __name__=="__main__":
    unittest.main()
