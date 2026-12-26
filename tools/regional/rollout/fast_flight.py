"""Generate the two-lap Fast flight for a UE 5.9 Windows Development package."""

import argparse
import json
from pathlib import Path


PREFIX = (
    "12:r.ScreenPercentage,14:r.ShadowQuality,17:t.MaxFPS,19:r.VSync,"
    "21:r.AntiAliasingMethod,28:FOV 78,33:Ghost,"
)
HZ = 30
STEP_CM = 300
HALF_LENGTH_CM = 120_000
STEPS = 2 * HALF_LENGTH_CM // STEP_CM


def fast_flight(prefix=PREFIX):
    """Use the R7 lead-in, holds and four-tick turns. Sections slice elapsed frame times."""
    commands = []
    timeline = []
    macros = {}
    sections = []

    def pose(y, yaw):
        return f"BugItGo -96000 {y} 6300 -5 {yaw} 0"

    def direct(frame, y, yaw):
        item = f"{frame}:{pose(y, yaw)}"
        timeline.append(item)
        commands.append(item)

    def leg(frame, origin, direction, yaw):
        # UE's command line is capped at 16,384 characters even with -CmdLineFile.
        # EXEC reads Engine/Binaries at tick start. TickDeferredCommands drains only
        # its initial queue at tick end, so one DEFER sets the next tick's pose.
        for offset in range(0, STEPS, 8):
            filename = f"{yaw}_{offset}.txt"
            commands.append(f"{frame + offset - 1}:exec Fast90/{filename}")
            lines = []
            for i in range(offset, min(offset + 8, STEPS)):
                move = pose(origin + direction * (i + 1) * STEP_CM, yaw)
                timeline.append(f"{frame + i}:{move}")
                lines.append("DEFER " * (i - offset + 1) + move)
            macros[filename] = "\n".join(lines) + "\n"

    direct(44, -HALF_LENGTH_CM, 90)
    start = 92
    for _ in range(2):
        leg(start, -HALF_LENGTH_CM, 1, 90)
        turn = start + STEPS + 10
        for i in range(4):
            direct(turn + i, HALF_LENGTH_CM, 135 + 45 * i)
        leg(turn + 4, HALF_LENGTH_CM, -1, 270)
        end = start + 2 * STEPS + 28
        for i in range(4):
            direct(end - 4 + i, -HALF_LENGTH_CM, 315 + 45 * i)
        sections.append([start + 1, end + 1])
        start = end

    return dict(route="Fast", n=STEPS, mps=STEP_CM * HZ / 100, diag=False,
                poses=[[-960, -1200, 63], [-960, 1200, 63]],
                frames=start + 12, sections=sections, macros=macros,
                commands=prefix + ",".join(commands), timeline=",".join(timeline))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="new output JSON file")
    parser.add_argument("--binaries", type=Path, help="stage macros in Engine/Binaries/Fast90")
    args = parser.parse_args()
    profile = fast_flight()
    if args.profile.exists():
        parser.error(f"existing profile {args.profile}")
    if args.binaries:
        folder = args.binaries / "Fast90"
        folder.mkdir()
        for name, content in profile["macros"].items():
            (folder / name).write_text(content, encoding="ascii")
    with args.profile.open("x", encoding="ascii") as stream:
        json.dump(profile, stream)


if __name__ == "__main__":
    main()
