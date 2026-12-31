"""Stage successive local Win64 tests at one path, from an existing project.

Run python -B tools/regional/playtest.py plan, cook or play.
Add --city to include L_RegionalStream in the cook or launch it with the
regional 1080p TSR settings. The startup map remains available in that cook.
Use play --city --gtx for 80% TSR input, shadow reuse, half-resolution GTAO
and grouped woodland beyond 1 km.
The default project is the working checkout. A plan does not write files.
"""

import argparse
import json
import msvcrt
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path

if __package__:
    from .approaches import stage
else:
    from approaches import stage


CITY = "/Game/World/Regional/L_RegionalStream"
CITY_COMMANDS = [
    *(f"sg.{group}Quality 3" for group in (
        "ViewDistance", "AntiAliasing", "Shadow", "GlobalIllumination",
        "Reflection", "PostProcess", "Texture", "Effects", "Foliage",
        "Shading", "Landscape",
    )),
    "r.AntiAliasingMethod 4", "r.ScreenPercentage 100",
    "r.DynamicRes.OperationMode 0", "r.TSR.History.ScreenPercentage 100",
    "r.Shadow.CSM.MaxCascades 2", "r.Shadow.MaxCSMResolution 1024",
    "t.MaxFPS 0",
]

# Apply the GTX changes after Epic scalability. Keep full-resolution TSR history.
GTX_OVERRIDES = {
    "r.ScreenPercentage": 80,
    "r.TSR.History.UpdateQuality": 3,
    "r.TSR.ShadingRejection.Flickering": 0,
    "r.TSR.RejectionAntiAliasingQuality": 2,
    "r.TSR.ReprojectionField": 1,
    "r.TSR.Resurrection": 0,
    "r.Shadow.CSMShadowDepthReuse.Interval": 2,
    "r.Shadow.CSMShadowDepthReuse": 1,
    "r.AmbientOcclusion.Method": 1,
    "r.GTAO.Downsample": 1,
}


def gtx_commands(*, woodland=False):
    """Keep renderer-only controls for the standalone canopy and horizon experiments."""
    settings = dict(command.split(" ", 1) for command in CITY_COMMANDS)
    settings.update(GTX_OVERRIDES)
    if woodland:
        settings["fred.Woodland"] = 1
    # Query the effective values in the Development log after the assignments.
    return [
        *(f"{name} {value}" for name, value in settings.items()),
        *settings,
        "r.TSR.History.R11G11B10",
        "r.Shadow.CSMShadowDepthReuse.SeparateDynamic", "r.Shadow.CSMCaching",
        "r.GTAO.TemporalFilter", "r.GTAO.SpatialFilter", "r.AmbientOcclusion.Compute",
        "wp.Runtime.MaxLoadingStreamingCells",
    ]


def plan(project, *, city=False):
    project = project.resolve(strict=True)
    if (
        project.name != "Fredericksburg.uproject"
        or not project.is_relative_to(stage.REPO)
        or project.is_relative_to(stage.LOCAL_PLAYTEST)
        or re.search(r'[%!^&|<>"]', str(project))
    ):
        raise ValueError("Use an existing Fredericksburg project inside this checkout")
    config = (project.parent / stage.CONFIG).read_text(encoding="utf-8-sig")
    (level,) = re.findall(r"(?m)^GameDefaultMap=(/Game/[\w/]+)(?:\.\w+)?\s*$", config)
    maps = [level]
    if city and level != CITY:
        maps.append(CITY)
    for name in maps:
        asset = project.parent / "Content" / (name.removeprefix("/Game/") + ".umap")
        if not asset.is_file():
            raise FileNotFoundError(asset)
    cmd = stage.playtest_command(project, "+".join(maps))
    if (project.parent / "Plugins/FredDevMenu/FredDevMenu.uplugin").is_file():
        # Project runtime modules require a native game target. Keep the
        # content-only path available for the original regional experiments.
        cmd.remove("-nocompileeditor")
        cmd.extend(["-build", "-UbtArgs=-NoUBA -WaitMutex"])
    return cmd


def game_command(root):
    """Launch the inner game directly, with the project only for generic UnrealGame."""
    native = root / "Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    content = root / "Engine/Binaries/Win64/UnrealGame.exe"
    if native.is_file() and native.stat().st_size:
        return [native]
    if content.is_file() and content.stat().st_size:
        return [content, r"..\..\..\Fredericksburg\Fredericksburg.uproject"]
    raise FileNotFoundError(f"No Development game executable under {root}")


def fingerprint():
    root = stage.LOCAL_PLAYTEST / "Windows"
    game_command(root)
    required = [
        "Fredericksburg.exe",
        "Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc",
        "Fredericksburg/Content/Paks/Fredericksburg-Windows.ucas",
        "Fredericksburg/Content/Paks/Fredericksburg-Windows.pak",
    ]
    for name in required:
        if not (root / name).is_file() or not (root / name).stat().st_size:
            raise FileNotFoundError(root / name)
    return stage.digest(stage.inventory(root, True))


def city_inputs(project):
    """Bind the dual-map test to its source project, including native menu code."""
    project = project.resolve(strict=True)
    root = project.parent
    files = stage.inventory(root)
    sources = [root / "Source"]
    for plugin in (root / "Plugins").glob("*/*.uplugin"):
        files[plugin.relative_to(root).as_posix()] = stage.sha(plugin)
        sources.extend(plugin.parent / name for name in ("Source", "Config", "Content", "Shaders"))
    for path in sources:
        if path.is_dir():
            prefix = path.relative_to(root).as_posix()
            files.update({f"{prefix}/{p}": h for p, h in stage.inventory(path, True).items()})
    return dict(project=str(project), sources=stage.digest(files))


def verify_city(project, package):
    """Require an unchanged checkout for a measured run, even if the maps share a name."""
    report = stage.read(stage.LOCAL_PLAYTEST / "city.json")
    if report != dict(city_inputs(project), package=package):
        raise RuntimeError("City playtest does not match this project and its current sources")


@contextmanager
def exclusive():
    """Do not replace the package while another local test is using it."""
    if not __debug__:
        raise RuntimeError("Run with unoptimized Python.")
    parent = stage.LOCAL_PLAYTEST
    if parent.resolve() != parent:
        raise ValueError(parent)
    parent.mkdir(exist_ok=True, parents=True)
    lock = parent / "session.lock"
    if lock.exists():
        stage.ordinary(lock)
    with lock.open("a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        yield


@exclusive()
def cook(project, *, city=False):
    cmd = plan(project, city=city)
    inputs = city_inputs(project) if city else None
    marker = stage.current_playtest()
    previous = marker.read_text().strip() if marker.exists() else None
    marker.write_text("pending local cook\n")
    print("Staging in", stage.LOCAL_PLAYTEST, flush=True)
    try:
        subprocess.run(
            cmd, cwd=stage.REPO, check=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
    except subprocess.CalledProcessError:
        # A compile failure can precede staging. Only restore the marker if the
        # verified package is still entirely intact, or no output ever appeared.
        root = stage.LOCAL_PLAYTEST / "Windows"
        if previous and root.is_dir() and stage.digest(stage.inventory(root, True)) == previous:
            marker.write_text(previous + "\n")
        elif previous is None and not root.exists():
            marker.unlink()
        raise
    value = fingerprint()
    if city:
        if inputs != city_inputs(project):
            raise RuntimeError("Source changed during city cook")
        receipt = stage.LOCAL_PLAYTEST / "city.json"
        if receipt.exists():
            stage.ordinary(receipt)
        receipt.write_text(json.dumps(dict(inputs, package=value), indent=2) + "\n")
    marker.write_text(value + "\n")
    print("Ready", value[:16])
    return value


def launch_args(city=False, *, gtx=False):
    if gtx and not city:
        raise ValueError("--gtx requires play --city")
    root = stage.LOCAL_PLAYTEST / "Windows"
    commands = gtx_commands(woodland=True) if gtx else CITY_COMMANDS
    return [
        root / "Fredericksburg.exe",
        *([CITY] if city else []),
        *stage.STANDALONE_FLAGS,
        "-NoSplash",
        "-windowed",
        "-d3d11",
        "-UserDir=" + str(stage.LOCAL_PLAYTEST / "User"),
        *(["-ResX=1920", "-ResY=1080", "-ForceRes", "-NoVSync",
           "-ExecCmds=" + ",".join(commands)] if city else []),
    ]


@exclusive()
def play(*, city=False, gtx=False):
    args = launch_args(city, gtx=gtx)
    marker = stage.current_playtest()
    if not marker.is_file() or not re.fullmatch(
        "[0-9a-f]{64}", marker.read_text().strip()
    ):
        raise RuntimeError("No completed local cook")
    if fingerprint() != marker.read_text().strip():
        raise RuntimeError("The staged files have changed")
    if city:
        receipt = stage.LOCAL_PLAYTEST / "city.json"
        if not receipt.is_file() or stage.read(receipt)["package"] != marker.read_text().strip():
            raise RuntimeError("Run cook --city before play --city")
    subprocess.run(args, cwd=stage.LOCAL_PLAYTEST / "Windows", check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "cook", "play"))
    parser.add_argument("--city", action="store_true", help="Include or launch the streamed city")
    parser.add_argument("--gtx", action="store_true", help="Use the GTX profile with play --city")
    parser.add_argument(
        "--project", type=Path, default=stage.REPO / "Fredericksburg.uproject"
    )
    args = parser.parse_args(argv)
    if args.gtx and (args.action != "play" or not args.city):
        parser.error("--gtx requires play --city")
    if args.action == "plan":
        print(subprocess.list2cmdline(plan(args.project, city=args.city)))
    elif args.action == "cook":
        cook(args.project, city=args.city)
    else:
        play(city=args.city, gtx=args.gtx)


if __name__ == "__main__":
    main()
