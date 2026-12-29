"""Cross-check float32 render surfaces, collision and house clearance.

Run after downtown.py prepare and access.py. Actual engine collider cooking,
capsule sweeps, existing terrain and actor ownership still need ue_access.py.
"""
import math
from collections import Counter

import downtown as d
from downtown_shapes import b, np


def first_hit(triangles, origin, direction, *, visible=False):
    """Möller–Trumbore intersection in UE cm, clockwise front faces on render meshes."""
    a, b1, c = triangles.transpose(1, 0, 2)
    ab, ac = b1 - a, c - a
    h = np.cross(direction, ac)
    det = (ab * h).sum(1)
    mask = det < -1e-8 if visible else np.abs(det) > 1e-8
    inv = 1.0 / det[mask]
    v = origin - a[mask]
    q = np.cross(v, ab[mask])
    s = (v * h[mask]).sum(1) * inv
    t = q @ direction * inv
    distance = (ac[mask] * q).sum(1) * inv
    valid = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8) & (distance > 0)
    return np.min(distance[valid], initial=np.inf)


def retained(owner, record, retained_ids, data, slots, collision):
    """Preserve every retained face, including the inherited collinear face.

    Check corner order, duplicates, UVs, palette and finish against the pinned
    C1 publication. Collision needs the same geometry but no surface data.
    """
    materials = [mat for mat, count in slots for _ in range(count)]
    assert len(materials) == len(data)
    render = Counter((mat, tri.tobytes()) for mat, tri in zip(materials, data))
    blockers = Counter(tri.tobytes() for tri in collision[:, :, :3])
    original_render, original_blockers = Counter(), Counter()
    for key in retained_ids:
        original, faces = b.sources()[key]
        if original != owner:
            continue
        assert key in record["ids"] and key not in b.TARGETS, key
        for _, xyz, mat in faces:
            coords = np.asarray(list(map(b.ue, xyz)), dtype="<f4")
            tri = np.column_stack((coords, b.DEFAULT, b.PIGMENT)).astype("<f4")
            item, shape = (mat, tri.tobytes()), coords.tobytes()
            original_render[item] += 1
            original_blockers[shape] += 1
    assert all(render[k] == count for k, count in original_render.items()), owner
    assert all(blockers[k] == count for k, count in original_blockers.items()), owner
    return sum(original_render.values())


def load_shapes(transfer, retained_ids):
    bodies = {}
    prior = d.read(d.ROLL / "R1/actors.json")
    checked = 0
    assert set(transfer["actors"]) == set(b.HIDE)
    for owner, record in transfer["actors"].items():
        pivot = prior[owner]["pos"]
        assert pivot == d.PIVOT and record["original"] == prior[owner]["mesh"]
        assert record["ids"] == [key for key, (label, _) in b.sources().items() if label == owner]
        shapes = {tag: row["mesh"] for tag, row in record["groups"].items()
                  if transfer["meshes"].get(row["mesh"], {}).get("hidden")}
        assert shapes.keys() == {"DT_Street", "DT_Shell"}
        shapes["Base"] = record["root"]
        shapes["DT_Trim"] = record["groups"]["DT_Trim"]["mesh"]
        local = {}
        for tag, mesh in shapes.items():
            if tag != "Base":
                assert not record["groups"][tag]["ids"], (owner, tag)
            path = d.OUT / (mesh + ".bin")
            spec = transfer["meshes"][mesh]
            assert spec["hidden"] == (tag in ("DT_Shell", "DT_Street"))
            assert d.sha(path) == spec["sha"]
            local[tag] = np.fromfile(path, "<f4").reshape(spec["triangles"], 3, 8)
            bodies[owner, tag] = local[tag][:, :, :3].astype(float) + pivot
        checked += retained(owner, record, retained_ids, local["Base"],
                            transfer["meshes"][record["root"]]["slots"], local["DT_Shell"])
    print(f"Matched {checked} original C1 faces and blockers on {len(retained_ids)} retained exteriors")
    return bodies


def house_clearance(transfer, bodies):
    """Use the actual vertex bounds of both hidden bodies on each C1 host."""
    assert transfer["houses"] == d.sha(d.HOUSES)
    houses = d.read(d.HOUSES)
    assert len(houses) == 134
    bounds = {key: (tri[:, :, :2].min((0, 1)), tri[:, :, :2].max((0, 1)))
              for key, tri in bodies.items() if key[1] in ("DT_Shell", "DT_Street")}
    assert len(bounds) == 6
    nearest = math.inf
    for ref, site in houses.items():
        path = d.HOUSES.parent / (ref + ".bin")
        assert d.sha(path) == site["sha"] and path.stat().st_size == 64 * site["triangles"]
        xyz = np.fromfile(path, "<f4", count=9 * site["triangles"]).reshape(-1, 3) + site["pivot"]
        lo, hi = xyz[:, :2].min(0), xyz[:, :2].max(0)
        for key, (lower, upper) in bounds.items():
            gap = np.linalg.norm(np.maximum(0, np.maximum(lo - upper, lower - hi)))
            assert gap > 100, (ref, key, gap)
            nearest = min(nearest, gap)
    print(f"Minimum horizontal bounds clearance, 6 hidden components x 134 houses: {nearest/100:.3f} m")


def compare_surfaces(bodies, name, owner, origin, direction, expected):
    """Compare against the visible door leaf or roof, independently of any fine trim."""
    t = first_hit(bodies[owner, "DT_Shell"], origin, direction)
    face = first_hit(bodies[owner, "Base"], origin, direction, visible=True)
    assert abs(t - expected) < .05 and abs(face - t) < .01, (name, t, face, expected)
    trim = first_hit(bodies[owner, "DT_Trim"], origin, direction, visible=True)
    # Center trim is intentionally nonblocking, including the 111 mm green
    # sash at the George arch. A trim hit alone can never satisfy this check.
    limit = 11.2 if name == "VGIN:2317350_3505_green" else 6.2 if expected == 100 else 0
    assert trim >= face - limit, (name, face, trim)
    return max(0, face - trim)


def main():
    assert __debug__
    transfer = d.read(d.OUT / "inputs.json")
    probes = d.read(d.OUT / "access-plan.json")
    assert probes["inputs"] == d.sha(d.OUT / "inputs.json")
    assert len(probes["walls"]) == 96 and len(probes["blockers"]) == 85
    assert probes["roofs"].keys() == b.sources().keys() - b.TARGETS.keys()
    bodies = load_shapes(transfer, probes["roofs"])
    house_clearance(transfer, bodies)
    for name, r in probes["blockers"].items():
        n = np.r_[r["direction"], 0]
        origin = np.array(r["center"]) + [0, 0, r["height"]] - 85 * n
        t = first_hit(bodies[r["owner"], "DT_Street"], origin, n)
        assert 51 <= t <= 89, (name, t)
    offsets = []
    for name, r in probes["walls"].items():
        leaf = np.array(r["leaf"])
        n = np.array(probes["routes"][name][-1]) - leaf
        n[2] = 0
        n /= np.linalg.norm(n)
        offsets.append(compare_surfaces(bodies, name, r["owner"], leaf + n*100 + [0, 0, 100], -n, 100))
    for name, r in probes["roofs"].items():
        assert b.sources()[name][0] == r["owner"]
        compare_surfaces(bodies, name, r["owner"], np.array(r["point"]) + [0, 0, 10],
                         np.array([0, 0, -1]), 10)
    print(f"Door and roof render faces agree with collision within 0.1 mm. "
          f"{sum(x > .01 for x in offsets)} doors have nonblocking center trim up to {max(offsets):.1f} cm.")
    displays = 0
    for key, (owner, faces) in b.sources().items():
        for panel in b.panels(faces):
            if panel.indices[0] not in b.DISPLAYS.get(int(key[5:]), {}):
                continue
            n = np.array([*panel.n, 0]) * [1, -1, 1]
            origin = np.array(b.ue(panel.pt(.11, 1.28, .8))) + d.PIVOT
            t = first_hit(bodies[owner, "DT_Shell"], origin, -n)
            assert math.isclose(t, 80, abs_tol=.3), (key, panel.indices, t)
            displays += 1
    assert displays == 57
    print("Verified 85 street contacts, 96 closed leaves, 7 retained roofs and 57 display fronts")


if __name__ == "__main__":
    main()
