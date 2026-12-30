"""Photograph the two Hanover blocks in the unchanged working project.

python -B tools/regional/blocks/hanover/pair.py trial
Pass --only followed by view keys for a shorter look or --check to assemble only.
"""

import argparse
import sys
from math import atan2, degrees
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import compare
from compare import preview
from viewpoints import en

ROOT = preview.ROLL / "Blocks02"
GROUPS = ("buildings", "public", "plants")

# Key, caption, across and along from William/Caroline (m), target, pitch, eye.
SHOTS = [
    ("Both", "From George to Hanover", 27, -103, -3, -193, -47, 110),
    ("South", "South along Caroline", -2, -117, 1, -169, 6, 1.7),
    ("Corner", "George at Caroline", -5, -117, 14, -132, 9, 1.7),
    ("Red", "The George Street corner", -4, -149, 13, -137, 8, 1.7),
    ("Shops", "East storefronts", -4, -162, 12, -184, 7, 1.7),
    ("Teal", "A taller shop", -5, -190, 12, -194, 13, 1.7),
    ("Dormers", "Three pairs of dormers", -4.5, -211, 12, -224, 11, 1.7),
    ("Roof", "East roofline", -14, -229, 22, -201, -15, 20),
    ("Hanover", "Caroline at Hanover", 4, -246, -12, -230, 10, 1.7),
    ("Crown", "Stepped parapet", 5, -217, -12, -204, 12, 1.7),
    ("West", "West storefronts", 5, -193, -12, -165, 8, 1.7),
    ("North", "Back toward Market Square", 3, -160, -9, -134, 9, 1.7),
    ("Walk", "Caroline sidewalk", -7, -184, -7, -218, 2, 1.7),
    ("Church", "Princess Anne tower", -104, -160, -87, -176, 22, 1.7),
    ("Anne", "Along Princess Anne", -105, -214, -85, -177, 14, 1.7),
    ("Garden", "Church garden", -79.4, -127, -79, -156, 6, 1.7),
    ("Steps", "The church approach", -96, -177, -88, -175, 7, 1.7),
    ("George", "George Street downhill", -81, -119, -34, -133, 5, 1.7),
    ("Lane", "West service lane", -52.7, -129, -52.6, -161, 3, 1.7),
    ("WestHigh", "Behind Princess Anne", -80, -230, -49, -170, -36, 54),
    ("HanoverWest", "Hanover toward the river", -87, -242, -37, -231, 5, 1.7),
    ("Sophia", "George at Sophia", 101, -117, 80, -141, 5, 1.7),
    ("Lot", "Behind the east shops", 85, -163, 57, -151, 3, 1.7),
    ("River", "Sophia sidewalk", 102, -191, 85, -154, 2, 1.7),
    ("Gravel", "South yard", 82, -201, 52, -196, 3, 1.7),
    ("EastHigh", "Two yards on Sophia", 112, -203, 45, -182, -34, 53),
    ("Cottage", "Sophia toward Hanover", 103, -213, 86, -230, 6, 1.7),
    ("HanoverEast", "Hanover toward Caroline", 67, -245, 32, -232, 5, 1.7),
    ("Crossing", "Hanover crossing", 16, -248, -10, -231, 4, 1.7),
    ("Baptist", "Amelia tower", -109, 101, -86, 101, 16, 1.7),
    ("Exchange", "William corner", -6, 5, 15, -19, 6, 1.7),
]


def poses(shots, ground, only):
    result = {}
    for key, _, u, v, a, b, pitch, eye in shots:
        if only and key not in only:
            continue
        x, y = en(u, v)
        tx, ty = en(a, b)
        grade = ground((x, y), v)
        height = grade[0] - 10 + eye
        yaw = degrees(atan2(y - ty, tx - x))
        result[key] = (
            f"{x * 100:.2f} {-y * 100:.2f} {height * 100 - 64:.2f} {pitch:g} {yaw:.3f} 0"
        )
    result.update({k: v for k, v in preview.VIEWS.items() if k.startswith("MS")})
    return {k: result[k] for k in only} if only else result


def cameras(only=None):
    from hanover.public import central, surface

    return poses(
        SHOTS, lambda xy, v: central.surface(xy) if v > -100 else surface(xy), only
    )


def options(description):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("name")
    ap.add_argument("--only", nargs="+")
    ap.add_argument(
        "--groups", nargs="+", choices=(*GROUPS, "street"), default=list(GROUPS)
    )
    ap.add_argument(
        "--side", nargs="+", choices=["before", "after"], default=["before", "after"]
    )
    ap.add_argument("--check", action="store_true")
    return ap.parse_args()


if __name__ == "__main__":
    args = options(__doc__)
    compare.run_city(ROOT, "hanover", cameras(args.only), args)
