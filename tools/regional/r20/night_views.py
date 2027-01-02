"""R20E fixed cameras and lamp checks in L_RegionalStream, Ghost, FOV 78."""
import math
from pathlib import Path
import re
import runpy


def street(u, v, ground, pitch, yaw):
    # phase4a/character.json uses street metres. Ground is estimated in NAVD 88.
    # Capsule centre 104 cm above pavement, plus the 64 cm camera offset.
    x, y = (v-2*u)*100/math.sqrt(5), (u+2*v)*100/math.sqrt(5)
    return f"{x:.3f} {y:.3f} {(ground-10)*100+104:.3f} {pitch} {yaw} 0"


def caroline(v, pitch=-9):
    # L01_C_001 at (5.92, 34.45), L01_C_002 at (5.89, 61.5).
    # Follow the shop side of the poles, interpolating their pavement heights
    # with ~2 cm of crossfall up to the camera line.
    ground = 12.028 - .139*(v-34.45)/27.05
    return street(7.45, v, ground, pitch, 63.435)


_prior = {v[0]: v for v in runpy.run_path(str(Path(__file__).with_name("views.py")))["VIEWS"]}
_air = {v[0]: v for v in runpy.run_path(str(Path(__file__).with_name("air.py")))["VIEWS"]}
VIEWS = [
    *((key, title, pose, "night", "clear") for key, title, pose, _, _ in _prior.values()
      if key.startswith("MS")),
    # Look uphill at the Jewel Box curb lantern L01_W_002, station 49.95.
    ("William", "William at the Jewel Box lantern", street(44, 7.8, 13.87, -3, 153.435), "night", "clear"),
    ("Lamp", "Caroline lantern beside 922", caroline(30.45, 0), "night", "clear"),
    ("Gap", "Caroline between the alley and antique shops", caroline(48), "night", "clear"),
    ("South", "Caroline toward George", street(7.45, 74, 11.82, -5, 63.435), "night", "clear"),
    ("Lee711", "Lee porch row", _prior["Lee711"][2], "night", "clear"),
    ("Lee703", "703 Lee entry", _prior["Lee703"][2], "night", "clear"),
    _prior["LaneDusk"],
    _prior["Lee703Dusk"],
    _air["Dusk"],  # Match R20D camera, cloud cover and fixed game time.
    ("Lee711Dusk", "Lee porch row at dusk", _prior["Lee711"][2], "dusk", "clear"),
    ("Noon", "William stairs at noon", _prior["MS04"][2], "noon", "clear"),
]
SITES = ("MS01", "MS02", "MS04", "Lamp", "Gap", "Lee711")
FPS = 30


def path():
    # Six seconds at 4.5 m/s. Start 4 m before the 922 lamp, pass the alley
    # and finish 4.2 m before the antique shop lamp. Keep the pavement in view.
    return [caroline(30.45 + i*4.5/FPS) for i in range(6*FPS)]


# Radius in cm and peak intensity, original and proposed.
POOLS = {
    "SM_MSI_FredericksburgLantern": ((780, 2.8), (1000, 2.85)),
    "SM_Fred_CurbLantern": ((780, 2.8), (1150, 3.05)),
    "SM_Fred_RoadwayArm": ((1390, 4.75), (2050, 4.25)),
    "SM_Fred_LaneArm": ((1060, 3.4), (1500, 3.15)),
    "SM_3L_Alley_South": ((740, 2.), (850, 2.)),
}

# Known lens centres in game cm. Crown curb lanterns use the positions above
# plus a 308.65 cm offset. The alley and plaza arm are checked in r16/travel.py.
_FIRST = ("SM_Fred_CurbLantern", (1011.15, 3346.05, 508.83))
_SECOND = ("SM_Fred_CurbLantern", (2223.55, 5764.14, 494.89))
# Opposite the antique shops, from the R20E m1 capture at frame 91.
_OPPOSITE = ("SM_Fred_CurbLantern", (3499., 5618.34, 469.17))
ANCHORS = {
    "MS02": [("SM_3L_Alley_South", (474.75, 4706.09, 560.30))],
    "MS06": [("SM_Fred_RoadwayArm", (-7960.74, 5573.57, 1537.11))],
    "William": [("SM_Fred_CurbLantern", (-4185.02, 2799.11, 729.53))],
    "Lamp": [_FIRST],
    "Gap": [_FIRST, _SECOND],
    "South": [_SECOND],
}


def selection(site, sample):
    """Check registered positions, ignoring the order of reusable light slots."""
    lamps = []
    for slot in sample["slots"].values():
        point = re.fullmatch(r"\(X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)\)", slot["cm"])
        if not point:
            raise ValueError(slot)
        lamps.append((slot["mesh"], tuple(map(float, point.groups())), float(slot["weight"])))
    if len(set(cm for _, cm, _ in lamps)) != len(lamps):
        raise ValueError("Two slots at one lamp")
    for fixture, position in ANCHORS.get(site, ()):
        if not any(name == fixture and math.dist(cm, position) < 1 and weight == 1 for name, cm, weight in lamps):
            raise ValueError(f"Missing lamp at {site}: {fixture} {position}")
    return sorted(lamps)


def check_sweep(samples):
    # The plugin fades each slot at 3 units/s before relocating it. A fixture
    # that enters or leaves the set must fade to/from zero at the same rate.
    previous = {}
    peak_step = 0.
    extended = samples[0]["status"].get("reach") == "1"
    for i, (sample, pose) in enumerate(zip(samples, path(), strict=True)):
        if (sample["status"].get("reach") == "1") != extended:
            raise ValueError(f"Changed reach at frame {i}")
        site = {0: "Lamp", 117: "Gap", len(samples)-1: "South"}.get(i)
        current = {(mesh, cm): weight for mesh, cm, weight in selection(site, sample)}
        if i:
            step = max(abs(previous.get(key, 0) - current.get(key, 0))
                       for key in previous.keys() | current.keys())
            peak_step = max(peak_step, step)
            if step > 3/FPS+.001:
                raise ValueError(f"Light moved or jumped at frame {i}")
        if extended:
            # The old eight slots first lit the two approaching lamps at 28.3
            # and 25.7 m. Both should now contribute from frame zero. Allow
            # distance sampling and smoothing to settle inside the 35 m band.
            x, y, z = map(float, pose.split()[:3])
            for mesh, cm in (_SECOND, _OPPOSITE):
                floor = .999 if math.dist((x, y, z+64), cm) <= 3300 else .60
                if not any(name == mesh and math.dist(point, cm) < 1 and weight >= floor
                           for (name, point), weight in current.items()):
                    raise ValueError(f"Late Caroline light at frame {i}: {cm}")
        previous = current
    return peak_step


def verify(log, expected, *, moving=False, reach=None):
    """Verify actual rendered light settings, including per-slot fade weights."""
    blocks = re.split(r"LogFredLighting: Display: status ", log)[1:]
    samples = []
    for block, (mode, clock) in zip(blocks, expected, strict=True):
        status = dict(pair.split("=") for pair in block.splitlines()[0].split())
        # Historical captures have none of these fields and always used eight slots.
        extended = status.get("reach") == "1"
        budget = 24 if extended else 8
        if reach is not None and status.get("reach") != str(reach):
            raise ValueError(status)
        keys = ("reach", "budget", "rangeCM")
        if any(k in status for k in keys):
            settings = ("1", "24", "8500") if extended else ("0", "8", "6500")
            if tuple(status.get(k) for k in keys) != settings:
                raise ValueError(status)
        factor = {"night": 1., "dusk": .6037, "noon": 0.}[clock]
        intensity = {"night": .045, "dusk": .10, "noon": 0.}[clock] if mode == 2 else 0.
        (report,) = re.findall(r"LogFredNight: Display: night ([^\r\n]+)", block)
        fill = dict(pair.split("=") for pair in report.split())
        if (int(fill["mode"]) != mode or int(fill["fill"]) != bool(intensity)
                or int(fill["mips"]) != (5 if intensity else 0)
                or not abs(float(fill["intensity"])-intensity) < .0001):
            raise ValueError((mode, clock, fill))
        slots = {}
        for line in re.findall(r"LogFredLighting: Display: slot=([^\r\n]+)", block):
            key, fields = line.split(" ", 1)
            slot = dict(re.findall(r"(\w+)=(\([^)]+\)|\S+)", fields))
            radius, peak = POOLS[slot["mesh"]][bool(mode)]
            weight = float(slot["weight"])
            if (not 0 <= int(key) < budget or key in slots or slot["shadows"] != "0"
                    or not 0 <= weight <= factor+.001 or int(slot["radius"]) != radius
                    or not abs(float(slot["intensity"])-weight*peak) < .001
                    or (not moving and not abs(float(slot["target"])-weight) <= .001)):
                raise ValueError((mode, clock, line))
            slots[key] = slot
        active = sum(float(s["intensity"]) > 0 for s in slots.values())
        if (status["sky"] != "1" or status["pools"] != "1" or float(status["gain"]) != 1
                or not abs(float(status["factor"])-factor) < .001
                or (not moving and status["pending"] != "0")
                or active != int(status["active"]) or (not factor and slots)
                or (clock == "night" and not active)):
            raise ValueError((mode, clock, status))
        samples.append(dict(status=status, slots=slots, fill=fill))
    return samples
