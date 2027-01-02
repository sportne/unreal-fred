"""Atmosphere views. Original sky presets, fixed Ghost cameras and a 78 degree horizontal FOV."""
from pathlib import Path
import runpy
import re

# Keep the existing square and downtown poses. The deck uses Fred.Dev bridge.
# The upper islands follow R18. The return view looks across the bridge from the river.
_previous = {v[0]: v for v in runpy.run_path(str(Path(__file__).with_name("shadow_views.py")))["VIEWS"]}
_DECK = "38800 -18500 280 0 155 0"
_CROSSING = "32700 3800 2550 -10.5 -99 0"
_ROOFS = "48800 -22600 4400 -8 156 0"
_UPPER = "-34500 -131000 8300 -15 -123 0"
VIEWS = [
    ("Bridge", "Chatham Bridge toward town", _DECK, "noon", "clouds"),
    ("Crossing", "Upstream toward Chatham Bridge", _CROSSING, "noon", "clouds"),
    ("Rooftops", "Steeples from the far bank", _ROOFS, "noon", "clouds"),
    ("City", "Market Square and downtown", _previous["City"][2], "noon", "clouds"),
    ("Upper", "Rappahannock islands", _UPPER, "noon", "clouds"),
    ("William", "William Street toward the river", _previous["William"][2], "noon", "clouds"),
    *((key, title, pose, "noon", "clouds") for key, title, pose, _, _ in _previous.values()
      if key.startswith("MS")),
    ("Clear", "Far bank in clear daylight", _ROOFS, "noon", "clear"),
    ("Overcast", "Bridge under overcast skies", _CROSSING, "noon", "overcast"),
    ("Dusk", "Dusk across the river", _ROOFS, "dusk", "clouds"),
    _previous["CarolineNight"],
]

SITES = ("Bridge", "Crossing", "City", "Upper", "William", "MS04")
# Each mode takes each ordinal position once. All 30 ordered transitions are represented.
ORDERS = [tuple((k+i) % 6 for k in (0, 1, 5, 2, 4, 3)) for i in range(6)]


def verify(log, expected):
    samples = []
    for line, (mode, clock, weather) in zip(re.findall(r"LogFredAir: Display: air ([^\r\n]+)", log),
                                            expected, strict=True):
        data = dict(field.split("=", 1) for field in line.split())
        tune = mode in (1, 5)
        cloud = mode in (2, 5) and weather == "clouds" and clock != "night"
        settings = dict(mode=mode, haze=tune, clouds=cloud, volume=mode == 3, fade=mode == 4,
                        fog=1, sun=1, function=1, volumeEnabled=1, shadows=1,
                        gridPixel=8, gridZ=128, cap=.34 if tune else .20,
                        range=17000, fraction=.45 if mode == 4 else .10)
        if not tune or clock == "night":
            settings["density"] = .0022
        elif clock == "noon":
            settings["density"] = .0022 * (2.65 if weather in ("overcast", "storm") else 1.80)
        if weather == "storm":
            settings["cap"] = .67
            if "density" in settings:
                settings["density"] *= 3.4
        if any(not abs(float(data[k])-v) <= .00001 for k, v in settings.items()):
            raise ValueError((mode, clock, weather, data))
        samples.append(data)
    return samples
