"""Offline palette and buffer checks. Unreal readback runs in the installer."""

import importlib.util
import json
import struct
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import MagicMock, patch

if __package__:
    from . import palette
    from . import trial_layout as layout
else:
    import palette
    import trial_layout as layout

HERE = Path(__file__).resolve().parent
SAVED = HERE.parents[3] / "Saved/regional-rollout"
LIGHT = SAVED / "Wolfe6/geometry/light"
FAR = SAVED / "M7/far"


def scripts():
    """Run the real M6 reader and inspect the arrays handed to Geometry Script."""
    u = MagicMock()
    u.Vector = u.Vector2D = u.IntVector = lambda *p: p
    u.GeometryScript_List.convert_array_to_index_list = lambda ids: ids

    def load(path):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    with patch.dict(sys.modules, {"unreal": u, "palette": palette}):
        return load(HERE.parent / "wolfe/ue_assets.py"), load(HERE / "ue_palette.py")


class PaletteTest(unittest.TestCase):
    def test_authored_lod_replaces_automatic_reduction(self):
        for count in (1, 2):
            assets, ue = scripts()
            utils = ue.u.GeometryScript_NewAssetUtils
            create = utils.create_new_static_mesh_asset_from_mesh_lods
            mesh = MagicMock()
            create.return_value = (mesh, assets.SUCCESS)
            editor = assets.EDITOR
            reduction = editor.get_lod_reduction_settings.return_value
            settings = {"base_lod_model": 0, "percent_triangles": 0.5}
            reduction.set_editor_property.side_effect = settings.__setitem__
            levels = [MagicMock() for _ in range(count)]
            ue._create(assets, "/Game/Test", levels, {}, 0.15)
            if count == 1:
                editor.set_lod_reduction_settings.assert_not_called()
                editor.set_lod_screen_sizes.assert_not_called()
            else:
                editor.set_lod_reduction_settings.assert_called_once_with(
                    mesh, 1, reduction
                )
                self.assertEqual(
                    settings, {"base_lod_model": 1, "percent_triangles": 1.0}
                )
                editor.set_lod_screen_sizes.assert_called_once_with(mesh, [1.0, 0.15])

    def test_linear_glass_roughness_and_face_order(self):
        assets, _ = scripts()
        keys = ["street_glass", "white", "ink"]
        colors = {
            k: palette.paint(k, assets.PAINT[k], assets.linear)
            for k in ("street_glass", "ink")
        }
        self.assertEqual(colors["street_glass"][3], 0.115)
        self.assertEqual(colors["ink"][3], 0.65)
        self.assertEqual(
            colors["street_glass"][:3], tuple(map(assets.linear, (37, 61, 70)))
        )
        ids = [0, 1, 2, 1, 0]
        packed = palette.encode(keys, ids, colors)
        self.assertEqual([slot for slot, _ in packed], [0, 1, 0, 1, 0])
        self.assertEqual(packed[0], packed[-1])
        self.assertNotEqual(packed[0], packed[2])
        self.assertEqual(packed[1][1], (0, 0, 0, 0))
        self.assertEqual(ids, [0, 1, 2, 1, 0])

    def test_invalid_source_or_lod_mapping_fails(self):
        flat = {"ink": (0.1, 0.2, 0.3, 0.65)}
        for ids in ([-1, 0], [0, 2], [1, 1]):
            with self.assertRaises(ValueError):
                palette.encode(["ink", "white"], ids, flat)
        for color in ((0, 0, 0), (0, 0, 0, float("nan")), (0, 0, 1.1, 0.5)):
            with self.assertRaises(ValueError):
                palette.encode(["ink"], [0], {"ink": color})
        with self.assertRaises(ValueError):
            palette.encode(["white", "white"], [0, 1], {})
        with self.assertRaises(ValueError):
            palette.encode(["ink", "white"], [0, 1], {})
        with self.assertRaises(ValueError):
            palette.encode(["ink", "white"], [0, 1], flat, ["palette", "cream"])

    def replay(self, folder):
        assets, ue = scripts()
        near = json.loads((LIGHT / "manifest.json").read_bytes())
        records = json.loads((folder / "manifest.json").read_bytes())
        self.assertEqual(set(records), {"317", "319", "320", "324"})
        # Fixture for the three inherited M_Color instances. In Unreal the
        # importer reads all four values directly from each material instance.
        stock = {
            "brass": ("d1a252", 0.26),
            "iron": ("34414a", 0.67),
            "stone": ("b5a18a", 0.84),
        }
        sections = []
        counts = Counter()
        for site, row in sorted(records.items()):
            keys = row["slots"]
            layout = palette.slots(near[site]["slots"])
            sections.append(len(palette.slots(keys)))
            data = assets.read_buffer(
                folder / (site + ".bin"), row["triangles"], row["sha"]
            )
            xyz, uv0, ids = data
            colors = {}
            for key in keys:
                if key in stock:
                    hex_rgb, rough = stock[key]
                    colors[key] = (*map(assets.linear, bytes.fromhex(hex_rgb)), rough)
                elif key in assets.PAINT:
                    colors[key] = palette.paint(key, assets.PAINT[key], assets.linear)
            faces = palette.encode(keys, ids, colors, layout)
            ue.u.DynamicMesh.return_value.get_triangle_count.return_value = len(ids)
            dm = ue._dynamic(data, faces)
            (b,) = dm.append_buffers_to_mesh.call_args.args
            (output,) = dm.set_all_triangle_material_i_ds.call_args.args
            self.assertEqual(b.vertices, xyz)
            self.assertEqual(b.uv0, uv0)
            self.assertEqual(
                b.triangles, [(i, i + 1, i + 2) for i in range(0, len(xyz), 3)]
            )
            self.assertEqual(len(b.uv1), len(b.uv2))
            self.assertEqual(len(b.uv1), len(xyz))
            self.assertEqual(set(output), set(range(sections[-1])))
            for i, idx in enumerate(ids):
                key = keys[idx]
                slot = "palette" if key in colors else key
                counts[slot] += 1
                self.assertEqual(layout[output[i]], slot)
                expected = struct.pack("<4f", *colors.get(key, palette.EMPTY))
                for j in range(3 * i, 3 * i + 3):
                    self.assertEqual(struct.pack("<4f", *b.uv1[j], *b.uv2[j]), expected)
        return sections, counts

    @unittest.skipUnless((LIGHT / "manifest.json").exists(), "Run wolfe/geometry.py")
    def test_light_sections_and_every_corner(self):
        sections, counts = self.replay(LIGHT)
        self.assertEqual(sections, [4, 2, 3, 3])
        self.assertEqual(
            counts,
            {"palette": 5212, "white": 114, "cream": 174, "brick": 40, "slate": 36},
        )

    @unittest.skipUnless((FAR / "manifest.json").exists(), "Run runtime/distance.py")
    def test_far_reuses_light_material_indices(self):
        sections, counts = self.replay(FAR)
        self.assertEqual(sections, [3, 2, 2, 2])
        self.assertEqual(
            {k: counts[k] for k in palette.RELIEF},
            {"white": 114, "cream": 174, "brick": 24, "slate": 0},
        )

    @unittest.skipUnless((FAR / "manifest.json").exists(), "Run runtime/distance.py")
    def test_pairing_keeps_active_sections_in_the_same_order(self):
        near = json.loads((LIGHT / "manifest.json").read_bytes())
        far = json.loads((FAR / "manifest.json").read_bytes())

        def names(rows, pair):
            keys = dict.fromkeys(k for site in pair for k in rows[site]["slots"])
            return palette.slots(keys)

        for pair, count in zip(layout.STREETS, (4, 3), strict=True):
            self.assertEqual(len(names(near, pair)), 5)
            self.assertEqual(names(far, pair), names(near, pair)[:count])


if __name__ == "__main__":
    unittest.main()
