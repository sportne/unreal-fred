"""Desktop transfer for the three existing non-spatial C1 owners.

Keep the render and collision pivots of all three actors. Do not add another
ground layer to the continuous regional and 3M4 walking collision. The five
Sophia aprons alone rise far enough above the curb to need walkable faces.
"""
import math
import sys
from collections import Counter, defaultdict

import downtown as d

sys.path.insert(0, str(d.HERE.parent))
from blocks import buildings as b, plants, street, yards
from streetscene import lowplants

np = plants.np
# Host each block's independent streetscape with a retained shell on that block.
HOST = {"A": b.HIDE[2], "B": b.HIDE[1], "C": b.HIDE[0]}
# 4A pedestrian proxy dimensions in cm. Fittings, shoe and signal arms ride
# with their host. None require another barrier at walking height.
POSTS = {"lamp": (11, 210), "bin": (28.5, 73.3), "pole": (16.5, 220),
         "signal": (22, 210), "sign": (3.1, 256)}
PAVING = {"road surface", "brick walk", "concrete walk", "parking paving",
          "parking service", "parking station", "curb apron"}


def encode(faces):
    data = np.concatenate(tuple(map(np.asarray, zip(*faces))), axis=2).astype("<f4")
    assert data.shape == (len(faces), 3, 8) and np.isfinite(data).all()
    return data


def mesh(plan, key, groups, hidden=False):
    assert key.isidentifier() and key not in plan["meshes"] and groups
    slots, n, raw = [], 0, bytearray()
    for mat, faces in sorted(groups.items()):
        data = encode(faces)
        xyz = data[:, :, :3]
        areas = np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1)
        # A retained C1 neighbor has one collinear face. The original mesh
        # kept it and we preserve its corners, material and section.
        if (areas < 1e-6).any():
            assert key in ("A_Base", "A_Shell") and (areas == 0).sum() == 1, key
        raw.extend(data.tobytes())
        slots.append([mat, len(faces)])
        n += len(faces)
        plan["stock"].add(mat)
    path = d.OUT / (key + ".bin")
    assert path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1)
    path.write_bytes(raw)
    plan["meshes"][key] = dict(slots=slots, triangles=n, sha=d.digest(raw), hidden=hidden)


def merge(out, groups):
    for mat, faces in groups.items():
        out[mat].extend(faces)


def triangles(groups):
    for faces in groups.values():
        for xyz, _, _ in faces:
            yield xyz


def record(plan, row, owner):
    assert row["id"] not in plan["placements"] and owner in plan["actors"]
    for key in ("xyz_cm", "scale", "rotation"):
        assert len(row[key]) == 3 and all(map(math.isfinite, row[key]))
    assert min(row["scale"]) > 0
    plan["placements"][row["id"]] = dict(row, owner=owner)


def group(plan, owner, tag, shape, ids, distance=0, shadow=True):
    components = plan["actors"][owner]["groups"]
    assert tag not in components
    components[tag] = dict(mesh=shape, ids=ids, distance=distance, shadow=shadow)


def split(key, faces, reviewed):
    """Seal glass at the original cap. Keep the visible 57 shop interiors behind it."""
    if key not in b.TARGETS:
        return reviewed, {}, list(triangles(reviewed))
    cases, trim = defaultdict(list), defaultdict(list)
    shell = b.detail(key, faces, fittings=trim, showcases=cases)
    solid = list(triangles(shell))
    displays = b.DISPLAYS.get(int(key[5:]), {})
    for p in b.panels(faces):
        if p.indices[0] in displays:
            solid.extend(tuple(map(b.ue, faces[i][1])) for i in p.indices)
    full = defaultdict(list, shell)
    merge(full, cases)
    # Compare all corners, winding, UVs, colors and multiplicity to the trial.
    assert reviewed.keys() == full.keys() | trim.keys()
    for mat, values in reviewed.items():
        assert Counter(values) == Counter(full.get(mat, []) + trim.get(mat, [])), (key, mat)
    return full, trim, solid


def buildings(plan):
    old = d.read(d.ROLL / "R1/actors.json")
    reference = b.geometry()
    for block, owner in HOST.items():
        prior = old[owner]
        assert prior["pos"] == d.PIVOT and not prior["spatial"] and prior["profile"] == "BlockAll"
        plan["actors"][owner] = dict(original=prior["mesh"], triangles=prior["tri"],
                                    slots=prior["materials"], ids=[], groups={}, root=block + "_Base")
        base, fittings, shell = defaultdict(list), defaultdict(list), []
        for row in b.placements():
            key = "VGIN:" + row["id"].split("_")[1]
            batch, faces = b.sources()[key]
            if batch != owner:
                continue
            record(plan, row, owner)
            plan["actors"][owner]["ids"].append(key)
            visible, trim, solid = split(key, faces, reference[row["mesh"]])
            merge(base, visible)
            merge(fittings, trim)
            shell.extend(solid)
        mesh(plan, block + "_Base", base)
        mesh(plan, block + "_Trim", fittings)
        group(plan, owner, "DT_Trim", block + "_Trim", [], distance=42000)
        collision(plan, owner, block, "Shell", shell)
    assert len(plan["placements"]) == 20


def collision(plan, owner, block, kind, coords):
    key = block + "_" + kind
    faces = [(xyz, b.DEFAULT, b.PIGMENT) for xyz in coords]
    mesh(plan, key, {street.CONCRETE: faces}, hidden=True)
    group(plan, owner, "DT_" + kind, key, [], shadow=False)


def prism(row):
    """Low-cost closed barriers at posts, the rack, bins and street-tree trunks."""
    role = row["role"]
    if role == "rack":
        # Wave uprights and bends guard the full span, including both buried feet.
        ring = [(-3, -89), (3, -89), (3, 0), (-3, 0)]
        height = 82
    else:
        if role == "street tree":
            radius = 18.5 if row["mesh"].endswith("BroadTree") else 12
            radius, height = radius * row["scale"][0], 210
        else:
            radius, height = POSTS[role]
        ring = [(radius * math.cos(i * math.tau / 16), radius * math.sin(i * math.tau / 16))
                for i in range(16)]
    yaw = math.radians(row["rotation"][1])
    c, s = math.cos(yaw), math.sin(yaw)
    origin = np.array(row["xyz_cm"]) - d.PIVOT
    lo, hi = [[origin + [c*x - s*y, s*x + c*y, z] for x, y in ring] for z in (-3, height)]
    # Clockwise front faces in UE coordinates.
    for i in range(len(ring)):
        yield lo[i-1], hi[i-1], hi[i]
        yield lo[i-1], hi[i], lo[i]
    for i in range(2, len(ring)):
        yield lo[0], lo[i-1], lo[i]
        yield hi[0], hi[i], hi[i-1]


def streetscape(plan):
    props, solid = defaultdict(list), defaultdict(list)
    for module in (street, plants, yards):
        geometry = module.geometry()
        for row in module.placements():
            key, path, role = row["id"], row["mesh"], row["role"]
            block = key.split("_")[1][0]
            owner = HOST[block]
            record(plan, row, owner)
            if role in POSTS or role in ("street tree", "rack"):
                solid[block].extend(prism(row))
            elif role == "curb apron" or key == "Plant_A_Amelia":
                # Fence only, leave the bed, loam and path visual. A concrete
                # bevel bridges the existing step without another full sidewalk.
                mat = street.CONCRETE if role == "curb apron" else lowplants.PALETTE
                offset = np.array(row["xyz_cm"]) - d.PIVOT
                solid[block].extend(offset + tri for tri, _, _ in geometry[path][mat])
            if path in lowplants.SIZES_CM or path in geometry:
                shape = path.split("/")[-1].removeprefix("SM_")
                if shape not in plan["meshes"]:
                    parts = lowplants.geometry(path) if path in lowplants.SIZES_CM else geometry[path]
                    mesh(plan, shape, parts)
            else:
                shape = path
                plan["stock"].add(path)
            # Long enough to cover the matched aerial poses. Furniture and
            # foliage can fall away well before the 1 km building grid limit.
            distance = (120000 if role in PAVING else 62000 if role == "street tree" else
                        32000 if role in {"low planting", "flowering crown"} else 45000)
            shadow = role not in PAVING | {"crossing", "parking paint", "planting surface"}
            props[owner, shape, distance, shadow or key == "Plant_A_Amelia"].append(key)
    for (owner, shape, distance, shadow), ids in props.items():
        tag = "DT_" + shape.split("/")[-1]
        group(plan, owner, tag, shape, ids, distance, shadow)
    for block, owner in HOST.items():
        collision(plan, owner, block, "Street", solid[block])


def prepare():
    plan = dict(actors={}, placements={}, meshes={}, stock=set(), houses=d.sha(d.HOUSES))
    buildings(plan)
    streetscape(plan)
    rows = plan["placements"]
    assert len(rows) == 288
    assert Counter(r["role"] for r in rows.values())["street tree"] == 35
    assert sum(r["role"] in POSTS or r["role"] == "rack" for r in rows.values()) == 46
    staged = [key for a in plan["actors"].values() for g in a["groups"].values() for key in g["ids"]]
    assert Counter(staged) == Counter(k for k in rows if not k.startswith("Building_"))
    houses = d.read(d.HOUSES)
    assert len(houses) == 134 and not set(b.sources()).intersection(
        q for h in houses.values() for q in h["owners"]
    )
    plan["stock"] = sorted(plan["stock"])
    pins = d.pins()
    for path in plan["stock"]:
        assert d.filename(path) in pins or path == lowplants.PALETTE, path
    d.write(d.OUT / "inputs.json", plan)
    print("Downtown:", len(rows), "placements,", len(plan["meshes"]), "assets,",
          sum(x["triangles"] for x in plan["meshes"].values()), "triangles including collision")
