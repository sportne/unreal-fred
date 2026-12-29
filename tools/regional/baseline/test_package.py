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
