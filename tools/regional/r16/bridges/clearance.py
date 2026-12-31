"""R8g coarse ground at the Blue & Gray crossing over the rail corridor.

The coarse grid took heights from the highway deck across a hole in the
terrain. Restore clearance under the C308/C314 rail grade. The imported
source surface, detailed ground, highway, tracks and collision stay intact.
"""

from hashlib import sha256
from math import hypot
from pathlib import Path
from struct import pack

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Saved/R16/Bridges/Clearance"
LABEL = "R8gDistant_C314_150_150"
PATH = "/Game/RegionalBatches/R8g/" + LABEL
ACTOR = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/8/ZG/N7DBQXMKCT6K41QY1W5DUN"
ORIGINAL = "cd91b0d7e7588f293f742f1d28f5cc20978012f47db89e94931940a871ee9149"
INSTALLED = "917d4fa887676db72cac9b62f08016acf7bbe5e4d3e6d333d3d49c720adcb1c8"
UNCHANGED = {
    ACTOR: "582c7e163a1c4c92a1e57cce5a72101f2a0a56a7f8b1396798614c4476aeaedb",
    "/Game/World/C3/C308/Meshes/SM_WP_C308_rail_block_dbfa6c1cfd4c6a35":
        "2dd23a0c4e5eac7711232ac4ec237363d19529ec42f6b872ecce83f906df33e2",
    "/Game/World/C3/C314/Meshes/SM_WP_C314_rail_block_10a4e0d64427527f":
        "c8d1e5f831b26564aa87c487169bbef7cc5c79c20043d744c920330cb23a728f",
}
BEFORE = "28de10e72bf271fbffed136dca1073c655db1104fddd28ff0d047f32fc4781fb"
AFTER = "99171024a04742d83a213d59ab290dd5c7b24316272693839600506777d56734"

# NAVD88 cm on the 10 m lattice. clearance_test.py derives these from both
# published rail meshes and tests the full piecewise linear intersection.
HEIGHTS = {
    (183,154): 1799.2, (183,155): 1819.1, (183,156): 1818.9, (183,157): 1821.7,
    (184,154): 1850.7, (184,155): 1865.2, (184,156): 1867.8, (184,157): 1869.8,
    (184,158): 1876.7, (184,159): 1886.8, (184,160): 1896.7, (184,161): 1903.4,
    (184,162): 1910.3,
    (185,154): 1834.2, (185,155): 1859.2, (185,156): 1853.5, (185,157): 1860.0,
    (185,159): 1854.1, (185,160): 1860.2, (185,161): 1875.2, (185,162): 1881.2,
}
GRID = [(i,j) for i in range(150,201) for j in range(150,201)]
FACES = [face for i,j in GRID if i<200 and j<200 for face in (
    ((i,j),(i,j+1),(i+1,j)), ((i,j+1),(i+1,j+1),(i+1,j)))]


def package(path):
    assert path in UNCHANGED or path == PATH
    f = ROOT / "Content" / (path[6:]+".uasset")
    assert f.resolve() == f and f.stat().st_nlink == 1
    return f


def signature(z):
    assert z.keys() == set(GRID)
    return sha256(pack("<2601f", *(z[k] for k in GRID))).hexdigest()


def normal(z,i,j):
    dx, dy = z[i-1,j]-z[i+1,j], z[i,j-1]-z[i,j+1]
    length = hypot(dx,dy,2000)
    return dx/length, dy/length, 2000/length


def correct(z,normals):
    assert signature(z) == BEFORE
    assert all(z[k] > v for k,v in HEIGHTS.items())
    z.update(HEIGHTS)
    assert signature(z) == AFTER
    for i,j in HEIGHTS:
        for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
            normals[a,b] = normal(z,a,b)
