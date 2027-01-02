"""Exercise Fred.Dev travel on foot in both maps of one installed Win64 game.

    python -B tools/regional/r16/travel.py release
    python -B tools/regional/r16/travel.py release --check
    python -B tools/regional/r16/travel.py old --check --prior-pool

Use a fresh tag. Inspect the 720p images in Saved/R16/travel/<tag> after
the log checks. This exercises F10 commands, not the physical keyboard.
"""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools/regional"))
import playtest

OUT = HERE.parents[2] / "Saved/R16/travel"
MAPS = {"main": "/Game/MarketSquare/L_MarketSquare_Main", "city": playtest.CITY}
# FredDevSession.cpp, capsule center XY in cm and the requested view angles.
POSES = {
    "william": (-8049.84, 4695.74, -4, -26.565),
    "caroline": (-268.33, 916.79, 0, 64.032),
    "alley": (1225.37, 4015.98, 6, 153.59),
    "market": (-5867.44, 5617, 2, 157.703),
    "sunken": (-123196, -4234, -2.2, -33.25),
}
# S01_W_001 from phase4a/character.json, converted by phase4a/level.py.
MAST = ((-2*93.14+6.55)*100/math.sqrt(5), (93.14+2*6.55)*100/math.sqrt(5))
# Mesh-local diffuser centers in Alley_South.blend, transformed by L_Alley_South.
# The light sits 12.8 cm below the bottom face of each opaque diffuser.
ALLEY_LIGHTS = (
    (474.748, 4706.088, 560.30), (-121.841, 5004.368, 560.30),
    (-718.430, 5302.647, 560.30), (-1315.019, 5600.927, 560.30),
)
SQUARE_FIXTURES = 5 + 11 + len(ALLEY_LIGHTS)  # StreetLife, Crown, wall lamps
SKY = {"noon": (40, .8660, 0), "dusk": (152, .0905, .6037), "night": (280, -.8660, 1)}
SHOTS = {"WilliamNoon", "WilliamDusk", "WilliamNight", "Caroline", "Alley", "AlleyWalk", "Market"}
XYZ = r"X=([-.\d]+) Y=([-.\d]+) Z=([-.\d]+)"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def schedule(out, city, *, prior_pool=False):
    away = "sunken" if city else "market"
    extra = 0 if prior_pool else 120
    actions = {
        45: "noon", 48: "clouds", 70: "william", 152: "fly", 161: "walk",
        170: "dusk", 240: "night", 305: "caroline", 385: "alley", 465+extra: "market",
        545+extra: "william", 625+extra: away, 790+extra: "back", 960+extra: "noon",
    }
    samples = {
        140: ("WilliamNoon", "william", "noon"),
        230: ("WilliamDusk", "william", "dusk"),
        295: ("WilliamNight", "william", "night"),
        375: ("Caroline", "caroline", "night"),
        455: ("Alley", "alley", "night"),
        535+extra: ("Market", "market", "night"),
        615+extra: ("BeforeAway", "william", "night"),
        780+extra: ("Away", away, "night"),
        950+extra: ("Back", "william", "night"),
        1010+extra: ("DayAgain", "william", "noon"),
    }
    commands = {t: "Fred.Dev " + key for t, key in actions.items()}
    commands.update({55: "GetAll CapsuleComponent CapsuleRadius",
                     56: "GetAll CapsuleComponent CapsuleHalfHeight", 1020+extra: "quit"})
    if not prior_pool:
        # Walk ~10.5 m along the MS02 sightline at 450 cm/s, then let the pawn and pool settle.
        commands.update({460: "Input.+key W", 533: "Input.-key W"})
        samples[575] = ("AlleyWalk", "alley_walk", "night")
    for tick, (name, _, _) in samples.items():
        commands.update({
            tick-15: "LogLoc", tick-6: "GetAll CharacterMovementComponent MovementMode",
            tick-5: "GetAll CharacterMovementComponent CurrentFloor",
            tick-4: "GetAll ArchVisCharacter bActorEnableCollision",
            tick-3: "Fred.Dev status", tick-2: "Fred.Lighting.Status", tick-1: "LogLoc",
        })
        if name in SHOTS:
            commands[tick] = f"shot -nosuffix filename={(out / name).as_posix()}.png"
    return dict(sorted(commands.items())), dict(sorted(samples.items()))


def blocks(log, level, commands):
    require(re.findall(r"LogLoad: LoadMap: ([^?\s]+)", log) == [level], "Unexpected map")
    require("LogCheatManager: BugItGo to:" not in log, "Unexpected teleport")
    parts = re.split(r'CSVEvent "CsvExecCommand : (.*?)" \[Frame (\d+)\]', log)
    seen = [(int(t), cmd) for cmd, t in zip(parts[1::3], parts[2::3], strict=True)]
    require(seen == list(commands.items()), "Missing or reordered CSV commands")
    result = dict(zip(commands, parts[3::3], strict=True))
    for frame, field, value in [(55, "CapsuleRadius", 34), (56, "CapsuleHalfHeight", 88)]:
        got = re.findall(r"\.BP_MarketWalker_C_\d+\.CollisionCylinder\." + field + r" = ([\d.]+)", result[frame])
        require(list(map(float, got)) == [value], f"Unexpected {field} {got}")
    for frame, cmd in commands.items():
        if not cmd.startswith("Fred.Dev "):
            continue
        key = cmd.split()[1]
        lines = re.findall(r"LogFredDev: (?:Display: )?action=([^\r\n]+)", result[frame])
        actions = [line.split()[0] for line in lines]
        travel = key in POSES or key == "back"
        require(actions == ([key, "landed"] if travel else [key]), f"Frame {frame} {key} got {actions}")
        for line in lines:
            require(f" map={Path(level).name} " in line and " collision=1 " in line, line)
        if travel or key in ("fly", "walk"):
            require((" mode=5 " if key == "fly" else " mode=1 ") in lines[-1], lines[-1])
    return result


def check_alley(lamps, pos, place, city, factor, extended):
    # LogLoc gives the capsule center. Selection uses the eye, and slot order can vary.
    eye = (*pos[:2], pos[2] + 64)
    nearest = sorted(ALLEY_LIGHTS, key=lambda p: math.dist(eye, p))
    require(len(lamps) > 8 if extended else len(lamps) == 8, "Unexpected downtown lamp count")
    matched = set()
    for row in lamps.values():
        if row["mesh"] != "SM_3L_Alley_South":
            continue
        point = min(nearest, key=lambda p: math.dist(row["xyz"], p))
        weight = float(row["weight"])
        require(point not in matched and math.dist(row["xyz"], point) < 1
                and math.dist(eye, point) < 3500 and abs(weight-factor) < .001
                and float(row["radius"]) == (850 if extended else 740)
                and abs(float(row["intensity"])-2*weight) < .001,
                f"Incorrect alley wall lamp {row}")
        matched.add(point)
    missing = set(nearest) - matched
    if city and not extended and place == "alley" and missing == {nearest[-1]}:
        # The fourth wall lamp competes with five nearby regional street fixtures.
        require(all(math.dist(eye, row["xyz"]) <= math.dist(eye, nearest[-1]) + 201
                    for row in lamps.values()), "A distant slot displaced the fourth alley lamp")
    else:
        require(not missing, f"Missing alley wall lamps {missing}")


def lighting(text, pos, place, light, city, *, prior_pool=False):
    lines = re.findall(r"LogFredLighting: (?:Display: )?([^\r\n]+)", text)
    lines = [line for line in lines if not line.startswith("ambient mode=")]
    require(lines and lines[0].startswith("status "), "Missing Fred.Lighting.Status")
    status = dict(pair.split("=") for pair in lines[0].split()[1:])
    # Archived R16 captures predate Reach. New captures must start with the
    # map defaults and should not rely on a command from the test harness.
    current = bool({"reach", "budget", "rangeCM"} & status.keys())
    extended = city and current
    budget, distance = (24, 8500) if extended else (8, 6500)
    if current:
        require((status.get("reach"), status.get("budget"), status.get("rangeCM"))
                == (str(int(city)), str(budget), str(distance)), status)
    if extended:
        require(re.findall(r"LogFredNight: Display: night mode=(\d+) fill=(\d+) intensity=([\d.]+) mips=(\d+)", text)
                == [("1", "0", "0.00000", "0")], "Expected wider pools with sky fill off")
    _, solar, factor = SKY[light]
    require(status["sky"] == status["pools"] == "1" and status["pending"] == "0"
            and abs(float(status["solarZ"]) - solar) < .001
            and abs(float(status["factor"]) - factor) < .001
            and 0 < float(status["hazeDensity"]) <= .01, status)
    fixtures, active = int(status["fixtures"]), int(status["active"])
    require(0 <= active <= budget and active == len(lines)-1, status)
    if light == "noon":
        require(active == fixtures == int(status["levels"]) == 0, status)
    elif place != "sunken":
        count = SQUARE_FIXTURES - (len(ALLEY_LIGHTS) if prior_pool else 0)
        require(active > 0 and (fixtures > count if city else fixtures == count), status)

    lamps = {}
    for line in lines[1:]:
        slot = dict(re.findall(r"(\w+)=(\([^)]+\)|\S+)", line))
        coordinates = re.fullmatch(r"\(" + XYZ + r"\)", slot.pop("cm"))
        require(coordinates, f"Invalid slot location {line}")
        xyz = tuple(map(float, coordinates.groups()))
        i = int(slot["slot"])
        weight = float(slot["weight"])
        require(0 <= i < budget and i not in lamps and slot["shadows"] == "0"
                and 0 <= weight <= factor+.001 and abs(float(slot["target"])-weight) < .001
                and math.dist(pos[:2], xyz[:2]) <= distance+1, line)
        lamps[i] = dict(slot, xyz=xyz)
    if place == "william" and factor:
        # L02_P_001_Arm uses the plaza pole's rotated +Y arm. A pole-origin light fails here.
        require(any(row["mesh"] == "SM_Fred_RoadwayArm"
                    and math.dist(row["xyz"], (-7960.74, 5573.57, 1537.11)) < 1
                    and abs(float(row["weight"])-factor) < .001
                    and int(row["radius"]) == (2050 if extended else 1390)
                    and abs(float(row["intensity"])-factor*(4.25 if extended else 4.75)) < .001
                    for row in lamps.values()), "Missing or misplaced plaza arm")
    if place in ("alley", "alley_walk") and factor and not prior_pool:
        check_alley(lamps, pos, place, city, factor, extended)
    return dict(status, slots=lamps)


def pose(text, place):
    matches = re.findall(r"\?BugLoc=" + XYZ + r"\?BugRot=P=([-.\d]+) Y=([-.\d]+) R=([-.\d]+)", text)
    require(len(matches) == 1, f"{place} missing or duplicate LogLoc")
    pos = tuple(map(float, matches[0]))
    walk = place == "alley_walk"
    x, y, pitch, yaw = POSES["alley" if walk else place]
    if walk:
        dx, dy = pos[0]-x, pos[1]-y
        ux, uy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        require(925 <= dx*ux+dy*uy <= 1175 and abs(dx*uy-dy*ux) < 12, f"Alley walk off course {pos}")
    else:
        require(math.dist(pos[:2], (x, y)) <= .2, f"{place} off target {pos}")
    require(all(abs((a-b+180) % 360-180) < .1 for a, b in zip(pos[3:], (pitch, yaw, 0))),
            f"{place} off target {pos}")
    return pos


def sample(data, tick, place, light, city, *, prior_pool=False):
    first, pos = (pose(data[n], place) for n in (tick-15, tick-1))
    require(math.dist(first[:3], pos[:3]) <= .1, f"Unsettled landing {first} -> {pos}")
    require(" mode=1 collision=1 " in data[tick-3] and
            f" day={SKY[light][0]}.00 playing=0 weather=10.00 playing=0 " in data[tick-3],
            "Expected walking and held time/weather")
    require(".CharMoveComp.MovementMode = MOVE_Walking" in data[tick-6] and
            ".bActorEnableCollision = True" in data[tick-4], "Unsupported movement mode")
    hits = re.findall(r"\.BP_MarketWalker_C_\d+\.CharMoveComp.CurrentFloor = ([^\r\n]+)", data[tick-5])
    require(len(hits) == 1 and "bBlockingHit=True,bWalkableFloor=True" in hits[0]
            and "bStartPenetrating=False" in hits[0], "No walkable support")
    component = re.search(r",Component=\"[^']+'([^']+)'", hits[0])
    surface = re.search(r"ImpactPoint=\(X=[^,]+,Y=[^,]+,Z=([-.\d]+)\)", hits[0])
    require(component and surface and abs(pos[2]-float(surface[1])-90.15) < 6, "Floor height mismatch")
    result = dict(frame=tick, pose=pos, floor=component[1], impact_z_cm=float(surface[1]),
                  lighting=lighting(data[tick-2], pos, place, light, city, prior_pool=prior_pool))
    if place == "william":
        # 22 cm mast cylinder and the verified 34 cm player capsule.
        result["mast_gap_cm"] = round(math.dist(MAST, pos[:2])-56, 3)
        require(result["mast_gap_cm"] > 0, "Signal mast overlap")
    return result


def check(out, *, prior_pool=False):
    receipt = json.loads((out / "game.json").read_bytes())
    print("Package", receipt["package"])
    problems = {}
    for key, level in MAPS.items():
        folder = out / key
        commands, samples = schedule(folder, key == "city", prior_pool=prior_pool)
        rows = {}
        try:
            log = (folder / "travel.log").read_text(encoding="utf-8-sig", errors="replace")
            data = blocks(log, level, commands)
            images = set()
            for tick, (name, place, light) in samples.items():
                row = sample(data, tick, place, light, key == "city", prior_pool=prior_pool)
                rows[name] = row
                print(key, name, row["pose"], row["lighting"]["active"], "lights",
                      f'mast gap {row["mast_gap_cm"]} cm' if place == "william" else "")
                if name in SHOTS:
                    png = (folder / f"{name}.png").read_bytes()
                    require(png.startswith(b"\x89PNG\r\n\x1a\n") and png[16:24] == bytes.fromhex("00000500000002d0")
                            and png[-8:-4] == b"IEND" and png not in images, f"Bad or repeated capture {name}")
                    images.add(png)
            before, back = rows["BeforeAway"], rows["Back"]
            require(math.dist(before["pose"][:3], back["pose"][:3]) < .2 and before["floor"] == back["floor"],
                    "Back missed the original floor or position")
        except (ValueError, OSError, KeyError) as exc:
            problems[key] = f"{len(rows)} samples passed, {exc}"
        (folder / "report.json").write_text(json.dumps(dict(game=receipt, level=level, hz=30, stops=rows,
                                                           failure=problems.get(key)), indent=2))
    if problems:
        raise SystemExit(problems)
    print("Log checks passed. Inspect the street views under", out)


def arguments(exe, folder, key):
    commands, _ = schedule(folder, key == "city")
    launch = [*playtest.CITY_COMMANDS, "t.IdleWhenNotForeground 0", "r.MotionBlurQuality 0",
              "r.VSync 0", "csvprofile START", f"csvprofile FRAMES={max(commands)+8}"]
    return [
        str(exe), MAPS[key], "-RenderOffscreen", "-windowed", "-ResX=1280", "-ResY=720",
        "-ForceRes", "-NoScreenMessages", "-NoVSync", "-d3d11", *playtest.stage.STANDALONE_FLAGS,
        "-unattended", "-NoSplash", "-NoSound", "-NoWrite", "-NoSaveConfig", "-nop4",
        f"-UserDir={folder}/user", f"-abslog={folder}/travel.log",
        "-UseFixedTimeStep", "-fps=30", "-ExitAfterCsvProfiling", "-ExecCmds=" + ",".join(launch),
        "-csvExecCmds=" + ",".join(f"{t}:{command}" for t, command in commands.items()),
    ]


@playtest.exclusive()
def record(out):
    stage = playtest.stage
    package = playtest.fingerprint()
    receipt = json.loads((stage.LOCAL_PLAYTEST / "city.json").read_bytes())
    require(package == receipt["package"] == stage.current_playtest().read_text().strip(),
            "Installed game does not match the completed city cook")
    exe = stage.LOCAL_PLAYTEST / "Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    require(exe.is_file(), f"Missing native game {exe}")
    out.mkdir(parents=True)
    (out / "game.json").write_text(json.dumps(receipt, indent=2))
    for key in MAPS:
        folder = out / key
        folder.mkdir()
        args = arguments(exe, folder, key)
        require(len(subprocess.list2cmdline(args)) < 16000, "Command line too long")
        print(key, package[:16], max(schedule(folder, key == "city")[0]), "frames", flush=True)
        subprocess.run(args, cwd=exe.parent, check=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=600)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="Directory name under Saved/R16/travel")
    parser.add_argument("--check", action="store_true", help="Recheck existing logs and images without launching")
    parser.add_argument("--prior-pool", action="store_true", help="Recheck a 16-fixture capture from before the alley lights")
    args = parser.parse_args()
    out = OUT / args.tag
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.tag) or out != out.resolve() or re.search(r'[\s,"]', str(out)):
        parser.error("Use a simple tag and a path without spaces or commas")
    if not args.check:
        if args.prior_pool:
            parser.error("--prior-pool applies only to --check")
        record(out)
    check(out, prior_pool=args.prior_pool)
