"""R20A-E. Stationary lighting comparisons in one packaged city. No travel."""
import argparse
from itertools import permutations
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import air
import night_views

VIEWS = runpy.run_path(str(Path(__file__).with_name("views.py")))["VIEWS"]

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r185"))
import still
import metrics
import reference

m = still.m
HOST = "rts-physical-2022"
SHADOW = runpy.run_path(str(Path(__file__).with_name("shadow_views.py")))
SITES = ("MS02", "MS04", "MS06", "Lee703", "Buff", "Lee719")


def study(variable):
    if variable == "Night":
        return night_views.VIEWS, night_views.SITES, list(permutations(range(3)))
    if variable == "Air":
        return air.VIEWS, air.SITES, air.ORDERS
    if variable == "Shade":
        return SHADOW["VIEWS"], SHADOW["SITES"], [(0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1)] * 2
    return VIEWS, SITES, list(permutations(range(3)))


def design(variable="Ambient"):
    # Balance order and immediate predecessors. Clear and fully overcast
    # presets disable the light function, so time R20D under broken cloud.
    views, sites, orders = study(variable)
    poses = {v[0]: v[2] for v in views}
    weather = "clouds" if variable == "Air" else "clear"
    template = still.schedules(False)["static"]["Static"]
    clock = "night" if variable == "Night" else "noon"
    events = [template["commands"].split(",44:BugItGo ")[0], f"38:Fred.Dev {clock}", f"40:Fred.Dev {weather}"]
    spans, names = [], []
    settle = 132 if variable in ("Grade", "Night") else 60
    t = 44
    for site, order in zip(sites, orders, strict=True):
        events.append(f"{t}:BugItGo {poses[site]}")
        t += 80
        for power in order:
            events += [f"{t}:Fred.{variable} {power}", f"{t+settle-12}:Fred.Lighting.Status"]
            t += settle
            spans.append([t, t+100])
            names.append((site, power))
            t += 110
    events.append(f"{t}:Fred.Dev status")
    plan = dict(template, commands=",".join(events), score=spans, frames=t+18)
    plans = {"light": {"Ambient": plan}}
    m.check_travel(plans)
    return plans, names


def states(log):
    # Ignore asynchronous change reports. Match the sample requested after settling.
    return re.findall(r"LogFredLighting: Display: status sky=1 [^\r\n]+\r?\n[^\r\n]*?"
                      r"LogFredLighting: Display: ambient mode=(\d+) active=(\d) intensity=([\d.]+) "
                      r"solarZ=(-?[\d.]+) coverage=([\d.]+) mips=(\d+)", log)


def check(sample, mode, clock):
    def smooth(x):
        x = min(1., max(0., x))
        return x*x*(3.-2.*x)

    number, active, gain, z, coverage, levels = map(float, sample)
    expected = {"noon": .866, "night": -.866, "dusk": .0905}[clock]
    power = (0., .12, .30)[mode] * smooth(z/.42) * (1. - .5*smooth((coverage-.57)/.43))
    if (number != mode or abs(z-expected) > .002 or bool(active) != bool(mode and clock != "night")
            or levels != active * 5 or abs(power-gain) > .0001):
        raise ValueError((sample, mode, clock))


def grades(log, expected):
    reports = re.findall(r"LogFredGrade: Display: grade ([^\r\n]+)", log)
    samples = []
    for text, (mode, clock) in zip(reports, expected, strict=True):
        data = dict(field.split("=", 1) for field in text.split())
        x = {"noon": 1., "dusk": .035, "night": 0.}[clock] if mode else 0.
        day = x*x*(3.-2.*x)
        auto = mode == 2 and day > 0
        settings = dict(mode=mode, active=int(mode != 0), minEV=-.2*day if auto else 0,
                        maxEV=.12*day if auto else 0, bias=0, slope=.88-.03*day,
                        toe=.55-.03*day, shoulder=.26+.015*day)
        if (data["method"] != ("histogram" if auto else "manual")
                or any(not abs(float(data[k])-v) <= .0002 for k, v in settings.items())):
            raise ValueError((mode, clock, data))
        exposure = float(data["exposure"])
        if auto and not 2**(-settings["maxEV"])-.002 <= exposure <= 2**(-settings["minEV"])+.002:
            raise ValueError(("Check delayed eye adaptation readback", data))
        samples.append(exposure)
    return samples


def shades(log, expected):
    reports = re.findall(r"LogFredShade: Display: shade ([^\r\n]+)", log)
    samples = []
    for text, mode in zip(reports, expected, strict=True):
        data = dict(field.split("=", 1) for field in text.split())
        ao, contact = mode & 1, mode >> 1
        settings = dict(mode=mode, ao=ao, intensity=.5+.2*ao, fadeRadius=5000+2000*ao,
                        fadeDistance=8000, method=1, downsample=1, spatial=1, contact=contact,
                        sun=1, length=12*contact, world=contact, strength=1-.5*contact, enabled=1, overrides=0)
        if int(data["levels"]) == 0 or any(not abs(float(data[k])-v) <= .0002 for k, v in settings.items()):
            raise ValueError((mode, data))
        samples.append(data)
    return samples


def score(label, plans, names, variable="Ambient"):
    _, sites, orders = study(variable)
    root = m.SCRATCH / label
    metrics.NAMES["light"] = [f"{site}-{power}" for site, power in names]
    log = (root / (label+"light") / "Ambient.log").read_text(encoding="utf-8-sig")
    samples = states(log)
    clock = "night" if variable == "Night" else "noon"
    for row, (_, mode) in zip(samples, names, strict=True):
        check(row, mode if variable == "Ambient" else 0, clock)
    weather = "clouds" if variable == "Air" else "clear"
    if f"day={reference.SECONDS[clock]}.00 playing=0 weather={reference.SECONDS[weather]}.00 playing=0" not in log:
        raise ValueError(f"Unconfirmed {clock} weather")
    result = metrics.score(label, plans, True, False, set())
    if variable == "Grade":
        result["exposure"] = grades(log, [(mode, "noon") for _, mode in names])
    if variable in ("Shade", "Air", "Night"):
        grades(log, [(0, clock)] * len(names))
        result["shade"] = shades(log, [mode if variable == "Shade" else 0 for _, mode in names])
    if variable in ("Air", "Night"):
        result["air"] = air.verify(log, [(mode if variable == "Air" else 1, clock, weather) for _, mode in names])
    if variable == "Night":
        result["night"] = night_views.verify(log, [(mode, clock) for _, mode in names])
        selected = {}
        for (site, mode), sample in zip(names, result["night"], strict=True):
            lamps = night_views.selection(site, sample)
            if selected.setdefault(site, lamps) != lamps:
                raise ValueError(f"Changed timed fixture selection at {site}, mode {mode}")
    for mode in range(len(orders[0])):
        rows = [result["totals"][f"{site}-{mode}"] for site in sites]
        print(mode, "fps", round(sum(r["n"] for r in rows)/sum(r["n"]/r["fps"] for r in rows), 2),
              "late", sum(r["late"] for r in rows))
    result["ambient"] = samples
    (root/f"{variable.lower()}.json").write_text(json.dumps(result, indent=2))


def photos(label, collect, variable="Ambient"):
    root = m.SCRATCH / label
    digest, receipt = m.verify(root)
    tag = label+"v"
    plans = {}
    views, _, orders = study(variable)
    for mode in range(len(orders[0])):
        plan = reference.schedule(tag, receipt["package"], m.score.SETTINGS["gpu"], "noon", "clear")
        events = plan["events"].split(",")[:4] + [f"42:Fred.{variable} {mode}"]
        extra = 60 if variable == "Grade" else 0
        shots = {}
        for i, (key, _, pose, clock, weather) in enumerate(views):
            t = 240 + extra + (144+extra)*i
            shots[key] = t
            events += [f"{t-130-extra}:BugItGo {pose}", f"{t-128-extra}:Fred.Dev {clock}",
                       f"{t-126-extra}:Fred.Dev {weather}", f"{t-4}:Fred.Dev status",
                       f"{t-3}:Fred.Lighting.Status", f"{t-1}:LogLoc",
                       f"{t}:shot -nosuffix filename=@OUT@/{key}.png"]
        events += [f"{t+6}:Fred.Woodland.Status", f"{t+11}:quit"]
        plan["events"] = ",".join(events)
        plan["startup"] = plan["startup"].replace("FRAMES=588", f"FRAMES={t+18}")
        plan["report"].update(poses={v[0]: v[2] for v in views}, shots=shots, commands=plan["startup"].split(","),
                              ambient=mode if variable == "Ambient" else 0, conditions={v[0]: list(v[3:]) for v in views})
        plan["report"][variable.lower()] = mode
        if variable == "Night":
            plan["report"]["air"] = 1  # Verify the new default without setting it.
        plans[f"mode{mode}"] = plan
    if collect:
        if (m.SCRATCH/tag).exists():
            raise FileExistsError(tag)
        script = reference.remote_script(root, tag, digest, plans, False)
        command = ["ssh", "-o", "BatchMode=yes", HOST, "powershell -NoProfile -NonInteractive -Command -"]
        if subprocess.check_output(command, input=script, text=True).strip() != "Ready":
            raise ValueError("GTX capture incomplete")
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r", HOST+":FredPlaytest/"+tag, m.SCRATCH], check=True)
    selected = {}
    for name, plan in plans.items():
        folder = m.SCRATCH/tag/name
        reference.verify(folder, plan)
        log = (folder/"capture.log").read_text(encoding="utf-8-sig")
        skies = re.findall(r"LogFredDev: Display: action=status .*?day=(\d+)\.00 playing=0 weather=(\d+)\.00 playing=0", log)
        for view, row, sky in zip(views, states(log), skies, strict=True):
            check(row, plan["report"]["ambient"], view[3])
            if list(map(int, sky)) != [reference.SECONDS[key] for key in view[3:]]:
                raise ValueError((view, sky))
        report = plan["report"]
        if variable == "Grade":
            print("Exposure", grades(log, [(report["grade"], v[3]) for v in views]))
        if variable in ("Shade", "Air", "Night"):
            grades(log, [(0, v[3]) for v in views])
            shades(log, [report.get("shade", 0)] * len(views))
        if variable in ("Air", "Night"):
            reports = air.verify(log, [(report["air"], v[3], v[4]) for v in views])
        if variable == "Night":
            for key, data in zip(report["shots"], reports, strict=True):
                if abs(float(data["seconds"]) - (report["shots"][key]-2)/60) > .001:
                    raise ValueError(f"Unmatched sky time at {key}")
            samples = night_views.verify(log, [(report["night"], v[3]) for v in views])
            (folder/"lighting.json").write_text(json.dumps(dict(zip(report["shots"], samples, strict=True)), indent=2))
            for key, sample in zip(report["shots"], samples, strict=True):
                lamps = night_views.selection(key, sample)
                if selected.setdefault(key, lamps) != lamps:
                    print(f"Inspect {key}, {name}: selected lamps or weights differ from mode0")
        print("Verified", name, len(skies), "views")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["bench", "score", "photos", "verify", "plan"])
    parser.add_argument("label")
    parser.add_argument("--replace")
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument("--shade", action="store_const", dest="study", const="Shade", help="Run R20C with the original manual camera")
    kind.add_argument("--grade", action="store_const", dest="study", const="Grade", help="Run R20B with R20A disabled")
    kind.add_argument("--air", action="store_const", dest="study", const="Air", help="Run R20D atmosphere")
    kind.add_argument("--night", action="store_const", dest="study", const="Night", help="Run R20E street lighting")
    parser.set_defaults(study="Ambient")
    a = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,4}", k) for k in [a.label, a.replace or "empty"]):
        parser.error("Choose a short run label")
    plans, names = design(a.study)
    if a.action == "bench":
        folder = m.SCRATCH/a.label
        m.launch(folder, a.label, HOST, a.replace, plans, False, prepare=still.rhi.prepare, bench=folder/"bench.ps1")
    if a.action in ("bench", "score"):
        score(a.label, plans, names, a.study)
    elif a.action == "plan":
        print(names, plans["light"]["Ambient"]["frames"], "frames")
    else:
        photos(a.label, a.action == "photos", a.study)
