"""Offline checks for partition identity and packaged mesh coverage."""
import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.regional.baseline import package


class CityPackage(unittest.TestCase):
    def test_corridor_replacements(self):
        active, retired = package.corridor_packages(set())
        self.assertIn("/Game/World/Regional/Corridors/M_R18_River.uasset", active)
        self.assertIn("/Game/World/Regional/StreetFinish/M_R16_River.uasset", retired)
        old = "/Game/World/Regional/CityBlocks/SM_X100Y102_Surface00_620bc7f963cf.uasset"
        self.assertIn(old, retired)
        with self.assertRaises(AssertionError):
            package.corridor_packages({old.casefold()})
        files = {p.casefold() for p in active | {package.CITY + ".umap", package.MAIN + ".umap"}}
        with patch.object(package, "expansion_packages", return_value={old}):
            meshes = package.check_files(files, set(), True, active, retired)
            self.assertEqual(meshes, package.stage.read(package.CORRIDORS)["meshes"])
            omitted = next(p for p in active if p.endswith("CharlesWalk.uasset"))
            with self.assertRaises(AssertionError):
                package.check_files(files - {omitted.casefold()}, set(), True, active, retired)

    def test_landmark_owners_and_visibility(self):
        release = json.loads(package.LANDMARKS.read_bytes())
        actors = {label: (label, row["path"].removesuffix(".uasset"), None)
                  for label, row in release["actors"].items()}
        active = package.landmark_packages(actors, set())
        self.assertEqual(active, set(release["meshes"]))
        self.assertEqual(sum(label.startswith("HLOD_Proxy/") for label in actors), 2)
        self.assertFalse(set(release["retired"]) & package.expansion_packages())
        self.assertFalse(set(release["distant_retired"]) & active)
        for label in actors:
            with self.subTest(missing=label), self.assertRaises(AssertionError):
                package.landmark_packages({k: v for k, v in actors.items() if k != label}, set())
        for path in release["retired"] + release["distant_retired"]:
            with self.subTest(stale=path), self.assertRaises(AssertionError):
                package.landmark_packages(actors, {path.casefold()})
        # A collision-only package is just as necessary as a visible mesh.
        meshes = active | package.installed_meshes()
        files = {p.casefold() for p in meshes | {package.CITY + ".umap", package.MAIN + ".umap"}}
        self.assertEqual(package.check_files(files, set(), extra=active), len(meshes))
        for path in active:
            with self.subTest(omitted=path), self.assertRaises(AssertionError):
                package.check_files(files - {path.casefold()}, set(), extra=active)

    def test_station_collision_stays_on_fixed_bridge(self):
        row = json.loads((package.R16.parent / "r17/collision_release.json").read_bytes())
        actor = row["label"], row["actor"], None
        self.assertEqual(package.station_packages({"station": actor}),
                         {row["mesh"] + ".uasset", row["original"] + ".uasset"})
        with self.assertRaises(AssertionError):
            package.station_packages({"station": (*actor[:2], "streamed")})

    def test_active_bridges_and_tree_lods(self):
        # Use the real three Cambridge predecessor paths and actor identities.
        with TemporaryDirectory() as temp, patch.object(package.stage, "REPO", Path(temp)):
            root = Path(temp)
            folder = root / "bridges"
            folder.mkdir()
            pins = (package.R16 / "bridge_pins.json").read_bytes()
            (root / "bridge_pins.json").write_bytes(pins)
            cambridge = json.loads(pins)
            access = json.loads((package.R16 / "bridges/access.json").read_bytes())
            (folder / "access.json").write_text(json.dumps(access))
            guard = access["actors"]["C399"]
            rows = {"guard": ("SM_WP_C399_barrier_block_hidden", guard["actor"], None),
                    "street": ("StreetFinish_X99Y104", "/Game/Street", ("cell", "key"))}
            mat = package.BRIDGE_ROOT + "MI_Bridge_Pearl"
            mesh = {"slots": [[mat, 12]], "triangles": 12, "sha": "a" * 64}
            suffix = sha256(json.dumps(mesh, sort_keys=True).encode()).hexdigest()[:12]
            plan = dict(stock={}, mix={mat: []}, meshes={}, sources={})
            release = dict(inputs=plan, actors={}, materials={mat: "b" * 64})
            for tile in ("C1", "C2", "C315", "C320", "C321", "C326"):
                name = package.BRIDGE_ROOT + f"SM_Bridge_{tile}_{suffix}"
                source = cambridge.get(tile, dict(actor="/Game/Actor" + tile, derived="/Game/Old" + tile))
                label = f"SM_WP_{tile}_bridge_structure_pass"
                rows[tile] = label, source["actor"], None
                plan["sources"][tile] = dict(label=label, original=source["derived"])
                plan["meshes"][tile] = mesh
                release["actors"][tile] = dict(actor=source["actor"], original=source["derived"], mesh=name)
            old = {r["derived"] + ".uasset" for r in cambridge.values()}
            keep = "/Game/World/Regional/StreetFinish/SM_R16_Cambridge_Other.uasset"
            for path in old | {keep}:
                file = root / "Content" / path.removeprefix("/Game/")
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
            receipt = folder / "release.json"
            with patch.object(package, "R16", root), patch.object(package, "installed_meshes", return_value=set()), \
                    patch.object(package, "FINISH_PARTITION", package.stage.digest({"street": rows["street"]})):
                with self.assertRaises(FileNotFoundError):
                    package.finishes(rows)
                receipt.write_text(json.dumps(release))
                active = package.finishes(rows)
                self.assertFalse(active & old)
                self.assertIn(keep, active)
                self.assertIn(guard["mesh"] + ".uasset", active)
                self.assertIn(mat + ".uasset", active)
                self.assertEqual(len(package.TREE_LODS), 4)
                self.assertTrue(package.TREE_LODS <= active)
                files = {p.casefold() for p in active | {package.MAIN + ".umap", package.CITY + ".umap"}}
                self.assertEqual(package.check_files(files, set(), extra=active), 12)
                for path in active:
                    with self.subTest(path=path), self.assertRaises(AssertionError):
                        package.check_files(files - {path.casefold()}, set(), extra=active)
                with self.assertRaises(AssertionError):
                    package.finishes(dict(rows, C1=rows["C2"]))
                receipt.write_text(json.dumps(dict(release, materials={})))
                with self.assertRaises(AssertionError):
                    package.finishes(rows)
                del release["actors"]["C320"]
                receipt.write_text(json.dumps(release))
                with self.assertRaises(AssertionError):
                    package.finishes(rows)

    def test_traffic_is_separate_and_spatial(self):
        name = "Traffic_X96Y101"
        self.assertTrue(package.added_cell(name))
        self.assertTrue(package.traffic_cell(name))
        self.assertFalse(package.street_cell(name) or package.finish_cell(name))
        for key in ("Traffic", "Traffic_X96Y101_copy", "Light_Traffic_X96Y101", "Traffic_XY101"):
            self.assertFalse(package.traffic_cell(key))
        rows = {"Traffic1": (name, "/Game/Actor", ("cell", "key"))}
        with TemporaryDirectory() as temp, patch.object(package.stage, "REPO", Path(temp)), \
                patch.object(package, "TRAFFIC_PARTITION", package.stage.digest(rows)):
            folder = Path(temp) / "Content" / package.TRAFFIC
            (folder / "Displays").mkdir(parents=True)
            for panel in ("M_Faces", "T_R16_Signs"):
                (folder / (panel + ".uasset")).touch()
            with self.assertRaises(AssertionError):
                package.traffic_packages(rows)
            for mesh in ("M_Signal", "SM_SignalLens", "SM_SignalBar", "SM_SignalHand", "SM_SignalWalk"):
                (folder / "Displays" / (mesh + ".uasset")).touch()
            with self.assertRaises(AssertionError):
                package.traffic_packages(rows)
            (folder / "SM_PedestrianPost4m.uasset").touch()
            assets = package.traffic_packages(rows)
            self.assertIn("/Game/World/Regional/Traffic/SM_PedestrianPost4m.uasset", assets)
            self.assertIn("/Game/World/Regional/Traffic/Displays/SM_SignalLens.uasset", assets)
            self.assertIn("/Game/Streetscape/SM_Fred_WalkBracket.uasset", assets)
            fixed = {"Traffic1": (name, "/Game/Actor", None)}
            with patch.object(package, "TRAFFIC_PARTITION", package.stage.digest(fixed)), \
                    self.assertRaises(AssertionError):
                package.traffic_packages(fixed)

    def test_street_finish_labels_and_packages(self):
        self.assertTrue(package.finish_cell("StreetFinish_X99Y104"))
        for label in ("CityBlocks_X99Y104", "StreetFinish", "StreetFinish_X99Y104_Original"):
            self.assertFalse(package.finish_cell(label))
        art = {"/Game/World/Regional/StreetFinish/SM_Walk.uasset"}
        with patch.object(package, "installed_meshes", return_value=set()):
            files = {s.casefold() for s in (package.CITY + ".umap", package.MAIN + ".umap")}
            with self.assertRaises(AssertionError):
                package.check_files(files, set(), extra=art)
            files.update(p.casefold() for p in art)
            self.assertEqual(package.check_files(files, set(), extra=art), 1)

    def test_assignment_digest_covers_actor_fields_and_settings(self):
        original = {"name": ("label", "/Game/Actor", ("cell", "key")),
                    "fixed": ("fixed", "/Game/Fixed", None)}
        grids = [("Buildings", "Origin", "60000", "100000.00")]
        pin = package.stage.digest({"actors": original, "grids": grids})
        with patch.object(package, "R8I_PARTITION", pin), patch.object(package, "partition") as parse:
            parse.return_value = dict(reversed(original.items())), grids
            self.assertEqual(package.verified_partition("cook"), original)
            for row in (("changed", "/Game/Actor", ("cell", "key")),
                        ("label", "/Game/Other", ("cell", "key")),
                        ("label", "/Game/Actor", ("cell", "moved")),
                        ("label", "/Game/Actor", None)):
                parse.return_value = dict(original, name=row), grids
                with self.assertRaises(ValueError):
                    package.verified_partition("cook")
            parse.return_value = original, [(*grids[0][:3], "120000.00")]
            with self.assertRaises(ValueError):
                package.verified_partition("cook")

    def test_map_cell_and_shared_mesh_required(self):
        meshes = package.installed_meshes()
        paths = {package.MAIN + ".umap", package.CITY + ".umap",
                 package.CITY + "/_Generated_/cell.umap"} | meshes
        files = {path.casefold() for path in paths}
        self.assertEqual(package.check_files(files, {"cell"}), 253)
        for name in (package.MAIN + ".umap", package.CITY + "/_Generated_/cell.umap",
                     "/Game/Streetscape/SM_Fred_CurbLantern.uasset"):
            with self.assertRaises(AssertionError):
                package.check_files(files - {name.casefold()}, {"cell"})

    def test_new_street_cells_do_not_exempt_other_actors_from_comparison(self):
        original = {"house": ("House", "/Game/House", ("old", "housecell"))}
        pin = package.stage.digest({"actors": original, "grids": []})
        extra = ("CityBlocks_X99Y100", "/Game/New", ("new", "streetcell"))
        rows = dict(original, street=extra)
        with patch.object(package, "R8I_PARTITION", pin), patch.object(package, "partition") as parse:
            parse.return_value = rows, []
            self.assertEqual(package.verified_partition("cook"), rows)
            for bad in (dict(rows, street=("CityBlocks_X99Y100_Backup", *extra[1:])),
                        dict(rows, house=("House", "/Game/House", extra[2]))):
                parse.return_value = bad, []
                with self.assertRaises(ValueError):
                    package.verified_partition("cook")

    def test_expanded_package_includes_new_materials_and_cells(self):
        new = "/Game/World/Regional/CityBlocks/"
        assets = {new + "SM_Solid.uasset", new + "M_Instanced.uasset"}
        paths = {package.MAIN + ".umap", package.CITY + ".umap",
                 package.CITY + "/_Generated_/street.umap"} | assets
        files = {path.casefold() for path in paths}
        with patch.object(package, "expansion_packages", return_value=assets):
            self.assertEqual(package.check_files(files, {"street"}, expanded=True), 1)
            for name in paths:
                with self.assertRaises(AssertionError):
                    package.check_files(files - {name.casefold()}, {"street"}, expanded=True)
