"""Use an offline UE 5.9 commandlet and the current checkout. Close the editor first."""

import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R18"


def run(mode, review=False):
    if mode not in ("probe", "street", "geometry", "assets", "rehearse", "install", "update", "verify"):
        raise ValueError(mode)
    if mode in ("probe", "street") and (ROOT / "Content/World/Regional/Corridors").is_dir():
        raise ValueError(
            "Extract the R17 sources before installing R18. The installed city is already revised."
        )
    engine = Path(os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")) / "Engine"
    OUT.mkdir(exist_ok=True)
    assert OUT.resolve() == OUT
    render = mode in ("geometry", "assets", "update", "verify")
    cmd = [
        engine / "Binaries/Win64/UnrealEditor-Cmd.exe",
        ROOT / "Fredericksburg.uproject",
        "-run=PythonScript",
        "-script=" + str(HERE / "ue_corridors.py"),
        *(["-AllowCommandletRendering", "-RenderOffscreen", "-d3d11"] if render else ["-nullrhi"]),
        "-corelimit=8",
        "-NoTraceServer",
        "-UDPMESSAGING_TRANSPORT_ENABLE=false",
        "-ModelContextProtocolPort=8887",
        "-NoAnalytics",
        "-NoLiveCoding",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        "-NoAssetRegistryCache",
        "-unattended",
        "-nop4",
        "-NoSound",
        "-NoSplash",
        "-nosaveconfig",
        "-NoAutoSave",
        "-abslog=" + str(OUT / (mode + ".log")),
    ]
    with (OUT / (mode + ".out")).open("wb") as out:
        r = subprocess.run(
            cmd,
            cwd=ROOT,
            env=dict(os.environ, FRED_CORRIDORS=mode, FRED_CORRIDORS_REVIEW=str(int(review))),
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
    log = (OUT / (mode + ".log")).read_text(errors="replace")
    for line in [s for s in log.splitlines() if "LogPython: Error:" in s or "LogPython: R18 " in s][-14:]:
        print(line)
    r.check_returncode()
    assert f"R18 {mode} complete" in log


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--review"):
        raise ValueError("Run with a single commandlet mode and assertions enabled.")
    run(sys.argv[1], len(sys.argv) == 3)
