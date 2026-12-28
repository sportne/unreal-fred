"""Estimated roof profiles for the common street-facing comparison volume."""

import math


def gable(h, tag, start, yaw, span, length, z, rise, attic=0, lip=.19):
    """The kit gable has an open far end for burial in a receiving roof."""
    thickness = rise * (1 + 2 * lip / span) * .12 / 2.5
    h.gable(tag, start, yaw, span, length, z, z + rise + thickness, False, lip)
    if attic:
        if yaw:
            raise ValueError("Attic openings require a street-facing gable")
        h.items.pop(f"{h.site}/{tag}/peak")
        x, y = start
        spacing = min(1.29, .50 * span / attic)
        size = min(.84, .73 * spacing)
        sill = z + .22
        headroom = rise * (1 - ((attic - 1) * spacing + size) / span)
        height = min(1.19, headroom - .43)
        if height <= .32 or size < .29:
            raise ValueError("Attic group exceeds gable")
        holes = [h.insert(f"{tag}/attic/{j}", "sash",
                          x + span / 2 + (j - (attic - 1) / 2) * spacing, y, sill, size, height)
                 for j in range(attic)]
        h.panels(tag, x, x + span, y, z, z + rise, holes, slope=2 * rise / span)
        h.fitted["attic"] = len(holes)
    return thickness


def cheeks(h, tag, a, b, y, base, end, top, holes):
    h.panels(tag + "/front", a, b, y, base, top, holes)
    for j, (x, start, yaw) in enumerate(((a, end, -90), (b, y, 90))):
        h.place(f"{tag}/cheek/{j}", "wall_unit", (x, start, base),
                (end - y, 1, top - base), yaw)
    h.box(tag + "/lintel", (a - .035, y - .056, top - .09),
          (b - a + .07, .065, .09))


def dormers(h, left, right, surface, run, n):
    """Set windows just above the host slope, then bury roof ends below it.

    The D insert is .21 m deep. Check the far end of the return, not only
    the face, against the pitch. The fitted cheeks extend below the roof.
    """
    if n < 1:
        return
    y = min(.63, run * .14)
    slope = (surface(run) - surface(y)) / (run - y)
    base = surface(y)
    sill = base + max(.21, .22 * slope + .09)
    available = surface(run) - sill - .40
    pitch = (right - left) / n
    scale = min(1.15, pitch / 1.64, available / 1.48)
    if scale < .46:
        h.changes.append(f"{n} dormer(s) omitted, insufficient pitched roof.")
        return
    for i in range(n):
        center = left + pitch * (i + .5)
        width, height = 1.34 * scale, 1.01 * scale
        top = sill + height + .20
        rise = .43 * scale
        end = y + (top + rise + .11 - base) / slope
        if end > run + .001:
            raise ValueError("Dormer spans host ridge")
        a, b = center - width / 2, center + width / 2
        tag = f"dormer/{len(h.fitted.get('dormers', []))}"
        holes = [h.insert(tag + "/sash", "sash", center, y, sill, width * .63, height)]
        cheeks(h, tag, a, b, y, base - .04, end, top, holes)
        gable(h, tag + "/cap", (a, y), 0, width, end - y, top, rise, lip=.085)
        h.fitted.setdefault("dormers", []).append(dict(x=center, depth=end - y, width=width))


def hip_or_mansard(h, mansard, count):
    """A hipped top and a steep apron around a shallow crown share four slopes."""
    w, d, z = h.w, h.d, h.eave
    lip = .21
    if mansard:
        run = min(1.50, d * .175)
        inset, rise = min(w * .235, run), 2.70
    else:
        run = d * .5
        # A shorter hip leaves a continuous strip to receive multiple dormers.
        inset = min(w * (.32 if count <= 1 else .19), run)
        rise = max(2.62, min(3.12, .59 * run))
    lower = [(-lip, -lip, z), (w + lip, -lip, z),
             (w + lip, d + lip, z), (-lip, d + lip, z)]
    upper = [(inset, run, z + rise), (w - inset, run, z + rise),
             (w - inset, d - run, z + rise), (inset, d - run, z + rise)]
    for i in range(4):
        j = (i + 1) % 4
        face = [lower[i], lower[j], upper[j]]
        if upper[i] != upper[j]:
            face.append(upper[i])
        h.faces.append(("roof", face))
    h.box("cap/soffit", (-lip, -lip, z - .145), (w + 2 * lip, d + 2 * lip, .145))
    h.box("cap/drip", (-lip - .012, -lip - .012, z - .045),
          (w + 2 * lip + .024, d + 2 * lip + .024, .046), "iron")
    if mansard:
        h.box("cap/crown", (inset - .04, run - .04, z + rise - .04),
              (w - 2 * inset + .08, d - 2 * run + .08, .11), "iron")
    else:
        h.box("cap/ridge", (inset - .05, run - .055, z + rise - .04),
              (w - 2 * inset + .10, .11, .075), "iron")

    def surface(x, y):
        return z + rise * min(1, (min(x, w - x) + lip) / (inset + lip),
                              (min(y, d - y) + lip) / (run + lip))

    dormers(h, inset, w - inset, lambda y: surface(w / 2, y), run, count)
    return surface, rise


def gambrel(h, count):
    w, d, z = h.w, h.d, h.eave
    bend = d * .215
    profile = [(0, z), (bend, z + 2.48), (d / 2, z + 3.46)]
    profile += [(d - bend, z + 2.48), (d, z)]
    for i, ((a, low), (b, high)) in enumerate(zip(profile, profile[1:])):
        h.faces.append(("roof", [(-.16, a, low), (w + .16, a, low),
                                 (w + .16, b, high), (-.16, b, high)]))
        for x in (0, w):
            face = list(dict.fromkeys([(x, a, z), (x, b, z), (x, b, high), (x, a, low)]))
            h.faces.append((h.siding[2:], face if x else face[::-1]))
            edge = x + (.16 if x else -.16)
            trim = [(edge, a, low - .13), (edge, b, high - .13),
                    (edge, b, high), (edge, a, low)]
            h.faces.append(("paint", trim if x else trim[::-1]))
    for j, (y, top) in enumerate(profile):
        h.box(f"gambrel/{j}", (-.17, y - .052, top - .096),
              (w + .34, .104, .111), "iron" if j else "trim")

    def surface(x, y):
        y = min(y, d - y)
        return z + (2.48 * y / bend if y <= bend
                    else 2.48 + .98 * (y - bend) / (d / 2 - bend))

    dormers(h, .22, w - .22, lambda y: surface(w / 2, y), bend, count)
    return surface, 3.46


def roof(h):
    w, d, z = h.w, h.d, h.eave
    kind = h.value("roof", "flat")
    attic = int(h.obs.get("attic") or 0)
    count = int(h.obs.get("dormers") or 0)
    if attic and kind not in ("front_gable", "cross_gable"):
        h.changes.append(f"{attic} attic opening(s) omitted, no street gable.")
    if count and kind in ("flat", "front_gable"):
        h.changes.append(f"{count} dormer(s) omitted, no front slope.")
    if kind in ("front_gable", "side_gable", "cross_gable"):
        front = kind == "front_gable"
        start, yaw, span, length = ((0, 0), 0, w, d) if front else ((w, 0), 90, d, w)
        rise = max(2.45, min(3.48, span * .305))
        thickness = gable(h, "main", start, yaw, span, length + .16, z, rise,
                          attic if front else 0)
        h.place("rear/peak", "gable", (w, d, z) if front else (0, d, z),
                (span, 1, rise), yaw + 180)
        def surface(x, y):
            u = x if front else y
            return z + thickness + 2 * rise * min(u, span - u) / span

        if kind == "cross_gable":
            end = w * .59
            wing = rise * .85
            gable(h, "wing", ((w - end) / 2, 0), 0, end, d * .49, z, wing, attic)
            h.changes.append("Cross gable centered on host. Projecting roof only.")
            if count:
                for i, n in enumerate((count // 2, count - count // 2)):
                    left = 0 if not i else (w + end) / 2 + .20
                    dormers(h, left, left + (w - end) / 2 - .20,
                            lambda y: surface(0, y), d / 2, n)
        elif not front:
            dormers(h, .16, w - .16, lambda y: surface(0, y), d / 2, count)
    elif kind in ("hip", "mansard"):
        surface, rise = hip_or_mansard(h, kind == "mansard", count)
    elif kind == "gambrel":
        surface, rise = gambrel(h, count)
    elif kind == "shed":
        rise = 1.26
        h.place("shed/cap", "roof_slate", (-.14, 0, z),
                ((w + .28) / 10, d / 5, rise / 2.5))
        h.place("shed/back", "wall_unit", (w, d, z), (w, 1, rise), 180)
        for x in (0, w):
            pts = [(x, 0, z), (x, d, z), (x, d, z + rise)]
            h.faces.append((h.siding[2:], pts if x else pts[::-1]))
        def surface(x, y):
            return z + rise * (y / d + .12 / 2.5)
        dormers(h, .16, w - .16, lambda y: surface(0, y), d, count)
    elif kind == "flat":
        rise = .16
        h.box("roof/deck", (-.055, -.10, z), (w + .11, d + .16, .16), "roof")
        h.box("roof/fascia", (-.075, -.145, z + .012), (w + .15, d + .22, .11))
        if h.shop:
            n = math.ceil(w / 3.2)
            for i in range(n):
                h.place(f"roof/dentils/{i}", "r9_cornice", (i * w / n, 0, z - .26),
                        (w / (3 * n), 1, 1))
        def surface(x, y):
            return z + rise
    else:
        raise ValueError(kind)
    h.fitted.update(roof=kind, roof_rise=rise)
    stacks = []
    for i, fraction in enumerate(h.obs.get("chimneys") or []):
        if fraction is None:
            fraction = (i + .5) / len(h.obs["chimneys"])
            h.changes.append(f"Chimney {i}: unknown station estimated.")
        x = max(.49, min(w - .49, w * fraction))
        if abs(x - fraction * w) > .005:
            h.changes.append(f"Chimney {i}: inset to keep base over roof.")
        y = d * .54
        while any(math.dist((x, y), p[:2]) < .93 for p in stacks):
            y += .94
        if y > d - .4:
            h.changes.append(f"Chimney {i}: omitted, roof full.")
            continue
        levels = [surface(x + u, y + v) for u in (-.38, 0, .38) for v in (-.265, 0, .265)]
        base = min(levels) - .14
        h.place(f"stack/{i}", "chimney", (x, y, base), (1, 1, (max(levels) + 1.48 - base) / 2.28))
        stacks.append((x, y, base))
    h.fitted["chimneys"] = stacks
