"""Build once from the adopted source, or verify an existing local partition."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from regional import (
    ACTORS,
    BASE,
    HERE,
    KITS,
    MAP,
    OBJECTS,
    OUT,
    ROOT,
    SOURCE,
    STOPS,
    disk,
    read,
    sha,
)

ENGINE = Path(os.getenv("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9"))
EXE = ENGINE / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
BUILD = ["far", "meshes", "prepare", "convert", "hlod", "swap"]
TEST = ["reload", "audit", "collision", "entrance", "sweep"]
MODES = {"build": BUILD + TEST, "verify": TEST, "update": ["far", "refresh"] + TEST}


def game(render):
    commands = ["t.MaxFPS 60"]

    def at(frame, *items):
        commands.extend("defer " * frame + cmd for cmd in items)

    if render:
        args = [
            "-RenderOffscreen",
            "-windowed",
            "-ResX=1600",
            "-ResY=900",
            "-ForceRes",
            "-NoScreenMessages",
            "-NoVSync",
        ]
        # Market views from phase4a/views.py, with the player eye offset
        # subtracted from the target Z. Teleports settle to local collision.
        shots = {
            "market": None,
            "facade": "2825 -17023 123 4 153.4 0",
            "oblique": "2608 -16084 124 5 -144 0",
            "MS01": "-268.33 916.79 328.47 0 64.032 0",
            "MS02": "1225.37 4015.98 283.75 6 153.59 0",
            "MS03": "-2710.11 5983.72 514.27 6 154.772 0",
            "MS04": "-5867.44 5617 754.81 2 157.703 0",
            "MS05": "-7200.14 5947.94 966 -6 -4.161 0",
            "MS06": "-8049.84 4695.74 811.68 -4 -26.565 0",
            "skyline": "-140000 0 16500 -11 5 0",
        }
        timeline = ["80:FOV 78"]
        for i, (name, camera) in enumerate(shots.items()):
            frame = 180 + i * 50
            if camera:
                timeline.append(f"{frame - 44}:BugItGo {camera}")
            timeline.extend(
                [
                    f"{frame}:wp.Runtime.DumpStreamingSources",
                    f"{frame + 1}:shot -nosuffix filename={OUT.as_posix()}/{name}.png",
                ]
            )
        timeline.append("650:quit")
        commands += [
            "t.IdleWhenNotForeground 0",
            "r.ScreenPercentage 100",
            "csvprofile START",
            "csvprofile FRAMES=650",
        ]
        args += [
            "-UseFixedTimeStep",
            "-fps=30",
            "-ExitAfterCsvProfiling",
            "-csvExecCmds=" + ",".join(timeline),
        ]
    else:
        args = [
            "-nullRHI",
            "-NoLogThread",
            "-ModelContextProtocolPort=8021",
            "-LogCmds=LogWorldPartition Verbose",
        ]
        for frame, _, _ in STOPS:
            at(
                frame,
                "wp.Runtime.DumpStreamingSources",
                "GetAll StaticMeshActor StaticMeshComponent",
                "GetAll InstancedStaticMeshComponent bVisible",
                "GetAll InstancedStaticMeshComponent StaticMesh",
                "GetAll DirectionalLightComponent RelativeRotation",
                "GetAll LevelSequencePlayer Status",
            )
        at(20, "BugItGo -140000 0 4500 0 20 0")
        at(115, "BugItGo 0 0 4000 0 20 0")
        at(210, "quit")
    return [MAP, "-game", *args, "-seconds=60", "-ExecCmds=" + ",".join(commands)]


def run(task, folder, historical=False):
    print("Running", task, flush=True)
    if task == "far":
        subprocess.run([sys.executable, HERE / "far.py", folder], check=True)
        return
    args = [EXE, ROOT / "Fredericksburg.uproject"]
    log = OUT / (task + ".log")
    ini = disk(MAP, ".ini")
    if task in ("render", "sweep"):
        args += game(task == "render")
    else:
        args.append("-nullRHI")
        if task == "convert":
            assert not disk(ACTORS, "").exists() and not disk(OBJECTS, "").exists()
            assert not ini.exists() and disk(MAP, ".umap").is_file()
            assert sha(disk(MAP, ".umap")) == read("template")["sha"]
            args += [
                "-run=WorldPartitionConvertCommandlet",
                MAP,
                "-AllowCommandletRendering",
            ]
        elif task == "hlod":
            assert disk(ACTORS, "").exists() and disk(BASE + "/M_Far").exists()
            assert (
                len(list(disk(ACTORS, "").rglob("*.uasset")))
                == read("converted")["actors"]
            )
            assert sha(disk(MAP, ".umap")) == read("converted")["sha"]
            args += [
                "-run=WorldPartitionBuilderCommandlet",
                MAP,
                "-builder=WorldPartitionHLODsBuilder",
                "-AllowCommandletRendering",
            ]
        else:
            args += ["-run=PythonScript", f"-script={HERE.as_posix()}/ue_stream.py"]
    args += [
        "-unattended",
        "-nop4",
        "-NoSound",
        "-NoSplash",
        "-nosaveconfig",
        "-NoAutoSave",
        f"-abslog={log.as_posix()}",
    ]
    if task == "convert":
        ini.write_bytes((HERE / ini.name).read_bytes())
    try:
        with (OUT / (task + ".out")).open("wb") as stdout:
            subprocess.run(
                args,
                check=True,
                env=dict(
                    os.environ,
                    FRED_STREAM_TASK=task,
                    FRED_STREAM_HISTORICAL="1" if historical else "0",
                ),
                stdout=stdout,
                stderr=subprocess.STDOUT,
            )
    finally:
        if task == "convert":
            ini.unlink()
    if task in ("prepare", "convert"):
        from regional import write

        write(
            "template" if task == "prepare" else "converted",
            {
                "sha": sha(disk(MAP, ".umap")),
                "actors": len(list(disk(ACTORS, "").rglob("*.uasset"))),
            },
        )
    if task == "sweep":
        import coverage_game

        coverage_game.check()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=[*MODES, "render", *BUILD, *TEST])
    parser.add_argument(
        "--folder",
        default="Saved/stream03/buildings/export",
        help="Project-relative Sophia transfer for build, far or update",
    )
    options = parser.parse_args()
    mode = options.mode
    if mode in ("build", "meshes", "prepare", "convert", "hlod", "swap") and any(
        disk(kit, "").exists() for kit in KITS
    ):
        raise RuntimeError(
            "Stock generation would replace the Elm and Germania batches 0122, 0123 and 0149. "
            "Use verify, or update for Sophia only. Recreate the historical template only in "
            "an isolated project without Content/Germania or Content/Elm."
        )
    OUT.mkdir(exist_ok=True, parents=True)
    if mode in ("build", "prepare"):
        assert disk(SOURCE, ".umap").exists()
        assert all(
            p.name in {"Source", "Far", "M_Far.uasset"}
            for p in disk(BASE, "").iterdir()
        )
        assert not disk(ACTORS, "").exists() and not disk(OBJECTS, "").exists()
    for stage in MODES.get(mode, [mode]):
        run(stage, options.folder, historical=mode == "build")
