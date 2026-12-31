"""Desktop checks for the adopted horizon trees and original-mesh trial."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "trees"))
import distant as d


class TestDistant(unittest.TestCase):
    def test_uv_grid_without_source(self):
        grids = [(.125, .875)] * 3 + [(.125, .5, .875)]
        uv = [[(column + x) / 4, y / 4] for column, grid in enumerate(grids)
              for y in grid for x in grid]
        points = [[i, -i, .1234] for i in range(21)]
        rows = [[i, -i, .1234001, *uv[i]] for i in range(21)]
        self.assertEqual(d.source_vertices(reversed(rows + rows[:3])), (points, uv))
        with self.assertRaises(AssertionError):
            d.source_vertices(rows + [[99, 99, 99, *uv[0]]])

    @unittest.skipUnless(d.ART.is_file(), "optional R8a mesh source")
    def test_source_round_trip(self):
        self.assertEqual(d.digest(d.ART), d.ART_SHA)
        art = json.loads(d.ART.read_bytes())
        for name in d.PINS:
            m = art[name.replace("SM_Mid_", "SM_Fred_")]
            # Simulate split render vertices, float32 positions and arbitrary index order.
            rows = [struct.unpack("5f", struct.pack("5f", *m["verts"][i], *m["uv"][i]))
                    for face in m["faces"] for i in face]
            source = d.source_vertices(reversed(rows))
            self.assertEqual(source, (m["verts"], m["uv"]))
            verts, uv, faces = d.cards(*source)
            self.assertEqual((len(verts), len(uv), len(faces)), (12, 12, 6))
            self.assertEqual(verts[:4], source[0][:4])
            self.assertEqual({p[0] for p in verts[4:8]}, {0})
            self.assertEqual(len({p[2] for p in verts[8:]}), 1)
            self.assertEqual(uv[8:], [m["uv"][i] for i in (12, 14, 18, 20)])

    def test_lod_guard(self):
        ed, sm = Mock(), Mock()
        ed.get_lod_count.return_value = 2
        sm.is_lod_screen_size_auto_computed.return_value = False
        ed.get_lod_screen_sizes.return_value = [2., 40/1024]
        reduction = ed.get_lod_reduction_settings.return_value
        reduction.get_editor_property.return_value = 1
        state = dict(origin=[0, 1, 2], extent=[3, 4, 5], radius=6., collision=True, physics=None)
        with patch.object(d, "ED", ed, create=True), patch.object(d, "render") as render, \
                patch.object(d, "metadata", return_value=state):
            d.check(sm, dict(state, radius=6.00005))
            self.assertEqual([c.args[1] for c in render.call_args_list], [0, 1])
            for change in (dict(radius=6.001), dict(collision=False)):
                with self.assertRaises(AssertionError):
                    d.check(sm, dict(state, **change))
            ed.get_lod_screen_sizes.return_value = [2., 18/1024]
            with self.assertRaises(AssertionError):
                d.check(sm, state)

    def test_restore_refuses_unknown_successor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pins = {k: (sha256(k.encode()).hexdigest(), "", "") for k in d.PINS}
            with patch.multiple(d, OUT=root/"trial", PKG=root, PINS=pins, DEPS={}, ART=root/"absent"):
                for name in pins:
                    (root / (name+".uasset")).write_text(name)
                d.offline("backup")
                rows = d.preflight("apply")
                for path, _, receipt, original, _ in rows:
                    path.write_bytes(b"trial")
                    receipt.write_text(json.dumps(dict(original=original, digest=d.digest(path))))
                with self.assertRaises(AssertionError):
                    d.preflight("apply")
                path.write_bytes(b"unexpected")
                with self.assertRaises(AssertionError):
                    d.offline("restore")
                self.assertEqual(rows[0][0].read_bytes(), b"trial")
                path.write_bytes(b"trial")
                d.offline("restore")
                self.assertFalse(d.OUT.exists())
                self.assertTrue(all(d.digest(p) == h for p, _, _, h, _ in rows))

    def test_adopted_reload_without_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ue = Mock()
            ue.SystemLibrary.get_command_line.return_value = "-run=PythonScript -AllowCommandletRendering"
            ue.Paths.convert_relative_path_to_full.return_value = str(d.ROOT)
            adopted, meshes = {}, {}
            for name in d.PINS:
                path = root / (name + ".uasset")
                path.write_text(name)
                adopted[name] = (d.digest(path), {"original_metadata": name})
                meshes[d.BASE + name] = sm = Mock()
                sm.get_path_name.return_value = d.BASE + name + "." + name
            ue.load_asset.side_effect = meshes.__getitem__
            material = root / "material.uasset"
            material.write_bytes(b"original")
            with patch.multiple(d, PKG=root, OUT=root/"absent", ART=root/"absent.json",
                                ADOPTED=adopted, DEPS={"material": d.digest(material)}), \
                    patch.object(d, "ue", ue, create=True), patch.dict(d.os.environ, FRED_DISTANT_MODE="verify"), \
                    patch.object(d, "render"), patch.object(d, "source_vertices"), patch.object(d, "check") as check:
                d.offline("adopted")
                d.commandlet()
                self.assertEqual([c.args for c in check.call_args_list],
                                 [(meshes[d.BASE + n], adopted[n][1]) for n in d.PINS])
                ue.EditorAssetLibrary.save_loaded_asset.assert_not_called()
                self.assertFalse(d.OUT.exists())
                material.write_bytes(b"changed")
                with self.assertRaises(AssertionError):
                    d.preflight("verify")

    def test_adopted_set_protected_even_with_trial_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pins = {k: (sha256(k.encode()).hexdigest(), "", "") for k in d.PINS}
            adopted = {k: (sha256((k+"-new").encode()).hexdigest(), {}) for k in pins}
            with patch.multiple(d, OUT=root/"trial", PKG=root, PINS=pins, DEPS={}, ART=root/"absent",
                                ADOPTED=adopted):
                for name in pins:
                    (root / (name+".uasset")).write_text(name)
                d.offline("backup")
                rows = d.preflight("apply")
                for path, _, receipt, original, _ in rows:
                    path.write_text(path.stem+"-new")
                    receipt.write_text(json.dumps(dict(original=original, digest=d.digest(path))))
                for mode in ("baseline", "backup", "pilot", "apply", "restore"):
                    with self.assertRaises(AssertionError):
                        d.preflight(mode)
                # A single reverted mesh must not make the others eligible for rollback.
                path.write_text(path.stem)
                for mode in ("adopted", "verify", "restore"):
                    with self.assertRaises(AssertionError):
                        d.preflight(mode)
                # Even a complete set of matching trial receipts cannot bless a mixed set.
                path.write_bytes(b"other trial")
                receipt.write_text(json.dumps(dict(original=original, digest=d.digest(path))))
                for mode in ("adopted", "verify", "restore"):
                    with self.assertRaises(AssertionError):
                        d.preflight(mode)


if __name__ == "__main__":
    unittest.main()
