"""R20F. Same cameras and lighting for dry and wet streets on the GTX."""
import argparse
import json
import re
import subprocess

import ambient
import air
import night_views as night
import transition
from ambient import HOST, m, metrics, reference, still

POSES = {v[0]: v[2] for v in night.VIEWS}
POSES.update(Hall="-6114 6018 846 -20 -116.565 0", Shop="1404 4732 352 -16 -26.565 0",
             Awning=night.street(8.74, 80.2, 12.45, 9, -26.565),
             Crown="-454 1349 406 -16 -26.565 0", Crossing=POSES["MS01"], Stairs=POSES["MS04"])
SHOTS = [("MS01", "noon"), ("MS02", "noon"), ("MS03", "noon"), ("MS04", "noon"),
         ("MS05", "noon"), ("MS06", "noon"), ("Hall", "noon"), ("Crown", "noon"),
         ("Shop", "noon"), ("Awning", "noon"), ("Lee703", "noon"), ("William", "dusk"), ("Lee711", "dusk"),
         ("Lamp", "night"), ("Gap", "night"), ("South", "night"),
         ("Crossing", "night"), ("Stairs", "night")]


def schedule():
    # Same six positions and balanced orders as R20E. Retain default Night 1.
    plans, names = ambient.design("Night")
    p = plans["light"]["Ambient"]

    def arm(match):
        frame, mode = map(int, match.groups())
        return (f"{frame}:Fred.Lighting.Reach {int(mode!=0)},"
                f"{frame+2}:Fred.Rain {'soaked' if mode==2 else 'dry'}")
    p["commands"] = re.sub(r"(\d+):Fred.Night (\d)", arm, p["commands"].replace("40:Fred.Dev clear", "40:Fred.Dev overcast"))
    # One continuous storm after the balanced dry and rain samples. Give
    # the squall time to build before scoring. Retain any lightning frames.
    base, last = p["commands"].rsplit(",", 1)
    t = int(last.split(":")[0])
    events = [base, f"{t}:Fred.Lighting.Reach 1", f"{t+2}:Fred.Rain soaked",
              f"{t+4}:Fred.Dev storm"]
    t += 450
    for site in night.SITES:
        events.extend((f"{t}:BugItGo {POSES[site]}", f"{t+140}:Fred.Lighting.Status"))
        names.append((site, 3))
        p["score"].append([t+152, t+252])
        t += 262
    p.update(commands=",".join(events + [f"{t}:Fred.Dev status"]), frames=t+18)
    m.check_travel(plans)
    return plans, names


def weather(log):
    return [dict(k.split("=", 1) for k in text.split()) for text in re.findall(
        r"LogFredLighting: Display: weather ([^\r\n]+)", log)]


def endpoint(row, wet, storm=False):
    for key in ("shower", "rain", "wet", "puddles", "field", "film", "fillPools"):
        if float(row[key]) != int(wet):
            raise ValueError((key, row))
    if (int(row["rainError"]) or (int(row["wetSlots"]) > 0) != wet
            or int(row["wetVariants"]) != 12 * wet or not 0 <= int(row["streaks"]) <= (2560 if storm else 1024)
            or int(row["storm"]) != storm or float(row["strength"]) != storm
            or (int(row["stormStreaks"]) > 0) != storm
            or (int(row["streaks"]) > 0) != wet):
        raise ValueError(row)


def score(label, plans, names):
    root = m.SCRATCH / label
    log = (root / (label+"light") / "Ambient.log").read_text(encoding="utf-8-sig")
    if "day=280.00 playing=0 weather=56.00 playing=0" not in log:
        raise ValueError("Expected overcast night")
    lamps = night.verify(log, [(1, "night")]*len(names))
    for (key, mode), lamp, rain in zip(names, lamps, weather(log), strict=True):
        endpoint(rain, mode >= 2, mode == 3)
        if int(lamp["status"]["reach"]) != int(mode != 0):
            raise ValueError((key, mode, lamp))
    air.verify(log, [(1, "night", "storm" if mode==3 else "overcast") for _, mode in names])
    metrics.NAMES["light"] = [f"{key}-{mode}" for key, mode in names]
    result = metrics.score(label, plans, True, False, set())
    for mode in range(4):
        rows = [result["totals"][f"{site}-{mode}"] for site in night.SITES]
        print(mode, round(sum(r["n"] for r in rows)/sum(r["n"]/r["fps"] for r in rows), 2),
              "FPS, late", sum(r["late"] for r in rows))
    (root/"weather.json").write_text(json.dumps(result, indent=2))


def photo_plan(tag, package, variant):
    plan = reference.schedule(tag, package, m.score.SETTINGS["gpu"], "noon", "overcast")
    events = plan["events"].split(",")[:4]
    shots, poses, clocks = {}, {}, {}
    if variant == "cycle":
        # The same presets as the F10 buttons. Hold noon and keep identical sky
        # coverage while the drops diminish and the wet film evaporates.
        events += ["260:Fred.Dev rain", "1460:Fred.Dev overcast"]
        timeline = zip(("Dry", "Rising", "Film", "Pool", "Soaked", "Drain", "Damp", "Restored"),
                       (240, 310, 525, 930, 1450, 1880, 2750, 3670))
        views = [(key, t, "noon", POSES["MS01"]) for key, t in timeline]
    else:
        events.append("50:Fred.Rain " + ("dry" if variant == "dry" else "soaked"))
        if variant == "storm":
            events.append("52:Fred.Dev storm")
        views = [(key, 240+i*150, clock, POSES[key]) for i, (key, clock) in enumerate(SHOTS)]
    for key, t, clock, pose in views:
        shots[key], poses[key], clocks[key] = t, pose, clock
        events.extend([f"{t-(40 if variant=='cycle' else 130)}:BugItGo {pose}",
                       f"{t-4}:Fred.Dev status", f"{t-3}:Fred.Lighting.Status", f"{t-1}:LogLoc",
                       f"{t}:shot -nosuffix filename=@OUT@/{key}.png"])
        if variant != "cycle":
            events.append(f"{t-128}:Fred.Dev {clock}")
    events += [f"{t+6}:Fred.Woodland.Status", f"{t+11}:quit"]
    plan["events"] = ",".join(sorted(events, key=lambda e: int(e.split(":")[0])))
    plan["startup"] = plan["startup"].replace("FRAMES=588", f"FRAMES={t+18}")
    plan["report"].update(poses=poses, shots=shots, commands=plan["startup"].split(","), clocks=clocks)
    return plan


def verify_photos(folder, plan, variant):
    reference.verify(folder, plan)
    log = (folder/"capture.log").read_text(encoding="utf-8-sig")
    clocks = plan["report"]["clocks"]
    skies = re.findall(r"LogFredDev: Display: action=status .*?day=(\d+)\.00 playing=0 weather=(\d+)\.00 playing=0", log)
    reports = air.verify(log, [(1, c, "storm" if variant=="storm" else "overcast") for c in clocks.values()])
    night.verify(log, [(1, c) for c in clocks.values()], reach=1)
    samples = weather(log)
    for (key, c), sky, data, status in zip(clocks.items(), skies, reports, samples, strict=True):
        if list(map(int, sky)) != [reference.SECONDS[c], 56]:
            raise ValueError((key, sky))
        if abs(float(data["seconds"]) - (plan["report"]["shots"][key]-2)/60) > .001:
            raise ValueError(f"Wrong sky time {key}")
        if variant != "cycle":
            endpoint(status, variant in ("rain", "storm"), variant == "storm")
        if variant in ("rain", "storm") and key in ("Hall", "Shop", "Crown", "Awning", "Lee703"):
            if status["sheltered"] != "1":
                raise ValueError((key, status))
            # A camera looking straight out of a narrow awning can see only
            # exterior drops. The other poses also see the sheltered volume.
            if key in ("Hall", "Crown", "Lee703") and int(status["blocked"]) < 1:
                raise ValueError(f"No drops intercepted under {key}")
    if variant == "cycle":
        for i in (0, 4, 7):
            endpoint(samples[i], i==4)
        for i in (2, 6):  # Wet film before puddles and after they drain.
            row = samples[i]
            if not 0 < float(row["film"]) < 1 or float(row["fillPools"]) != 0:
                raise ValueError(row)
        for k in ("wet", "puddles"):
            values = [float(s[k]) for s in samples]
            if (values[:5] != sorted(values[:5]) or values[4:] != sorted(values[4:], reverse=True)
                    or not any(0 < v < 1 for v in values[1:4]) or not 0 < values[5] < 1):
                raise ValueError(values)
    print(variant, len(clocks), "verified")


def photos(label, collect):
    root, tag = m.SCRATCH / label, label+"v"
    digest, receipt = m.verify(root)
    plans = {k: photo_plan(tag, receipt["package"], k) for k in ("dry", "rain", "storm", "cycle")}
    if collect:
        if (m.SCRATCH/tag).exists():
            raise FileExistsError(tag)
        script = reference.remote_script(root, tag, digest, plans, False)
        ssh = ["ssh", "-o", "BatchMode=yes", HOST, "powershell -NoProfile -NonInteractive -Command -"]
        if subprocess.check_output(ssh, input=script, text=True).strip() != "Ready":
            raise ValueError("Incomplete GTX collection")
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r", HOST+":FredPlaytest/"+tag, m.SCRATCH], check=True)
    for key, plan in plans.items():
        verify_photos(m.SCRATCH/tag/key, plan, key)


def motion_plan(tag, package, variant):
    # Match the R20E clear-night approach and keep controls unchanged for the
    # dry/wet pair under a held overcast sky. One fixed 30 Hz camera per arm.
    p = transition.recipe(tag, package, 1, night=True)
    if variant != "clear":
        p["events"] = p["events"].replace("34:Fred.Dev clear", "34:Fred.Dev overcast")
        p["report"]["weather"] = "overcast"
    p["events"] = p["events"].replace("42:Fred.Night 1",
        "42:Fred.Rain soaked" if variant == "rain" else "42:Fred.Rain dry")
    return p


def motion(label, collect, wet_only=False):
    root, tag = m.SCRATCH / label, label+"w"
    digest, receipt = m.verify(root)
    # A material-only revision can reuse both earlier dry captures.
    variants = ("rain",) if wet_only else ("clear", "dry", "rain")
    plans = {k: motion_plan(tag, receipt["package"], k) for k in variants}
    if collect:
        transition.collect(root, tag, digest, plans)
    for variant, plan in plans.items():
        folder = m.SCRATCH/tag/variant
        transition.verify(folder, plan)
        log = (folder/"capture.log").read_text(encoding="utf-8-sig")
        for _, row in zip(range(180), weather(log), strict=True):
            endpoint(row, variant=="rain")
        samples = night.verify(log, [(1, "night")]*180, moving=True, reach=1)
        print(variant, "peak lamp step", night.check_sweep(samples))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "bench", "score", "photos", "verify", "motion", "frames"])
    parser.add_argument("label")
    parser.add_argument("--replace")
    parser.add_argument("--wet-only", action="store_true", help="Capture just a new rain variant on the matched path")
    a = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,4}", v) for v in (a.label, a.replace or "empty")):
        parser.error("Use short labels")
    folder = m.SCRATCH / a.label
    plans, names = schedule()
    if a.action == "bench":
        m.launch(folder, a.label, HOST, a.replace, plans, False, prepare=still.rhi.prepare, bench=folder/"bench.ps1")
    if a.action in ("bench", "score"):
        score(a.label, plans, names)
    elif a.action == "plan":
        print(names, plans["light"]["Ambient"]["commands"][:350])
    elif a.action in ("photos", "verify"):
        photos(a.label, a.action=="photos")
    else:
        motion(a.label, a.action=="motion", a.wet_only)
