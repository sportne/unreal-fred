"""Run in the UE editor with L_MarketSquare open and PIE stopped.

Exercises the possessed character and collision, without sending keyboard or mouse
events. The report is final once its status changes from running to passed/failed.
"""
import json
import math
from pathlib import Path
import time
import traceback

import unreal as u


MAP = "/Game/MarketSquare/Foundation/L_MarketSquare"
REPORT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "walk-report.json"
SPAWN = (-268, 806)
LEGS = (("Caroline", (1340, 4020), 63.45), ("Alley", (-3770, 6570), 153.45))


class WalkTest:
    def __init__(self):
        self.level = u.get_editor_subsystem(u.LevelEditorSubsystem)
        self.editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
        self.started = time.monotonic()
        self.leg = 0
        self.last = None
        self.travel = 0.0
        self.stopping = False
        self.report = dict(status="running", map=MAP, samples=[], checkpoints=[], walking_ticks=0)

    def write(self):
        self.report.update(elapsed_s=round(time.monotonic() - self.started, 2),
                           distance_cm=round(self.travel, 1))
        temp = REPORT.with_suffix(".tmp")
        temp.write_text(json.dumps(self.report, indent=2), encoding="utf-8")
        temp.replace(REPORT)

    def start(self):
        if self.level.is_in_play_in_editor() or self.editor.get_game_world():
            raise RuntimeError("Stop the existing play session before running the walk test.")
        if self.editor.get_editor_world().get_path_name().split(".")[0] != MAP:
            raise RuntimeError("Open " + MAP + " before running the walk test.")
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
            if not self.stopping:
                self.walk(now)
                if self.leg < len(LEGS):
                    return True
                self.stopping = now
                self.level.editor_request_end_play()
            if self.level.is_in_play_in_editor() or self.editor.get_game_world():
                if now - self.stopping > 10:
                    raise TimeoutError("PIE did not stop after end-play request")
                return True
            self.report.update(status="passed", pie_stopped=True)
            self.write()
            u.log("MS_WALK_OK")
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
        if not pawn or not pawn.character_movement.is_walking():
            if not self.last and now - self.started < 20:
                return  # Wait for PIE, possession and the initial drop onto the ground.
            raise RuntimeError("Player 0 lost its character or is not walking on the ground")
        if (pawn.get_class().get_name() != "ArchVisCharacter" or
                pawn.get_controller() != u.GameplayStatics.get_player_controller(world, 0)):
            raise RuntimeError("Player 0 must possess the ArchVisCharacter")

        name, target, yaw = LEGS[self.leg]
        pos = pawn.get_actor_location()
        xy = (pos.x, pos.y)
        heading = pawn.get_actor_rotation().yaw
        distance = math.dist(xy, target)
        sample = dict(leg=name, xyz_cm=[round(v, 1) for v in (pos.x, pos.y, pos.z)],
                      yaw_deg=round(heading, 2), target_error_cm=round(distance, 1))
        self.report["last_observation"] = sample
        if self.last is None:
            if math.dist(xy, SPAWN) > 30 or abs(pos.z - 93) > 10:
                raise RuntimeError("Unexpected player start")
            self.report.update(player=pawn.get_path_name(), start=sample)
            self.last = xy
            self.best, self.progress = distance, now
            self.next_sample = 0
        if abs((heading - yaw + 180) % 360 - 180) > 1:
            raise RuntimeError("Unexpected heading on " + name)
        self.travel += math.dist(xy, self.last)
        self.last = xy
        self.report["walking_ticks"] += 1
        if self.travel >= self.next_sample:
            self.report["samples"].append(sample)
            self.next_sample = self.travel + 250
            self.write()
        if distance < self.best - 5:
            self.best, self.progress = distance, now
        if now - self.progress > 8 or now - self.started > 180:
            raise TimeoutError("No progress or time budget exceeded on " + name)

        if distance > 40:
            pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0)
        elif pawn.get_velocity().length() < 2:
            self.report["checkpoints"].append(sample)
            self.leg += 1
            if self.leg < len(LEGS):
                # ArchVis reads yaw from the actor. Only change its heading, never its location.
                pawn.set_actor_rotation(u.Rotator(yaw=LEGS[self.leg][2]), False)
                self.best, self.progress = math.inf, now


if __name__ == "__main__":
    WalkTest().start()
