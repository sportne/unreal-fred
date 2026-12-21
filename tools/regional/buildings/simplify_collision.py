def reduce(k, t):
    """Discard only faces enclosed in another verified solid box of this assembly."""
    if k not in (
        "fitted_window",
        "fitted_door",
        "display",
        "industrial",
        "ribbon",
        "shop_door",
        "roll_up",
        "rail_74",
        "rail_83",
        "chimney",
        "hood",
    ):
        return t
    from itertools import product

    base = (
        6
        if k
        in (
            "fitted_window",
            "fitted_door",
            "display",
            "industrial",
            "ribbon",
            "shop_door",
            "roll_up",
        )
        else 0
    )

    def bounds(group):
        return [
            (min(r), max(r))
            for r in zip(*(v[j : j + 3] for v in group for j in (1, 6, 11)))
        ]

    boxes = {}
    for j in range(base, len(t) - 11, 12):
        b = bounds(t[j : j + 12])
        pts = {tuple(v[n : n + 3]) for v in t[j : j + 12] for n in (1, 6, 11)}
        if len(pts) != 8 or set(product(*b)) != pts:
            continue
        faces = [bounds(t[i : i + 2]) for i in range(j, j + 12, 2)]
        if len({str(a) for a in faces}) != 6:
            continue
        if any(sum(lo == hi for lo, hi in a) != 1 for a in faces):
            continue
        boxes[j] = b
    out = t[:base]
    for j in range(base, len(t), 2):
        a = bounds(t[j : j + 2])
        if not any(
            all(lo < x and y < hi for (x, y), (lo, hi) in zip(a, b))
            for b in boxes.values()
        ):
            out.extend(t[j : j + 2])
    return out
