"""Offline checks for partition identity and packaged mesh coverage."""
import unittest
from unittest.mock import patch

from tools.regional.baseline import package


class CityPackage(unittest.TestCase):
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
