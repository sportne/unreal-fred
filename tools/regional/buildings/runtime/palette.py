"""M7 face finishes. Keep M6 positions, winding, UV0 and editable slots intact."""

import struct

# In the Wolfe trial, sides retain their siding longer than their minor
# brickwork or slate. Keep retained LOD1 materials at the front of LOD0.
RELIEF = ("white", "cream", "brick", "slate")
SOLIDS = ("brass", "iron", "stone")
EMPTY = (0.0, 0.0, 0.0, 0.0)


def slots(keys):
    """Ordered material slots actually drawn at this LOD."""
    if not keys or len(keys) != len(set(keys)):
        raise ValueError(f"Empty or repeated source slots: {keys}")
    names = [k for k in RELIEF if k in keys]
    if len(keys) != len(names):
        names.insert(0, "palette")
    return names


def paint(key, hex_rgb, linear):
    """Match wolfe/ue_assets.finish without creating a material per paint."""
    rough = 0.115 if key == "street_glass" else 0.65
    return (*map(linear, bytes.fromhex(hex_rgb)), rough)


def floats(values):
    """Use the same precision as the M6 material parameters and render UVs."""
    if len(values) != 4 or not all(0 <= x <= 1 for x in values):
        raise ValueError(f"Invalid linear pigment or roughness: {values}")
    return struct.unpack("<4f", struct.pack("<4f", *values))


def encode(keys, ids, pigments, layout=None):
    """Map each original face to (section, linear RGB + roughness).

    The optional layout is the complete LOD0 slot list. A lower LOD may
    omit trailing sections without changing any retained material index.
    """
    active = slots(keys)
    if layout is None:
        layout = active
    if list(layout[: len(active)]) != active or len(layout) != len(set(layout)):
        raise ValueError(f"LOD material mismatch: {active} in {layout}")
    if set(ids) != set(range(len(keys))):
        raise ValueError("Unmapped face or unused source slot")
    if set(pigments) != set(keys).difference(RELIEF):
        raise ValueError("Supply a pigment for every flat finish only")
    table = [
        (layout.index(k), EMPTY)
        if k in RELIEF
        else (layout.index("palette"), floats(pigments[k]))
        for k in keys
    ]
    return [table[i] for i in ids]
