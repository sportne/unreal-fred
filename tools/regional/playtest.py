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
    cmd = stage.playtest_command(project, level)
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
    marker.write_text(value + "\n")
    print("Ready", value[:16])
    return value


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
