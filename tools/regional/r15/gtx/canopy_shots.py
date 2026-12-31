"""Separate untimed GTX photographs, using the local comparison's smoke schedule."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import canopy
from canopy import m

sys.path.insert(0, str(m.REGIONAL / "trees/experiment"))
import capture


def schedule(package, mode):
    shots = capture.sequence("smoke")
    ticks = [240, 350, 460, 570]
    events = ["24:FOV 78", "28:Ghost", "32:Fred.Dev noon", "34:Fred.Dev clouds", f"60:Fred.Canopy {mode}"]
    for start, (key, pose), tick in zip([80, 244, 354, 464], shots.items(), ticks, strict=True):
        events += [f"{start}:BugItGo {pose}", f"{tick}:LogLoc", f"{tick}:shot -nosuffix filename=@OUT@/{key}.png"]
    events += ["576:Fred.Canopy.Status", "581:quit"]
    commands = [*capture.playtest.gtx_commands(), "t.IdleWhenNotForeground 0", "r.VSync 0",
                "csvprofile START", "csvprofile FRAMES=588"]
    report = dict(package=package, mode=mode, poses=shots, shots=dict(zip(shots, ticks)), lighting="noon",
                  weather="clouds", level=capture.playtest.CITY, size=[1920, 1080], commands=commands, fov=78)
    return dict(events=",".join(events), startup=",".join(commands), report=report)


REMOTE = r"""
& {
    $ErrorActionPreference='Stop'
    $root = Join-Path $HOME FredPlaytest
    $out = Join-Path $root 'LABEL'
    New-Item -ItemType Directory -Path $out | Out-Null
    $exe = Join-Path $root 'Windows\Fredericksburg\Binaries\Win64\Fredericksburg.exe'
    $plans = 'PLANS' | ConvertFrom-Json
    foreach ($item in $plans.PSObject.Properties) {
        $p = $item.Value
        $folder = Join-Path $out $item.Name
        New-Item -ItemType Directory -Path $folder | Out-Null
        $events = $p.events.Replace('@OUT@',$folder.Replace('\','/'))
        $flags = @($p.report.level,'-RenderOffscreen','-windowed','-ResX=1920','-ResY=1080',
            '-ForceRes','-NoScreenMessages','-NoVSync','-d3d11','-sm5','-NoTraceServer','-NoSplash',
            '-UDPMESSAGING_TRANSPORT_ENABLE=false','-unattended','-NoSound','-NoWrite','-NoSaveConfig',
            "-UserDir=$root\iso",'-UseFixedTimeStep','-fps=60','-ExitAfterCsvProfiling',
            ('-ExecCmds="'+$p.startup+'"'),('-csvExecCmds="'+$events+'"'),"-abslog=$folder\capture.log")
        $game = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -ArgumentList $flags -WindowStyle Hidden -PassThru
        if (!$game.WaitForExit(240000) -or $game.ExitCode -ne 0) {throw 'Screenshot run failed'}
    }
    'Ready'
}
"""


def launch(host, label, expected, plans):
    ssh = ["ssh", "-o", "BatchMode=yes", host, "powershell -NoProfile -NonInteractive -Command -"]
    preflight = Path(m.__file__).with_name("preflight.ps1").read_text(encoding="ascii")
    check = preflight.replace("BATCHES", label).replace("EXPECTED", expected)
    for command in (check, REMOTE.replace("LABEL", label).replace("PLANS", json.dumps(plans))):
        if subprocess.check_output(ssh, input=command + "\n\n", text=True).strip() != "Ready":
            raise ValueError("Incomplete GTX check or capture")
    subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r", f"{host}:FredPlaytest/{label}", m.SCRATCH],
                   check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("previous", help="Verified GTX benchmark on the installed game")
    parser.add_argument("modes", nargs="+", choices=canopy.CANOPY)
    parser.add_argument("--host", help="Dedicated GTX SSH alias. Omit for local checks")
    args = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,9}", x) for x in (args.label, args.previous)):
        parser.error("Use short lowercase alphanumeric labels")
    expected, receipt = m.verify(m.SCRATCH / args.previous)
    root = m.SCRATCH / args.label
    plans = {mode: schedule(receipt["package"], mode) for mode in args.modes}
    if args.host:
        if root.exists() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", args.host):
            parser.error("Choose a fresh label and the GTX SSH alias")
        launch(args.host, args.label, expected, plans)
    for mode, plan in plans.items():
        out = root / mode
        report = out / "views.json"
        if args.host:
            report.write_text(json.dumps(plan["report"], indent=2), encoding="utf8")
        if capture.views.verify(out) != plan["report"]:
            raise ValueError("Photo schedule or package mismatch")
        log = (out / "capture.log").read_text(encoding="utf-8-sig")
        if (re.search("Error:|Failed to compile|Failed to load package", log)
                or 'gpu="NVIDIA GeForce GTX 1650 SUPER"' not in log
                or "RHI D3D11 with Feature Level SM5 is supported and will be used" not in log
                or plan["startup"] not in log
                or any(f'CSVEvent "Cmd: {s}" [Frame {t}]' not in log for t, s in
                       [(24, "FOV 78"), (28, "Ghost"), (32, "Fred.Dev noon"), (34, "Fred.Dev clouds")])):
            raise ValueError(f"Unexpected GPU, profile or camera setup in {out}")
        print(mode, canopy.canopy_evidence(log, mode, 588, status_tail=12))


if __name__ == "__main__":
    main()
