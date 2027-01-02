"""R20 final. One untimed 30 Hz GTX photo sequence, with no scored travel."""

import math
import re

import weather
from weather import ambient, night, reference

FPS = 30
START = 1600  # After the held clear-noon controls, including R20G's SunLee703.
SITES = ("Lee703", "MS06", "MS05", "MS04", "MS03", "MS02", "Shop", "Lamp", "MS01")


def tick(seconds):
    return START + round(seconds * FPS)


def schedule(tag, package, gpu):
    plan = reference.schedule(tag, package, gpu, "noon", "clear")
    events = plan["events"].split(",")[:4]
    # The day runs uninterrupted. Resume clouds independently at the end
    # so they too return to the initial phase (56 + 74 = 130).
    events += [f"{START}:Fred.Dev dayplay", f"{START+1}:Fred.Dev weatherplay",
               f"{tick(185)}:Fred.Dev overcast", f"{tick(240)}:Fred.Dev rain",
               f"{tick(306)}:Fred.Dev storm", f"{tick(320)}:Fred.Dev overcast",
               f"{tick(406)}:Fred.Dev weatherplay"]
    shots, poses = {}, {}

    def photo(t, phase, site="MS01"):
        name = phase + site
        pose = weather.POSES[site]
        # Reassert the same pose for stationary transitions. The shared
        # photo verifier pairs one BugItGo and one settled LogLoc per shot.
        previous = next(reversed(shots), None)
        cut = max(t-130, shots.get(previous, 0)+8)
        if t-cut < (30 if poses.get(previous) == pose else 130):
            raise ValueError(f"Too little time to settle at {name}")
        shots[name], poses[name] = t, pose
        events.extend([f"{cut}:BugItGo {pose}", f"{t-4}:Fred.Dev status",
                       f"{t-3}:Fred.Lighting.Status", f"{t-1}:LogLoc",
                       f"{t}:shot -nosuffix filename=@OUT@/{name}.png"])

    for i, site in enumerate(SITES):
        photo(240+150*i, "Sun", site)
    for s, phase in [(10, "Clear"), (48, "CloudIn"), (52, "CloudOut"), (80, "Clouds"),
                     (100, "Overcast"), (112, "Dusk"), (120, "Sunset"), (150, "Dark"),
                     (181, "ClearNight")]:
        photo(tick(s), phase)
    for i, site in enumerate(SITES):
        photo(tick(191+5*i), "Dry", site)
    photo(tick(244), "Film")
    photo(tick(251), "Pool")
    for i, site in enumerate(SITES):
        photo(tick(260+5*i), "Rain", site)
    for s, phase in [(310.7, "Flash"), (316, "Storm"), (329, "Drain"), (344, "Damp"),
                     (357, "Restored"), (368, "Dawn"), (390, "Morning"),
                     (439, "BeforeWrap"), (441, "AfterWrap"), (481, "Return")]:
        photo(tick(s), phase)

    end = tick(481)
    events += [f"{end+6}:Fred.Woodland.Status", f"{end+11}:quit"]
    events.sort(key=lambda event: int(event.partition(":")[0]))
    if len(set(e.partition(":")[0] for e in events)) != len(events):
        raise ValueError("Conflicting photo events")
    plan["events"] = ",".join(events)
    plan["startup"] = re.sub(r"FRAMES=\d+$", f"FRAMES={end+18}", plan["startup"])
    plan["report"].update(poses=poses, shots=shots, commands=plan["startup"].split(","), fps=FPS)
    return plan


def clocks(t):
    """Expected sequence positions and playback flags at a Fred.Dev status tick."""
    day = (40 + max(0, t-START)/FPS) % 480
    if t < tick(185):
        clouds = (130 + max(0, t-START-1)/FPS) % 180
        running = t > START
    else:
        clouds = 56 + max(0, t-tick(406))/FPS
        running = t >= tick(406)
    return day, t >= START, clouds, running


def coverage(seconds):
    # Linear Coverage keys in tools/unreal/import_sky.py.
    keys = [(0, .5), (20, .5), (46, 1), (68, 1), (90, .5), (122, 0), (145, 0), (180, .5)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= seconds <= b:
            return x + (y-x)*(seconds-a)/(b-a)
    raise ValueError(seconds)


def check_sky(name, t, clock, sky, air):
    day, playing, clouds, drifting = clocks(t-4)
    actual, run, cover, auto = map(float, clock)
    # A tick of leeway on resume or wrap. FredLighting samples the sky at
    # 10 Hz, between the sequence update and the later frame readback.
    if not (run == playing and auto == drifting
            and abs(actual-day) <= (.05 if playing else 0)
            and abs(cover-clouds) <= (.05 if drifting else 0)):
        raise ValueError((name, "sequence", clock, clocks(t-4)))
    z = math.sqrt(.75)*math.cos(math.tau*(day-40)/480)
    if not (sky[:3] == ("0", "0", "0.00000") and sky[-1] == "0"
            and abs(float(sky[3])-z) < .003 and abs(float(sky[4])-coverage(clouds)) < .005
            and abs(float(air["seconds"])-(t-2)/FPS) < .01
            and air["mode"] == air["haze"] == air["sun"] == air["shadows"] == "1"
            and air["clouds"] == air["volume"] == air["fade"] == "0"
            and float(air["cap"]) == (.67 if name in ("StormMS01", "FlashMS01") else .34)):
        raise ValueError((name, "solar or atmosphere", sky, air))


def check_weather(name, row):
    # Require material-level accumulation and release, including when the
    # rain has already stopped. Film and puddles advance at different rates.
    if name in ("FilmMS01", "PoolMS01", "DrainMS01", "DampMS01"):
        raining = name in ("FilmMS01", "PoolMS01")
        wet, water = float(row["wet"]), float(row["puddles"])
        if not (int(row["shower"]) == float(row["rain"]) == int(row["field"]) == raining
                and (int(row["streaks"]) > 0) == raining and int(row["wetSlots"]) > 0
                and int(row["wetVariants"]) == 12 and row["storm"] == row["rainError"] == "0"
                and abs(wet-float(row["film"])) < .001 and abs(water-float(row["fillPools"])) < .001
                and 0 < wet <= 1 and (wet == 1) == (name == "PoolMS01")
                and (0 < water < 1 if name in ("PoolMS01", "DrainMS01") else water == 0)):
            raise ValueError((name, row))
        return
    storm = name in ("FlashMS01", "StormMS01")
    weather.endpoint(row, storm or name.startswith("Rain"), storm)
    if (name in ("RainLee703", "RainShop") and row["sheltered"] != "1"
            or name == "RainLee703" and int(row["blocked"]) < 1
            or name == "FlashMS01" and not float(row["flash"]) > .5
            or name == "StormMS01" and not (int(row["strikes"]) == 1 and float(row["flash"]) == 0)):
        raise ValueError((name, row))


def verify(folder, plan):
    """Check local contents against a freshly constructed schedule and the game log."""
    from PIL import Image

    report = plan["report"]
    if plan != schedule(report["label"], report["package"], report["gpu"]):
        raise ValueError("Changed cycle plan")
    reference.verify(folder, plan)
    log = (folder/"capture.log").read_text(encoding="utf-8-sig")
    if (not all(flag in log for flag in ("-RenderOffscreen", "-NoSound", "-UseFixedTimeStep -fps=30 ",
                                         "Load map complete " + report["level"]))
            or log.count("Capture started. CSV ID:") != 1
            or re.search("Default Material will be used|missing usage flag", log, re.I)):
        raise ValueError("Expected one muted, fixed-step regional capture without material errors")
    # Verify dispatch at every planned tick, including both clock restarts.
    events = re.findall(r'CSVEvent "CsvExecCommand : ([^"]+)" \[Frame (\d+)\]', log)
    for event, (cmd, frame) in zip(plan["events"].split(","), events, strict=True):
        cmd = re.sub(r"filename=.*/", "filename=@OUT@/", cmd)
        if event != f"{frame}:{cmd}":
            raise ValueError((event, frame, cmd))

    shots = report["shots"]
    samples = re.findall(r"LogFredDev: Display: action=status .*?day=([\d.]+) playing=(\d) "
                         r"weather=([\d.]+) playing=(\d) trees=1 hidden=0 shadows=1", log)
    air = [dict(p.split("=") for p in line.split()) for line in
           re.findall(r"LogFredAir: Display: air ([^\r\n]+)", log)]
    # The shared lamp verifier assumes stationary sun presets. Use it for
    # full night and the noon controls, and inspect intermediate fades separately.
    blocks = re.split(r"(?=LogFredLighting: Display: status )", log)[1:]
    exposure = ambient.grades(log, [(0, "noon")]*len(shots))  # Manual mode is constant.
    ambient.shades(log, [0]*len(shots))
    for (name, t), clock, sky, haze, rain, block, ev in zip(
            shots.items(), samples, ambient.states(log), air, weather.weather(log), blocks, exposure, strict=True):
        check_sky(name, t, clock, sky, haze)
        check_weather(name, rain)
        status = dict(pair.split("=") for pair in block.partition("status ")[2].splitlines()[0].split())
        z = float(sky[3])
        x = min(1., max(0., (.25-z)/.28))
        if not (abs(float(status["factor"])-x*x*(3-2*x)) < .001 and abs(ev-1) < .001):
            raise ValueError((name, status, ev))
        if z < -.03 or z > .25:
            lamp, = night.verify(block, [(1, "night" if z < 0 else "noon")], reach=1)
            if z < 0:
                night.selection(next(site for site in SITES if name.endswith(site)), lamp)
        with Image.open(folder/(name+".png")) as image:
            image.verify()
    print(report["label"], len(shots), "photos verified through noon, twilight, storm and return")
