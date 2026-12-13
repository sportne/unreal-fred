"""Lay reusable textures onto the unchanged 3G hardscape.

Run python tools/phase3f/square.py first, then python tools/phase3h/build.py.
All positions are east, north, NAVD88 metres. Only UV seams split vertices.
3G sets the grades from the Dec 2022 USGS 3DEP survey and VGIN block (CC0).
Paving layout is estimated from the museum photos and Billy Wilson's Oct 2022
views, for visual comparison only. No photographs enter the transfer.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Saved/phase3f/site/square.json"
PILOT = ROOT / "Art/MarketSquare-2B.json"
OUT = ROOT / "Saved/phase3h/site"
FINISH = {
    "SM_MarketPanels": "Panel", "SM_MarketSoil": "Soil",
    "SM_MarketFloor": "Cobble", "SM_ChurchCobbles": "Cobble",
    "SM_MarketLanding": "Brick", "SM_MarketTiers": "Brick",
    "SM_ChurchThreshold": "Brick", "SM_WilliamBeds": "Brick",
    "SM_Square": "Walk", "SM_Stairs_Terrace": "Stone",
    "SM_MarketUpperSteps": "Stone", "SM_ChurchPassage": "Stone",
    "SM_Stairs_North": "Stone",
}


def local(e, n, z):
    return (-2*e-n)/math.sqrt(5), (e-2*n)/math.sqrt(5), z


def normal(a, b, c):
    x, y, z = (i-j for i, j in zip(b, a))
    u, v, w = (i-j for i, j in zip(c, a))
    return y*w-z*v, z*u-x*w, x*v-y*u


def panel_mapping(study, x, y):
    # A single continuous double-border tile spans the rim and soil meshes
    # at each tree. The other 20 cells run the herringbone down the court.
    i, = [i for i, (l, r) in enumerate(study["rows"]) if l < x < r]
    j, = [j for j, (l, r) in enumerate(study["cols"]) if l < y < r]
    x0, y0 = sum(study["rows"][i])/2, sum(study["cols"][j])/2
    side = 2.61
    sign = -1 if ("0110100", "1001011", "0101101", "1010010")[i][j] == "1" else 1

    def project(u, v, z):
        if j in (0, 6):
            a, b = .5+sign*(u-x0)/side, .5-sign*(v-y0)/side
        else:
            a, b = .5-sign*(v-y0)/side, .5-sign*(u-x0)/side
        assert -.00001 < min(a,b) and max(a,b) < 1.00001, (a,b)
        # Snap projected borders exactly to the texture edges.
        return tuple(max(0., min(1., t)) for t in (a,b))

    return project, (i, j, sign)


def upright_axis(n):
    # Positive texture X goes to the viewer's right on a vertical face.
    if abs(n[0]) > abs(n[1]):
        return lambda u,v: math.copysign(1., n[0])*(v-43.7)
    return lambda u,v: -math.copysign(1., n[1])*(u-55.2)


def brick(name, x, y, n, horizontal):
    # One 12 x 24 running bond tile. 20 by 8 cm exposed on risers and
    # 20 by 10 cm on top. The central bench is six courses per rise.
    if not horizontal:
        across = upright_axis(n)
        return lambda u,v,z: (across(u,v)/2.4, (14.72-z)/1.92)
    if name == "SM_MarketTiers":
        if x > 70.25 and 37.1 < y < 49:
            return lambda u,v,z: ((43.7-v)/2.4, (70.87-u)/2.4)
        if x < 55.6:
            return lambda u,v,z: ((43.7-v)/2.4, (55.6-u)/2.4)
        # Narrow rowlock bands cross the flights. Long axis runs uphill.
        return lambda u,v,z: ((u-70.87)/2.4, (43.7-v)/2.4)
    sign = math.copysign(1., n[2])  # The closed planters also have undersides.
    return lambda u,v,z: (sign*(43.7-v)/2.4, (77.225-u)/2.4)


def stone(name, x, z, n, horizontal):
    # Match each tread to one row of the 8-row slab texture, even where
    # greybox triangles subdivide it. Face joints line up with the tread.
    if name == "SM_Stairs_Terrace":
        first, base, rise, depth = 70.25, 14.72, .16, .31
        group = math.floor((x-first+.0001)/1.05)
        first += group*(1.05-3*depth)
    elif name == "SM_MarketUpperSteps":
        first, base, rise, depth = 75.72, 16.16, .195, .43
    elif name == "SM_ChurchPassage":
        first, base, rise, depth = 83.35, 16.96, .17, .34
    else:
        first, base, rise, depth = 86.5+2/11, 16.86, .16, 4/11
    if horizontal:
        return lambda u,v,h: ((43.7-v)/3.6, (first-u)/(8*depth))
    across = upright_axis(n)
    row = math.floor((z-base)/rise)
    top = base+(row+1)*rise
    return lambda u,v,h: (across(u,v)/3.6, (-row-1+(top-h)/.31)/8)


def unwrap(mesh, study):
    name = mesh["name"]
    finish = FINISH[name]
    points = [local(*p) for p in mesh["vertices"]]
    ids, vertices, uv0, faces, areas = {}, [], [], [], Counter()
    slots = []
    materials = ["MS_"+finish]
    if finish == "Panel":
        materials.append("MS_Soil")
    bounds = [math.inf, 0.]
    for tri in mesh["faces"]:
        p = [points[i] for i in tri]
        x, y, z = (sum(row)/3 for row in zip(*p))
        n = normal(*p)
        horizontal = abs(n[2]) > max(abs(n[0]), abs(n[1]))
        slot = 0
        if finish in ("Panel", "Soil"):
            project, cell = panel_mapping(study,x,y)
            areas[cell] += n[2]/2
            if cell[1] in (0,6):
                slot = int(finish=="Panel")
        elif finish == "Cobble":
            project = lambda u,v,h: ((u-56.365)/2.79, (55.625-v)/2.79)
        elif finish == "Walk":
            project = lambda u,v,h: ((u-55.2)/4, (57.3-v)/4)
        elif finish == "Brick":
            project = brick(name,x,y,n,horizontal)
        else:
            project = stone(name,x,z,n,horizontal)
        uv = [tuple(round(q,8) for q in project(*v)) for v in p]
        a, b, c = uv
        det = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        density = abs(det)/math.hypot(*n)
        assert det < 0 and .04 < density < .5, (name,tri,p,det,density)
        bounds = [min(bounds[0],density), max(bounds[1],density)]
        face = []
        for index, tex in zip(tri,uv):
            key = index, tex
            if key not in ids:
                ids[key] = len(vertices)
                vertices.append(mesh["vertices"][index])
                uv0.append(tex)
            face.append(ids[key])
        faces.append(face)
        slots.append(slot)
        assert [vertices[i] for i in face] == [mesh["vertices"][i] for i in tri]
    if finish == "Panel":
        assert len(areas)==28 and {k[2] for k in areas}=={-1,1}
        for (i,j,_), area in areas.items():
            # Corrected G4 seating overlaps only 20 cm of its brick edge.
            expected = 2.61**2 - (1.90**2 if j in (0,6) else 0)
            if i==3 and j==6:
                expected -= .20*2.61
            assert abs(area-expected)<.0002, (i,j,area,expected)
    if finish == "Soil":
        assert len(areas)==8 and all(abs(a-1.90**2)<.0002 for a in areas.values())
    assert set(slots)==set(range(len(materials)))
    record = dict(name=name, vertices=vertices, uv0=uv0, faces=faces, slots=slots,
                  materials=materials, collision=mesh["collision"])
    return record, dict(name=name, material=finish, triangles=len(faces), vertices=len(vertices),
                        triangles_by_material={m:slots.count(i) for i,m in enumerate(materials)},
                        source_vertices=len(points), uv_area_per_m2=bounds, cells=len(areas))


def main():
    payload = SOURCE.read_bytes()
    site = json.loads(payload)
    pilot = PILOT.read_bytes()
    assert hashlib.sha256(pilot).hexdigest() == site["source_sha256"]
    assert site["study"]["release"] == "3G" and site["zero_navd88_m"] == 10
    originals = {r["name"]:r for r in json.loads(pilot)["meshes"]}
    originals.update({r["name"]:r for r in site["meshes"]})
    meshes, results = [], []
    for name in FINISH:
        record, result = unwrap(originals[name], site["study"])
        meshes.append(record)
        results.append(result)
    # World-space shared edges use identical UVs despite the mesh split.
    panels, soil = meshes[:2]
    rim = dict(zip(map(tuple,panels["vertices"]),panels["uv0"]))
    joints = [uv==rim[tuple(xyz)] for xyz,uv in zip(soil["vertices"],soil["uv0"]) if tuple(xyz) in rim]
    assert len(joints)>=32 and all(joints)
    assert all(max(abs(a-.5),abs(b-.5)) <= .95/2.61+.00001 for a,b in soil["uv0"])
    transfer = dict(meshes=meshes, materials=sorted({"MS_"+f for f in FINISH.values()}),
                    source_sha256=hashlib.sha256(payload).hexdigest(), zero_navd88_m=10)
    OUT.mkdir(exist_ok=True,parents=True)
    raw = json.dumps(transfer, separators=(",",":"), allow_nan=False).encode()
    report = dict(meshes=results, source_sha256=transfer["source_sha256"],
                  transfer_sha256=hashlib.sha256(raw).hexdigest(), sections=sum(len(r["materials"]) for r in meshes),
                  continuous_soil_seam_vertices=len(joints), paved_cells=20, bordered_wells=8,
                  triangles=sum(len(m["faces"]) for m in meshes), geometry_unchanged=True)
    (OUT / "hardscape.json").write_bytes(raw)
    (OUT / "validation.json").write_text(json.dumps(report, indent=2))
    print(report["triangles"], "unchanged triangles and", report["sections"], "sections.")


if __name__ == "__main__":
    main()
