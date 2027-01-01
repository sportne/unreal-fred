"""Check the R17 approach deck and clearance after probe, grade and site."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blocks"))
from expansion import hvchatham
from hanover.building_check import intersections, near
from r17.chatham import grounds as g
from r17.chatham.grounds import np, sh

ROOT = HERE.parents[3]
SAVED = ROOT / "Saved/R17Landmarks"


def local(xy):
    return (xy - g.ORIGIN) @ np.array([[g.A, g.B], [-g.B, g.A]])


def triangles(mesh):
    for mat in mesh:
        assert mat.startswith("/Game/")
        assert (ROOT / "Content" / (mat[6:] + ".uasset")).is_file()
    abc = np.array([q for faces in mesh.values() for q, _, _ in faces], "<f4")
    assert np.isfinite(abc).all()
    a, b, c = abc.transpose(1, 0, 2)
    assert np.linalg.norm(np.cross(b - a, c - a), axis=1).min() > 0.01
    assert len({tuple(sorted(map(tuple, t))) for t in abc}) == len(abc)
    xyz = abc * [0.01, -0.01, 0.01]
    xyz[:, :, :2] = local(xyz[:, :, :2])
    return xyz


def installed(plan):
    probe = json.loads((SAVED / "grade.json").read_bytes())
    (data,) = [
        np.array(t)
        for name, t in probe.items()
        if name.startswith("SM_WP_C321_terrain_block")
    ]
    data[:, :, :2] = local(data[:, :, :2])
    pieces = sh.polygons(data[:, :, :2])
    tested = sh.intersects(pieces, plan)
    delta = [abs(z - g.grade(x, y)) for x, y, z in data[tested].reshape(-1, 3)]
    outside = (plan - sh.union_all(pieces)).area
    print(
        "C321",
        tested.sum(),
        "triangles, max grade delta",
        round(max(delta), 6),
        "m, outside probe",
        round(outside, 3),
        "m²",
    )
    assert max(delta) < 0.001 and outside < 0.001
    trunks = []
    for component in json.loads((SAVED / "site.json").read_bytes()):
        if component["asset"].endswith("Cylinder.Cylinder"):
            for q in component["instances"].values():
                point = sh.Point(local(np.array(q[:2]) * [0.01, -0.01]))
                trunks.append((point, max(q[7:9]) * 0.5))
    gap = min(p.distance(plan) - r for p, r in trunks)
    print("tree clearance", round(gap, 3), "m")
    assert gap > 0.6
    return trunks, data


def first_rises(terrain, deck, surface, plan):
    """Use check.py's outer-tread stations with the actual surface at each toe."""
    exterior, panels = hvchatham.manor()
    visible, collision = triangles(exterior), triangles(hvchatham.collision())
    doors = [p for p in panels if p.mat == "HouseDoor"]
    assert len(doors) == 5
    for door in doors:
        label = door.indices[0]
        half_width, length = {
            "River": (3.474, 3.2),
            "Garden": (2.834, 2.4),
            "Hyphen": (0.887, 2.355),
        }[label]
        paved = 0
        rises = []
        for t in np.linspace(-0.95, 0.95, 35):
            run = length if label == "Hyphen" else length * np.sqrt(1 - t * t)
            approach, toe = [
                np.array(door.pt(half_width * t, 0, door.depth + run + d))
                for d in (0.05, -0.14)
            ]
            for pt in (approach, toe):
                pt[:2] = local(pt[:2])
            axis = [0, 0, 1]
            ground = max(intersections(terrain, approach, axis))
            hits = intersections(deck, approach, axis)
            finish = intersections(surface, approach, axis)
            assert (
                bool(len(hits))
                == bool(len(finish))
                == plan.covers(sh.Point(approach[:2]))
            )
            paved += bool(len(hits))
            floor = max(ground, max(hits, default=ground))
            face = max(ground, max(finish, default=ground))
            assert abs(floor - face) < 0.009
            for mesh, bottom in ((visible, face), (collision, floor)):
                tread = intersections(near(mesh, toe, 1.4), toe, axis)
                # The iron side rails are above the lowest tread.
                rise = max(h for h in tread if h < -0.4) - bottom
                rises.append(rise)
                assert 0.04 < rise < 0.24, (door.indices, t, rise)
        print(
            door.indices,
            "paved",
            paved,
            "of 35, first rises (m)",
            np.round(np.min(rises), 4),
            np.round(np.max(rises), 4),
        )


def verify():
    garden = g.Garden()
    garden.walks()
    deck = triangles(garden.solid)
    surface = triangles(garden.mesh)
    slate, brick = g.layout()
    plan = slate | brick
    trunks, terrain = installed(plan)
    # Compare the entire float32 deck with the walk plan, allowing a fraction
    # of a millimetre for casting the original EN centimetres to float.
    for title, mesh in [("deck", deck), ("surface", surface)]:
        top = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])[:, 2]
        up = mesh[top > 0]
        polys = sh.polygons(up[:, :, :2])
        actual = sh.union_all(polys, grid_size=0.00001)
        error = plan.symmetric_difference(actual)
        assert error.buffer(-0.00015).is_empty, title
        pts = np.unique(up.reshape(-1, 3), axis=0)
        heights = [z - g.grade(x, y) for x, y, z in pts]
        print(
            title,
            len(up),
            "upward faces, range mm",
            round(min(heights) * 1000, 2),
            round(max(heights) * 1000, 2),
        )
        assert min(heights) > 0.0138 and max(heights) < 0.0222
    garden.gates()
    garden.pergola()
    garden.plants()
    visual, solid = triangles(garden.mesh), triangles(garden.solid)
    print(len(visual), "visible,", len(solid), "solid")
    # Clear the whole 1 m ribbon on the two axes, by both wings, across the
    # rear garden, through the service gate and to the foot of each stair.
    paths = [
        [(0, -30.4), (0, -3.24)],
        [(0, 81.99), (0, 10.12)],
        [(-30, g.RIVER), (30, g.RIVER)],
        [(-30, g.CROSS), (30, g.CROSS)],
        [(-30, 82), (30, 82)],
        [(14.65, 9.57), (14.65, g.CROSS)],
        g.PARKING,
    ]
    for s in [-1, 1]:
        paths.extend(
            [
                [(30 * s, g.RIVER), (30 * s, 82)],
                [(s * 13.525, g.RIVER), (s * 13.525, -1.90)],
            ]
        )
    lines = sh.MultiLineString(paths)
    assert plan.buffer(0.0001).covers(lines.buffer(0.5, cap_style="flat"))
    fixed = sh.linestrings(solid[len(deck) :, :, :2])
    clearance = sh.distance(lines, fixed).min()
    print("closest obstacle to centerline", round(clearance, 3), "m")
    assert clearance > 0.5
    gap = min(sh.distance(p, fixed).min() - r for p, r in trunks)
    print("tree clearance at fixed obstacles", round(gap, 3), "m")
    assert gap > 0
    first_rises(terrain, deck, surface, plan)


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Checks require assertions")
    verify()
