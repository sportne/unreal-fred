"""PIE acceptance walk for Market Square 3G, both ways without jumps.

Open L_MarketSquare_3F with Play stopped and run this script. Use the normal
possessed walker. Confirm a trunk, the middle tier and a barrier each block
the player. Climb both offset stairs and the central upper steps, approach
both end doors and visit the north pad via the curb and lower path. Walk
the church stair to the street and back. Follow William and reverse the
loop to repeat the climbs. Check both ramps and the seating corner once
on the outbound lap.
"""
import importlib.util
import json
import math
import time
from pathlib import Path

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
OUT = ROOT / "Saved/phase3g/ue"
MAP = "/Game/MarketSquare/Square/L_MarketSquare_3F"
BLOCK = "Central_tier_contact"
TREE = "Tree_contact"
GATE = "Church_barrier_contact"


def tour(north, south, end_n, end_s, cross):
    # Foot and landing checkpoints sit beyond the tips of the rails.
    return [
        # Cross between paving rows 3 and 4. Pass ~90 cm to the inside of
        # the lamp at B4 before turning into the center of the stair lane.
        ("Court", cross, 41),
        ("South_cross", cross, south - .65),
        ("South_foot", 69.3, south - .65), ("South_entry", 69.3, south),
        ("South_top", 74.5, south),
        ("George_lower", 74.5, end_s), ("George_upper", 78.5, end_s),
        ("Church_turn", 80, 58.15), ("Church_door", 81.6, 56.99),
        ("Gate_start", 82, 57.05), (GATE, 84.2, 57.05), ("Gate_return", 82, 57.05),
        ("Church_foot", 82.8, 58.15), ("Church_stair", 89.7, 58.15),
        ("Church_street", 91.5, 58.15), ("Church_down", 82.8, 58.15),
        ("Church_walk", 80, 58.15), ("George_return", 78.5, end_s),
        ("Upper_landing", 78.5, 41.75), ("Second_landing", 74.5, 41.75),
        ("North_top", 74.5, north), ("North_foot", 68.5, north),
        ("North_return", 74.5, north),
        ("William_lower", 74.5, end_n), ("William_upper", 78.9, end_n),
        ("William_return", 74.5, end_n),
        # The angled rear building wall reaches u=75.05. Stay well beyond it.
        ("Lower_path", 76.5, 25.1), ("Bypass", 76.8, 22.5),
        ("Through_path", 81.4, 22.5), ("Canopy_pad", 81.4, 25.4),
        ("William_door", 81.6, 26.48), ("Pad_return", 81.4, 25.4),
        ("Canopy_foot", 78.7, 25.4), ("Lower_return", 76.5, 25.1),
    ]


def validate(report):
    for direction in ("forward", "reverse"):
        heights = {s["target"]: s["capsule_base_navd88_m"] for s in report["checkpoints"]
                   if s["direction"] == direction}
        for top, bottom, expected in [
            # Checkpoints span both sloping aprons beyond the 2.72 m flight.
            ("Church_stair", "Church_foot", 2.84), ("Church_stair", "Church_down", 2.84),
            ("North_top", "North_foot", 1.44), ("North_return", "North_foot", 1.44),
            ("South_top", "South_foot", 1.44), ("George_upper", "George_lower", .78),
            ("Canopy_pad", "Canopy_foot", .32), ("Canopy_pad", "Through_path", .25),
            ("William_upper", "William_lower", .78), ("Upper_landing", "Second_landing", .78)
        ]:
            if abs(heights[top] - heights[bottom] - expected) > .13:
                raise RuntimeError(f"Unexpected rise on {direction} {top} / {bottom}")
        if heights["Canopy_pad"] - heights["Bypass"] < .30:
            raise RuntimeError(f"Missing lower bypass on {direction} lap")
    if set(report["contacts"]) != {TREE, BLOCK, GATE}:
        raise RuntimeError("Incomplete collision checks")
    if not report.get("blocked"):
        raise RuntimeError("Tier collision check missing")
    for name, base in (("Church", 14.738), ("William", 14.618)):
        h = {s["target"]: s["capsule_base_navd88_m"] for s in report["checkpoints"]
             if s["direction"] == "forward"}
        if (abs(h[name+"_ramp_top"] - 16.18) > .06 or
                any(abs(h[name+"_ramp_"+k] - base) > .07 for k in ("foot", "return"))):
            raise RuntimeError(f"Unexpected {name} ramp grade")


def run():
    study = json.loads((ROOT / "Saved/phase3f/site/square.json").read_bytes())["study"]
    spec = importlib.util.spec_from_file_location("square_walk", ROOT / "tools/unreal/walk_2b.py")
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    driver.MAP, driver.REPORT = MAP, OUT / "walk.json"
    cross = study["jog_u"]
    route = list(driver.ROUTE[:3]) + tour(*study["stair_paths"], *study["end_paths"], cross)
    square_end = route[-1][0]
    route.extend(driver.ROUTE[5:])
    route.insert(4, (BLOCK, 74.5, 41))
    route.insert(5, ("Court_return", cross, 41))
    # Walk up and down both ramps. Approach G3 between rows 2 and 3,
    # then follow the inside of the tree row past G4.
    side_trip = [
        ("Alley_turn", 53.6, 41),
        ("Church_ramp_foot", 53.6, 58.1), ("Church_ramp_top", 74.5, 58.1),
        ("Church_ramp_return", 53.6, 58.1),
        ("William_ramp_foot", 53.6, 28.5), ("William_ramp_top", 74.5, 28.5),
        ("William_ramp_return", 53.6, 28.5), ("Alley_return", 53.6, 41),
        ("Grid", 62.98, 41), ("Tree_aisle", 62.98, 34.4), ("G3", 64.75, 34.4),
        (TREE, 64.75, 33.08), ("G3_return", 64.75, 34.4), ("G4_turn", cross, 34.85),
        ("G4_side", 69.25, 34.85), ("G4_return", cross, 34.85)
    ]
    route[3:3] = side_trip
    driver.ROUTE = route
    out = list(range(len(route))) + [0]
    back = [i for i in out[::-1] if not 3 <= i < 3 + len(side_trip)
            and route[i][0] not in (BLOCK, "Court_return", GATE, "Gate_return")]
    last_square = next(i for i, p in enumerate(route) if p[0] == square_end)
    driver.LEGS = [(label, i, j) for label, seq in (("forward", out), ("reverse", back))
                   for i, j in zip(seq, seq[1:])]

    class SquareWalk(driver.Loop):
        def __init__(self):
            super().__init__()
            self.contact_start = None
            self.trail = []
            self.report.update(route=route, stop_radius_cm="8 within the square, 25 elsewhere",
                               contacts={}, trial="three intentionally blocked approaches and two laps",
                               trail_fields=["time_s", "target", "u", "v", "base_navd88", "speed_cm_s", "mode"])
            # The three blocked approaches do not reach their targets.
            self.report.pop("route_m")

        def walk(self, now):
            _, _, target = driver.LEGS[self.leg]
            driver.STOP_RADIUS = 8 if 3 <= target <= last_square else 25
            super().walk(now)
            if self.last is None:
                return
            s = self.report["last_observation"]
            x, y, _ = s["xyz_cm"]
            a = (-2*x+y)/math.sqrt(5)/100
            b = (x+2*y)/math.sqrt(5)/100
            self.trail.append([s["elapsed_s"], s["target"], round(a,3), round(b,3),
                               s["capsule_base_navd88_m"], s["xy_speed_cm_s"], s["mode"]])
            name = s["target"]
            if name not in (BLOCK, TREE, GATE):
                return
            if name == TREE:
                gap = math.hypot(a - 64.75, b - 33.08) - .10
            else:
                gap = (study["tier_u"][0] if name == BLOCK else 83.08) - a
            if gap < .24 or (name == BLOCK and s["capsule_base_navd88_m"] > study["floor"] + .1):
                raise RuntimeError("Player penetrated " + name)
            if abs(gap-.34) > .09 or s["xy_speed_cm_s"] > 4:
                self.contact_start = None
                return
            if self.contact_start is None:
                self.contact_start = now
            # Keep movement input directed into the obstruction.
            if now-self.contact_start >= 1.25:
                contact = dict(sample=s, u=round(a,3), v=round(b,3),
                               pushed_s=round(now-self.contact_start,2))
                self.report["contacts"][name] = contact
                if name == BLOCK:
                    self.report["blocked"] = dict(contact, tier_u=study["tier_u"][0])
                self.contact_start = None
                self.leg += 1
                self.best = math.inf
                self.write()

        def write(self):
            if self.report["status"] == "passed":
                validate(self.report)
            # Windows can briefly lock the destination during progress reads.
            for attempt in range(30):
                try:
                    super().write()
                    break
                except PermissionError:
                    if attempt == 29:
                        raise
                    time.sleep(.02)
            if self.report["status"] != "running":
                (OUT / "trail.json").write_text(json.dumps(self.trail))

    SquareWalk().start()


if __name__ == "__main__":
    run()
