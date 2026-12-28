"""Urban studies in metres, +X right from the named street, +Y inward.

Z=0 is an estimated main threshold, not the lowest point of the building.
Only comparisons need the original local studies and their dependencies.
"""

import json
import math
import sys
from hashlib import sha256
from io import BytesIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from residential.house_sites import ROLL, _interval, local, world

__all__ = [
    "comparator",
    "comparator_definitions",
    "comparator_finishes",
    "grade",
    "load_sites",
    "local",
    "world",
]

OUT = ROLL / "Urban/sites"
PHASE2 = ROLL.parent / "phase4b/procedural/ue02/export"
TEXTURES = ROLL.parents[1] / "Art/World/Regional/Textures"
CHURCH = "VGIN:2316942"
CHURCH_MESH = "phase2_2316942"


def load_sites():
    """Width measures the first edge. front_span includes the flanking bays."""
    sites = json.loads((HERE / "sites.json").read_bytes())
    for key, site in sites.items():
        ring = site["envelope"]
        site.update(id=key, width=ring[1][0], footprint=ring, deck=0)
    return sites


def grade(site, x, y):
    """Bilinear R2/R3 height, clamped at the edges of the sampled patch.

    Use a 96 mm curb break between the asphalt and the first walk sample.
    Follow the left-hand cross street only where its walk continues past
    the front walk. Keep the gaps at the Princess Anne approaches.
    """
    xs = site["stations"]
    rows = site["grade_mm"]
    i, f = _interval(xs, x)
    curb = site["curb_y"]
    side = site.get("side_curb")
    if (side is None or x >= side) and not any(
        a <= x <= b for a, b in site["walk_gaps"]
    ):
        if y < curb:
            rows = rows[:3] + [[curb, *(v - 96 for v in rows[3][1:])]]
        else:
            rows = rows[3:]

    def height(row):
        if side is not None and xs[i - 1] < side < xs[i] and row[0] >= site["walk"][1]:
            if x >= side:
                return row[i + 1]
            t = (x - xs[i - 1]) / (side - xs[i - 1])
            return (1 - t) * row[i] + t * (row[i + 1] - 96)
        return (1 - f) * row[i] + f * row[i + 1]

    j, g = _interval([r[0] for r in rows], y)
    return ((1 - g) * height(rows[j - 1]) + g * height(rows[j])) / 1000


def _checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Changed earlier study " + str(path))
    return raw


_PRIOR = {
    "VGIN:2317330": (
        "R11/A/base/placements.json",
        "4e72112b03c39a768a1ba2630f3e872dc0cd672dd4b5fcadb358624ed67ad0f1",
    ),
    "VGIN:2317273": (
        "R11/eight/base/placements.json",
        "1733153883ccc6d6152fe8374aa9eda2d15481b294806f4969cc176c5b55d0df",
    ),
}


def _prior(key):
    if key == "VGIN:2317233":
        # The catalog retained the prescreen outcome only. Replay the fit
        # with the same road and terrain without using the architectural cues.
        from manhattan.sites import prescreen

        status, fits = prescreen([key])
        if key not in fits:
            raise ValueError(status[key])
        rows = fits[key]["result"]["placements"]
        stamp = sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        if stamp != "dfcbe81141d49b27a785d37b935f410f61e386648e94cc0e311d5f62fddf0e59":
            raise ValueError("Different Hanover R11 fit")
        return rows
    path, expected = _PRIOR[key]
    return json.loads(_checked(ROLL / path, expected))


def comparator(sites):
    """Original R11 placements, or the earlier Phase 2 mesh where R11 held.

    Each earlier model includes only the primary ID. Neither separate bank
    corner nor either balcony strip appeared in the R11 draft.
    """
    result = {}
    for key, site in sites.items():
        if key == CHURCH:
            result[key] = [
                {
                    "id": key + "/phase2",
                    "site": key,
                    "mesh": CHURCH_MESH,
                    "loc": [0, 0, 0],
                    "yaw": 0,
                    "scale": [1, 1, 1],
                    "overrides": {},
                    "solid": True,
                }
            ]
            continue
        a, b = site["frame"]["right"]
        angle = math.degrees(math.atan2(b, a))
        rows = [
            dict(row, loc=local(site, row["loc"]), yaw=row["yaw"] - angle)
            for row in _prior(key)
            if row["site"] == key
        ]
        if sum(r["mesh"] == "fitted_door" for r in rows) != 1:
            raise ValueError("Missing or ambiguous earlier door " + key)
        result[key] = rows
    return result


def _manifest():
    return json.loads(
        _checked(
            PHASE2 / "manifest.json",
            "bd32ec16d4ae627165f767649ade7fd58dc4a2f75271e5e035f8bbd484ee7ef7",
        )
    )


def comparator_definitions(site):
    """Read the church's original triangles, UVs and material indices only."""
    if site["id"] != CHURCH:
        return {}
    # The single-site replay bypasses the R11 imports that add this path.
    if str(ROLL / "R9/sites/lib") not in sys.path:
        sys.path.append(str(ROLL / "R9/sites/lib"))
    import numpy as np

    batch = _manifest()["batches"][199]
    raw = _checked(
        PHASE2 / batch["file"],
        "932f9d98e83b651708596bca737f3c5fbf6a7c15293feb212cf520c74060e5ad",
    )
    owners = _checked(
        ROLL / "R3a/work/0199/owners.npz",
        "a4d4f02f08a02300705542787079c02be720aa9a08d28de007d43bb63ff51c98",
    )
    with np.load(BytesIO(owners), allow_pickle=False) as data:
        keep = data["near"] == CHURCH
    n = batch["count"]
    if len(raw) != 64 * n or len(keep) != n or keep.sum() != 5146:
        raise ValueError("Phase 2 church ownership mismatch")
    # Reverse the UE02 export's centimetre conversion and flipped texture V.
    xyz = np.frombuffer(raw, "<f4", n * 9).reshape(-1, 3, 3)[keep]
    xyz = (xyz + batch["pivot"]) / [100, -100, 100] + [0, 0, 10]
    uv = np.frombuffer(raw, "<f4", n * 6, n * 36).reshape(-1, 3, 2)[keep]
    uv[:, :, 1] = 1 - uv[:, :, 1]
    slots = np.frombuffer(raw, "<i4", n, n * 60)[keep]
    a, b = site["frame"]["right"]
    xyz -= site["frame"]["origin"]
    xyz[:, :, :2] = xyz[:, :, :2] @ [[a, -b], [b, a]]
    return {
        CHURCH_MESH: [
            ["phase2_" + batch["materials"][i], v, t]
            for i, v, t in zip(slots, xyz.tolist(), uv.tolist(), strict=True)
        ]
    }


_MAPS = {
    "Atlascottage": "7fa16b6fc32de96d9980cfcea2d0eff993c95a5e9b7c8fde89b82401d08b4f35",
    "Blue": "01d3dc09b9108ebc69476cf3f2217512fa764513040d163e900183d9738d9a75",
    "Membrane": "88b55fb85be2b82dedc0b39d2e90d582cc414c87eebb4186c1e24164add0cd97",
}


def comparator_finishes(palette):
    """Register the original Phase 2 finishes in the common Blender palette."""
    if not (PHASE2 / "manifest.json").exists():
        return
    materials = _manifest()["materials"]
    for key in (*_MAPS, "Ivory", "Teal"):
        source = materials[key]
        # The kit converts sRGB byte values to linear RGB at material creation.
        color = [255 * (1.055 * c ** (1 / 2.4) - 0.055) for c in source["color"][:3]]
        entry = {"color": color, "rough": source["roughness"]}
        if key in _MAPS:
            path = TEXTURES / source["texture"]
            _checked(path, _MAPS[key])
            entry["texture"] = path.relative_to(ROLL.parents[1]).as_posix()
            if "bpy" in sys.modules:
                # Phase 2 has a linear color map and no normal map. The
                # studio kit expects a pair, so register this material first.
                data = sys.modules["bpy"].data
                name = "phase2_" + key
                if not data.materials.get(name):
                    material = data.materials.new(name)
                    tree = material.node_tree
                    node = tree.nodes.new("ShaderNodeTexImage")
                    node.image = data.images.load(str(path), check_existing=True)
                    node.image.colorspace_settings.name = "Non-Color"
                    bs = tree.nodes["Principled BSDF"]
                    bs.inputs["Roughness"].default_value = entry["rough"]
                    tree.links.new(node.outputs["Color"], bs.inputs["Base Color"])
        palette["phase2_" + key] = entry
