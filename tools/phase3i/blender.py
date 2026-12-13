"""Rebuild the 3I paving variant from the unchanged 3H hardscape transfer.

Generate the transfer with tools/phase3h/build.py and the 3I materials with
tools/phase3i/paving.py first. Run Blender 5.2 with
-b --factory-startup --python-exit-code 1 -P tools/phase3i/blender.py.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    spec = importlib.util.spec_from_file_location("hardscape", ROOT / "tools/phase3h/blender.py")
    scene = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene)
    scene.TARGET = ROOT / "Art/MarketSquare/3I/MarketSquare.blend"
    scene.REPORT = ROOT / "Saved/phase3i/paving/blender.json"
    data = scene.SOURCE.read_bytes()
    transfer = json.loads(data)
    digest = hashlib.sha256(data).hexdigest()
    scene.build(transfer, digest)
    scene.verify(transfer, digest)
    for img in scene.bpy.data.images:
        if img.source == "FILE":
            path = Path(scene.bpy.path.abspath(img.filepath)).resolve()
            assert path.parent == (scene.TARGET.parent / "Surfaces").resolve(), path


if __name__ == "__main__":
    main()
