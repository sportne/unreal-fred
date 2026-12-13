"""Offline regression checks. Only fresh temporary output directories are used."""
from collections import Counter
import json
from math import hypot
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
import run


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = run.read(run.DEFAULT)
        cls.b = run.read(run.HERE / "george_caroline.json")
        cls.pair = {"schema": 1, "junctions": [
            {k:v for k,v in tile.items() if k in run.TILE_KEYS} for tile in (cls.a, cls.b)
        ]}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def build(self, recipe, name):
        src = self.folder / (name + ".json")
        src.write_bytes(run.encode(recipe))
        return run.generate(src, self.folder/name)

    def test_preflight(self):
        overlap = self.pair["junctions"][:1] * 2
        for key, bad in [
            ("overlap", {"schema":1, "junctions":overlap}),
            ("incomplete", {"schema":1}),
            ("swapped", dict(self.a, u_street="Caroline")),
            ("zero", dict(self.b, profile={"curb_height":0})),
            ("typo", dict(self.b, profile={"curb_high":.12})),
            ("cut", dict(self.b, v_extent=[-1,1])),
            ("nonfinite", dict(self.b, profile={"gutter_slope":float("inf")})),
            ("leg", dict(self.a, ramp_legs=["north"])),
            ("surface", dict(self.b, finish={"block_u":"Asphalt"})),
            ("axis", dict(self.b, finish={"block_x":"SiteBrick"})),
            ("outside", dict(self.b, base="../other.json")),
            ("missing", dict(self.b, base="Saved/missing-street-source.json")),
            ("template", dict(self.a, ue=dict(self.a["ue"], release="3M1"))),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                path = self.folder/(key + ".json")
                path.write_text(json.dumps(bad))
                run.generate(path, self.folder/key)
            self.assertFalse((self.folder/key).exists())

    def test_malformed_json(self):
        for data in ('{"schema":1,"schema":1}', '{"schema"'):
            src = self.folder/"bad.json"
            src.write_text(data)
            with self.assertRaises(ValueError):
                run.generate(src, self.folder/"output")
            self.assertFalse((self.folder/"output").exists())

    def test_continuous_block(self):
        path = run.HERE/"block.json"
        recipe = run.read(path)
        self.assertTrue(recipe["continuous"])
        for label in ("gap", "missing", "wrong_arm"):
            bad = run.read(path)
            tile = bad["junctions"][0]
            if label == "gap":
                side = int("u+" in tile["ramp_legs"])
                tile["u_extent"][side] += 1 if side == 0 else -1
            elif label == "missing":
                bad["junctions"].pop()
            else:
                tile["stripe_legs"].pop()
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.build(bad, label)
            self.assertFalse((self.folder/label).exists())
        out, manifest = run.generate(path, self.folder/"block")
        self.assertEqual(manifest, run.generate(path, self.folder/"block-repeat")[1])
        report = run.read(out/"report.json")
        self.assertEqual(len(report["tiles"]), 4)
        crossings = [c for t in report["tiles"] for c in t["crossings"]]
        self.assertEqual(len(crossings), 8)
        self.assertTrue(all(c["ramp"] and c["stripes"] for c in crossings))
        from pilot import local
        walk = next(m for m in run.read(out/"site.json")["meshes"]
                    if m["name"] == "SM_3M_Sidewalk")
        verge = walk["materials"].index("SiteGround")
        bank = [f for f,i in zip(walk["faces"],walk["slots"]) if i == verge]
        self.assertTrue(bank)
        for f in bank:
            for i in f:
                u,v,_ = local(walk["vertices"][i])
                self.assertTrue(49.249 < u < 73.18 and 111.499 < v < 112.376)

    def test_existing_folder_protected(self):
        out = self.folder/"keep"
        out.mkdir()
        sentinel = out/"site.json"
        sentinel.write_bytes(b"prior transfer")
        with self.assertRaises(ValueError):
            run.generate(run.DEFAULT, out, refresh=True)
        self.assertEqual(sentinel.read_bytes(), b"prior transfer")

    def test_market_frontages(self):
        path = run.HERE / "corrections.json"
        recipe = run.read(path)
        for field, value in (("alley_flare", 0), ("george_start", 9.5)):
            bad = dict(recipe, frontages=dict(recipe["frontages"], **{field:value}))
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.build(bad, field)
        folder, manifest = run.generate(path, self.folder/"frontages")
        self.assertEqual(manifest, run.generate(path, self.folder/"repeat")[1])
        site = run.read(folder/"site.json")
        self.assertEqual(set(site["collision"]), {"M_Sidewalk","M_Road","M_Junction","M_Ground"})
        self.assertTrue({"SM_Alley","L_Site_Ground","SM_Ground"} <= set(site["hide"]))
        probes = [p for p in run.read(folder/"probes.json") if p["kind"]=="alley"]
        self.assertEqual(len(probes), 36)
        self.assertTrue(any(p["new_z_cm"]!=p["old_z_cm"] for p in probes))
        from pilot import local
        from frontages import Frontages
        meshes = {m["name"]:m for m in site["meshes"]}
        base = run.read(run.ROOT/run.BASE)
        source, alley = run.frontage_sources(base)
        ground = meshes["SM_3M_Ground"]
        def triangles(m):
            return [[m["vertices"][i] for i in f] for f in m["faces"]]
        self.assertEqual(len(source["faces"]), len(ground["faces"]))
        for before,after in zip(triangles(source), triangles(ground)):
            for p,q in zip(before,after):
                self.assertEqual(p[:2],q[:2])
                if p[2] != q[2]:
                    u,v,_ = local(q)
                    self.assertTrue((49.249 < u < 54.14 and 94.59 < v < 102.552) or
                                    (49.249 < u < 50.251 and 102.55 < v < 111.501) or
                                    (49.249 < u < 59.963 and abs(v-111.5)<.001))
        walk = meshes["SM_3M_Sidewalk"]
        retained = triangles(walk)[-len(alley["faces"]):]
        self.assertEqual(retained, [[[x,y,round(z-10,7)] for x,y,z in tri]
                                    for tri in triangles(alley)])
        area = gate = 0.
        edges = Counter()
        lane, drive, wall = [], [], []
        for m in meshes.values():
            pts = [local(p) for p in m["vertices"]]
            for face, slot in zip(m["faces"], m["slots"]):
                mat = m["materials"][slot]
                tri = [pts[i] for i in face]
                xs,ys,_ = zip(*tri)
                x,y = sum(xs)/3,sum(ys)/3
                if mat=="Whitewash":
                    wall.append(tri)
                    self.assertLess(run.det(*(m["uv0"][i] for i in face)), 0)
                if mat=="Asphalt" and m is ground:
                    lane.append(tri)
                    if (47.25<x<54.14 and 96.585<y<102.551 or
                            47.25<x<50.25 and 102.551<y<111.5):
                        a,b,c = tri
                        dx,dy,dz = (q-p for p,q in zip(a,b))
                        ex,ey,ez = (q-p for p,q in zip(a,c))
                        slope = hypot(dz*ey-ez*dy, dz*ex-ez*dx) / run.det(a,b,c)
                        self.assertLess(slope,.20)
                    for i in face:
                        u,v,_ = pts[i]
                        self.assertAlmostEqual(m["uv0"][i][0],u/4,places=5)
                        self.assertAlmostEqual(m["uv0"][i][1],-v/4,places=5)
                if 47.25<x<50.25 and 111.5<y<115 and mat!="Whitewash":
                    self.assertEqual(mat, "SiteSlab" if y<114.84 else "Curb")
                    drive.append(tri)
                if 4.90<x<50.25 and 37.50<y<44.60:
                    self.assertEqual(mat, "Asphalt")
                    area += run.det(*tri)/2
                    for a,b in zip(tri,tri[1:]+tri[:1]):
                        if abs(a[0]-b[0]) < .001 and min(abs(a[0]-v) for v in (8.25,9.25))<.001:
                            edges[a,b] += 1
                if 72.587<x<75.5 and 109.511<y<111.5:
                    self.assertEqual(mat, "SiteSlab")
                    gate += run.det(*tri)/2
                if 8.25<x<12.5 and 111.5<y<113.2 and mat in ("SiteSlab","SiteBrick"):
                    if mat=="SiteBrick":
                        self.assertLessEqual(max(xs), 8.9401)
                    else:
                        self.assertGreaterEqual(min(xs), 8.9399)
                if mat=="SiteSlab":
                    for i in face:
                        u,v = Frontages.slab_uv(*pts[i][:2])
                        self.assertAlmostEqual(m["uv0"][i][0],u,places=5)
                        self.assertAlmostEqual(m["uv0"][i][1],v,places=5)
        self.assertAlmostEqual(area,(50.25-4.90)*7.10,delta=.003)
        self.assertAlmostEqual(gate,(75.5-72.587)*(111.5-109.511),delta=.003)
        self.assertEqual(len(edges), 32)
        self.assertTrue(all(edges[a,b]==edges[b,a]==1 for a,b in edges))
        from streets import Height
        asphalt, apron = Height(lane), Height(drive)
        def seam(tris):
            return {p for tri in tris for p in tri
                    if 47.249 < p[0] < 50.251 and abs(p[1]-111.50)<.001}
        self.assertEqual(len(seam(lane)), 4)
        self.assertEqual(seam(lane), seam(drive))
        for u in (47.3,48.5,50.2):
            for v in (58.81,70.,84.,97.,102.5,108.,111.49):
                asphalt.at(u,v)
            # Slab, cap and road all meet on the lowered driveway.
            self.assertLess(abs(apron.at(u,114.84)-apron.at(u,114.999)),.011)
        for u,v in ((36,84),(30,92),(46,96),(53,100)):
            asphalt.at(u,v)
        for u,v in ((36,82),(30,90),(53,108),(48,112)):
            with self.assertRaises(ValueError):
                asphalt.at(u,v)
        caps = Height(wall)
        for u,v in ((50.25,105.), (50.25,111.5), (52.,111.5), (57.,111.5)):
            caps.at(u,v)
        self.assertAlmostEqual(sum(run.det(*tri) for tri in wall), 0., places=6)
        self.assertAlmostEqual(sum(run.det(*tri)/2 for tri in drive), 3*3.5,delta=.001)

    def test_incomplete_build_never_published(self):
        def partial(recipe, stage):
            (stage/"site.json").write_bytes(b"{}")
        with mock.patch.dict(sys.modules, streets=mock.Mock(build=partial)):
            with self.assertRaises(FileNotFoundError):
                run.generate(run.DEFAULT, self.folder/"bad")
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_refresh_rollback(self):
        def make(folder, text):
            folder.mkdir()
            for name in run.FILES:
                (folder/name).write_bytes(run.encode({"recipe_sha256": text}))
            (folder/"manifest.json").write_bytes(run.encode({
                "generator":"MarketSquareStreets", "schema":1, "recipe_sha256":text,
                "outputs":{f:run.digest(folder/f) for f in run.FILES}
            }))
        stage, out = self.folder/"stage", self.folder/"active"
        make(stage, "next")
        make(out, "previous")
        original = Path.rename
        def locked(source, destination):
            if source == stage:
                raise PermissionError("Output locked")
            return original(source, destination)
        with mock.patch.object(Path, "rename", locked), self.assertRaises(PermissionError):
            run.publish(stage, out, True)
        self.assertEqual(run.read(out/"site.json")["recipe_sha256"], "previous")
        self.assertTrue(stage.exists())

    def test_both_corners_and_rebuild(self):
        a, sig = self.build(self.a, "first")
        self.assertEqual(sig, self.build(self.a, "repeat")[1])
        self.assertEqual(sig, self.build(self.a, "first")[1])
        b, other = self.build(self.b, "other")
        self.assertNotEqual(sig["outputs"]["site.json"], other["outputs"]["site.json"])
        pair, manifest = self.build(self.pair, "pair")
        self.assertEqual(manifest, self.build(self.pair, "pair-repeat")[1])
        reports = [run.read(path/"report.json")["tiles"] for path in (a,b,pair)]
        self.assertEqual(len(reports[-1]), 2)
        for recipe, tile in zip((self.a, self.b), reports[-1]):
            profile = recipe["profile"]
            pitch = profile.get("stripe_width", .4) + profile.get("stripe_gap", .45)
            for crossing in tile["crossings"]:
                self.assertAlmostEqual(crossing["stripe_pitch"], pitch)
        for key in ("name", "u_extent", "v_extent", "cut_faces", "new_faces", "boundary_edges"):
            self.assertEqual([row[key] for row in reports[-1]], [s[0][key] for s in reports[:2]])
        # A combined transfer must include the same corners, including UV seams
        # and material names, even if indices or material slot order change.
        def triangles(path):
            patch = next(m for m in run.read(path/"site.json")["meshes"]
                         if m["name"] == "SM_3M_Junction")
            points = [tuple(xyz + uv) for xyz, uv in zip(patch["vertices"], patch["uv0"])]
            return Counter((patch["materials"][slot], *(points[i] for i in face))
                           for face, slot in zip(patch["faces"], patch["slots"]))
        self.assertTrue(triangles(pair) == triangles(a) + triangles(b))
        # Both example corners must continue their retained paving at every
        # common edge, even where George and Caroline need different finishes.
        def paving(path):
            meshes = {m["name"]:m for m in run.read(path/"site.json")["meshes"]}
            def edges(m):
                xyz = list(map(tuple, m["vertices"]))
                return {(xyz[i], xyz[j]): m["materials"][slot]
                        for f, slot in zip(m["faces"], m["slots"])
                        for i,j in zip(f, f[1:] + f[:1])}
            walk = edges(meshes["SM_3M_Sidewalk"])
            patch = edges(meshes["SM_3M_Junction"])
            common = {(u,v) for u,v in walk if (v,u) in patch}
            self.assertTrue(common)
            for u,v in common:
                self.assertEqual(walk[u,v], patch[v,u], (path.name, u, v))
            return len(common)
        self.assertEqual(paving(pair), paving(a) + paving(b))
        report = run.read(a/"report.json")
        patch = next(m for m in run.read(a/"site.json")["meshes"] if m["name"]=="SM_3M_Junction")
        for field, bad in [("projected_m2", 0), ("min_triangle_altitude_mm", 0), ("grades", {})]:
            altered = dict(report, tiles=[dict(report["tiles"][0], **{field:bad})])
            with self.subTest(field=field), self.assertRaises(ValueError):
                run.check_geometry(patch, altered)
        uv = patch["uv0"]
        i, j, _ = patch["faces"][0]
        original = uv[i]
        uv[i] = uv[j]
        with self.assertRaisesRegex(ValueError, "UV"):
            run.check_geometry(patch, report)
        uv[i] = original
        saved = run.digest(pair/"site.json")
        with self.assertRaises(ValueError):
            self.build(self.b, "pair")
        self.assertEqual(saved, run.digest(pair/"site.json"))
        run.generate(self.folder/"pair.json", pair, refresh=True)
        previous = list(self.folder.glob("pair.prev-*"))
        self.assertEqual(len(previous), 1)
        self.assertEqual(saved, run.digest(previous[0]/"site.json"))
        self.assertEqual(run.digest(pair/"site.json"), run.digest(b/"site.json"))
        run.generate(self.folder/"pair.json", pair, refresh=True)
        self.assertEqual(previous, list(self.folder.glob("pair.prev-*")))
        # Simulate an incomplete probe transfer separately from geometry generation.
        (pair/"probes.json").write_bytes(b"[]")
        with self.assertRaises(ValueError):
            run.validate_outputs(pair, [self.b])
        with self.assertRaises(ValueError):
            run.generate(self.folder/"pair.json", pair, refresh=True)
        self.assertEqual((pair/"probes.json").read_bytes(), b"[]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
