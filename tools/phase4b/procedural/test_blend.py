"""Run via blender -b --factory-startup --python-exit-code 1 -P tools/phase4b/procedural/test_blend.py."""

import json
import sys
import tempfile
from pathlib import Path


def main():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import blend

    xy = [[800, 400], [806, 400], [806, 407], [800, 407]]
    roof = [[x, y, 24] for x, y in xy]
    case = {
        "id": "test",
        "footprint": xy,
        "ground": 18,
        "roof": [roof[:3], [roof[0], *roof[2:]]],
        "eaves": [[roof[i - 1], roof[i % 4]] for i in range(1, 5)],
        "front": 0,
        "suppress": [1],
        "style": "sash",
        "finish": "Clay",
        "roof_finish": "Membrane",
    }
    seed = case["roof"] + [[roof[0], [800, 400, 18], roof[1]]]
    cases = [
        case,
        dict(case, id="blocked", suppress=[0]),
        dict(case, id="slope", roof_finish="Slate"),
        dict(case, id="shop", style="workshop", finish="Plum"),
        dict(case, id="house", style="cottage", finish="Blue"),
        dict(case, id="simple", tier="simplified", seed_triangles=seed),
        dict(case, id="fallback", tier="simplified", seed_triangles=seed, suppress=[0]),
        dict(case, id="seed", tier="minimum", seed_triangles=seed),
    ]
    blend.ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=blend.ROOT) as temp:
        path = Path(temp) / "plan.json"
        path.write_text(json.dumps({"buildings": cases}), encoding="utf-8")
        stats = blend.run(path, 3)
        assert set(stats["skipped"]) == {"blocked", "slope"}
        assert stats["tiers"] == dict(full=3, simplified=1, minimum=2)
        assert "fallback_reason" in stats["buildings"]["fallback"]
        for ob in bpy.data.objects:
            assert ob["tier"] == "minimum"
            assert stats["buildings"][ob["source_id"]]["doors"] == 0
            assert [tuple(v.co + ob.location) for v in ob.data.vertices] == [
                tuple(p) for tri in seed for p in tri
            ]
        for part, ids in enumerate([{"test"}, {"shop", "house", "simple"}], 1):
            bpy.ops.wm.open_mainfile(
                filepath=str(path.parent / "preview" / f"part-{part:04}.blend")
            )
            assert {ob["source_id"] for ob in bpy.data.objects} == ids
            for ob in bpy.data.objects:
                item = stats["buildings"][ob["source_id"]]
                assert item["doors"] == 1 and all(row[0] != 1 for row in item["layout"])
                assert (
                    ob.location.z == 18
                    and len(ob.data.loop_triangles) == item["triangles"]
                )
                for name in [ob["finish"], ob["roof_finish"], "Atlas" + ob["style"]]:
                    tex = ob.data.materials[name].node_tree.nodes["Image Texture"]
                    assert tex.image.packed_file
        bpy.ops.wm.read_factory_settings(use_empty=True)
        try:
            blend.run(path, 3)
        except FileExistsError:
            pass
        else:
            raise AssertionError("reused existing output")


if __name__ == "__main__":
    main()
