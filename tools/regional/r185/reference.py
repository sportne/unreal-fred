"""Untimed matched GTX-profile photographs. Omit --host to validate existing files."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r15/gtx"))
from canopy_shots import REMOTE, capture, m
import rhi


SCENES = (("noon", "clear"), ("dusk", "clear"), ("noon", "overcast"), ("night", "clear"))
SECONDS = {"noon": 40, "dusk": 152, "night": 280, "clear": 130, "clouds": 10, "overcast": 56}


def schedule(label, package, gpu, light, weather):
    cameras = capture.views.cameras()
    poses = {key: cameras[key] for key in ("MS01", "Skyline", "Lafayette")}
    poses["RockRise"] = "-87800 -175600 -590 -11.2 -17.1 0"
    shots = dict(zip(poses, (240, 350, 460, 570), strict=True))
    events = ["24:FOV 78", "28:Ghost", f"32:Fred.Dev {light}", f"34:Fred.Dev {weather}"]
    for start, (name, tick) in zip((80, 244, 354, 464), shots.items(), strict=True):
        events += [f"{start}:BugItGo {poses[name]}", f"{tick-1}:LogLoc",
                   f"{tick}:shot -nosuffix filename=@OUT@/{name}.png"]
    events += ["574:Fred.Dev status", "576:Fred.Woodland.Status", "581:quit"]
    commands = [*capture.playtest.gtx_commands(woodland=True), "t.IdleWhenNotForeground 0",
                "r.VSync 0", "csvprofile START", "csvprofile FRAMES=588"]
    report = dict(label=label, package=package, gpu=gpu, poses=poses, shots=shots, lighting=light,
                  weather=weather, level=capture.playtest.CITY, size=[1920, 1080], commands=commands, fov=78)
    return dict(events=",".join(events), startup=",".join(commands), report=report)


def remote_script(previous, label, expected, plans, reference):
    check = Path(m.__file__).with_name("preflight.ps1").read_text(encoding="ascii").strip()
    check = check.replace("BATCHES", label).replace("EXPECTED", expected)
    if reference:
        check += " -Reference4090"
    check += " -RunnerHash " + hashlib.sha256((previous / "bench.ps1").read_bytes()).hexdigest()
    # Record the schedule alongside its images on the verified machine before retrieval.
    marker = "        $events = $p.events"
    if REMOTE.count(marker) != 1:
        raise ValueError("Review changed screenshot runner")
    data = json.dumps(plans, separators=(",", ":"))
    if "'" in data:
        raise ValueError("Unexpected quote in screenshot plan")
    run = REMOTE.replace(marker, "        $p.report | ConvertTo-Json -Depth 5 | "
                         "Set-Content -Encoding UTF8 -LiteralPath (Join-Path $folder views.json)\n" + marker)
    run = run.strip().replace("LABEL", label).replace("PLANS", data)
    # Keep preflight and all launches in one PowerShell block and SSH session.
    return ("& {\n$ErrorActionPreference = 'Stop'\n$verified = " + check +
            "\nif ($verified -ne 'Ready') {throw 'Preflight failed'}\n" + run + "\n}\n\n")


def verify(folder, plan):
    meta = plan["report"]
    if capture.views.verify(folder) != meta or {p.stem for p in folder.glob("*.png")} != set(meta["shots"]):
        raise ValueError(f"Unexpected photograph set or schedule in {folder}")
    log = (folder / "capture.log").read_text(encoding="utf-8-sig")
    verify_profile(folder, plan, log)


def verify_profile(folder, plan, log):
    """Check actual renderer, lighting and weather for stills and fixed-step captures."""
    meta = plan["report"]
    rhi.check_woodland(log)
    if (re.search(r"Error:|Fatal error|Ensure condition failed|Failed to compile|Failed to load package", log)
            or f'gpu="{meta["gpu"]}"' not in log or plan["startup"] not in log
            or "RHI D3D11 with Feature Level SM5 is supported and will be used" not in log):
        raise ValueError(f"Unexpected GPU, profile or Unreal errors in {folder}")
    for key, value in (("r.ScreenPercentage", 80), ("r.TSR.History.ScreenPercentage", 100),
                       ("r.AntiAliasingMethod", 4), ("r.DynamicRes.OperationMode", 0)):
        reads = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', log)
        if list(map(float, reads)) != [value]:
            raise ValueError(f"Unexpected {key} in {folder}: {reads}")
    for event in plan["events"].split(",")[:4]:
        frame, cmd = event.split(":")
        if f'CSVEvent "Cmd: {cmd}" [Frame {frame}]' not in log:
            raise ValueError(f"Missing setup {event} in {folder}")
    day, weather = SECONDS[meta["lighting"]], SECONDS[meta["weather"]]
    if not re.search(r"LogFredDev: Display: action=status .*?" +
                     rf"day={day}\.00 playing=0 weather={weather}\.00 playing=0", log):
        raise ValueError(f"Unconfirmed lighting or weather in {folder}")


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("label")
    p.add_argument("previous", help="Verified launcher label for the installed game")
    p.add_argument("--host", help="Approved SSH alias, only for fresh captures")
    p.add_argument("--reference-4090", action="store_true", help="Owner-approved reference host only")
    args = p.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,15}", x) for x in (args.label, args.previous)):
        p.error("Use short lowercase alphanumeric labels")
    previous, root = m.SCRATCH / args.previous, m.SCRATCH / args.label
    expected, receipt = m.verify(previous)
    gpu = m.REFERENCE_GPU if args.reference_4090 else m.score.SETTINGS["gpu"]
    plans = {weather + light: schedule(args.label, receipt["package"], gpu, light, weather)
             for light, weather in SCENES}
    if args.host:
        if root.exists() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", args.host):
            p.error("Choose a fresh label and an approved SSH alias")
        script = remote_script(previous, args.label, expected, plans, args.reference_4090)
        ssh = ["ssh", "-o", "BatchMode=yes", args.host, "powershell -NoProfile -NonInteractive -Command -"]
        if subprocess.check_output(ssh, input=script, text=True).strip() != "Ready":
            raise ValueError("Incomplete preflight or photography")
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r",
                        f"{args.host}:FredPlaytest/{args.label}", m.SCRATCH], check=True)
    for name, plan in plans.items():
        verify(root / name, plan)
        print(args.label, name, gpu, receipt["package"][:16], "verified", *plan["report"]["poses"])


if __name__ == "__main__":
    main()
