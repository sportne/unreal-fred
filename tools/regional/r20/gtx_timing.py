"""R20 final. Plan and check one paced GTX run offline. No photographic frames."""

import json
import math
import re
from string import ascii_lowercase, digits

import renderer_route as route
import renderer_score as score
import weather
from ambient import m, metrics, still

TAG = "fxh20p"


def plan(manifest):
    # Reuse the actual launcher assignments, including the GTX TSR settings,
    # woodland and query sequence. Only the frame limiter changes.
    template = still.schedules(False)["static"]["Static"]
    settings = template["startup"].split(",")
    if settings.count("t.MaxFPS 0") != 1 or route.FPS != 60:
        raise ValueError("Review launcher pacing")
    settings[settings.index("t.MaxFPS 0")] = "t.MaxFPS 60"
    events = template["commands"].split(",44:BugItGo ")[0].split(",")
    windows, spans = [], []
    t = 260
    for clock, sites in [("dusk", ("Caroline", "William")), ("night", ("Caroline",))]:
        for treatment, state in [("Dry", "dry"), ("Rain", "soaked")]:
            # Keep the same cloud cover while changing only precipitation and paving.
            events += [f"{t}:Fred.Dev {clock}", f"{t+2}:Fred.Dev overcast", f"{t+4}:Fred.Rain {state}"]
            t += 10
            for site in sites:
                start, *poses = route.ROUTES[site][15:136]
                events.append(f"{t}:BugItGo {start}")
                t += 260
                events += [f"{t-20}:Fred.Dev status", f"{t-19}:Fred.Lighting.Status"]
                name = clock.title()+treatment+site
                windows.append(dict(name=name, clock=clock, weather=treatment.lower(),
                                    site=site, start=start, poses=poses))
                # The command at t gives a view on row t and an elapsed sample on row t+1.
                spans.append([t+1, t+121])
                events += [f"{t+i}:BugItGo {pose}" for i, pose in enumerate(poses)]
                t += 137
    frames = t+30
    startup = ",".join(["t.IdleWhenNotForeground 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1",
                        "CsvCategory LevelStreamingDetail enable", *settings,
                        f"csvprofile STARTFILE={TAG}", f"csvprofile FRAMES={frames}"])
    # renderer.ps1 creates one short script per tick, keeping the UE command line below 16K.
    scripts, compact = {}, []
    chars = digits+ascii_lowercase
    events.sort(key=lambda e: int(e.partition(":")[0]))
    for i, event in enumerate(events):
        tick, command = event.split(":", 1)
        key = chars[i//36]+chars[i%36]
        scripts[key] = [command]
        compact.append(f"{tick}:exec {key}")
    if (len(startup)+len(",".join(compact)) > 15500
            or len({e.partition(":")[0] for e in events}) != len(events)
            or any(len(w["poses"]) != 120 for w in windows)):
        raise ValueError("Check GTX exec schedule")
    return dict(manifest=manifest, width=1920, height=1080, flags=["-d3d11", "-sm5"],
                paced=True, frames=frames, startup=startup, commands=",".join(events),
                compact=",".join(compact), scripts=scripts, windows=windows, score=spans)


def check_profile(text, startup, capture_id):
    if any(flag in text.lower() for flag in ("-usefixedtimestep", "-fps=", "-deterministic")):
        raise ValueError("Unexpected fixed-step flag in paced capture")
    if re.findall(r'\bt\.MaxFPS = "([^"]+)"\s+LastSetBy:', text, re.I) != ["60"]:
        raise ValueError("Missing or conflicting limiter readback")
    for item in ("Load map complete /Game/World/Regional/L_RegionalStream", "-windowed -RenderOffscreen",
                 "-NoSound", "-d3d11 -sm5", startup, "Capture started. CSV ID: "+capture_id):
        if item not in text:
            raise ValueError(f"Missing {item}")
    if re.search(r"Error:|Fatal error|Ensure condition failed|Failed to load package|Missing package|"
                 r"Failed to find package|Failed to compile Material|Default Material will be used|"
                 r"missing usage flag|Could not find package|Can.t find file for package", text, re.I):
        raise ValueError("Unreal or material error in timing capture")
    settings = still.rhi.CVARS | {"r.ScreenPercentage": 80, "t.MaxFPS": 60}
    for key, expected in settings.items():
        values = re.findall(r"\b" + re.escape(key) + r' = "([^"]+)"', text, re.I)
        if not values or any(float(v) != expected for v in values):
            raise ValueError(f"Expected {key}={expected}, saw {values}")
    still.rhi.screen.check(text, still.PROFILE, startup=True)
    still.rhi.screen.check_effects(text, still.EFFECTS)
    still.rhi.check_woodland(text)


def check_weather(text, windows):
    status = re.findall(r"LogFredDev: Display: action=status .*?day=(\d+)\.00 playing=0 "
                        r"weather=56\.00 playing=0 trees=1 hidden=0 shadows=1", text)
    weather.air.verify(text, [(1, w["clock"], "overcast") for w in windows])
    weather.night.verify(text, [(1, w["clock"]) for w in windows], reach=1)
    for w, day, row in zip(windows, status, weather.weather(text), strict=True):
        if int(day) != weather.reference.SECONDS[w["clock"]]:
            raise ValueError(f"Wrong day preset at {w['name']}")
        weather.endpoint(row, w["weather"] == "rain")


def check_cameras(rows, header, recipe, text):
    # Check every macro dispatch and all camera positions and directions, including warmup.
    m.score.check_camera(score.camera_rows(rows, recipe, text), header, recipe)
    camera = score.check_motion(rows, header, recipe)
    for w in recipe["windows"]:
        # check_motion tests all 120 moving views to 1 mm. Require the same
        # precision at the starting hold to catch an early first step.
        x, y, z, *_ = map(float, w["start"].split())
        if not math.dist(camera[w["name"]]["startViewCm"], (x, y, z+64)) < .1:
            raise ValueError(f"Wrong starting view at {w['name']}")
    return camera


def summarize(data, recipe, camera):
    """Retain all elapsed samples, including loading, and pool by treatment."""
    groups = {"Dry": [], "Rain": [], "All": []}
    for w, (a, b) in zip(recipe["windows"], recipe["score"], strict=True):
        name = w["name"]
        rows = data[a:b]
        groups[name] = rows
        groups[w["weather"].title()].extend(rows)
        groups["All"].extend(rows)
        view = camera[name]
        view["elapsedSeconds"] = math.fsum(row["ms"] for row in rows)/1000
        view["elapsedMPS"] = view["horizontalM"]/view["elapsedSeconds"]
    return {key: score.summarize(rows) | {"over33": sum(r["ms"] > 1000/30 for r in rows)}
            for key, rows in groups.items()}


def verify(root):
    manifest, inputs = m.verify(root)
    recipe = plan(manifest)
    folder = root/TAG
    if (json.loads((root/(TAG+".json")).read_bytes()) != recipe
            or (folder/"verified.txt").read_text(encoding="utf-8-sig").strip() != "Verified "+manifest):
        raise ValueError("Changed schedule or package receipt")
    log = folder/"city.log"
    text = log.read_text(encoding="utf-8-sig")
    check_weather(text, recipe["windows"])
    m.check_cascade(log, 0, cells=8)
    reader = m.capture_reader(False)
    reader.OUT = root
    reader.SETTINGS = dict(reader.SETTINGS, rhifeaturelevel="SM5", shaderplatform="PCD3D_SM5")
    reader.OPTIONAL |= m.PASSES | {"calls"}
    reader.check_log = lambda log, _, uid: check_profile(log, recipe["startup"], uid)
    camera = {}
    reader.check_camera = lambda rows, header, p: camera.update(check_cameras(rows, header, p, text))
    seen = set()
    data, changes, version = reader.read(TAG, "city", recipe, seen)
    hardware, flushes = metrics.evidence(folder/"city.csv", recipe, set())
    results = summarize(data, recipe, camera)
    for key, row in results.items():
        speed = ""
        if key in camera:
            view = camera[key]
            speed = f', {view["elapsedMPS"]:.3f} m/s over {view["elapsedSeconds"]:.3f} s'
        print(key, f'{row["frames"]} frames, {row["fps"]:.2f} FPS, p95 {row["p95"]:.2f} ms, '
                   f'worst {row["worst"]:.2f} ms, {row["late"]} over 1/60 s, '
                   f'{row["over20"]} over 20 ms, {row["over33"]} over 1/30 s{speed}')
    return dict(tag=TAG, package=inputs["package"], version=version, capture_id=seen.pop(),
                hardware=hardware, results=results, camera=camera, flushes=flushes,
                streaming_changes=changes)
