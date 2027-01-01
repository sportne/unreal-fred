"""Fit a visual wet edge to the actual exposed canal, keeping the first transfer intact."""

import json
import shutil
from collections import Counter

from canal import (
    MATERIALS,
    OUT,
    ROOT,
    Canal,
    Grade,
    channel,
    clip_tile,
    np,
    sh,
    strip,
    xyz,
)

DEST = OUT.parent / "revised"
SOIL = "/Game/MarketSquare/StreetLife/M_MS_Soil"
LEAF = "/Game/MarketSquare/Square/MI_Market_leaf"


def margin(canal):
    # Ignore bridges when measuring the land-water intersection beneath them.
    bank = Grade(
        np.concatenate(
            [t for k in ("earth", "towpath", "gravel", "waterline") for t in canal.parts[k] if len(t) > 20]
        )
    )

    def land(points):
        return np.fmax(canal.grade(points), bank(points))

    s = np.arange(626.0, 3088.0, 1.25)
    p, right, width, h = channel(s)
    rng = np.random.default_rng(18076)
    soil, blades = [], []
    for sign in (1, -1):
        r = right * sign
        offset = np.arange(0.3, 12.6, 0.24)
        pos = p[:, None, :] + r[:, None, :] * offset[None, :, None]
        exposed = (land(pos) < h[:, None]) & (offset[None, :] < width[:, None] + 0.45)
        distance = np.where(exposed, offset[None, :], 0).max(axis=1)
        # Ease the broad grid corners. Restrict the cover to the first few
        # decimetres of the bank. Fade the end panels beneath the old grade.
        smooth = np.convolve(
            np.pad(distance, 3, mode="edge"), [0.06, 0.12, 0.2, 0.24, 0.2, 0.12, 0.06], mode="valid"
        )
        edge = np.clip(smooth, distance - 0.56, distance + 0.14)
        shift = 0.23 + 0.13 * np.sin(0.43 * s + sign) + rng.uniform(-0.12, 0.12, len(s))
        foot = np.maximum(0.24, edge - shift - 0.54)
        crest = np.maximum(foot + 0.22, edge - shift + 0.24)
        # A fixed run from the crest can end in a submerged crease before
        # reaching the berm. Continue beneath the shelf beyond the pool edge.
        end = width + rng.uniform(1.02, 1.18, len(s))
        foot_xy, crest_xy, end_xy = (p + r * d[:, None] for d in (foot, crest, end))
        z = np.maximum(h + rng.uniform(0.075, 0.132, len(h)), np.minimum(h + 0.22, land(crest_xy) + 0.036))
        active = (distance > 2.15) & (s > 629) & (s < 3084)
        z[~active] = h[~active] - 0.18
        a = xyz(foot_xy, np.fmin(h - 0.15, land(foot_xy) - 0.09))
        b = xyz(crest_xy, z)
        # Keep the entire rear slope above water until it intersects land.
        # Check the full run, since successive stations can straddle a hollow.
        d = xyz(end_xy, np.minimum(h + 0.055, land(end_xy) - 0.08))
        u = np.arange(8)[None, :, None] / 8
        rear = (d[:-1, None] + u * np.diff(d, axis=0)[:, None]).reshape(-1, 3)
        assert (land(rear[:, :2]) - rear[:, 2]).min() > 0.065
        assert (d[:, 2] - h).min() > 0.04
        assert (z[active] - d[active, 2]).min() > 0.015
        for face in [strip(a, b), strip(b, d)]:
            normal = np.cross(face[:, 1] - face[:, 0], face[:, 2] - face[:, 0])
            down = normal[:, 2] < 0
            face[down] = face[down, ::-1]
            soil.append(face)
        # Sparse clumps along the exposed edge, concentrated near irregular
        # bank returns. All of these small visual details stay off the path.
        probability = np.where(s > 1735, 0.059, 0.025) + 0.095 * (np.abs(distance - smooth) > 0.34)
        selected = np.flatnonzero(active & (rng.random(len(s)) < probability))
        for i in selected:
            if s[i] > 3075 or abs(s[i] - 2222) < 6:
                continue
            scale = rng.uniform(0.28, 0.55)
            for _ in range(rng.integers(4, 9)):
                center = b[i, :2] + rng.normal(0, 0.32, 2)
                root = np.r_[center, h[i] - 0.11]
                for angle in rng.uniform(0, 2 * np.pi, 4):
                    outward = np.array([np.cos(angle), np.sin(angle), 0.0])
                    half = np.array([-outward[1], outward[0], 0.0]) * scale * rng.uniform(0.095, 0.18)
                    tip = (
                        root
                        + outward * scale * rng.uniform(0.25, 0.90)
                        + [0, 0, 0.19 + scale * rng.uniform(0.6, 1.22)]
                    )
                    # Crossed, folded blades avoid coincident reverse faces.
                    fold = root + outward * 0.034
                    blades.extend([[root - half, fold, tip], [root + half, fold, tip]])
    tufts = np.asarray(blades)
    base = tufts[:, :2]
    base[:, :, 2] = np.fmin(base[:, :, 2], land(base[:, :, :2]) - 0.035)
    return [(SOIL, np.concatenate(soil)), (LEAF, tufts)]


def finish():
    c = Canal()
    c.build()
    extras = margin(c)
    DEST.mkdir(exist_ok=True)
    index = json.loads((OUT / "index.json").read_bytes())
    for key, row in index.items():
        tile = int(key[-3:])
        path = OUT / row["file"]
        target = DEST / path.name
        slots = row["slots"]
        if row["collision"]:
            # The isolated pale gravel was the visible part of a larger
            # buried slope. Share the ground page with the adjacent bank.
            assert slots[2][0] == MATERIALS["gravel"] and slots[0][0] == MATERIALS["earth"].format(tile)
            assert slots[1][0] == MATERIALS["waterline"]
            t = np.fromfile(path, "<f8").reshape(-1, 3, 3)
            cutoff = sum(count for _, count in slots[:3])
            # A single beam shares the previous waterline finish.
            intake = np.zeros(len(t), bool)
            a, b = slots[0][1], slots[1][1]
            intake[a : a + b] = np.ptp(t[a : a + b, :, 2], axis=1) > 1
            if tile == 320:
                beam = np.flatnonzero(intake)
                assert len(beam) == 8
                intake[beam[0] : beam[-1] + 1] = True
                assert intake.sum() == 12
            order = np.r_[np.flatnonzero(~intake[:cutoff]), np.flatnonzero(intake), np.arange(cutoff, len(t))]
            assert np.array_equal(np.sort(order), np.arange(len(t)))
            slots[0][1] = int(cutoff - intake.sum())
            slots[1][1] = int(intake.sum())
            del slots[2]
            if not intake.any():
                del slots[1]
            t[order].tofile(target)
        else:
            assert slots[0][0] == "CanalWater"
            with target.open("wb") as f:
                f.write(path.read_bytes())
                for mat, faces in extras:
                    assert (ROOT / "Content" / (mat[6:] + ".uasset")).is_file()
                    t = clip_tile(faces, tile)
                    a, b, d = t.transpose(1, 0, 2)
                    area = np.linalg.norm(np.cross(b - a, d - a), axis=1)
                    assert np.isfinite(t).all()
                    t = t[area > 1.0e-5]
                    t.astype("<f8").tofile(f)
                    slots.append([mat, len(t)])
            assert target.read_bytes().startswith(path.read_bytes())
        assert target.stat().st_size == sum(n for _, n in slots) * 72
        print(key, slots)
    shutil.copyfile(OUT / "trees.json", DEST / "trees.json")
    (DEST / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    verify(c)


def verify(c):
    """Compare the visual pass with the source pool and the original collision."""

    def faces(raw):
        return Counter(raw[i : i + 72] for i in range(0, len(raw), 72))

    assert (OUT / "trees.json").read_bytes() == (DEST / "trees.json").read_bytes()
    path = sh.STRtree(sh.polygons(np.concatenate(c.parts["towpath"])[:, :, :2]))
    land = Grade(np.concatenate([t for k in ("waterline", "gravel", "earth") for t in c.parts[k]]))
    pool = Grade(np.concatenate(c.parts["pool"]))
    for row in json.loads((DEST / "index.json").read_bytes()).values():
        raw = (DEST / row["file"]).read_bytes()
        source = (OUT / row["file"]).read_bytes()
        if row["collision"]:
            assert faces(raw) == faces(source)
            continue
        water, soil, tufts = row["slots"]
        assert [water[0], soil[0], tufts[0]] == ["CanalWater", SOIL, LEAF]
        assert raw[: water[1] * 72] == source
        extras = np.frombuffer(raw[len(source) :], "<f8").reshape(-1, 3, 3)
        assert not path.query(sh.polygons(extras[:, :, :2]), predicate="intersects").size
        if row["label"] == "SM_WP_C320_water_pass":
            # Follow the right bank in PondTrail and PondCross, looking
            # inland from the pool. A second exposed pool behind visible
            # soil indicates the landward face dipped below water early.
            p, right, _, _ = channel(np.arange(2010.0, 2205.0, 0.2))
            xy = p[:, None, :] + right[:, None, :] * np.arange(1.0, 10.01, 0.05)[None, :, None]
            ground = np.fmax(c.grade(xy), land(xy))
            wet = pool(xy)
            edge = Grade(extras[: soil[1]])(xy)
            behind = np.maximum.accumulate((edge > wet + 0.005) & (edge > ground), axis=1)
            assert not (behind & (wet > np.fmax(edge, ground) + 0.005)).any()
        for parts, limit in [(extras[: soil[1]], 0.15), (extras[soil[1] :], 0.8)]:
            samples = np.vstack((parts.mean(1), parts.reshape(-1, 3)))
            xy = samples[:, :2]
            top = np.fmax(pool(xy), np.fmax(land(xy), c.grade(xy)))
            assert (samples[:, 2] - top).max() < limit


if __name__ == "__main__":
    assert __debug__
    finish()
