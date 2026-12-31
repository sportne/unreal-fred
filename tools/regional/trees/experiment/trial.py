"""Build helpers for the optional CanopyTrial development game only.

See README.md for setup, visual checks and how to retire the experiment.
No maps or original content packages are written by this helper.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parents[1]))
import playtest

WORK = ROOT / "Saved/Canopy"
SRC = ROOT / "Plugins/FredLighting/Source/FredLighting/Private"
PROBE = SRC / "FredDistanceProbe.cpp"
PROBE_COPY = WORK / "OriginalDistance.cpp"
FILES = ["Canopy.cpp", "Groves.inl"]
ASSETS = ROOT / "Content/CanopyTrial"
READY = WORK / "trial.json"


def digest(data):
    return sha256(data).hexdigest()


def ground(data):
    """Add the ground mode alongside the two existing stationary tests for this cook."""
    def once(before, after, count=1):
        nonlocal data
        assert data.count(before.encode()) == count, before
        data = data.replace(before.encode(), after.encode())

    once('bool Fixed() const { return Mode == TEXT("simple")',
         'bool SimpleSurface() const { return Mode == TEXT("simple") || Mode == TEXT("ground"); }\n'
         '    bool Fixed() const { return SimpleSurface()')
    once('if (Mode == TEXT("simple"))', 'if (SimpleSurface())', 2)
    once('if (Item.bChanged && Mode == TEXT("simple"))', 'if (Item.bChanged && SimpleSurface())')
    once('if (!bCityPart || D <= Cut()', 'if ((!bCityPart && Mode != TEXT("ground")) || D <= Cut()')
    once('if (Fixed()) { Mask = 1 << Buildings; }',
         'if (Fixed()) { Mask = Mode == TEXT("ground") ? ((1 << Terrain) | (1 << Roads)) : (1 << Buildings); }')
    return data


def trial_sources():
    return {PROBE: ground(PROBE_COPY.read_bytes()), **{SRC / f: (HERE / f).read_bytes() for f in FILES}}


def contents():
    paths = [ASSETS / (base + ".uasset") for base in
             ["T_CanopyViews", "M_Directional", "M_Sprite"] +
             [f"SM_{v}_{s}" for v in ["Directional", "Sprite"]
              for s in ["BroadTree", "MatureShade", "StreetTree", "TallWood"]]]
    assert ASSETS.resolve() == ASSETS and set(ASSETS.iterdir()) == set(paths)
    assert all(p.resolve(strict=True) == p and p.is_file() for p in paths)
    return {p.name: digest(p.read_bytes()) for p in paths}


def verified_assets():
    assets = contents()
    folder = WORK / "Sprites"
    check_bytes = (folder / "verify.json").read_bytes()
    assert json.loads((folder / "verified.json").read_bytes()) == {
        **assets, "verify.json": digest(check_bytes)
    }, "Run the fresh verify commandlet on the current meshes and materials"
    rows = json.loads(check_bytes)
    paths = {"/Game/CanopyTrial/" + Path(n).stem for n in assets if n.startswith("SM_")}
    assert len(rows) == len(paths) == 8 and {r["path"] for r in rows} == paths
    for r in rows:
        assert r["lod"] == [14, 2] and r["slots"] == [0, 1]
        assert r["source_radius"] > 0 and abs(r["radius"] - r["source_radius"]) < .001
        assert abs(r["render_radius"] - r["source_radius"]) < .00025
    return assets


def install():
    assert not READY.exists() and not PROBE_COPY.exists()
    assert PROBE.resolve(strict=True) == PROBE and not any((SRC / f).exists() for f in FILES)
    assets = verified_assets()
    original = PROBE.read_bytes()
    ground(original)
    PROBE_COPY.write_bytes(original)
    targets = trial_sources()
    record = dict(source={p.name: digest(b) for p, b in targets.items()}, assets=assets, original=digest(original))
    READY.write_text(json.dumps(record, indent=2))
    for p, b in targets.items():
        p.write_bytes(b)
    check()


def check():
    record = json.loads(READY.read_bytes())
    assert digest(PROBE_COPY.read_bytes()) == record["original"]
    assert contents() == record["assets"]
    for name, sig in record["source"].items():
        target = SRC / name
        assert target.resolve(strict=True) == target and digest(target.read_bytes()) == sig, target
    return record


def cook():
    check()
    assert all(f.read_bytes() == v for f, v in trial_sources().items())
    old = playtest.plan

    def plan(project, city):
        assert city
        return old(project, city=city) + ["-AdditionalCookerOptions=-CookDir=" + ASSETS.as_posix()]

    playtest.plan = plan
    try:
        playtest.cook(ROOT / "Fredericksburg.uproject", city=True)
    finally:
        playtest.plan = old
    check()


def restore():
    check()
    # The staged files are disposable only after exact byte verification.
    assert not (WORK / "Retired").exists()
    assert (WORK / "Retired").resolve() == WORK / "Retired"
    (WORK / "Retired").mkdir()
    for name in FILES:
        (SRC / name).rename(WORK / "Retired" / name)
    PROBE.write_bytes(PROBE_COPY.read_bytes())
    for p in ASSETS.iterdir():
        p.rename(WORK / "Retired" / p.name)
    ASSETS.rmdir()
    print("Trial source and assets retired")


if __name__ == "__main__":
    if not __debug__ or ROOT != Path.cwd() or SRC != SRC.resolve() or WORK.resolve() != WORK:
        raise SystemExit("Use unoptimized Python from the project root, without links")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("step", choices=["install", "check", "cook", "restore"])
    {"install": install, "check": check, "cook": cook, "restore": restore}[args.parse_args().step]()
