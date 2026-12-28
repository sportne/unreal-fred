"""Stage successive local Win64 tests at one path, from an existing project.

Run python -B tools/regional/playtest.py plan, cook or play.
The default project is the working checkout. A plan does not write files.
"""

import argparse
import msvcrt
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path

if __package__:
    from .approaches import stage
else:
    from approaches import stage


def plan(project):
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
    asset = project.parent / "Content" / (level.removeprefix("/Game/") + ".umap")
    if not asset.is_file():
        raise FileNotFoundError(asset)
    return stage.playtest_command(project, level)


def fingerprint():
    root = stage.LOCAL_PLAYTEST / "Windows"
    required = [
        "Fredericksburg.exe",
        "Engine/Binaries/Win64/UnrealGame.exe",
        "Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc",
        "Fredericksburg/Content/Paks/Fredericksburg-Windows.ucas",
        "Fredericksburg/Content/Paks/Fredericksburg-Windows.pak",
    ]
    for name in required:
        if not (root / name).is_file() or not (root / name).stat().st_size:
            raise FileNotFoundError(root / name)
    return stage.digest(stage.inventory(root, True))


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
def cook(project):
    cmd = plan(project)
    marker = stage.current_playtest()
    marker.write_text("pending local cook\n")
    print("Staging in", stage.LOCAL_PLAYTEST, flush=True)
    subprocess.run(
        cmd, cwd=stage.REPO, check=True, creationflags=subprocess.CREATE_NO_WINDOW
    )
    value = fingerprint()
    marker.write_text(value + "\n")
    print("Ready", value[:16])


@exclusive()
def play():
    marker = stage.current_playtest()
    if not marker.is_file() or not re.fullmatch(
        "[0-9a-f]{64}", marker.read_text().strip()
    ):
        raise RuntimeError("No completed local cook")
    if fingerprint() != marker.read_text().strip():
        raise RuntimeError("The staged files have changed")
    root = stage.LOCAL_PLAYTEST / "Windows"
    args = [
        root / "Fredericksburg.exe",
        *stage.STANDALONE_FLAGS,
        "-NoSplash",
        "-windowed",
        "-d3d11",
        "-UserDir=" + str(stage.LOCAL_PLAYTEST / "User"),
    ]
    subprocess.run(args, cwd=root, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "cook", "play"))
    parser.add_argument(
        "--project", type=Path, default=stage.REPO / "Fredericksburg.uproject"
    )
    args = parser.parse_args()
    if args.action == "plan":
        print(subprocess.list2cmdline(plan(args.project)))
    elif args.action == "cook":
        cook(args.project)
    else:
        play()
