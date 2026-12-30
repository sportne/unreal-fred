"""Check Charles planting against the current exterior, public and planting transfers."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from charles import buildings, plants, public, street, yards
from charles.plants import GRID, kit, np, require, sh

# isort: split
from blocks.plant_check import check_buffers


def obstacles():
    meshes = buildings.geometry()
    xyz = np.array(
        [
            tri
            for row in buildings.placements()
            for group in meshes[row["mesh"]].values()
            for tri, _, _ in group
        ],
        dtype="<f4",
    ) / [100, -100, 100]
    require(
        all(r["xyz_cm"] == [0, 0, -1000] for r in buildings.placements()),
        "Changed pivots",
    )
    doors = [
        public.kit.rect(
            np.array(p.origin[:2]),
            np.array([-p.n[1], p.n[0]]),
            np.array(p.n),
            p.w / 2 + 0.25,
            0,
            p.depth + 8,
        )
        for _, p in buildings.entrances()
    ]
    road = np.concatenate(
        [
            tris
            for name, tris in public.layers().items()
            if name in ("Road", "Curb", "Gutter", "Asphalt")
        ]
    )
    return sh.STRtree(kit.plan(xyz)), sh.STRtree(doors), sh.STRtree(kit.plan(road))


def hull(tris, z):
    low = tris[tris[:, :, 2].min(1) < z]
    return sh.convex_hull(sh.multipoints(low[:, :, :2].reshape(-1, 2)))


def main():
    rows, shapes = plants.build()
    json.dumps(rows, allow_nan=False)
    print(Counter(r["role"] for r in rows))
    for body in shapes.values():
        check_buffers(body)
    print(
        sum(len(v) for body in shapes.values() for v in body.values()), "new triangles"
    )
    walls, doors, road = obstacles()
    fixtures = sh.MultiPoint([[x, y] @ GRID for _, _, x, y in street.DATA["fixtures"]])
    original = np.fromfile(public.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    old = original[:, :2] / [100, -100]
    uv = old @ GRID.T
    retained = old[((uv > [-201, -121]) & (uv < [-100, 122])).all(1)]
    require(len(retained) == 0, "Recheck old stems")
    centers = sh.MultiPoint(old[((uv > [-220, -140]) & (uv < [-80, 142])).all(1)])
    clearances = {}

    def gap(name, kind, distance, minimum):
        require(distance > minimum, f"{name} {kind} {distance:.3f}")
        clearances[kind] = min(clearances.get(kind, (np.inf, "")), (distance, name))

    lawn = sh.union_all([area for _, area, _, _ in plants.lawns()])
    hard = sh.union_all([*street.walks().values(), *yards.yards().values()])
    print(round(lawn.area, 2), "square metres of lawn")
    require(
        abs(sum(spec[1].area for spec in plants.lawns()) - lawn.area) < 1e-6,
        "Overlapping lawns",
    )
    stems = sh.MultiPoint([[x, y] @ GRID for _, x, y, *_ in plants.DATA["trees"]])
    require(lawn.intersection(hard).area < 1e-6, "Grass on paving")
    for spec in plants.lawns():
        bed = plants.lawn(*spec)
        gap(bed.name, "lawn to wall", kit.distance(walls, bed.shape), 0.04)
        if bed.name == "FStrip":
            mulch = np.asarray([v for v, _, _ in bed.parts[kit.SOIL]], dtype="<f4")
            mulch = mulch / [100, -100, 100] + bed.xyz
            for row in bed.rows[:9]:
                pitch, yaw, roll = row["rotation"]
                frame = kit.basis(
                    {"pitch_deg": pitch, "yaw_deg": yaw, "roll_deg": roll}
                )
                pos = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
                feet = (kit.feet(row["mesh"]) * row["scale"]) @ frame + pos
                depth = kit._heights(mulch, feet[:, :2]) - feet[:, 2]
                require(((depth > 0) & (depth < 0.02)).all(), row["id"] + " mulch fit")
        for row in bed.rows:
            pitch, yaw, roll = row["rotation"]
            pos = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
            plant = kit.project(
                {
                    "xyz_m": pos,
                    "scale": row["scale"],
                    "pitch_deg": pitch,
                    "yaw_deg": yaw,
                    "roll_deg": roll,
                },
                kit.SIZE[row["mesh"]],
            )
            gap(row["id"], "plant to door approach", kit.distance(doors, plant), 0.05)
            gap(row["id"], "plant to new trunk", plant.distance(stems), 0.30)
            gap(row["id"], "plant to retained trunk", plant.distance(centers), 0.6)

    crowns = []
    for entry in plants.DATA["trees"]:
        name, u, v, _angle, sx, sy, sz, habit = entry
        bed = plants.tree(entry, {})
        _, raw, faces = plants.model(habit)
        row = bed.rows[0]
        frame = kit.basis(
            {"yaw_deg": row["rotation"][1], "pitch_deg": 0, "roll_deg": 0}
        )
        base = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
        xyz = (raw * [sx, -sy, sz]) @ frame + base
        tris = xyz[faces]
        if len(bed.rows) == 2:
            petals = np.array([tri for tri, _, _ in kit.blossoms()[kit.low.PALETTE]])
            tris = np.vstack([tris, (petals / 100 * row["scale"]) @ frame + base])
        crown = hull(tris, np.inf)
        gap(name, "crown to building", kit.distance(walls, crown), 0.15)
        gap(name, "crown to fixture center", fixtures.distance(crown), 0.35)
        gap(name, "crown to retained trunk", centers.distance(crown), 2.4)
        gap(name, "well to door approach", kit.distance(doors, bed.shape), 0.05)
        gap(
            name,
            "low branches to road",
            kit.distance(road, hull(tris, bed.xyz[2] + 4.90)),
            0.09,
        )
        for other in crowns:
            gap(name, "crown to crown", crown.distance(other), 0.2)
        crowns.append(crown)
        if name[:2] in street.OUT and len(name) == 4:
            opening = sh.Point(u, v).buffer(0.49)
            require(
                opening.within(sh.union_all(list(street.walks().values()))),
                name + " outside paved walk",
            )
            xy, along, out = street.frame(name, u, v)
            strip = public.kit.rect(xy, along, out, 0.82, -1.74, -0.54)
            gap(name, "walking strip to building", kit.distance(walls, strip), 0.01)
            walk = np.concatenate(
                [v for label, v in public.patch(xy, 2.2) if label in public.WALK]
            )
            cuts = sh.intersection(kit.plan(walk), strip)
            require(
                strip.difference(sh.union_all(cuts)).area < 1e-5, name + " off walk"
            )
            heights = kit._heights(walk, sh.get_coordinates(cuts))
            top = np.nanmax(heights) + public.kit.LIFT + 2.40
            gap(
                name,
                "walking strip to low branches",
                hull(tris, top).distance(strip),
                0.025,
            )
        else:
            require(lawn.contains(sh.Point(u, v).buffer(0.73)), name + " outside lawn")

    for label, (distance, name) in clearances.items():
        print(label, name, round(distance, 3), "m")


if __name__ == "__main__":
    main()
