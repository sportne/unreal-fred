"""R20C clear noon, L_RegionalStream, Ghost, horizontal FOV 78 at 16:9.

Follow the City flight in blocks/hanover/gtx/routes.py from pose 108
toward the north. Pitch down five more degrees to show roof and pavement
shadows. The fixed heading keeps distant surfaces in view during travel.
"""

FPS = 30


def path() -> list[str]:
    """Six seconds of BugItGo arguments at 18 m/s, 107.4 m between end samples."""
    return [f"0 {12600 - 60 * frame} 3600 -19 -90 0" for frame in range(6 * FPS)]
