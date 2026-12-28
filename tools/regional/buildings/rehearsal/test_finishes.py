"""Check the guided material vocabulary without starting Unreal."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generator


class GuidedFinishes(unittest.TestCase):
    def test_all_wall_and_roof_choices_encode(self):
        with patch.dict(sys.modules, {"unreal": MagicMock()}):
            from rehearsal import ue_finishes as finishes

            ue = finishes.ue_palette
            keys = sorted(set(generator.WALLS.values()) | set(generator.ROOFS.values()))
            with (
                patch.dict(finishes.assets.PAINT),
                patch.object(ue.palette, "SOLIDS", ue.palette.SOLIDS),
                patch.object(ue.palette, "RELIEF", ue.palette.RELIEF),
                patch.object(finishes.assets, "DEST"),
                patch.object(finishes.assets, "TAG"),
            ):
                assets = finishes.configure([], False)
                paints = set(keys).difference(ue.palette.RELIEF, ue.palette.SOLIDS)
                pigments = ue._pigments(assets, paints)
                for key in paints:
                    ue.palette.floats(pigments[key])
                self.assertEqual(assets.PAINT["blue"], "7694a7")
                self.assertEqual(assets.PAINT["sand"], "d7b984")
                self.assertEqual(assets.PAINT["old_brick"], "8c503c")


if __name__ == "__main__":
    unittest.main()
