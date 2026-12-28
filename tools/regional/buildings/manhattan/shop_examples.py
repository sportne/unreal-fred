"""Five development comparisons in shop coordinates. No installed assets change.

The detailed half is the original 3L assembly, including authored lettering and
merchandise. See data/README.md and phase3l/signs.py for credits and reuse.
The cheap half fits stock R11 openings, then applies R11's shop proposal on a
flat synthetic host. The host copies front width, approximate eave, storey count
and primary entrance station. It does not reproduce the lot, slope or roof.
"""

import runpy
import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEGACY = HERE.parents[2] / "phase3l"
sys.path.append(str(HERE.parent / "r11"))
from facade_parts import _paint, _proposal
from fit import Fit
from inspect_fit import inspect_fit
from shapely.geometry import shape


# Stations are measured from the LEFT on the street. 3L Caroline runs backwards.
# Depth, turns, colours and spacing here describe an artist's interpretation.
STUDIES = {
    "William_04": (
        "Jewel Box", "_jewel_box", 3, 0.475,
        dict(entry="stepped", depth=1.62, splay=0.93, door_width=2.22, base=1.06,
             wall="white", trim="zinc", skirt="brick", fascia="navy", bays=3,
             head=2.67, transom=False, crown="lintel", leaf="iron"),
        "Two turns per side, high brick plinth, navy band and three aligned sash bays.",
        "The narrow leaf is flanked by sidelights. Jewelry and lettering stay in 3L.",
    ),
    "William_05": (
        "Raven Hi Fi", "_raven", 2, 0.31,
        dict(entry="island", depth=1.22, splay=0.15, door_width=1.36, base=0.46,
             wall="white", trim="iron", skirt="dark", fascia="dark", bays=4,
             head=2.77, transom=False, crown="dentil", leaf="dark"),
        "Twin recessed entrances flank a middle cabinet beneath four windows.",
        "Only the left door has a stock approach. The second entrance remains a "
        "reference difference. Do not assume two usable doors from symmetry.",
    ),
    "William_06": (
        "William Street deli", "_deli", 2, 0.50,
        dict(entry="flush", base=0.64, wall="sage", trim="dark", skirt="pine",
             fascia="dark", leaf="terra", bays=3, head=2.88, transom=True,
             grid=True, crown="lintel", upper_trim="dark"),
        "Shallow entrance, gridded lights, ochre door and continuous transoms.",
        "The D palette approximates green painted brick. No awning.",
    ),
    "Caroline_01": (
        "Oldies But Goodies", "oldies", 2, 0.475,
        dict(entry="splayed", depth=1.43, splay=0.67, door_width=1.39, base=0.41,
             wall="navy", trim="trim", skirt="pine", fascia="navy", bays=4,
             head=3.28, transom=False, crown="deco", accent="left"),
        "Angled returns, low pine panels, four tall upper lights and a stepped parapet.",
        "Retain the tall slate-coloured upper storey without repeating the stock.",
    ),
    "Caroline_02": (
        "Court of Shoppes", "court_of_shoppes", 2, 0.419,
        dict(entry="splayed", depth=1.26, splay=0.49, door_width=1.81, base=0.47,
             wall="navy", trim="trim", skirt="pine", fascia="white", bays=3,
             head=2.89, transom=False, crown="deco", accent="right"),
        "Off-centre, wider entrance, pale fascia and three tall upper lights.",
        "In 3L two leaves share this recess. The stock single door uses sidelights.",
    ),
}


@cache
def _source():
    # Only call pure constructors. build.run() would write the block transfer.
    sys.path.insert(0, str(LEGACY))
    try:
        build = runpy.run_path(str(LEGACY / "build.py"))
        return build["assembly"], *build["sources"]()
    finally:
        sys.path.pop(0)


def _front(key):
    _, g, *_ = _source()
    return next(e for e in g["elevations"] if e.name == key and e.side in ("-u", "-v"))


def _ground(e):
    return _source()[1]["grade"](e.xy(e.L / 2, 0.08))


# Match by role where the D kit lacks a corresponding surface. In particular,
# the 3L glass materials are names, not colours that could be sampled directly.
PALETTE = {
    "BrickField": "brick", "Whitewash": "white", "Stone": "stone",
    "RetailGlass": "reflect", "RetailDark": "glass", "Glass": "glass",
    "DarkGlass": "dark", "BlueGlass": "reflect", "LightGlass": "reflect",
    "Zinc": "zinc", "Ivory": "trim", "Sash": "dark", "Gold": "brass",
    "Flashing": "iron", "Bronze": "iron", "SlateField": "slate", "Tar": "dark",
    "steel": "navy", "ShopPanel": "white", "DeepPine": "pine", "Mahogany": "door",
    "navy": "navy", "NavySeam": "dark", "CoalBrick": "dark", "RavenRed": "oxblood",
    "DeliGreen": "moss", "DeliBoard": "pine", "DeliOchre": "terra",
}


def detailed(key):
    """Return [(D material, a, b, c), ...] in metres, +X right, +Y inside.

    Origin is left corner at the front's midpoint grade. The front basis is
    right-handed for both streets. Do not mirror Caroline lettering.
    """
    assembly, g, data, shells, palette, units = _source()
    street = key.split("_")[0].lower()
    plugin = runpy.run_path(str(LEGACY / f"{street}.py"))["detail"]
    rec, inst, _ = assembly(key, units[key], g, data, shells, palette.copy(), {street: plugin})
    e = _front(key)
    u, v = e.xy(0 if e.sign == 1 else e.L, 0)
    ground = _ground(e)

    def local(vertex):
        a, b, z = g["local"](*(p + q for p, q in zip(vertex, inst["position"])))
        x = e.sign * ((a - u) * e.t[0] + (b - v) * e.t[1])
        y = -((a - u) * e.n[0] + (b - v) * e.n[1])
        return x, y, z - ground

    vertices = list(map(local, rec["vertices"]))
    slots = [PALETTE[k] for k in rec["materials"]]
    return [(slots[m], vertices[a], vertices[b], vertices[c])
            for (a, b, c), m in zip(rec["faces"], rec["slots"], strict=True)]


def flat(points):
    """Synthetic comparison datum. Never used on a regional site."""
    return [0.0] * len(points)


def _host(key, width, height, levels, station, wall):
    # Suppress both party walls. The exterior below is a fixture, not a survey.
    depth, deck = 12.0, 0.15
    ring = [[0, 0], [width, 0], [width, depth], [0, depth]]
    u = station * width
    plan = dict(id=key, footprint=ring, front=0, suppress=[1, 3], ground=0,
                access=dict(mode="road", door=[u, 0], destination=[u, -6]))
    record = dict(plan=plan, xyz=[], flat_fixture=True,
                  neighbors={"type": "GeometryCollection", "geometries": []})
    top = height - 0.12
    storey = (top - deck) / levels
    sills = [deck + i * storey + 0.69 for i in range(levels)]
    h = Fit(plan, 0, wall, deck, -0.25, sills, (1.04, min(1.65, storey - 1.09)))
    h.base("base/0", 0, 0, width, depth)
    h.base("landing", u - 0.78, -0.75, 1.56, 0.75)
    # Clip outer bay centres to leave the stock 15 cm pier by the entrance.
    left = min(1.32, (u - 0.39) / 2)
    right = width - min(1.32, (width - u - 0.39) / 2)
    centers = [v for v in (left, u, right) if min(v, width - v) >= 1.08]
    for i, a in enumerate(ring):
        h.wall(f"wall/{i}", a, ring[(i + 1) % 4], top,
               centers if not i else (), u if not i else None)
    h.box("roof/0/cap", (0, 0, top), (width, depth, height - top), "iron", True)
    rows = list(h.items.values())
    entry = dict(levels=levels, storey=storey, finish=wall, door_u=u, door_y=0,
                 deck=deck, threshold=deck + 0.066, left=u - 0.78, right=u + 0.78,
                 landing_y=-0.75, toe_y=-0.75, risers=1, porch=False, footing=-0.25)
    mass = dict(outline=ring, levels=levels, eave=top,
                roofs=[dict(kind="flat", eave=top, peak=height, axis="y")])
    neighbors = shape(record["neighbors"])
    checks = inspect_fit(rows, neighbors, flat)
    result = dict(placements=rows, entry=entry, mass=mass, checks=checks,
                  stage="visual review", issues=checks["issues"])
    # Same builder as facade_parts.adapt, without querying real terrain at (0, 0).
    cheap = _proposal(record, entry, rows, {"type": "shop"}, dict(cornices=0, displays=0))
    # _proposal recuts the panels but inherits their *old* UV domains.
    cheap = [_paint(p, wall) for p in cheap]
    for report in (checks, inspect_fit(cheap, neighbors, flat)):
        if report["issues"]:
            raise ValueError((key, report))
    return record, result, cheap


def examples():
    result = []
    for key, (name, fn, levels, station, cues, expected, notes) in STUDIES.items():
        e = _front(key)
        width = round(e.L, 3)
        height = round((e.z + e.Z) / 2 - _ground(e), 3)
        site, stock, cheap = _host(key, width, height, levels, station, cues["wall"])
        street = key.split("_")[0].lower()
        result.append(dict(
            id=key, name=name, width=width, height=height, levels=levels,
            record=site, result=stock, cheap=cheap, cues=cues.copy(),
            expected=expected, notes=notes,
            source=f"tools/phase3l/{street}.py · {fn} · 3L original estimated geometry. "
                   "Private visual references received 12–13 December 2026, capture dates "
                   "unknown. Reference only. See data/README.md for sources and credits.",
        ))
    return result
