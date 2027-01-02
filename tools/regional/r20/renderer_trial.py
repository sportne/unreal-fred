"""R20G. One packaged 1440p motion sample per renderer on the approved 4090."""
import argparse
import json
from pathlib import Path
import re
from string import ascii_lowercase, digits

import weather
import dx12
import features
import renderer_route as route

HOST = "rts-physical-2024"
CASES = ("dx11q", "base", "vsm")
STILLS = {
    "Dusk": ("dusk", "clear", list(route.PHOTO)),
    "Rain": ("dusk", "rain", ["MS01", "MS02", "MS04", "Lee703", "Lamp", "Shop", "Lafayette"]),
    "Night": ("night", "rain", ["MS01", "Lamp", "Shop"]),
    "Sun": ("noon", "clear", ["MS01", "MS04", "Lee703", "Skyline"]),
}


def schedule(case, tag, manifest):
    if case.name not in CASES or route.FPS != 60 or tag not in ("fx"+case.name+"p", "fx"+case.name+"g"):
        raise ValueError("Use the three matched R20G cases")
    paced = tag.endswith("p")
    plan = dx12.schedule(case, tag, manifest)
    events, scripts, line = {}, {}, []

    def put(t, *actions):
        if t in events or any(re.search('[,"\r\n]', a) for a in actions):
            raise ValueError((t, actions))
        events[t] = list(actions)

    for event in plan["commands"].split(","):
        t, cmd = event.split(":", 1)
        if int(t) < 100:
            put(int(t), cmd)
    samples, score, windows, photos, cameras = [], [], [], {}, {}

    def sample(t, name, clock, sky):
        put(t, "Fred.Dev status")
        put(t+1, "Fred.Lighting.Status")
        samples.append([name, clock, sky])

    def set_phase(t, clock, sky):
        put(t, "Fred.Dev " + clock)
        put(t+2, "Fred.Dev " + ("overcast" if sky == "rain" else "clear"))
        put(t+4, "Fred.Rain " + ("soaked" if sky == "rain" else "dry"))

    t = 260
    for phase in ("Dusk", "Rain", "Night"):
        clock, sky, _ = STILLS[phase]
        set_phase(t, clock, sky)
        t += 10
        for key in (["Caroline"] if phase == "Night" else route.ROUTES):
            poses = route.ROUTES[key][15:136]
            name = phase + key
            put(t, "BugItGo " + poses[0])
            t += 260
            sample(t-20, name, clock, sky)
            if paced:
                windows.append(dict(name=name, clock=clock, weather=sky, poses=poses[1:]))
                score.append([t+1, t+len(poses)])
                for i, pose in enumerate(poses[1:]):
                    put(t+i, "BugItGo " + pose)
            t += len(poses)+16

    # Use a separate fixed-step process for images. Record the actual poses too.
    def photograph(t, key, pose, move=False):
        photos[key], cameras[key] = t, pose
        put(t, *(["BugItGo " + pose] if move else []), "LogLoc",
            f"shot -nosuffix filename=@OUT@/{key}.png")

    for phase, (clock, sky, keys) in (() if paced else STILLS.items()):
        set_phase(t, clock, sky)
        t += 10
        for key in keys:
            pose = route.PHOTO[key]
            put(t, "BugItGo " + pose)
            sample(t+145, phase+key, clock, sky)
            photograph(t+152, phase+key, pose)
            t += 163
        if phase in ("Dusk", "Rain"):
            # Continue along Caroline beyond the measured section.
            poses = [weather.night.caroline(42 + i*4.5/60) for i in range(60)]
            put(t, "BugItGo " + poses[0])
            sample(t+162, phase+"Approach", clock, sky)
            for i, pose in enumerate(poses):
                photograph(t+180+i, f"{phase}F{i:03d}", pose, True)
            t += 252

    if paced:
        set_phase(t, "noon", "clear")
        t += 10
    put(t, "BugItGo " + dx12.cameras()["MS01"])
    for i, cmd in enumerate(features.GPU_SETUP):
        put(t+20+i, cmd)
    sample(t+150, "Profile", "noon", "clear")
    put(t+164, "ProfileGPU")
    frames = t+320

    # ULocalPlayer resolves "exec ab" inside the game's Binaries folder.
    # Short temporary filenames keep the whole schedule within UE's 16K limit.
    chars = digits + ascii_lowercase
    for tick, commands in sorted(events.items()):
        n = len(scripts)
        key = chars[n//36] + chars[n%36]
        scripts[key] = commands
        line.append(f"{tick}:exec {key}")
    compact = ",".join(line)
    startup = re.sub(r"FRAMES=\d+$", f"FRAMES={frames}", plan["startup"])
    if paced:
        startup = startup.replace("t.MaxFPS 0,", "t.MaxFPS 60,")
    if len(compact) + len(startup) > 15500:
        raise ValueError("UE command line limit")
    plan.update(commands=",".join(f"{i}:{cmd}" for i in sorted(events) for cmd in events[i]),
                compact=compact, scripts=scripts, samples=samples, windows=windows,
                score=score, frames=frames, startup=startup, photos=photos, cameras=cameras, paced=paced)
    return plan


def verify_views(folder, plan):
    from PIL import Image

    log = (folder/"city.log").read_text(encoding="utf-8-sig")
    samples = plan["samples"]
    sky = [(1, c, "overcast" if w == "rain" else "clear") for _, c, w in samples]
    air = weather.air.verify(log, sky)
    lamps = weather.night.verify(log, [(1, c) for _, c, _ in samples], reach=1)
    status = re.findall(r"LogFredDev: Display: action=status .*?day=(\d+)\.00 playing=0 "
                        r"weather=(\d+)\.00 playing=0 trees=1 hidden=0 shadows=1", log)
    expected = [int(s.partition(":")[0]) for s in plan["commands"].split(",")
                if s.endswith(":Fred.Lighting.Status")]
    for info, lamp, data, skytime, timing, tick in zip(samples, lamps, weather.weather(log), status,
                                                      air, expected, strict=True):
        key, clock, treatment = info
        wet = treatment == "rain"
        weather.endpoint(data, wet)
        if (list(map(int, skytime)) != [weather.reference.SECONDS[clock], 56 if wet else 130]
                or (not plan["paced"] and abs(float(timing["seconds"]) - (tick+1)/60) > .001)):
            raise ValueError((key, skytime, tick, timing))

    poses = re.findall(r"\?BugLoc=X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)"
                       r"\?BugRot=P=([-\d.]+) Y=([-\d.]+) R=([-\d.]+)", log)
    if set(plan["photos"]) != {p.stem for p in folder.glob("*.png")}:
        raise ValueError(f"Unexpected shot set at {folder}")
    for (key, pose), actual in zip(plan["cameras"].items(), poses, strict=True):
        errors = [float(a)-float(b) for a, b in zip(pose.split(), actual, strict=True)]
        if any(abs(v) > .1 for v in errors[:3]) or any(abs((v+180)%360-180) > .01 for v in errors[3:]):
            raise ValueError((key, errors))
        with Image.open(folder/(key+".png")) as image:
            if image.size != (plan["width"], plan["height"]):
                raise ValueError((key, image.size))
            image.verify()


def check_photos(cases):
    manifest, _ = dx12.m.verify(dx12.OUT)
    for case in cases:
        tag = "fx"+case+"g"
        folder = dx12.OUT/tag
        plan = schedule(features.CASES[case], tag, manifest)
        saved = json.loads((dx12.OUT/(tag+".json")).read_bytes())
        # The first two photographic captures had extra warmup poses before
        # photography. Reject changes to any camera or command in the photo tail.
        first_photo = min(plan["photos"].values()) - 162
        def tail(p):
            return [c for c in p["commands"].split(",") if int(c.partition(":")[0]) >= first_photo]
        if (any(plan[k] != saved[k] for k in ("manifest", "startup", "flags", "frames", "samples",
                                              "photos", "cameras", "case", "width", "height"))
                or tail(plan) != tail(saved)
                or (folder/"verified.txt").read_text().strip() != "Verified " + manifest):
            raise ValueError(tag)
        log = (folder/"city.log").read_text(encoding="utf-8-sig")
        if "-usefixedtimestep -fps=60" not in log or plan["startup"] not in log:
            raise ValueError("Expected 60 Hz photography")
        features.validate(features.CASES[case], log, gpu_log=log)
        verify_views(folder, plan)
        print(case, len(plan["photos"]), "images", len(plan["samples"]), "readbacks")



def check(cases):
    import renderer_score

    manifest, inputs = dx12.m.verify(dx12.OUT)
    runs = []
    for case in cases:
        tag = "fx"+case+"p"
        plan = schedule(features.CASES[case], tag, manifest)
        if json.loads((dx12.OUT/(tag+".json")).read_bytes()) != plan:
            raise ValueError(f"Schedule or package changed on {tag}")
        folder = dx12.OUT/tag
        verify_views(folder, plan)
        result = renderer_score.score(folder, plan)
        result["package"] = inputs["package"]
        runs.append(result)
        print(case, len(plan["samples"]), "readbacks")
        for key, row in result["results"].items():
            camera = result["camera"].get(key)
            speed = ""
            if camera:
                speed = f', {camera["elapsedMPS"]:.3f} m/s over {camera["elapsedSeconds"]:.3f} s'
                if abs(camera["elapsedMPS"] / camera["simulatedMPS"] - 1) > .01:
                    print("Check elapsed travel speed", key, speed)
            print(key, f'{row["fps"]:.2f} FPS, p95 {row["p95"]:.2f} ms, '
                       f'worst {row["worst"]:.2f} ms, {row["over20"]} over 20 ms{speed}')
    if (len({r["capture_id"] for r in runs}) != len(runs)
            or any((r["version"], r["hardware"]) != (runs[0]["version"], runs[0]["hardware"]) for r in runs)):
        raise ValueError("Repeat capture or changed system")
    totals = [r["results"]["All"] for r in runs]
    if max(r["budget_min"] or 0 for r in totals) > min(r["budget_max"] or 0 for r in totals):
        print("GPU budgets differ between runs. Check for competing workloads.")
    (dx12.OUT/"comparison.json").write_text(json.dumps(runs, indent=2), encoding="utf-8")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", choices=CASES, nargs="+")
    parser.add_argument("--host", choices=[HOST], help="Explicit approval required. Omit for plan only.")
    parser.add_argument("--install", action="store_true")
    parser.add_argument('--check', action='store_true', help='Verify existing local files only')
    parser.add_argument('--photos', action='store_true', help='Use a separate fixed-step image schedule')
    args = parser.parse_args()
    suffix = 'g' if args.photos else 'p'
    if args.check and (args.host or args.install):
        parser.error('Use --check offline')
    if len(set(args.cases)) != len(args.cases):
        parser.error("One sample per setting")
    for name in args.cases:
        p = schedule(features.CASES[name], "fx"+name+suffix, "local")
        print(name, p["frames"], len(p["scripts"]), len(p["compact"])+len(p["startup"]))
    if args.check:
        (check_photos if args.photos else check)(args.cases)
    if args.host:
        dx12.RUNNER = Path(__file__).with_name("renderer.ps1")
        dx12.run(args.host, args.cases, args.install, suffix, make_plan=schedule)
