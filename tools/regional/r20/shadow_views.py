"""R20C stills in L_RegionalStream. Ghost, horizontal FOV 78 at 16:9.

Rows give ID, title, BugItGo arguments, clock and weather. Keep MS01–06
and the night control matched to R20A/B. Step views come from r19/views.py.
"""

from pathlib import Path
import runpy

_prior = runpy.run_path(str(Path(__file__).with_name("views.py")))["VIEWS"]
_matched = {row[0]: row for row in _prior}

VIEWS = [
    *(_matched[f"MS{i:02}"] for i in range(1, 7)),
    ("Step719", "719 Lee step edges", "-43703 59149 603 -39 -10 0", "noon", "clear"),
    ("Step713", "713 Lee stair and path", "-42343 61788 735 -39 -10 0", "noon", "clear"),
    # Tilt the R20A Lee711 and Lee703 views down to include the porch bases.
    ("LeeBase", "Lee porch foundations", "-42507 63512 743 -13 -35.68 0", "noon", "clear"),
    ("LeeEntry", "703 Lee doorway and footing", "-39819 65901 752 -19 17.9 0", "noon", "clear"),
    # R16 lee_check.py east timber pole at station 123.028, offset 5.327 m.
    # Look from station 120 on the walk toward the base at (-43073, 61093).
    ("LeeLamp", "Timber lamp at the curb", "-42837 61311 655 -25 -137.27 0", "noon", "clear"),
    # Sight along the r15 William traverse. City is frame zero of shadow_walk.
    ("William", "Down William toward Caroline", "-8095 4383 809 -5 -26.565 0", "noon", "clear"),
    ("City", "North across downtown roofs", "0 12600 3600 -19 -90 0", "noon", "clear"),
    ("Skyline", "Market Square from above", "6842.37 7423.75 10181.77 -32 -127.747 0", "noon", "clear"),
    _matched["CarolineNight"],
]

SITES = ("MS02", "MS04", "MS05", "Step719", "LeeBase", "LeeLamp", "William", "City")
