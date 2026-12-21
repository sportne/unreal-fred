"""Prepare ENZ collision geometry and matching distant envelopes for the active near kit."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from simplify_collision import reduce


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def transform(a, loc, yaw, scale=(1, 1, 1)):
    angle = np.radians(yaw)
    c, s = np.cos(angle), np.sin(angle)
    return (np.asarray(a) * scale) @ [[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]] + loc


def far(site, palette):
    (v,) = site["volumes"]
    w, d, z, h, r = [v[k] for k in ("w", "d", "z", "h", "rise")]
    lo, top = z, z + h
    rect = [(0.0, 0.0), (w, 0.0), (w, d), (0.0, d)]
    tris = []
    tones = []
    for i, k in enumerate(("front", "right", "back", "left")):
        a, b = rect[i], rect[(i + 1) % 4]
        L = (*a, lo)
        R = (*b, lo)
        A = (*a, top)
        B = (*b, top)
        tris.extend([[L, R, B], [L, B, A]])
        m = "d_" + v.get("sides", {}).get(k, v["material"])
        tones.extend([m, m])
        if (v["roof"] == "gable_y" and not i % 2) or (v["roof"] == "gable_x" and i % 2):
            tris.append([A, B, (*((np.array(a) + b) * 0.5), top + r)])
            tones.append(m)
    if v["roof"] == "flat":
        a, b, c, d1 = [(*p, top + 0.065) for p in rect]
        tris.extend([[a, b, c], [a, c, d1]])
        tones.extend(["iron"] * 2)
    else:
        if v["roof"] == "gable_y":
            rect = rect[1:] + rect[:1]
        a, b, c, d1 = [(*p, top) for p in rect]
        ab = (*((np.array(rect[0]) + rect[3]) * 0.5), top + r)
        bc = (*((np.array(rect[1]) + rect[2]) * 0.5), top + r)
        tris.extend([[a, b, bc], [a, bc, ab], [ab, bc, c], [ab, c, d1]])
        tones.extend(["slate"] * 4)
    xyz = transform(tris, site["loc"], site["yaw"])
    return xyz, np.array([palette[k]["color"] for k in tones], dtype="u1")


def run(src):
    """Regenerate paired arrays beside a complete, locally exported transfer."""
    data = read(src / "transfer.json")
    sites = read(src / "recipes.json")
    info = read(src / "selected.json")
    out = {}
    bybatch = defaultdict(list)
    for id, v in info.items():
        bybatch[v["batch"][-4:]].append(id)
    bysite = defaultdict(list)
    for p in data["scenes"][0]["placements"]:
        bysite[p["site"]].append(p)
    if not set(bysite) == set(sites) == set(info):
        raise ValueError("Near, proxy and batch IDs disagree")
    parts = {}
    for k, m in data["meshes"].items():
        parts[k] = np.array([t[1:] for t in reduce(k, m["tri"])], dtype="f8").reshape(
            -1, 3, 5
        )[:, :, :3]
    for batch, ids in sorted(bybatch.items()):
        fxyz = []
        fc = []
        fi = []
        solid = []
        si = []
        groups = Counter()
        for id in sorted(ids):
            a, c = far(sites[id], data["materials"])
            fxyz.append(a)
            fc.append(c)
            fi.extend([id] * len(a))
            for p in bysite[id]:
                key = p["mesh"]
                is_solid = (
                    key not in ("shutter", "barge", "molding")
                    or p["id"].endswith("/roof/cap")
                    or "/step/" in p["id"]
                )
                groups[(key, tuple(sorted(p["overrides"].items())), is_solid)] += 1
                if not is_solid:
                    continue
                tri = transform(parts[key], p["loc"], p["yaw"], p["scale"])
                solid.append(tri)
                si.extend([id] * len(tri))
        col = np.concatenate(solid)
        dist = np.concatenate(fxyz)
        outputs = {}
        for a, ids2, kind in [(col, si, "collision"), (dist, fi, "far")]:
            assert a.shape == (len(ids2), 3, 3) and np.isfinite(a).all()
            assert (
                np.min(
                    np.linalg.norm(
                        np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1
                    )
                )
                > 1e-10
            )
            path = src / (batch + "_" + kind + ".npz")
            np.savez(
                path,
                triangles=a,
                sites=np.array(ids2),
                **({"colors": np.concatenate(fc)} if kind == "far" else {}),
            )
            outputs[kind] = {"count": len(a), "sha256": sha(path)}
        out[batch] = dict(
            ids=sorted(ids),
            groups=len(groups),
            placements=sum(groups.values()),
            **outputs,
        )
    (src / "packages.json").write_text(
        json.dumps(out, sort_keys=True, indent=1), encoding="utf8"
    )
    print(
        "Batches",
        len(out),
        "groups",
        sum(v["groups"] for v in out.values()),
        "placements",
        sum(v["placements"] for v in out.values()),
        "collisions",
        sum(v["collision"]["count"] for v in out.values()),
        "far",
        sum(v["far"]["count"] for v in out.values()),
    )


if __name__ == "__main__":
    run(Path(__file__).resolve().parents[3] / "Saved/regional-export/R3a/buildings")
