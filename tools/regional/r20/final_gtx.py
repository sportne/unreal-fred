"""R20 final GTX checks. Day cycle images and paced route timing run separately."""
import argparse
import json
from pathlib import Path
import subprocess

from ambient import HOST, m, reference, still
import night_views

LEE = {
    "SunLee703": next(v[2] for v in night_views.VIEWS if v[0] == "Lee703"),
    "Exterior": "-40425 66564 752 13.4 -31.83 0",
    "Reverse": "-39576 66319 752 30.9 -86.52 0",
    "Approach": "-39948 65997 752 23.92 4.3 0",
}


def porch(tag, package, gpu):
    p = reference.schedule(tag, package, gpu, "noon", "clear")
    events = p["events"].split(",")[:4]
    shots = {}
    for i, (key, pose) in enumerate(LEE.items()):
        tick = 310 + 165*i
        events += [f"{tick-200 if i==0 else tick-153}:BugItGo {pose}", f"{tick-1}:LogLoc",
                   f"{tick}:shot -nosuffix filename=@OUT@/{key}.png"]
        shots[key] = tick
    events += ["815:Fred.Dev status", "818:Fred.Woodland.Status", "825:quit"]
    p["events"] = ",".join(events)
    p["startup"] = p["startup"].replace("FRAMES=588", "FRAMES=845")
    p["report"].update(poses=LEE, shots=shots, commands=p["startup"].split(","))
    return p


def photographs(label, parent, cycle=False, collect=False):
    previous = m.SCRATCH/parent
    digest, receipt = m.verify(previous)
    if cycle:
        from cycle import schedule, verify
        name = "cycle"
    else:
        schedule, verify, name = porch, reference.verify, "porch"
    plan = schedule(label, receipt["package"], m.score.SETTINGS["gpu"])
    path = m.SCRATCH/label
    if collect:
        if path.exists():
            raise FileExistsError(label)
        script = reference.remote_script(previous, label, digest, {name: plan}, False)
        if cycle:
            script = script.replace("-fps=60", "-fps=30").replace("WaitForExit(240000)", "WaitForExit(480000)")
        if len(plan["startup"])+len(plan["events"].replace("@OUT@", "C:/Users/steph/FredPlaytest/"+label+"/"+name)) > 15500:
            raise ValueError("Schedule does not fit the Unreal command line")
        ssh = ["ssh", "-o", "BatchMode=yes", HOST, "powershell -NoProfile -NonInteractive -Command -"]
        if subprocess.check_output(ssh, input=script, text=True).strip() != "Ready":
            raise ValueError("GTX image capture failed")
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r", HOST+":FredPlaytest/"+label, m.SCRATCH],
                       check=True)
    verify(path/name, plan)
    print(label, name, len(plan["report"]["shots"]), "verified", receipt["package"][:16])



def preflight(tag, previous):
    from dx12 import sha
    check = Path(m.__file__).with_name("preflight.ps1").read_text(encoding="ascii").strip()
    digest, _ = m.verify(previous)
    check = check.replace("BATCHES", tag).replace("EXPECTED", digest)
    check += " -RunnerHash " + sha(previous/"bench.ps1")
    ssh = ["ssh", "-o", "BatchMode=yes", HOST]
    if subprocess.check_output([*ssh, "powershell -NoProfile -NonInteractive -Command -"],
                               input=check+"\n\n", text=True).strip() != "Ready":
        raise ValueError("GTX preflight")
    return ssh, ["scp", "-q", "-o", "BatchMode=yes", "-r"], HOST+":FredPlaytest/"


def install(root, previous):
    import playtest
    _, scp, remote = preflight("h20new,h20day,fxh20p,r20run.ps1", previous)
    root.mkdir()
    m.routes.OUT = root
    still.rhi.prepare(root)
    _, inputs = m.verify(root)
    with playtest.exclusive():
        if playtest.fingerprint() != inputs["package"]:
            raise ValueError("Playtest changed before transfer")
        package = playtest.stage.LOCAL_PLAYTEST/"Windows"
        subprocess.run([*scp, package, root/"bench.ps1", root/"package_files.json", remote], check=True)
    print("Transferred", inputs["package"], flush=True)


def timing(root):
    from dx12 import sha
    import gtx_timing as timing
    tag = timing.TAG
    ssh, scp, remote = preflight(tag+",r20run.ps1", root)
    target = root/(tag+".json")
    with target.open("x", encoding="ascii") as f:
        json.dump(timing.plan(m.verify(root)[0]), f, indent=2)
    subprocess.run([*scp, Path(__file__).with_name("renderer.ps1"), remote+"r20run.ps1"], check=True)
    subprocess.run([*scp, target, remote], check=True)
    result = subprocess.run([*ssh, "powershell -NoProfile -NonInteractive -File "
                             f"FredPlaytest/r20run.ps1 -Tag {tag} -PlanHash {sha(target)}"])
    subprocess.run([*scp, remote+tag, root], check=True)
    result.check_returncode()
    print(timing.verify(root))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("steps", nargs="+", choices=["before", "install", "after", "cycle", "timing"])
    parser.add_argument("--previous", default="f21")
    args = parser.parse_args()
    for step in args.steps:
        if step == "before":
            photographs("h20old", args.previous, collect=True)
        elif step == "install":
            install(m.SCRATCH/"h20", m.SCRATCH/args.previous)
        elif step == "timing":
            timing(m.SCRATCH/"h20")
        else:
            is_cycle = step == "cycle"
            photographs("h20day" if is_cycle else "h20new", "h20", cycle=is_cycle, collect=True)
