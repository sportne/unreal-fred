"""Offline checks for R15A/D/D2/D3. Run python -B tools/regional/r15/lod_test.py."""
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

if __package__:
    from . import lod, lod_check
else:
    import lod, lod_check


class LodTest(unittest.TestCase):
    def test_reduced_material_indices_with_gaps(self):
        near = {0: {1, 2, 3}, 1: {4, 5, 6, 7}, 2: {7, 8, 9, 10}}
        votes, suspect = lod_check.evidence(near, {0: near[0], 2: near[2]})
        self.assertEqual(suspect, [])
        self.assertEqual(votes[2]["unambiguous_matches"], {2: 3})
        _, suspect = lod_check.evidence(near, {0: near[0], 1: near[2]})
        self.assertEqual(suspect, [1])

    def test_render_data_reports_slots_directly(self):
        u = sys.modules["unreal"]
        dm = MagicMock()
        u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh.return_value = (
            dm, u.GeometryScriptOutcomePins.SUCCESS)
        self.sm.get_num_sections.side_effect = [3, 2].__getitem__
        self.editor.get_lod_material_slot.side_effect = lambda sm, level, i: [2, 0][i]
        dm.get_triangle_count.return_value = 2
        self.sm.get_num_triangles.side_effect = [4, 2].__getitem__
        dm.get_triangle_material_id.side_effect = [(2, True), (0, True)]
        vertices = [MagicMock() for _ in range(6)]
        for x, vertex in enumerate(vertices):
            vertex.to_tuple.return_value = (x, 0, 0)
        dm.get_triangle_positions.side_effect = [(True, *vertices[:3]), (True, *vertices[3:])]
        points = lod_check.geometry(self.sm, 1)
        self.assertEqual(points[2], {(x, 0, 0) for x in range(3)})
        self.assertEqual(points[0], {(x, 0, 0) for x in range(3, 6)})
        dm.get_triangle_material_id.side_effect = [(1, True)]
        with self.assertRaises(AssertionError):
            lod_check.geometry(self.sm, 1)

    def test_edge_margin_includes_large_groups(self):
        for radius in [928.7, 10571, 18250, 23078, 52346]:
            size = lod.screen_size(radius)
            self.assertTrue(0 < size < 2)
            distance = (16 / 9) * radius / size
            self.assertAlmostEqual(distance - radius, 9000)
            self.assertGreater(distance / math.tan(math.radians(39)), distance)
            self.assertEqual(lod.levels(radius, "A"), lod.levels(radius, "AB"))
            steps = lod.levels(radius, "D")
            self.assertEqual(steps, lod.levels(radius, "BD"))
            self.assertEqual([f for f, _ in steps], [1., .36, .14])
            self.assertTrue(2 > steps[1][1] > steps[2][1] > 0)
            for (_, size), margin in zip(steps[1:], (5500, 23000)):
                self.assertAlmostEqual((16 / 9) * radius / size - radius, margin)
        self.assertGreater(lod.screen_size(23078), 1)
        for radius in (0, -1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                lod.screen_size(radius)

    def setUp(self):
        u = MagicMock()
        self.enterContext(patch.dict(sys.modules, {"unreal": u}))
        self.editor = e = u.get_default_object.return_value
        self.sm = sm = MagicMock()
        sm.get_path_name.return_value = "/Game/Building"
        sm.get_editor_property.side_effect = {"lod_for_collision": 0, "static_materials": [1]}.__getitem__
        sm.get_material.return_value.get_path_name.return_value = "/Game/Brick"
        sm.get_num_sections.return_value = 1
        sm.get_num_triangles.side_effect = [10000, 3000].__getitem__
        sm.is_lod_screen_size_auto_computed.return_value = False
        b = sm.get_bounds.return_value
        b.origin.to_tuple.return_value = (10, 20, 30)
        b.box_extent.to_tuple.return_value = (20000, 12000, 1300)
        b.sphere_radius = 23078
        e.get_lod_count.return_value = 1
        e.get_lod_build_settings.return_value.get_editor_property.side_effect = {
            "use_full_precision_u_vs": True, "generate_lightmap_u_vs": False, "remove_degenerates": False,
        }.__getitem__

        def struct():
            obj = MagicMock()
            fields = {}
            obj.set_editor_property.side_effect = fields.__setitem__
            obj.get_editor_property.side_effect = fields.__getitem__
            return obj

        u.StaticMeshReductionSettings.side_effect = struct
        u.StaticMeshReductionOptions.side_effect = struct
        self.fractions = [1.]
        self.bases = [0, 0, 0]

        def reduction(mesh, level):
            row = MagicMock()
            row.get_editor_property.side_effect = {
                "base_lod_model": self.bases[level], "percent_triangles": self.fractions[level],
            }.__getitem__
            return row

        def build(mesh, options):
            self.assertFalse(options.get_editor_property("auto_compute_lod_screen_size"))
            settings = options.get_editor_property("reduction_settings")
            self.fractions = [s.get_editor_property("percent_triangles") for s in settings]
            e.get_lod_count.return_value = len(settings)
            b.sphere_radius += 3.52  # observed in the C_Base pilot
            return len(settings)

        def screens(mesh, sizes):
            e.get_lod_screen_sizes.return_value = sizes
            return True

        e.get_lod_reduction_settings.side_effect = reduction
        e.set_lods.side_effect = build
        e.set_lod_screen_sizes.side_effect = screens

    def test_two_step_native_build_and_verify(self):
        self.sm.get_num_triangles.side_effect = [10000, 3600, 1400].__getitem__
        receipt = json.loads(json.dumps(lod.apply(self.sm, "BD")))
        self.assertEqual(self.fractions, [1., .36, .14])
        self.assertEqual(receipt["medium"]["triangles"], 3600)
        self.assertEqual(receipt["far"]["triangles"], 1400)
        lod.verify(self.sm, receipt, "BD")
        self.editor.set_lods.assert_called_once()
        self.editor.set_lod_screen_sizes.assert_called_once()
        with self.assertRaises(AssertionError):
            lod.verify(self.sm, receipt, "AB")
        self.bases[2] = 1
        with self.assertRaises(AssertionError):
            lod.verify(self.sm, receipt, "BD")
        self.bases[2] = 0
        for counts in ([10000, 3000, 1400], [10000, 3600, 504], [10000, 3600, 3000]):
            self.sm.get_num_triangles.side_effect = counts.__getitem__
            with self.assertRaises(AssertionError):
                lod.verify(self.sm, receipt, "BD")

    def city_fixture(self, name="SM_Near_0144_Building03_964f1e35f95d", root=lod.CITY_ROOT):
        u = sys.modules["unreal"]
        u.StaticMesh = type(self.sm)
        u.EditorAssetLibrary.get_metadata_tag.return_value = "964f1e35f95d" + "a"*52
        sm = self.sm
        sm.get_name.return_value = name
        sm.get_path_name.return_value = root + name + "." + name
        self.city_fields = {"lod_for_collision": 0, "static_materials": [1, 2, 3], "body_setup": None}
        sm.get_editor_property.side_effect = self.city_fields.__getitem__
        sm.get_num_sections.side_effect = [3, 3, 2].__getitem__
        sm.get_num_triangles.side_effect = [10000, 3600, 1400].__getitem__
        self.editor.get_lod_material_slot.side_effect = lambda sm, level, i: [0, 2][i] if level == 2 else i
        return u

    def test_direct_city_import_uses_rendered_sphere(self):
        u = self.city_fixture()
        receipt = lod.add_city_levels(self.sm)
        u.EditorAssetLibrary.get_metadata_tag.assert_called_once_with(self.sm, "CityBlocks")
        self.assertEqual(receipt["far"]["sections"], 2)
        self.assertEqual(self.fractions, [1., .36, .14])
        self.assertNotEqual(receipt["source"]["radius"], receipt["near"]["radius"])
        r = receipt["near"]["radius"]
        self.assertAlmostEqual((1.33333 / receipt["medium"]["screen_size"] - 1) * r, 7501.)
        self.assertAlmostEqual(receipt["far"]["screen_size"], lod.screen_size(receipt["source"]["radius"], 23000))
        lod.verify(self.sm, json.loads(json.dumps(receipt)), "D3")
        with self.assertRaises(ValueError):
            lod.add_city_levels(self.sm)
        self.editor.set_lods.assert_called_once()
        self.editor.set_lod_screen_sizes.assert_called_once()
        u.EditorAssetLibrary.save_loaded_asset.assert_not_called()

    def test_city_exempt(self):
        self.city_fixture()
        self.sm.get_num_triangles.side_effect = [604].__getitem__
        result = lod.add_city_levels(self.sm)
        self.assertIsNone(result["medium"])
        self.assertIsNone(result["far"])
        lod.verify(self.sm, result, "D3")
        self.editor.set_lods.assert_not_called()
        self.editor.set_lod_screen_sizes.assert_not_called()

    def test_direct_city_import_protects_large_part(self):
        self.city_fixture()
        bounds = self.sm.get_bounds.return_value
        bounds.sphere_radius = 52000
        bounds.box_extent.to_tuple.return_value = (50000, 20000, 1200)
        result = lod.add_city_levels(self.sm)
        radius = result["near"]["radius"]
        far = result["far"]["screen_size"]
        self.assertAlmostEqual((1.33333 / far - 1) * radius, 9502.)
        self.assertLess(far, lod.screen_size(result["source"]["radius"], 23000))
        lod.verify(self.sm, result, "D3")

    def test_direct_city_import_rejects_bad_sizes(self):
        self.city_fixture()
        bounds = self.sm.get_bounds.return_value
        bounds.sphere_radius = 0
        with self.assertRaises(ValueError):
            lod.add_city_levels(self.sm)
        self.editor.set_lods.assert_not_called()
        bounds.sphere_radius = 23078
        self.editor.set_lod_screen_sizes.side_effect = None
        self.editor.set_lod_screen_sizes.return_value = True
        self.editor.get_lod_screen_sizes.return_value = [2., 1.3, .5]
        with self.assertRaises(AssertionError):
            lod.add_city_levels(self.sm)
        sys.modules["unreal"].EditorAssetLibrary.save_loaded_asset.assert_not_called()

    def test_reject_non_city_targets_before_edit(self):
        for name in ("SM_Near_0144_Proxy03_964f1e35f95d", "SM_Near_0144_Building3_964f1e35f95d",
                     "SM_Near_0144_Building03_a64f1e35f95d", "SM_Near_0144_Wall03_964f1e35f95d"):
            self.city_fixture(name)
            with self.assertRaises(ValueError):
                lod.add_city_levels(self.sm)
        self.city_fixture(root="/Game/Other/")
        with self.assertRaises(ValueError):
            lod.add_city_levels(self.sm)
        u = self.city_fixture()
        with self.assertRaises(ValueError):
            lod.add_city_levels(self.sm, "A")
        u.EditorAssetLibrary.get_metadata_tag.return_value = ""
        with self.assertRaises(ValueError):
            lod.add_city_levels(self.sm)
        u = self.city_fixture()
        for double, flag in [(True, None), (False, u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)]:
            body = self.city_fields["body_setup"] = MagicMock()
            body.get_editor_property.side_effect = {
                "double_sided_geometry": double, "collision_trace_flag": flag}.__getitem__
            with self.assertRaises(ValueError):
                lod.add_city_levels(self.sm)
        self.editor.set_lods.assert_not_called()
        self.editor.set_lod_screen_sizes.assert_not_called()

    def test_city_bad_slot_maps(self):
        self.city_fixture()
        self.editor.get_lod_material_slot.side_effect = lambda sm, level, i: 0
        with self.assertRaises(AssertionError):
            lod.add_city_levels(self.sm)
        self.editor.set_lods.assert_not_called()
        self.editor.get_lod_material_slot.side_effect = lambda sm, level, i: 3 if level == 2 else i
        with self.assertRaises(AssertionError):
            lod.add_city_levels(self.sm)
        sys.modules["unreal"].EditorAssetLibrary.save_loaded_asset.assert_not_called()

    def test_player_guard_keeps_far_when_ordered(self):
        for radius in [928.7, 4500., 10571., 18250., 23078., 52346.]:
            d = lod.levels(radius, "D")
            r = radius + 111.91
            guarded = lod.levels(radius, "D2", r)
            self.assertEqual([f for f, _ in guarded], [1., .36, .14])
            self.assertEqual(guarded[2], d[2])
            self.assertLessEqual(guarded[1][1], d[1][1])
            self.assertGreaterEqual(1.33333 * r / guarded[1][1] - r, 3000)
        huge = lod.levels(75000, "D2")
        self.assertGreater(huge[1][1] - huge[2][1], .0001)
        self.assertLess(huge[2][1], lod.levels(75000, "D")[2][1])

    def test_d3_guard_and_middle_range(self):
        for radius in [930., 3000., 23078., 30600., 33000., 52346.]:
            d = lod.levels(radius, "D")
            r = radius + 3.52
            d3 = lod.levels(radius, "D3", r)
            self.assertEqual([f for f, _ in d3], [1., .36, .14])
            medium, far = [1.33333*r/size - r for _, size in d3[1:]]
            self.assertAlmostEqual(medium, 7501)
            self.assertGreaterEqual(far - medium, 2000)
            if 1.33333*r/d[2][1] - r - medium >= 2000:
                self.assertEqual(d3[2], d[2])
            else:
                self.assertAlmostEqual(far, 9502)

    def d_receipt(self):
        self.sm.get_num_triangles.side_effect = [10000, 3600, 1400].__getitem__
        # Match UE's single-precision storage of the D input.
        def screens(mesh, sizes):
            self.editor.get_lod_screen_sizes.return_value = [
                struct.unpack("f", struct.pack("f", s))[0] for s in sizes]
            return True
        self.editor.set_lod_screen_sizes.side_effect = screens
        receipt = lod.apply(self.sm, "D")
        self.editor.reset_mock()
        return receipt

    def test_promote_only_screen_size(self):
        d = self.d_receipt()
        previous = json.loads(json.dumps(d))
        d2 = lod.promote(self.sm, d)
        self.assertEqual(d, previous)
        self.assertEqual(d2["far"], d["far"])
        self.assertEqual(d2["near"], d["near"])
        self.assertLess(d2["medium"]["screen_size"], d["medium"]["screen_size"])
        self.editor.set_lods.assert_not_called()
        self.editor.set_lod_screen_sizes.assert_called_once()
        lod.verify(self.sm, d2, "D2")
        with self.assertRaises(AssertionError):
            lod.promote(self.sm, d)
        self.editor.set_lod_screen_sizes.assert_called_once()

    def test_reject_changed_d(self):
        d = self.d_receipt()
        self.bases[1] = 1
        with self.assertRaises(AssertionError):
            lod.promote(self.sm, d)
        with self.assertRaises(ValueError):
            lod.begin(self.sm, "D2")
        self.editor.set_lod_screen_sizes.assert_not_called()

    def test_d3_only_from_verified_d2(self):
        bounds = self.sm.get_bounds.return_value
        bounds.sphere_radius = 52000
        bounds.box_extent.to_tuple.return_value = (50000, 20000, 1200)
        d = self.d_receipt()
        with self.assertRaises(ValueError):
            lod.begin(self.sm, "D3")
        with self.assertRaises(AssertionError):
            lod.promote(self.sm, d, "D3")
        self.editor.set_lod_screen_sizes.assert_not_called()
        d2 = lod.promote(self.sm, d)
        d3 = lod.promote(self.sm, d2, "D3")
        lod.verify(self.sm, d3, "D3")
        self.assertEqual(d3["near"], d["near"])
        for tier in ("medium", "far"):
            self.assertLess(d3[tier]["screen_size"], d2[tier]["screen_size"])
            self.assertEqual(d3[tier]["triangles"], d[tier]["triangles"])
            self.assertEqual(d3[tier]["sections"], d[tier]["sections"])
        self.assertEqual(self.editor.set_lod_screen_sizes.call_count, 2)
        self.editor.set_lods.assert_not_called()

    def test_safe_smaller_mesh_skips_edit(self):
        self.sm.get_bounds.return_value.sphere_radius = 3000
        d = self.d_receipt()
        self.assertEqual(lod.promote(self.sm, d), d)
        self.editor.set_lods.assert_not_called()
        self.editor.set_lod_screen_sizes.assert_not_called()

    def test_commandlet_promotions_and_replay(self):
        spec = importlib.util.spec_from_file_location("lod_run", Path(__file__).with_name("lod_run.py"))
        run = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", sys.path.copy()), patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(run)
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        source, dest = (root / name / "test.json" for name in ("lod_D", "lod_D2"))
        source.parent.mkdir()
        dest.parent.mkdir()
        file = root / "fixture.txt"
        file.write_bytes(b"D")
        old = dict(before="a"*64, after=run.sha(file), result=self.d_receipt())
        source.write_text(json.dumps(old))
        save = run.u.EditorAssetLibrary.save_loaded_asset
        save.side_effect = lambda sm, dirty: file.write_bytes(b"D2")
        with self.assertRaises(AssertionError):
            run.promote_guard(self.sm, file, "b"*64, dest, None, "apply")
        with self.assertRaises(AssertionError):
            run.promote_guard(self.sm, file, run.sha(file), dest, None, "verify")
        self.editor.set_lod_screen_sizes.assert_not_called()
        d2 = run.promote_guard(self.sm, file, run.sha(file), dest, None, "apply")
        record = json.loads(dest.read_bytes())
        self.assertEqual(json.loads(source.read_bytes()), old)
        self.assertEqual(record, dict(before=old["before"], from_D=old["after"],
                                      after=run.sha(file), result=d2))
        for mode in ("apply", "verify"):
            self.assertEqual(run.promote_guard(self.sm, file, run.sha(file), dest, record, mode), d2)
        save.assert_called_once()
        self.editor.set_lod_screen_sizes.assert_called_once()
        with self.assertRaises(AssertionError):
            run.promote_guard(self.sm, file, run.sha(file), dest, dict(record, before="f"*64), "verify")
        final = root / "lod_D3" / "test.json"
        final.parent.mkdir()
        with self.assertRaises(AssertionError):
            run.promote_guard(self.sm, file, old["after"], final, None, "apply", "D3")
        dest.write_text(json.dumps(dict(record, from_D="f"*64)))
        with self.assertRaises(AssertionError):
            run.promote_guard(self.sm, file, run.sha(file), final, None, "apply", "D3")
        dest.write_text(json.dumps(record))
        save.side_effect = lambda sm, dirty: file.write_bytes(b"D3")
        d3 = run.promote_guard(self.sm, file, run.sha(file), final, None, "apply", "D3")
        self.assertEqual(json.loads(dest.read_bytes()), record)
        saved = json.loads(final.read_bytes())
        self.assertEqual(saved, dict(before=old["before"], from_D2=record["after"],
                                     after=run.sha(file), result=d3))
        for mode in ("apply", "verify"):
            self.assertEqual(run.promote_guard(self.sm, file, run.sha(file), final, saved, mode, "D3"), d3)
        self.assertEqual(save.call_count, 2)
        self.assertEqual(self.editor.set_lod_screen_sizes.call_count, 2)
        self.editor.set_lods.assert_not_called()

    def test_two_step_boxes_and_radius(self):
        self.sm.get_num_triangles.side_effect = [10000, 3600, 1400].__getitem__
        source = lod.begin(self.sm, "D")
        b = self.sm.get_bounds.return_value
        b.sphere_radius = 20000
        with self.assertRaises(AssertionError):
            lod.finish(self.sm, source, "D")
        b.sphere_radius = 23078
        b.box_extent.to_tuple.return_value = (20000, 12000, 1360)
        with self.assertRaises(AssertionError):
            lod.finish(self.sm, source, "D")

    def test_readback_and_failed_reapplication(self):
        receipt = json.loads(json.dumps(lod.apply(self.sm)))
        self.assertEqual(receipt["far"]["triangles"], 3000)
        lod.verify(self.sm, receipt)
        with self.assertRaises(AssertionError):
            lod.apply(self.sm)
        self.editor.set_lods.assert_called_once()
        self.editor.get_lod_screen_sizes.return_value = [0., 0.]
        with self.assertRaises(AssertionError):
            lod.verify(self.sm, receipt)

    def test_preserve_tiny_original(self):
        self.sm.get_num_triangles.side_effect = [604].__getitem__
        receipt = lod.apply(self.sm)
        self.assertIsNone(receipt["far"])
        lod.verify(self.sm, receipt)
        dual = lod.apply(self.sm, "D")
        self.assertIsNone(dual["medium"])
        self.assertIsNone(dual["far"])
        lod.verify(self.sm, dual, "D")
        self.assertEqual(lod.promote(self.sm, dual), dual)
        self.assertEqual(lod.promote(self.sm, dual, "D3"), dual)
        self.editor.set_lods.assert_not_called()

    def test_reject_loss_of_material_or_silhouette(self):
        receipt = lod.apply(self.sm)
        self.sm.get_material.return_value.get_path_name.return_value = "/Game/Slate"
        with self.assertRaises(AssertionError):
            lod.verify(self.sm, receipt)
        self.sm.get_material.return_value.get_path_name.return_value = "/Game/Brick"
        self.sm.get_bounds.return_value.sphere_radius += 130
        with self.assertRaises(AssertionError):
            lod.verify(self.sm, receipt)

    def test_reject_failed_reduction(self):
        self.sm.get_num_triangles.side_effect = [10000, 10000].__getitem__
        with self.assertRaises(AssertionError):
            lod.apply(self.sm)

    def test_bounds_union_can_expand_radius_without_changing_box(self):
        b = self.sm.get_bounds.return_value
        b.box_extent.to_tuple.return_value = (922.06, 2818.22, 541.20)
        b.sphere_radius = 2882.87
        source = lod.begin(self.sm)
        b.sphere_radius = 2994.78
        receipt = lod.finish(self.sm, source)
        lod.verify(self.sm, receipt)
        b.sphere_radius = 3100
        with self.assertRaises(AssertionError):
            lod.finish(self.sm, source)


if __name__ == "__main__":
    unittest.main()
