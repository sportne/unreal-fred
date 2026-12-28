"""Build and verify the M7 templates in the single isolated M6 staging path."""
import json
import os
import sys
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "wolfe")]
import trial_layout as layout
import ue_install as old
import ue_assets as assets

M7 = old.ROOT.parent / "M7"
PROFILE = old.PROFILE
PAIRED = PROFILE in ("pairs", "pairlod")
LOD = PROFILE in ("lod", "pairlod")
assert __debug__ and PROFILE in ("light", "palette", "pairs", "lod", "pairlod", "empty")
assert old.MODE in ("install", "verify")
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == old.ROOT / "region"
# Preserve M6's validation of source geometry and original near owner.
old.PROFILE = "light"
old.GEOMETRY = old.ROOT / "geometry/light"


def buffers(path):
    out = {}
    for key, r in old.read(path / "manifest.json").items():
        data = assets.read_buffer(path / (key+".bin"), r["triangles"], r["sha"])
        out[key] = (data, r)
    if PAIRED:
        return {"_".join(duo): layout.pair(out, duo) for duo in layout.STREETS}
    return out


def build():
    baseline = old.read(old.ROOT.parent / "R3a/verify.json")["batches"]["0196"]
    original = u.load_asset(baseline["near_check"]["mesh"])
    near, rows, shapes = old.prepare(original, baseline)
    if PROFILE not in ("light", "empty"):
        import ue_palette

        rows, shapes = {}, {}
        far = buffers(M7 / "far") if LOD else {}
        for key, (data, row) in buffers(old.GEOMETRY).items():
            shapes[key], rows[key] = ue_palette.mesh(
                assets, key, data, row, old.INSTALL, lod=far.get(key),
                screen_size=float(os.environ.get("M7_SCREEN_SIZE", "0.15"))
            )
    u.log("M7 Templates " + PROFILE + " " + str([
        (k, m.get_num_sections(0), m.get_num_triangles(0),
         m.get_num_sections(1) if LOD else None, m.get_num_triangles(1) if LOD else None)
        for k, m in shapes.items()]))
    return near, rows, shapes


if __name__ == "__main__":
    build()
