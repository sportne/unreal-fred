"""South Hanover verge. Identity pins and measurements in the VGIN 353361 frame."""
from hashlib import sha256
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/R16/bankCheck"
BASE = "/Game/World/Regional/CityBlocks/"
SLAB = "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab"
TAG = "R16_Hanover"
# Pivots in local east and north metres. Preserve the original asset names.
PINS = {
    "X96Y102": dict(
        pivot=(-875, -625), slot=5, count=16105, drop=68, area=206.39989,
        original="d2d6dc5a41265ed0153c9b568916814df091c2f89630b49ce68dcf82ae4276ae",
        city="db15d0a3cdcba0524c7a61314cbac3a3d4e50481252dd816adaaa2319f3b5afd",
        settings="a67da6adf5024ac88b8aec1fc957aa5e8e23091a40657da6a38c9573aa4d33c1",
        source="6fdb9dff9772b3265abc30a7cef278db499417c08ed1e97f555879433c1aafee",
        render="522717fb41ecb29b0e080304047e798dafb50abe50649e81b0e38d25616ebb16",
    ),
    "X96Y103": dict(
        pivot=(-875, -875), slot=4, count=4309, drop=64, area=180.85641,
        original="1d04b4ef73ca85b63a87da153ca67abdf0c82f325c3c1b748111540c7aaa2e07",
        city="c1f7f6dd7ae9f042fa9a88d2db2eeef87eda9e14b8de603ac6522f84f6f17793",
        settings="0564cb43f46de8bc24a462f100b4f3b61f19e7ebd72a2dc1be573a41d9ef7514",
        source="1b05f88e74e561f1573bb76952e3ba452f28e2c1ecafffc3fc29010a03add190",
        render="8b2f5038e30521e85d5fad4bd84c4690eaadeb6fcfda565a5cc783e32d8aad72",
    ),
}


def path(cell):
    return BASE + "SM_" + cell + "_Surface00_" + PINS[cell]["city"][:12]


def package(cell):
    return ROOT / "Content" / (path(cell)[6:] + ".uasset")


def station(east, north):
    # Use the first straight even beyond its end. The deviation at 120 m is 5 mm.
    dx, dy = east + 825.8965087968178, north + 720.8714101790843
    a, b = -77.4639273156057, -28.7856648935102
    length = math.hypot(a, b)
    return (dx*a + dy*b)/length, (dy*a - dx*b)/length


def inside(s, w):
    # Follow existing diagonal edges at Sunken and at the uphill curb return.
    return (5.09 < w < 8.43 and
            2.6009 + (w - 5.10)*.9741/3.31 < s <
            120.4095 - max(w - 7.3542, 0)*2.012/1.06)


def selection(pin, rows):
    east, north = pin["pivot"]
    drops = []
    area = 0.
    for i, (slot, corners) in enumerate(rows):
        if slot != pin["slot"]:
            continue
        x, y = (sum(c[j] for c in corners)/300 for j in (0, 1))
        if not inside(*station(east+x, north-y)):
            continue
        a, b, c = corners
        area += abs((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]))/20000
        drops.append(i)
    assert len(drops) == pin["drop"] and abs(area-pin["area"]) < .0001, (len(drops), area)
    return set(drops)


def signature(rows):
    """Sorted faces, oriented corners, material IDs, XYZ, UV0–2 and normals."""
    def pack(slot, corners):
        v = [struct.pack("<12f", *corner) for corner in corners]
        return bytes([slot]) + min(b"".join(v[i:]+v[:i]) for i in range(3))
    return sha256(b"".join(sorted(pack(*r) for r in rows))).hexdigest()
