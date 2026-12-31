"""Recover existing head and support pivots from reviewed placement sources.

This reads no live level. Square poses must reproduce the 4A Crown ledger.
The five other bases use the original Blocks01 and Charles grade samples.
"""
from hashlib import sha256
import json
from math import atan2, cos, degrees, radians, sin, sqrt
from pathlib import Path
from struct import pack, unpack

TOOLS = Path(__file__).resolve().parents[3]
SQUARE = TOOLS / "phase4a"
BLOCKS = TOOLS / "regional/blocks"

# Grade includes the 8 mm finish where present. Values are from
# blocks/street.seat + lift and charles/street.fixtures (FW_Signal).
# The last pair is the outward arm in the downtown street frame.
BASES = {
    "AP_Amelia": ("J353151s", 18.59924297296631, -1, 0),
    "AC_Amelia": ("J353064e", 12.832684988897848, 1, 0),
    "BA_Caroline": ("J353064e", 12.6474971635139, 0, 1),
    "CS_William": ("J353400s", 11.082571722299246, 1, 0),
    "FW_Signal": ("J353127s", 20.10371460802827, 0, -1),
}


def _cm(xyz):
    x, y, z = xyz
    return [100*x, -100*y, 100*(z-10)]


def _row(key, junction, kind, xyz, yaw, base, host, mast, square):
    angle = radians(yaw)
    return dict(id=key, junction=junction, kind=kind, xyz_cm=_cm(xyz), xyz=xyz,
                yaw=yaw, facing=[-sin(angle), -cos(angle)], base=base,
                base_cm=_cm(base), host=host, mast=mast, square=square)


def _square():
    ledger = json.loads((SQUARE / "installed.json").read_bytes())["actors"]
    rows = {r["id"]: r for r in json.loads((SQUARE / "character.json").read_bytes())["placements"]}
    junctions = {"L02_W_001": "J353165s", "S01_C_001": "J353047s",
                 "S01_W_001": "J353033e", "S01_P_001": "J353033e"}
    kinds = {"SM_Fred_SignalHead": "vehicle", "SM_Fred_WalkHead": "pedestrian",
             "SM_Fred_Countdown": "timer"}

    def pose(r):
        a, b, z = r["position"]
        xyz = [(-2*a+b) / sqrt(5), (-a-2*b) / sqrt(5), z]
        # UE Python Rotator exposes the angle as float32 in to_tuple().
        yaw, = unpack("<f", pack("<f", degrees(atan2(1, -2)) - r["yaw"]))
        obj = "/Game/Streetscape/{0}.{0}".format(r["mesh"])
        signature = [obj, _cm(xyz), [0., 0., yaw], [1., 1., 1.],
                     False, False, "Market Streets/" + r["folder"]]
        assert sha256(json.dumps(signature).encode()).hexdigest() == ledger[r["id"]], r["id"]
        return xyz, yaw

    for key, r in rows.items():
        if r["mesh"] not in kinds:
            continue
        base = r
        while "host" in base:
            base = rows[base["host"]]
        host = base["id"]
        yield _row(key, junctions[host], kinds[r["mesh"]], *pose(r), pose(base)[0],
                   host, base["mesh"] == "SM_Fred_SignalMast", True)


def _downtown():
    def en(a, b):
        return (2*a-b)/sqrt(5), (a+2*b)/sqrt(5)
    for folder in (BLOCKS, BLOCKS / "charles"):
        for r in json.loads((folder / "street.json").read_bytes())["fixtures"]:
            if isinstance(r, dict):
                key, kind, xy = r["id"], r["role"], r["xy"]
            else:
                key, kind, *xy = r
            if kind != "signal":
                continue
            junction, z, a, b = BASES[key]
            x, y = en(*xy)
            dx, dy = en(a, b)
            yaw = degrees(atan2(-dy, dx))
            for i, station in enumerate((4.95, 8.45)):
                xyz = [x + dx * station, y + dy * station, z + 5.95]
                yield _row(f"Street_{key}_Head{i}", junction, "vehicle", xyz,
                           yaw, [x, y, z], key, True, False)


def existing():
    """Facing points toward the intended viewer in EN. xyz_cm is the pivot."""
    rows = [*_square(), *_downtown()]
    assert len({r["id"] for r in rows}) == len(rows) == 19
    return rows
