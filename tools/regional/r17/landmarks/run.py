"""Run one R17 landmark commandlet against the checkout, with the editor closed."""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R17Landmarks"


def run(mode):
    assert mode in ("probe", "site", "grade", "assets", "rehearse", "install", "verify")
    engine = Path(os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")) / "Engine"
    OUT.mkdir(exist_ok=True)
    assert OUT.resolve() == OUT
    rendering = mode in ("assets", "verify")
    command = [
        engine / "Binaries/Win64/UnrealEditor-Cmd.exe",
        ROOT / "Fredericksburg.uproject",
        "-run=PythonScript",
        "-script=" + str(HERE / "ue_landmarks.py"),
        *(["-AllowCommandletRendering", "-RenderOffscreen", "-d3d11"] if rendering else ["-nullRHI"]),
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
        subprocess.run(
            command,
            cwd=ROOT,
            env=dict(os.environ, FRED_LANDMARKS=mode),
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    assert f"Landmarks {mode} complete" in (OUT / (mode + ".log")).read_text(errors="replace")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError("Run python -B run.py probe|site|grade|assets|rehearse|install|verify")
    run(sys.argv[1])
