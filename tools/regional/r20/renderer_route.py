"""R20G BugItGo poses in L_RegionalStream. Use Ghost and FOV 78 at 16:9.

Settle at index zero, then advance one pose per real-time 60 Hz tick.
Each route has 150 moving intervals, with no warmup or cuts inside them.
"""
import math

import night_views
import shadow_views

FPS = 60
_TICKS = range(151)


def _william(i):
    # Center 3.75 m of travel on the R20B stair apron shadow edge (walk.py).
    # Follow its grade at 1.5 m/s horizontally. Hold the MS04 heading.
    s = .5 + (i - 75) * (150 / FPS) / math.hypot(572.44, 339.88)
    x = -5867.44 - 572.44 * s
    y = 5617 - 339.88 * s
    z = 754.81 + 9.20 * s
    return f"{x:.3f} {y:.3f} {z:.3f} -5 157.703 0"


def _lafayette(i):
    # blocks/hanover/gtx/routes.py approach(), half the step at twice
    # the frequency. Fly northwest through R18.5 Lafayette-300 at 90 m/s.
    return f"{-7860 - 90*(i-75)} {143520 - 120*(i-75)} 9336 -19.38 -126.79 0"


ROUTES = {
    "Caroline": [night_views.caroline(30.45 + i * 4.5 / FPS) for i in _TICKS],
    "William": [_william(i) for i in _TICKS],
    "Lafayette": [_lafayette(i) for i in _TICKS],
}

PHOTO = {name: pose for name, _, pose, *_ in night_views.VIEWS
         if name.startswith("MS") or name in ("Lamp", "Lee703")}
PHOTO.update(
    Shop="1404 4732 352 -16 -26.565 0",  # R20F weather.py
    Skyline=next(row[2] for row in shadow_views.VIEWS if row[0] == "Skyline"),
    Lafayette=ROUTES["Lafayette"][75],
)
