"""Match the new trial with the checkout's city cook or a verified previous trial."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1]))
from rehearsal import routes, stage as rehearsal
from production import receipt
from approaches import stage
import playtest

OUT = rehearsal.OUT if rehearsal.PRODUCTION else rehearsal.ROLL / "R12A"


def cameras(sites):
    # Read the same six control views used for the published regional comparison.
    script = stage.read(rehearsal.BASE / "bench/ViewsI.json")["commands"].split(",")
    views = [s.split("BugItGo ", 1)[1] for s in script if ":BugItGo " in s][:6]
    assert len(views) == 6
    result = {f"MS{i+1:02}": v for i, v in enumerate(views)}
    for site in sites:
        assert site["ref"] not in result, ("Duplicate camera", site["ref"])
        assert not site.get("hold"), ("No surveyed frontage", site["ref"], site.get("hold"))
        center = sum(site["front_span"]) / 2
        height = min(4.45, 0.44 * site["height"])
        target = routes.world(site, (center, 0.4, height))
        distance = min(site["curb_y"] - 2, -12.8, -0.90 * (site["front_span"][1] + 2))
        xy = routes.world(site, (center + 1.8, distance, 0))[:2]
        z = routes.elevations([xy])[0]
        result[site["ref"]] = routes.look([*xy, z + 1.72], target)
    return result


def prior_label(batch):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", batch):
        raise ValueError("Invalid prior batch")
    return "R12B" if batch == "Core" else "prior_" + batch


def verify_source(which, prior_batch="Core"):
    if which == "before":
        package = playtest.fingerprint()
        assert package == stage.current_playtest().read_text().strip(), "Stale city playtest"
        playtest.verify_city(stage.REPO / "Fredericksburg.uproject", package)
        return package
    elif which == "prior":
        label = prior_label(prior_batch)
        previous = stage.read(HERE / prior_batch / "outcomes.json")
        assert OUT.name == "R12C"
        if prior_batch == "Core":
            assert previous["task"] == "R12B"
        else:
            assert previous["target_level"] == "L_RegionalStream"
            assert previous["selector_sha256"] == receipt.sha(HERE / prior_batch / "batch.json")
        assert (previous["build_sha256"] == stage.current_playtest().read_text().strip()
                == playtest.fingerprint()), f"The installed package is no longer {label}"
        return previous["build_sha256"]
    else:
        snap = stage.read(OUT / "snapshot.json")
        assert snap["profile"] == OUT.name
        receipt.check_build(stage.read(OUT / "cook.json"), snap, stage.REPO / "Plugins/FredDevMenu")
        assert snap["sha"] == stage.current_playtest().read_text().strip() == playtest.fingerprint()
        assert receipt.inputs(OUT / "live", OUT / "inventory", rehearsal.check_owners)[2] == snap["input_sha"]
        return snap["sha"]


def run(which, views, prior_batch="Core"):
    label = {"before": "city", "prior": prior_label(prior_batch), "after": OUT.name}[which]
    dest = OUT / "captures" / label
    package = verify_source(which, prior_batch)
    launch = playtest.game_command(stage.LOCAL_PLAYTEST / "Windows")
    if any(c in dest.as_posix() for c in ', "'):
        raise ValueError("No spaces, quotes or commas in csvExecCmds paths")
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise FileExistsError(f"Use an empty capture directory: {dest}")
    for i in range(0, len(views), 12):
        group = list(views.items())[i:i + 12]
        targets = []
        commands = ["5:r.TSR.History.ScreenPercentage 100", "6:r.Shadow.CSM.MaxCascades 2",
                    "7:r.Shadow.MaxCSMResolution 1024", "9:r.AntiAliasingMethod 4",
                    "28:FOV 78", "33:Ghost"]
        for j, (key, pose) in enumerate(group):
            assert re.fullmatch(r"[A-Za-z0-9_]+", key) and len(list(map(float, pose.split()))) == 6
            shot = dest / (key + ".png")
            assert shot.resolve() == shot and not shot.exists(), shot
            targets.append(shot)
            frame = 55 + j * 72
            commands.extend([f"{frame}:BugItGo {pose}",
                             f"{frame+66}:shot -nosuffix filename={shot.as_posix()}"])
        commands.append(f"{frame+76}:quit")
        log = dest / f"capture{i}.log"
        args = [*launch, playtest.CITY, *stage.STANDALONE_FLAGS, "-NoSound", "-RenderOffscreen", "-windowed",
                "-NoSplash", "-unattended", "-NoWrite", "-NoSaveConfig", "-d3d11",
                "-UserDir=" + str(OUT / "capture-user"), "-abslog=" + str(log), "-NoScreenMessages",
                "-ResX=1280", "-ResY=720", "-ForceRes", "-NoVSync", "-UseFixedTimeStep", "-fps=30",
                "-ExitAfterCsvProfiling", "-csvExecCmds=" + ",".join(commands),
                "-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,r.ScreenPercentage 100,"
                "r.DynamicRes.OperationMode 0,csvprofile START,csvprofile FRAMES=" + str(frame+85)]
        print(label, *[p.stem for p in targets], flush=True)
        subprocess.run(args, check=True, timeout=300, cwd=launch[0].parent,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        assert all(p.stat().st_size > 8000 for p in targets)
    (dest / "build.sha256").write_text(package + "\n")
    (dest / "views.json").write_text(json.dumps(views, indent=2))


def capture_poses(which, refs, prior_batch):
    """A named batch can include group views or a house withdrawn during review."""
    if which == "after":
        # Ordering changes the capture frame and may change the light.
        baseline = OUT / "captures/city/views.json"
        prior = OUT / "captures" / prior_label(prior_batch) / "views.json"
        if prior_batch != "Core":
            assert OUT.name == "R12C" and prior.is_file(), "Missing named baseline"
        if OUT.name == "R12C" and prior.exists():
            assert not baseline.exists(), "Select a single comparison baseline"
            baseline = prior
        else:
            assert baseline.is_file(), "Capture the current city with 'before' first"
            package = baseline.with_name("build.sha256").read_text().strip()
            assert re.fullmatch(r"[a-f0-9]{64}", package), "Missing city build identity"
        saved = stage.read(baseline)
        assert saved and all(re.fullmatch(r"[A-Za-z0-9_]+", key)
                             and (baseline.parent / (key + ".png")).is_file()
                             for key in saved), "Incomplete previous capture"
        if not refs and prior_batch != "Core":
            return saved
    sites = {s["ref"]: s for s in stage.read(OUT / "live/sites.json").values()}
    selected = refs or sorted(stage.read(OUT / "live/geometry/manifest.json"))
    poses = cameras([sites[ref] for ref in selected])
    if which == "after":
        assert list(poses.items()) == list(saved.items())
    return poses


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with checks enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("which", choices=["before", "prior", "after"])
    parser.add_argument("refs", nargs="*", help="Subset of site refs in the active export")
    parser.add_argument("--prior-batch", default="Core",
                        help="Previous R12C selection to compare, e.g. Ring. Core selects R12B.")
    args = parser.parse_args()
    poses = capture_poses(args.which, args.refs, args.prior_batch)
    with playtest.exclusive():
        run(args.which, poses, args.prior_batch)
