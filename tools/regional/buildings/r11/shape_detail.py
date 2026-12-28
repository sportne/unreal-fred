"""Fit documented opening rhythm and roof landmarks to a corrected street wall."""

from experiment import shape
from facade_parts import _at, _clearance, _local, _paint, _panels
from fit import Fit


def street_rhythm(record, rows, count, left_group=False):
    (door,) = [p for p in rows if p["mesh"] == "fitted_door"]
    root = door["id"].split("/opening/")[0]
    panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
    wall = next(p for p in panels if p["id"].endswith("/panel/0/0"))
    openings = [p for p in rows if p["id"].startswith(root + "/opening/")]
    upper = [p for p in openings if p["id"].endswith("_l1") and p["mesh"] == "r9_sash"]
    if left_group:
        count = len(upper)
    if not upper or type(count) is not int or count < 1 or wall["scale"][0] / count < 1.65:
        raise ValueError("unsupported upper rhythm")
    z = _local(wall, upper[0])[2]
    others = [p for p in openings if p not in upper]
    clear = _clearance(record["plan"], rows, shape(record["neighbors"]))
    for i in range(count):
        u = wall["scale"][0] * (i + 0.5) / count
        if left_group and i == 0:
            if not clear(wall, u - 1.1, u + 1.1):
                raise ValueError("paired upper clearance")
            for j, offset in enumerate((-0.58, 0.58)):
                others.append(
                    dict(
                        upper[0],
                        loc=_at(wall, u + offset, 0, z),
                        id=f"{root}/opening/pair{j}_l1",
                        scale=[0.94 / 1.12, 1, upper[0]["scale"][2]],
                    )
                )
            continue
        if not clear(wall, u - 0.65, u + 0.65):
            raise ValueError("upper clearance")
        others.append(dict(upper[0], loc=_at(wall, u, 0, z), id=f"{root}/opening/b{i}_l1"))
    height = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
    finish = wall["overrides"]["cream"].removeprefix("d_")
    return (
        [p for p in rows if p not in panels + openings]
        + others
        + [_paint(p, finish) for p in _panels(root, wall, others, height)]
    )


def accents(record, mass, entry, rows, cue):
    plan = record["plan"]
    h = Fit(plan, plan["front"], entry["finish"], entry["deck"], entry["footing"], [], (1.04, 1.65))
    if cue.get("chimneys") == 2:
        spec = mass["roofs"][0]
        x, y, r, t = mass["boxes"][0]
        if spec["kind"] == "gable" and spec["axis"] == "x" and r - x > 6 and t - y > 3:
            for i, u in enumerate((x + 0.7, r - 0.7)):
                mid = (y + t) / 2
                z = spec["peak"]
                h.box(
                    f"stacks/{i}/shaft", (u - 0.37, mid - 0.26, z - 0.95), (0.74, 0.52, 1.96), "terra"
                )
                h.box(
                    f"stacks/{i}/corbel", (u - 0.41, mid - 0.30, z + 0.86), (0.82, 0.6, 0.10), "terra"
                )
                h.box(f"stacks/{i}/cap", (u - 0.44, mid - 0.33, z + 1.01), (0.88, 0.66, 0.09), "stone")
    if cue.get("shutters"):
        door = next(p for p in rows if p["mesh"] == "fitted_door")
        root = door["id"].split("/opening/")[0]
        for p in rows:
            if not p["id"].startswith(root + "/opening/") or p["mesh"] != "r9_sash":
                continue
            u, v, z = _local(door, p)
            center = entry["door_u"] + u
            for side, dx in enumerate((-1.02, 0.63)):
                tag = p["id"].rsplit("/", 1)[1]
                h.place(
                    f"shutter/{tag}/{side}",
                    "r9_shutter",
                    (center + dx, entry["door_y"] + v, entry["threshold"] + z),
                    (1, 1, p["scale"][2]),
                    solid=False,
                )
    if cue.get("dark_door"):
        rows = [
            dict(p, overrides={"door": "iron", "terra": "dark"}) if p["mesh"] == "fitted_door" else p
            for p in rows
        ]
    return rows + list(h.items.values())
