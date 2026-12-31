"""UE PythonScript commandlet. FRED_GRADE=read, apply, verify. See grade.py."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r16/traffic"))
import ue_curb as c

OUT = c.ROOT / "Saved/R17Grade"
ASSET = "/Game/World/Regional/Traffic/SM_Curb_C315"
PIN = "7724672a034e6b874b47d09ec369bfc78e6ae013e0bce79cce45eda4f464a3f6"
CUT = "d97f44770063d0e6f1d24197571f015102b2db4ed47e7d2b803a1ff75dde5685"
MODE = os.environ["FRED_GRADE"]
SURFACE = "/Game/World/Regional/CityBlocks/SM_X101Y102_Surface00_0a642bf2f836"
SURFACE_PIN = "9f6ab8010995a526fe7c06d27abd23e11444c63ea03b0314938adbce69ebaf7f"


def prepare(folder, key, asset, pin, origin):
    sm = c.E.load_asset(asset)
    package = c.package(asset)
    installed = c.digest(package.read_bytes())
    settings = folder / "spec.json"
    if MODE == "read":
        assert installed == pin
        c.export(key, dict(asset=asset, origin_cm=origin), sm, folder)
        settings.write_text(json.dumps([c.settings(sm), c.section_info(sm)], indent=2))
        return
    assert MODE in ("apply", "verify")
    if MODE == "apply":
        assert installed == pin or (key == "C315" and installed == CUT)
        if key == "surface":
            settings.write_text(json.dumps([c.settings(sm), c.section_info(sm)], indent=2))
    spec, sections = json.loads(settings.read_bytes())
    channels = spec["channels"]
    fmt = c.row(channels)
    plan = json.loads((folder / "plan.json").read_bytes())
    original = (folder / f"input/{key}.bin").read_bytes()
    assert c.digest(original) == plan["source"]
    drop = set(plan["drop"])
    add = {int(k): v for k, v in plan["add"].items()}
    wanted = [original[i:i+fmt.size] for i in range(0, len(original), fmt.size)
              if i // fmt.size not in drop]
    wanted.extend(fmt.pack(k, *row) for k, rows in add.items() for row in rows)
    if key == "C315":
        assert "USE_COMPLEX_AS_SIMPLE" in spec["trace"] and all(sections["collision"])
    assert c.settings(sm) == spec and c.section_info(sm) == sections
    if MODE == "apply":
        dm = c.read(sm)
        actual = bytes(c.triangles(dm, channels))
        if installed == pin:
            assert actual == original
        else:
            # The first cut reordered sections. Replace only the delta, keyed
            # on complete triangle records with exact normals and UVs.
            have = Counter(actual[i:i+fmt.size] for i in range(0, len(actual), fmt.size))
            need = Counter(wanted)
            drop = c.live_indices(actual, fmt.size, have - need)
            add = defaultdict(list)
            for face in (need - have).elements():
                slot, *row = fmt.unpack(face)
                add[slot].append(row)
            assert 0 < len(drop) < 4000
        (folder / (installed[:12] + "_" + package.name)).write_bytes(package.read_bytes())
        c.revise(dm, drop, add, channels)
        c.write(sm, dm, spec["build"])
    assert c.settings(sm) == spec and c.section_info(sm) == sections
    assert sm.get_num_triangles(0) == len(wanted)
    c.check_faces(sm, wanted, channels)
    c.check_faces(sm, wanted, channels, True)
    c.u.log(f"R17 Caroline {key} {MODE} checked {len(wanted)} faces")
    return sm, package


meshes = [
    prepare(OUT, "C315", ASSET, PIN, [100000,100000,0]),
    prepare(c.ROOT / "Saved/R17Bank", "surface", SURFACE, SURFACE_PIN, [37500,62500,0]),
]
if MODE != "read":
    for sm, package in meshes:
        if MODE == "apply":
            assert c.E.save_loaded_asset(sm, False)
        c.u.log(f"R17 Caroline {MODE} {package.name} {c.digest(package.read_bytes())}")
