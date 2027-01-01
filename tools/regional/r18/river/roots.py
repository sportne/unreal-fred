"""Reseat R5a visuals and R8d colliders after banks.py and the canal removal pass.

Keep the original grade z in each result. Apply delta_m to the near and far
transforms. The invisible cylinder uses collision_delta_m, since it starts at
grade and does not inherit the flare's planting depth.
"""

from functools import lru_cache
import json

from banks import SAVED, OUT, SOURCE, TILES, read, np, sh, geometry, stage

ROLL = SAVED / "regional-rollout"
PLANTS = ROLL / "R5a"


@lru_cache(None)
def root_ring(name):
    # Follow R5a/trees/fit5a.py stock, including the Phase 4A fallback trees.
    folder = SAVED / "phase4a1/transfer" if name in ("BroadTree", "StreetTree") else PLANTS / "assets"
    mesh = json.loads((folder / (name + ".json")).read_bytes())["meshes"][0]
    v = np.asarray(mesh["vertices"])
    ring = v[mesh["root_seat_indices"]] if "root_seat_indices" in mesh else v[v[:, 2] < -0.058]
    return np.unique(ring, axis=0)


def roots(row):
    x, y, z = (root_ring(row["mesh"].removeprefix("SM_Fred_")) * row["scale"]).T
    angle = np.deg2rad(row["yaw_deg"])
    c, s = np.cos(angle), np.sin(angle)
    return np.stack((row["x"] + x * c + y * s, row["y"] - x * s + y * c, z), axis=1)


class Surface:
    def __init__(self):
        records = json.loads((SOURCE / "index.json").read_bytes())
        old, new = [], []
        for tile in TILES:
            label = f"SM_WP_C{tile}_terrain_block"
            row = records[label]
            before = read(row)
            after = np.fromfile(OUT / "geo" / row["file"], "<f8").reshape(before.shape)
            assert np.array_equal(before[:, :, :2], after[:, :, :2])
            # Only physical terrain. Skip curbs, terraces, distant visual
            # patches and the duplicate C320 render sections.
            assert row["materials"][0].startswith("/Game/RegionalGround/")
            take = np.repeat(*np.array(row["indices"]).T) == 0
            old.append(before[take])
            new.append(after[take])
        self.old, self.new = np.concatenate(old), np.concatenate(new)
        faces = sh.polygons(self.old[:, :, :2])
        changed = np.max(abs(self.new[:, :, 2] - self.old[:, :, 2]), axis=1) > 1e-6
        self.tree = sh.STRtree(faces)
        self.changed = sh.STRtree(faces[changed])

    def samples(self, xy):
        ids, tri = self.tree.query(sh.points(xy), predicate="intersects")
        for mesh in (self.old, self.new):
            a, b, c = mesh[tri].transpose(1, 0, 2)
            normal = np.cross(b - a, c - a)
            hits = a[:, 2] - ((xy[ids] - a[:, :2]) * normal[:, :2]).sum(1) / normal[:, 2]
            low, high = np.full(len(xy), np.inf), np.full(len(xy), -np.inf)
            np.minimum.at(low, ids, hits)
            np.maximum.at(high, ids, hits)
            # A different surface above or below the plant is ambiguous.
            low[abs(low - high) > 0.002] = np.nan
            yield low


def targets(surface):
    cylinders = np.fromfile(ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    xy = cylinders[:, :2] / [100, -100]
    # R5a forbids flares wider than 1.5 m from the stem centre.
    hit, _ = surface.changed.query(sh.points(xy), predicate="dwithin", distance=1.5)
    lookup = {tuple(xy[i]): cylinders[i] for i in np.unique(hit)}
    gone = {r["id"] for r in json.loads((SAVED / "R18Canal/geo/trees.json").read_bytes())}
    placements = json.loads((PLANTS / "trees/placements.json").read_bytes())["placements"]
    rows = [r for r in placements if (r["x"], r["y"]) in lookup]
    assert len(rows) == len(lookup)
    rows = [r for r in rows if r["id"] not in gone]
    for r in rows:
        cylinder = lookup[r["x"], r["y"]]
        assert abs(cylinder[2] * 0.01 + 10 - r["z"] - 1.05) < 0.001
        assert abs(cylinder[3] * 0.5 - r["trunk_m"]) < 0.001
    return rows


def shifts():
    surface = Surface()
    rows = targets(surface)
    rings = [roots(row) for row in rows]
    offsets = np.cumsum([0] + [len(v) for v in rings])
    samples = np.concatenate([np.array([[r["x"], r["y"]] for r in rows]), np.concatenate(rings)[:, :2]])
    old, new = surface.samples(samples)
    # A submerged stem would require an independent placement decision.
    bank = geometry()["river_reach"]
    sh.prepare(bank)
    assert not sh.contains_xy(bank, *samples.T).any()
    freeboard = new - stage(*samples.T)
    print(len(samples) - len(rows), "flare points, minimum dry ground above stage", np.nanmin(freeboard))
    assert np.nanmin(freeboard) > 0
    adjustments = {}
    changes = []
    excluded = []
    for i, row in enumerate(rows):
        base = row["z"] - row["sink_m"]
        sl = slice(len(rows) + offsets[i], len(rows) + offsets[i + 1])
        ring_z = rings[i][:, 2]
        if not np.isfinite(old[i]) or not np.isfinite(old[sl]).all() or abs(old[i] - row["z"]) > 0.002:
            excluded.append(row["id"])
            continue

        # Follow R5a's original 18 mm embedment and 28 cm maximum sink.
        def depth(z, i=i, ring_z=ring_z, sl=sl):
            return max(0, np.ceil((z[i] + ring_z - z[sl] + 0.018).max() * 1000) / 1000)

        assert abs(depth(old) - row["sink_m"]) < 0.002
        sink = depth(new)
        assert sink <= 0.28
        visual = round(float(new[i] - sink - base), 6)
        grade = round(float(new[i] - row["z"]), 6)
        visible_gap = float((base + ring_z - new[sl]).max())
        changes.append((grade, visual, visible_gap, sink))
        # Leave small grade changes alone only if the flare remains buried.
        if abs(visual) < 0.05 and abs(grade) < 0.05 and visible_gap < 0:
            continue
        assert visible_gap + visual < -0.01799
        x, y = row["x"], row["y"]
        k = row["id"]
        keys = ("id", "x", "y", "z", "height_m", "trunk_m")
        adjustments[k] = dict(
            {key: row[key] for key in keys},
            reason="bank",
            collision=f"R8dTrunk_{int(x // 150)}_{int(-y // 150)}",
            delta_m=visual,
            collision_delta_m=grade,
        )
    print("Candidates, excluded, moves", len(rows), excluded, len(adjustments))
    a = np.array(changes)
    print("grade, visual, exposed ring, sink quantiles", np.percentile(a, [0, 5, 50, 95, 100], axis=0))
    print("Large drops, rises, exposed", (a[:, 0] < -0.15).sum(), (a[:, 0] > 0.15).sum(), (a[:, 2] > 0).sum())
    for name, field in (("verified", "near"), ("verified_far", "far")):
        for entry in json.loads((PLANTS / (name + ".json")).read_bytes()).values():
            if not entry["collision"]:
                for k in entry["ids"]:
                    if k in adjustments:
                        assert field not in adjustments[k]
                        adjustments[k][field] = entry["actor"]
    assert all(r["far"] == r["near"].replace("R5Tree_", "R5Far_") for r in adjustments.values())
    return list(adjustments.values())


if __name__ == "__main__":
    records = shifts()
    (OUT / "roots.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf8")
