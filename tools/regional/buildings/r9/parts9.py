"""Additional shared residential and high-street details. Local -Y faces out."""

from parts import Part, library


def sash(shop=False):
    """Simple two-over-two or a broad transomed display light. Width scales about X=0."""
    p = Part()
    w, h = (2.4, 2.18) if shop else (1.12, 1.65)
    a, b, depth = -w / 2, w / 2, 0.208
    frame = "iron" if shop else "trim"
    # Full jamb, head and sill returns, including the corners behind the casing.
    p.face(frame, (a, 0, 0), (a, depth, 0), (a, depth, h), (a, 0, h))
    p.face(frame, (b, depth, 0), (b, 0, 0), (b, 0, h), (b, depth, h))
    p.face(frame, (a, depth, h), (b, depth, h), (b, 0, h), (a, 0, h))
    p.box("stone" if shop else "trim", a - 0.10, b + 0.10, -0.11, 0.22, -0.07, 0)
    for x in (a - 0.065, b):
        p.box(frame, x, x + 0.065, -0.039, 0.012, 0, h)
    p.box(frame, a - 0.095, b + 0.095, -0.071, 0.015, h, h + 0.10)
    for x in (a, b - 0.065):
        p.box(frame, x, x + 0.065, 0.112, depth, 0, h)
    l, r = a + 0.065, b - 0.065
    mid = h * (0.78 if shop else 0.50)
    p.face("glass", (l, depth, 0), (r, depth, 0), (r, depth, mid), (l, depth, mid))
    p.face("reflect", (l, depth, mid), (r, depth, mid), (r, depth, h), (l, depth, h))
    for z in (0, mid - 0.03, h - 0.06):
        p.box(frame, l, r, 0.104, 0.209, z, z + 0.06)
    if shop:
        for x in (-0.55, 0, 0.55):
            p.box(frame, x - 0.021, x + 0.021, 0.13, depth, mid + 0.03, h - 0.06)
    else:
        p.box(frame, -0.016, 0.016, 0.14, depth, 0.06, h - 0.06)
    return p


def hip():
    """Ridge is on the longer local X axis. Scale to fit one bay of roofing."""
    p = Part()
    a, b, c, d = (0, 0, 0), (12, 0, 0), (12, 8, 0), (0, 8, 0)
    l, r = (3.8, 4, 2.45), (8.2, 4, 2.45)
    for f in ((a, b, r, l), (b, c, r), (c, d, l, r), (d, a, l)):
        p.face("slate", *f)
    p.face("trim", (0, 0, -0.09), (0, 8, -0.09), (12, 8, -0.09), (12, 0, -0.09))
    for x, y in ((a, b), (b, c), (c, d), (d, a)):
        p.face("trim", (*x[:2], -0.09), (*y[:2], -0.09), y, x)
    return p


def additions():
    parts = library()
    parts["r9_sash"] = sash()
    parts["r9_display"] = sash(True)
    parts["r9_hip"] = hip()
    # Reuse earlier local components with the deployed R3a finish set.
    for old in ("vent", "hood", "porch_roof"):
        parts["r9_" + old] = Part(
            [("iron" if m == "dark" else m, pts, uv) for m, pts, uv in parts[old]]
        )
    p = parts["r9_post"] = Part()
    p.box("trim", -0.071, 0.071, -0.071, 0.071, 0, 2.40)
    for z, t, width, finish in (
        (0, 0.33, 0.116, "stone"),
        (0.33, 0.07, 0.104, "trim"),
        (2.25, 0.06, 0.099, "trim"),
        (2.31, 0.09, 0.119, "trim"),
    ):
        p.box(finish, -width, width, -width, width, z, z + t)
    p = parts["r9_shutter"] = Part()
    p.box("iron", 0, 0.39, -0.053, 0.004, 0, 1.65)
    for z in (0.07, 0.87):
        p.box("glass", 0.042, 0.348, -0.067, -0.05, z, z + 0.70)
    p = parts["r9_awning"] = Part()
    p.beam("door", 0, 2.5, -0.76, 0.01, 0, 0.32, 0.055)
    p.box("door", 0, 2.5, -0.77, -0.734, -0.157, -0.018)
    p.box("trim", 0, 2.5, -0.779, -0.766, -0.141, -0.117)
    for x in (0.037, 2.423):
        p.beam("iron", x, x + 0.04, -0.74, 0.006, -0.074, -0.315, 0.04)
    p = parts["r9_cornice"] = Part()
    p.box("stone", 0, 3, -0.09, 0.02, 0.04, 0.22)
    p.box("trim", 0, 3, -0.145, 0.03, 0.174, 0.251)
    p.box("iron", 0, 3, -0.158, 0.05, 0.251, 0.288)
    for j in range(8):
        x = (j + 0.5) * 3 / 8
        p.box("trim", x - 0.062, x + 0.062, -0.135, -0.08, 0.006, 0.17)
    p = parts["r9_shed"] = Part()
    p.beam("iron", 0, 5, 0, 4, 0.72, 0, 0.12)
    p.face("stone", (5, 0, -0.12), (5, 4, -0.12), (5, 0, 0.60))
    p.face("stone", (0, 4, -0.12), (0, 0, -0.12), (0, 0, 0.60))
    return parts
