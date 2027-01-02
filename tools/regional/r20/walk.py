"""Clear noon in L_RegionalStream, Ghost, horizontal FOV 78, 16:9.

Look into the shaded entrance at MS04, cross the William stair apron,
then look back toward the Visitor Center. On the R20A MS05 still the
projected path crosses the brick shadow edge near pixel (509, 817)
at 1920 x 1080, about halfway through the walk.
"""

FPS = 30


def _progress(frame: int, ramp: int) -> float:
    """Integrate a trapezoidal velocity profile over frames 14 to 160."""
    duration = 160 - 14
    t = min(duration, max(0, frame - 14))
    if t < ramp:
        distance = t * t / (2 * ramp)
    elif t > duration - ramp:
        distance = duration - ramp - (duration - t) ** 2 / (2 * ramp)
    else:
        distance = t - ramp / 2
    return distance / (duration - ramp)


def path() -> list[str]:
    """Return six seconds of BugItGo arguments, one per fixed 1/30 s tick."""
    # Street coordinates (77.6, 24) to (81.2, 18.4) in metres. Smooth the
    # 2B paving profile to its endpoint grade. Capsule Z is ground + 104 cm
    # and the walker adds 64 cm at the eye. Stay below the raised canopy pad.
    poses = []
    for frame in range(6 * FPS):
        s = _progress(frame, 12)
        look = _progress(frame, 36)
        x = -5867.44 - 572.44 * s
        y = 5617.00 - 339.88 * s
        z = 754.81 + 9.20 * s
        pitch = -4 + 10 * look
        yaw = 109 + 168 * look
        poses.append(f"{x:.2f} {y:.2f} {z:.2f} {pitch:.3f} {yaw:.3f} 0")
    return poses
