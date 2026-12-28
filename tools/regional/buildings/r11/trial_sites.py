"""Select offline R11E load cases, with additional checks in the regional frame.

The order is locked before the first fit. Eligibility here only authorizes a
disposable load test. No switch of production geometry or far proxy is implied.
"""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from batch import (
    ROOT,
    axes,
    conflicts,
    draft,
    export,
    load,
    np,
    require,
    sh,
    stock,
)
from batch import STUDIES as X
from experiment import grade

E = X / "E"
TRUNKS = "7c0e7af0e667edcdf95cf55779d8b0cf3d2c231d6b4c5b3ad735ce5e41c6a6ef"
R3A = "5c28378618df36b413745d4075621023aca54551a08953d2a171295ac729f1f9"


def read_bytes(path, digest):
    content = path.read_bytes()
    require(sha256(content).hexdigest() == digest, "changed input " + str(path))
    return content


def obstacles():
    data = json.loads(read_bytes(X.parent / "R3a/buildings/transfer.json", R3A))
    shapes = {
        k: np.array([row[1:] for row in m["tri"]]).reshape(-1, 5)[:, :3]
        for k, m in data["meshes"].items()
    }
    # Include all projections into an approach, even purely visual trim.
    items = [p for g in data["scenes"] for p in g["placements"]]
    parts = []
    for p in items:
        pts = shapes[p["mesh"]] * p["scale"] @ axes(p) + p["loc"]
        parts.append(sh.MultiPoint(pts[:, :2]).convex_hull)
    trunks = np.frombuffer(
        read_bytes(X.parent / "R8i/trunks.bin", TRUNKS), dtype="<f8"
    ).reshape(-1, 6)
    require(
        len(trunks) == 337813 and np.all(trunks[:, 3:5] > 0), "invalid trunk collision"
    )
    pts = sh.points(trunks[:, :2] / [100, -100])
    radii = np.max(trunks[:, 3:5], axis=1) * 0.5
    return sh.STRtree(parts), items, sh.STRtree(pts), pts, radii


def tree_hits(shape, index, pts, radii):
    row = index.query(shape, predicate="dwithin", distance=radii.max())
    return int(np.count_nonzero(sh.distance(shape, pts[row]) <= radii[row]))


def context(site, obs):
    idx, items, trees, pts, radii = obs
    path = site["path"]
    fixed = sorted({items[j]["site"] for j in idx.query(path, predicate="intersects")})
    route = tree_hits(path, trees, pts, radii)
    building = tree_hits(sh.union_all(site["solids"]), trees, pts, radii)
    (door,) = [p for p in site["placements"] if p["mesh"] == "fitted_door"]
    toe = np.array(door["loc"][:2]) + axes(door)[1, :2] * (
        site["results"]["entry"]["toe_y"] - site["results"]["entry"]["door_y"]
    )
    dest = site["inputs"]["plan"]["access"]["destination"]
    # Ground may include a separate street deck. Use as a warning, not a walk test.
    delta = None
    try:
        sample = grade(
            np.linspace(
                toe, dest, max(2, 1 + int(np.ceil(np.linalg.norm(toe - dest) / 0.35)))
            )
        )
        delta = round(float(np.max(np.abs(np.diff(sample)))), 3)
    except ValueError:
        pass
    return {
        "fixed": fixed,
        "trunks_on_approach": route,
        "trunks_in_solids": building,
        "max_ground_interval_m": delta,
    }


def distant(drafts, inventory):
    # R3a splices replacement proxies into its own far mesh, but these IDs
    # remain original. Check ownership rather than treating a whole batch as one house.
    old = ROOT / "Saved/stream03/map"
    prepared = load(X.parent / "R3a/work/prepared.json")
    catalog = load(ROOT / "tools/phase4b/streaming/source/batches.json")["rows"]
    out = {}
    for batch in sorted({inventory[k]["batch"] for k in drafts}):
        path = old / (batch + ".far")
        with np.load(X.parent / "R3a/work" / batch[-4:] / "owners.npz") as owners:
            names = owners["far"]
        raw = path.read_bytes()
        require(len(raw) == 48 * len(names), "far dimensions")
        if batch in prepared:
            prev = prepared[batch]
            require(sha256(raw).hexdigest() == prev["far_sha"], "different far source")
            mask = np.fromfile(
                X.parent / "R3a/work" / batch[-4:] / "beforeFar.mask", dtype="B"
            ).astype(bool)
        else:
            mask = np.ones(len(names), bool)
        xyz = (
            np.frombuffer(raw, "<f4", 9 * len(names)).reshape(-1, 3, 3)
            + catalog[batch]["pivot"]
            + [0, 0, 1000]
        ) / [100, -100, 100]
        for k, d in drafts.items():
            if inventory[k]["batch"] != batch:
                continue
            a = names == k
            require(a.any() and mask[a].all(), "missing prior far site " + k)
            far = xyz[a].reshape(-1, 3)
            near = np.concatenate(
                [
                    stock()[p["mesh"]].reshape(-1, 3) * p["scale"] @ axes(p) + p["loc"]
                    for p in d["placements"]
                ]
            )

            def span(a):
                return sh.MultiPoint(a[:, :2]).convex_hull

            out[k] = {
                "far_top_m": round(float(far[:, 2].max()), 2),
                "near_top_m": round(float(near[:, 2].max()), 2),
                "top_change_m": round(float(near[:, 2].max() - far[:, 2].max()), 3),
                "outline_change_m": round(
                    float(span(near).hausdorff_distance(span(far))), 3
                ),
            }
    return out


def gather(folder, requested=None):
    review = load(folder / "review.json")
    base = folder / "revised"
    inputs, results = (load(base / (f + ".json")) for f in ("inputs", "results"))
    parts = defaultdict(list)
    for p in load(base / "placements.json"):
        parts[p["site"]].append(p)
    require(parts.keys() == inputs.keys() == results.keys(), "missing draft data")
    eligible = {
        k
        for k, v in review.items()
        if v["disposition"] == "review"
        and not v["integration_hold"]
        and v["route"].startswith("clear against mapped")
    }
    wanted = eligible if requested is None else set(requested)
    require(wanted <= eligible, "ineligible requests " + str(wanted - eligible))
    data = {
        k: draft(inputs[k], dict(results[k], placements=parts[k]))
        for k in review
        if k in wanted
    }
    return review, data


def select(d_sites, omit=()):
    review, drafts = gather(E / "fitted")
    require(list(review) == load(E / "cohort.json"), "wrong source cohort")
    if d_sites:
        rd, dd = gather(X / "D/final", d_sites)
        require(
            not rd.keys() & review.keys()
            and set(d_sites) <= set(load(X / "D/inventory/eligible_ids.json")),
            "invalid D subset",
        )
        review.update(rd)
        drafts.update(dd)
    require(set(omit) <= set(drafts), "unexpected manual hold")
    blocked = conflicts(drafts)
    obs = obstacles()
    checks = {k: context(d, obs) for k, d in drafts.items()}
    far = distant(drafts, review)
    keep = {}
    for k, check in checks.items():
        check.update(far[k], other_trial=blocked.get(k, []), withheld=k in omit)
        if (
            check["fixed"]
            or check["trunks_on_approach"]
            or check["trunks_in_solids"]
            or check["other_trial"]
            or check["withheld"]
        ):
            continue
        keep[k] = drafts[k]
    return keep, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", choices=["preflight", "selected"])
    parser.add_argument("--block", type=Path)
    parser.add_argument("--omit", type=Path)
    args = parser.parse_args()
    out = E / args.output
    require(not out.exists(), "preserve existing trial")
    d_sites = load(args.block) if args.block else []
    keep, checks = select(d_sites, load(args.omit) if args.omit else [])
    require(len(keep) <= 200 and keep, "check trial size")
    summary = {
        "candidates": len(checks),
        "included": len(keep),
        "block": sum(k in keep for k in d_sites),
        "zones": Counter(d["inputs"]["plan"]["context"]["zone"] for d in keep.values()),
        "holds": {k: v for k, v in checks.items() if k not in keep},
    }
    out.mkdir()
    for name, val in dict(export(keep), context=checks, summary=summary).items():
        (out / (name + ".json")).write_text(
            json.dumps(val, separators=(",", ":"), allow_nan=False)
        )
    print(summary)


if __name__ == "__main__":
    main()
