"""Run from Unreal Editor on the generated 2B map, with PIE stopped.

Walk both ways using the possessed ArchVis character. Steering changes yaw and
tapers analog movement input. The saved character settings drive the walk.
Reports use XY path distance and capsule-base elevations, including floor clearance.
"""
import json
import math
from pathlib import Path
import time
import traceback

import unreal as u


MAP = "/Game/MarketSquare/Greybox/L_MarketSquare_2B"
REPORT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "phase2b/walk-report.json"
EXPECTED_SPEED = 450.0
PLAYER_CLASSES = {"ArchVisCharacter", "BP_MarketWalker_C"}
STOP_RADIUS = 30.0
ROUTE = (
    ("MS01_William_Caroline", 6.7, 7),
    ("MS02_Alley", 6.7, 41),
    ("MS03_Square", 51, 41),
    ("Terrace_foot", 68, 41),
    ("Terrace_top", 76.8, 41),
    ("MS04_North_foot", 76.8, 22.5),
    ("North_flight", 84, 22.5),
    ("MS05_Landing", 92, 22.5),
    ("MS06_William", 92, 7),
)


def xy(index):
    _, a, b = ROUTE[index]
    return ((-2*a+b)*100/math.sqrt(5), (a+2*b)*100/math.sqrt(5))


# Each tuple is (direction, start index, destination index).
LEGS = [(label, index, (index+step) % len(ROUTE))
        for label, step in (("forward", 1), ("reverse", -1))
        for index in ((i*step) % len(ROUTE) for i in range(len(ROUTE)))]


class Loop:
    def __init__(self):
        self.level = u.get_editor_subsystem(u.LevelEditorSubsystem)
        self.editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
        self.started = time.monotonic()
        self.leg = 0
        self.last = None
        self.travel = self.lap_start_cm = 0.0
        self.stopping = None
        self.best = math.inf
        self.next_write = self.started
        self.report = dict(status="running", map=MAP, checkpoints=[], laps=[],
                           movement_ticks={}, expected_speed_cm_s=EXPECTED_SPEED,
                           peak_xy_speed_cm_s=0.0, stop_radius_cm=STOP_RADIUS,
                           route_m=round(sum(math.dist(xy(a), xy(b)) for _, a, b in LEGS)/100, 2))

    def write(self):
        now = time.monotonic()
        self.report.update(elapsed_s=round(now-self.started, 2), distance_m=round(self.travel/100, 2),
                           legs_complete=self.leg, legs_total=len(LEGS))
        temp = REPORT.with_suffix(".tmp")
        temp.write_text(json.dumps(self.report, indent=2), encoding="utf-8")
        temp.replace(REPORT)
        self.next_write = now + 1

    def start(self):
        if self.level.is_in_play_in_editor() or self.editor.get_game_world():
            raise RuntimeError("Stop the existing play session before testing.")
        if self.editor.get_editor_world().get_path_name().split(".")[0] != MAP:
            raise RuntimeError("Open " + MAP + " before testing.")
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        self.write()
        try:
            self.handle = u.register_ticker_callback(self.tick)
            self.level.editor_request_begin_play()
        except Exception:
            if hasattr(self, "handle"):
                u.unregister_ticker_callback(self.handle)
            self.report.update(status="failed", error=traceback.format_exc())
            self.write()
            raise

    def tick(self, dt):
        now = time.monotonic()
        try:
            if self.stopping is None:
                self.walk(now)
                if self.leg < len(LEGS):
                    return True
                self.stopping = now
                self.level.editor_request_end_play()
            if self.level.is_in_play_in_editor() or self.editor.get_game_world():
                if now - self.stopping > 15:
                    raise TimeoutError("PIE did not stop")
                return True
            self.report.update(pie_stopped=True)
            if self.report["peak_xy_speed_cm_s"] < 0.95 * EXPECTED_SPEED:
                raise RuntimeError("Horizontal velocity never reached 95% of the intended walking speed")
            self.report.update(status="passed")
            self.write()
            u.log("MS_2B_WALK_OK")
        except Exception:
            self.report.update(status="failed", error=traceback.format_exc())
            u.log_error(self.report["error"])
            try:
                self.level.editor_request_end_play()
            finally:
                self.write()
        return False

    def walk(self, now):
        world = self.editor.get_game_world()
        pawn = u.GameplayStatics.get_player_character(world, 0) if world else None
        if self.last is None and now-self.started < 25 and (
                not pawn or not pawn.character_movement.is_walking()):
            return  # Allow the initial drop from spawn before beginning measurements.
        if (not pawn or pawn.get_class().get_name() not in PLAYER_CLASSES or
                pawn.get_controller() != u.GameplayStatics.get_player_controller(world, 0)):
            raise RuntimeError("Missing player 0 or lost possession of the Market Square walker")
        motion = pawn.character_movement
        pos = pawn.get_actor_location()
        here = (pos.x, pos.y)
        direction, origin, index = LEGS[self.leg]
        target = xy(index)
        distance = math.dist(here, target)
        if self.last is None:
            if math.dist(here, xy(0)) > STOP_RADIUS:
                raise RuntimeError("Unexpected player start")
            self.pawn = pawn
            self.half_height = pawn.capsule_component.get_scaled_capsule_half_height()
            self.last, self.lap_start_s = here, now
            self.report.update(player=pawn.get_path_name(), player_class=pawn.get_class().get_name(),
                               capsule_half_height_cm=self.half_height,
                               original_speed_cm_s=motion.get_editor_property("max_walk_speed"),
                               acceleration_cm_s2=motion.get_editor_property("max_acceleration"),
                               ground_friction=motion.get_editor_property("ground_friction"))
            if not math.isclose(self.report["original_speed_cm_s"], EXPECTED_SPEED, abs_tol=0.1):
                raise RuntimeError("Loaded walker speed differs from the intended 450 cm/s")
        if pawn != self.pawn:
            raise RuntimeError("Player character changed during test")
        self.travel += math.dist(here, self.last)
        self.last = here
        velocity = pawn.get_velocity()
        speed = round(math.hypot(velocity.x, velocity.y), 1)
        self.report["peak_xy_speed_cm_s"] = max(self.report["peak_xy_speed_cm_s"], speed)
        mode = "walking" if motion.is_walking() else str(motion.get_editor_property("movement_mode"))
        ticks = self.report["movement_ticks"]
        ticks[mode] = ticks.get(mode, 0) + 1
        sample = dict(direction=direction, target=ROUTE[index][0], mode=mode, xy_speed_cm_s=speed,
                      xyz_cm=[round(n, 1) for n in (pos.x, pos.y, pos.z)],
                      capsule_base_navd88_m=round(10+(pos.z-self.half_height)/100, 3),
                      target_error_cm=round(distance, 1), elapsed_s=round(now-self.started, 2),
                      distance_m=round(self.travel/100, 2))
        self.report["last_observation"] = sample
        if mode != "walking":
            raise RuntimeError(f"Lost walking contact on {direction} approach to {sample['target']}: {mode}")
        if "start" not in self.report:
            self.report["start"] = dict(sample, target=ROUTE[0][0], target_error_cm=round(math.dist(here, xy(0)), 1))
        if distance < self.best - 4:
            self.best, self.progress = distance, now
        if now-self.progress > 15 or now-self.started > 540:
            raise TimeoutError(f"No progress or timeout approaching {sample['target']} on {direction} loop")
        if distance <= STOP_RADIUS:
            # Let normal braking stop the character, then turn in place.
            if velocity.length() < 4:
                self.report["checkpoints"].append(sample)
                if index == 0:
                    self.report["laps"].append(dict(direction=direction,
                        distance_m=round((self.travel-self.lap_start_cm)/100, 2),
                        duration_s=round(now-self.lap_start_s, 2)))
                    self.lap_start_cm, self.lap_start_s = self.travel, now
                self.leg += 1
                self.best = math.inf
                self.write()
                return
        else:
            # Begin braking 2.5 m out. At 4 Hz the requested stride is at most
            # 45% of the remaining approach, keeping even tight reversals controllable.
            input_limit = 0.53 if min(origin, index) in (3, 5, 6) else 1.0
            scale = min(input_limit, distance/250.0)
            yaw = math.degrees(math.atan2(target[1]-pos.y, target[0]-pos.x))
            pawn.set_actor_rotation(u.Rotator(yaw=yaw), False)
            pawn.add_movement_input(pawn.get_actor_forward_vector(), scale)
        if now >= self.next_write:
            self.write()


if __name__ == "__main__":
    Loop().start()
