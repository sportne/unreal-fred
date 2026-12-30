"""Offline garden checks. Supply block labels, e.g. test_enrich.py HI JA JC."""

import json
import sys
from collections import Counter
from importlib import import_module
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from expansion import amenities, enrich, furnish
else:
    from . import amenities, enrich, furnish

GRID, kit, np, sh = enrich.GRID, enrich.kit, enrich.np, enrich.sh


def test_policy():
    plan = enrich.PLAN
    codes = {(p.name[:-11] or "H").upper() for p in enrich.HERE.glob("*plants.json")}
    active = " ".join(plan["entrances"].values()).split()
    held = " ".join(plan["hold"].values()).split()
    assert len(codes) == 271
    assert Counter(active + held) == Counter(codes)
    assert set(plan["islands"].split()) <= set(active)
    # A "well" is a cut in paving. The school infield uses the same
    # operation as the two turning circles. Keep it out of the island pass.
    assert {"HS", "GX"}.isdisjoint(plan["islands"].split())
    for section in ("trees", "groups", "keep", "front_gardens", "hedge_offsets_m"):
        assert plan[section].keys() <= set(active)
    for gardens in plan["front_gardens"].values():
        assert all(k.startswith("VGIN:") for k in gardens)
        assert set(gardens.values()) <= {"open", "specimen", "box"}
    for code in held:
        assert enrich.apply(code, None, None, []) == ([], {}, set())
    for code in active:
        keys = [r[0] for s in ("trees", "groups") for r in plan[s].get(code, [])]
        assert len(keys) == len(set(keys)), code


def load(code):
    prefix = enrich.__package__ + "." + code.lower()
    site, plants = (import_module(prefix + suffix) for suffix in ("public", "plants"))
    original = site.placements() + plants.placements()
    more, _, drop = furnish.apply(code, site, plants, original)
    rows = [r for r in original if r["id"] not in drop] + more
    added, fixtures, drop = amenities.apply(code, site, plants, rows)
    assert not drop
    return site, plants, rows + added, fixtures


def check_front_gardens(code, fronts, ids):
    doors = [(k, d) for k, d in fronts.entrances() if d.w <= 1.9]
    low = enrich.low
    expected = {
        "open": Counter(),
        "specimen": Counter({low.SHRUB: 1, low.CLUMP: 2}),
        "box": Counter({low.HEDGE: 2, low.CLUMP: 3}),
    }
    for key, style in enrich.PLAN["front_gardens"][code].items():
        prefix = f"Enrich_{code}_Walk_{key.removeprefix('VGIN:')}_"
        groups = {prefix + "_".join(map(str, d.indices)) for k, d in doors if k == key}
        assert groups, (code, key, "no eligible entrance")
        bed = {n: r["mesh"] for n, r in ids.items() if n.startswith(prefix)}
        assert Counter(bed.values()) == expected[style], (code, key, style, bed)
        if bed:
            used = {n.rsplit("_", 1)[0] for n in bed}
            assert len(used) == 1 and used <= groups, (code, key, used)


def check(code, conflict=False):
    site, plants, original, fixtures = load(code)
    before = json.dumps(original, allow_nan=False)
    rows, shapes, drop = enrich.apply(
        code, site, plants, original, extra_fixtures=fixtures
    )
    if fixtures:
        assert fixtures.keys().isdisjoint(site.geometry())
    assert not drop and before == json.dumps(original, allow_nan=False)
    assert not set(shapes) - {r["mesh"] for r in rows}
    json.dumps(rows, allow_nan=False)
    ids = {r["id"]: r for r in rows}
    assert len(ids) == len(rows)
    for name in enrich.PLAN["hedge_offsets_m"].get(code, {}):
        assert ids[f"Enrich_{code}_{name}_0"]["mesh"] == enrich.low.HEDGE
    if not rows:
        assert code not in enrich.PLAN["front_gardens"], code
        return Counter()
    # Probe every stem base on the exported sod and check the visible extent
    # against the actual hardscape, including the latest furniture.
    grass = sh.union_all([area for _, area, *_ in plants.lawns()])
    hard = [*site.walks().values(), *site.yards().values()]
    for layer in ("Curb", "Gutter", "Road", "Asphalt"):
        hard.extend(site.footprints(layer))
    fronts = import_module(f"{enrich.__package__}.{code.lower()}fronts")
    if code in enrich.PLAN["front_gardens"]:
        check_front_gardens(code, fronts, ids)
    for _, door in fronts.entrances():
        origin = np.asarray(door.origin[:2])
        reach = origin + np.asarray(door.n) * (8 + door.depth)
        path = sh.LineString(np.array([origin, reach]) @ GRID.T)
        hard.append(path.buffer(door.w / 2 + 0.25, cap_style="flat"))
    hard.extend(sh.box(*r) for r in enrich.PLAN["keep"].get(code, []))
    if code == "HS":
        hard.append(sh.Point(-631.92, 1509.61).buffer(6.7))
        hard.append(sh.box(-1314, 415, -1276, 481))
    hard = sh.STRtree(hard)
    world = enrich.grade(original, plants.geometry())
    bodies = []
    depths, roots_by_actor = [], []
    for name, row in ids.items():
        assert name.startswith("Enrich_" + code + "_") and row["evidence"].startswith(
            "Proposed "
        )
        assert min(row["scale"]) > 0
        if row["role"] == "flowering crown":
            tree = ids[name.removesuffix("_flower") + "_tree"]
            assert all(tree[k] == row[k] for k in ("xyz_cm", "scale", "rotation"))
            assert row["mesh"] in shapes
            continue
        xyz = enrich.location(row)
        pitch, yaw, roll = row["rotation"]
        frame = kit.basis({"yaw_deg": yaw, "pitch_deg": pitch, "roll_deg": roll})
        if row["role"] == "low planting":
            extent = enrich.outline(row)
            local = kit.feet(row["mesh"])
            limit = 0.05
        else:
            assert row["role"] == "street tree"
            habit = next(
                t[3]
                for t in enrich.PLAN["trees"][code]
                if name.endswith("_" + t[0] + "_tree")
            )
            mesh, raw, _ = enrich.shared.model(habit)
            assert mesh == row["mesh"]
            local = raw[raw[:, 2] < -0.055] * [1, -1, 1]
            reach = enrich.width(habit) * max(row["scale"][:2])
            extent = sh.Point(xyz[:2] @ GRID.T).buffer(reach)
            limit = 0.17
        assert grass.contains(extent) and not enrich.near(hard, extent, 0.1), name
        assert not enrich.near(enrich.retained(), extent, 0.6), name
        bodies.append(extent)
        roots = (local * row["scale"]) @ frame + xyz
        depths.extend([limit] * len(roots))
        roots_by_actor.append(roots)
    row_points = np.vstack(roots_by_actor)
    depth = kit._heights(world, row_points[:, :2]) - row_points[:, 2]
    assert np.all((depth > 0) & (depth < depths)), code
    index = sh.STRtree(bodies)
    for row in original:
        if row["id"].startswith("Furniture_"):
            center = sh.Point(enrich.location(row)[:2] @ GRID.T)
            assert not enrich.near(index, center, row["radius_m"] + 0.4), row["id"]
    if code == "JC":
        # The real rail clears these plants. Move one post onto a stem, leaving
        # the fence pivot well away so only its mesh can veto this proposal.
        fence = next(r for r in original if r["role"] == "pool fence")
        plant = next(r for r in rows if r["role"] == "low planting")
        cap_triangle, _, _ = fixtures[fence["mesh"]][amenities.CAP][0]
        cap = cap_triangle[0]
        assert np.linalg.norm(cap[:2]) > 500
        moved = dict(fence, xyz_cm=(np.array(plant["xyz_cm"]) - cap).tolist())
        trial = [moved if r is fence else r for r in original]
        assert rows == enrich.apply(code, site, plants, trial)[0]
        changed, _, _ = enrich.apply(code, site, plants, trial, extra_fixtures=fixtures)
        assert plant not in changed
    if conflict:
        repeat, _, _ = enrich.apply(code, site, plants, original, extra_fixtures=fixtures)
        assert rows == repeat
        first = rows[0]
        bench = dict(
            first,
            id="Furniture_" + code + "_Conflict",
            mesh="seat",
            role="bench",
            radius_m=1.0,
        )
        changed, _, _ = enrich.apply(
            code, site, plants, original + [bench], extra_fixtures=fixtures
        )
        assert (first["id"], first["xyz_cm"]) not in [
            (r["id"], r["xyz_cm"]) for r in changed
        ]
    return Counter(r["role"] for r in rows)


def test_examples():
    assert check("AA", conflict=True)["street tree"] > 0
    assert check("GU", conflict=True)["low planting"] > 0
    assert check("CM")["flowering crown"] > 0
    assert check("JC")["low planting"] > 0


def test_front_gardens():
    for code in enrich.PLAN["front_gardens"]:
        check(code)


if __name__ == "__main__":
    test_policy()
    if not sys.argv[1:]:
        test_examples()
        test_front_gardens()
    for code in sys.argv[1:]:
        if any(code in values.split() for values in enrich.PLAN["hold"].values()):
            print(code, "held")
        else:
            print(code, dict(check(code)), flush=True)
