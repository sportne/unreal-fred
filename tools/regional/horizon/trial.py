"""Stage an isolated Windows Development comparison in the usual playtest location."""
from pathlib import Path
import argparse
import json
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import playtest

stage = playtest.stage
ROOT = stage.REPO
WORK = ROOT / "Saved/Horizon"
ASSETS = ROOT / "Content/HorizonGround"
SRC = ROOT / "Plugins/FredLighting/Source/FredLighting/Private"
FILES = ("Horizon.cpp", "Woodland.cpp", "Ground.cpp", "GroundList.inl")
TRIAL = WORK / "trial.json"
PROJECT = ROOT / "Fredericksburg.uproject"


@playtest.exclusive()
def snapshot():
    """Record the existing game before the commandlets add any content."""
    dest = WORK / "original"
    assert not ASSETS.exists() and not any((SRC / n).exists() for n in FILES)
    assert not dest.exists() and dest.resolve() == dest
    receipt = stage.read(stage.LOCAL_PLAYTEST / "city.json")
    game = stage.inventory(stage.LOCAL_PLAYTEST / "Windows", True)
    assert stage.digest(game) == receipt["package"] == stage.current_playtest().read_text().strip()
    playtest.verify_city(PROJECT, receipt["package"])
    dest.mkdir(parents=True)
    for name,data in (("receipt",receipt), ("package",game), ("project",stage.inventory(ROOT))):
        (dest / (name + ".json")).write_text(json.dumps(data))
    print("Saved the original game manifest. Keep this verified game intact during the trial.")


def files():
    assert ASSETS.resolve(strict=True) == ASSETS
    paths = sorted(p for p in ASSETS.rglob("*") if p.is_file())
    assert paths and all(p.resolve(strict=True) == p and p.suffix == ".uasset" for p in paths)
    return {p.relative_to(ASSETS).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}


def check():
    record = json.loads(TRIAL.read_bytes())
    assert set(record["source"]) == set(FILES)
    for name, digest in record["source"].items():
        p = SRC / name
        assert p.resolve(strict=True) == p and sha256(p.read_bytes()).hexdigest() == digest, p
    assert files() == record["assets"]
    return record


def install():
    if TRIAL.exists():
        check()
    else:
        assert all(not (SRC / name).exists() for name in FILES)
        assert not (WORK / "Retired").exists()
    sources = {name: (HERE / name).read_bytes() for name in FILES}
    assets = files()
    verified = json.loads((WORK / "ground/checked.json").read_bytes())
    assert assets == {k+".uasset":v for k,v in verified["assets"].items()}
    assert sha256(sources["GroundList.inl"]).hexdigest() == verified["inl"]
    current = stage.inventory(ROOT)
    expected = json.loads((WORK / "original/project.json").read_bytes())
    assert current == {**expected, **{"Content/HorizonGround/" + p: h for p,h in assets.items()}}
    TRIAL.write_text(json.dumps(dict(source={k:sha256(v).hexdigest() for k,v in sources.items()},
                                     assets=assets), indent=2))
    for name, data in sources.items():
        (SRC / name).write_bytes(data)
    check()
    print("Trial files and initial project verified", len(assets))


def cook():
    check()
    assert all((HERE / p).read_bytes() == (SRC / p).read_bytes() for p in FILES)
    assert json.loads((WORK / "original/Game/city.json").read_bytes()) == json.loads((WORK / "original/receipt.json").read_bytes())
    old = playtest.plan
    def plan(project, *, city):
        assert city
        return old(project, city=True) + ["-AdditionalCookerOptions=-CookDir=" + ASSETS.as_posix()]
    playtest.plan = plan
    try:
        playtest.cook(PROJECT, city=True)
    finally:
        playtest.plan = old
    check()
    playtest.verify_city(PROJECT, playtest.fingerprint())
    print("Trial package verified", (stage.LOCAL_PLAYTEST / "city.json").read_text())


def restore():
    check()
    dest = WORK / "Retired"
    assert not dest.exists() and dest.resolve() == dest
    dest.mkdir()
    for name in FILES:
        (SRC / name).rename(dest / name)
    ASSETS.rename(dest / ASSETS.name)
    assert stage.inventory(ROOT) == json.loads((WORK / "original/project.json").read_bytes())
    assert playtest.city_inputs(PROJECT)["sources"] == json.loads((WORK / "original/receipt.json").read_bytes())["sources"]
    print("Original project and source digest verified")


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT or SRC.resolve(strict=True) != SRC or WORK.resolve(strict=True) != WORK:
        raise SystemExit("Run with unoptimized Python from the original project root")
    parser = argparse.ArgumentParser(description=__doc__)
    actions = dict(snapshot=snapshot, install=install, check=check, cook=cook, restore=restore)
    parser.add_argument("step", choices=actions)
    actions[parser.parse_args().step]()
