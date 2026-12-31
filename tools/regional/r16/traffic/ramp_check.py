"""Audit the saved R16 landing deltas without writing any files."""
import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json

from ramp import DATA, OUT, PILOT, Surface, dtype, landings, load, np, roads, sh, surfaces
from ramp_build import FROZEN, blockers, profile, verify_surface, world
from ramp_cut import rim


def read_delta(folder, key, loader=load):
    source, original = loader(key)
    rec = json.loads((folder / (key + ".json")).read_bytes())
    for name in ("asset", "origin_cm", "labels", "uv_count", "package_sha256"):
        assert source[name] == rec[name], (key, name)
    for name in ("count", "sha256"):
        assert source[name] == rec["input_" + name], (key, name)
    if folder.name == "full" and key in FROZEN:
        for suffix in (".drop", ".bin", ".json"):
            assert (folder / (key+suffix)).read_bytes() == (OUT / "expanded" / (key+suffix)).read_bytes()
    raw = (folder / (key + ".drop")).read_bytes()
    assert sha256(raw).hexdigest() == rec["drop_sha256"]
    indices = np.frombuffer(raw, dtype="<i4")
    assert len(indices) == rec["drop_count"] > 0 and np.all(np.diff(indices) > 0)
    assert 0 <= indices[0] <= indices[-1] < len(original)
    raw = (folder / (key + ".bin")).read_bytes()
    assert sha256(raw).hexdigest() == rec["sha256"]
    old = original[indices]
    new = np.frombuffer(raw, dtype=dtype(rec["uv_count"]))
    assert len(new) == rec["count"] > 0
    assert set(new["slot"]) == set(old["slot"])
    assert all(np.isfinite(new[field]).all() for field in ("xyz", "uv", "normal"))
    a, b, c = new["xyz"].astype(float).transpose(1, 0, 2)
    normal = np.cross(c-a, b-a)
    assert normal[:, 2].min() > .002
    assert np.allclose(new["normal"], (normal / np.linalg.norm(normal, axis=1)[:, None])[:, None])
    if not key.startswith("X"):
        assert rim(old["xyz"]) == rim(new["xyz"]), key
    return world(old, source), world(new, source)


def test(plan):
    include_core = plan == "core"
    extension = plan in ("extended", "trial", "core")
    folder = OUT / plan
    if extension:
        from ramp_extended import CORE, EXT, FULL, inventory, source, register, protect
        folder = CORE / "output" if include_core else EXT / ("output" if plan == "extended" else "trial")
    report = json.loads((folder / "results.json").read_bytes())
    layout = DATA.parent / "layout.json"
    current = sha256(layout.read_bytes()).hexdigest()
    if "layout_sha256" in report and report["layout_sha256"] != current:
        print("Changed pole layout, repeating clearance checks against", current)
    done = report["completed"]
    if extension:
        requested, surveyed, artwork, excluded = inventory(roads.sources()[0], include_core)
        assert sorted(excluded) == report["protected"]
        assert sha256((FULL / "results.json").read_bytes()).hexdigest() == report["full_sha256"]
        parent = EXT / "output" if include_core else FULL
        previous = (parent / "results.json").read_bytes()
        if include_core:
            assert sha256(previous).hexdigest() == report["extended_sha256"]
            additional = set(json.loads((CORE / "additional.json").read_bytes()))
        baseline = json.loads(previous)
        assert all(done[k] == v for k, v in baseline["completed"].items())
        for key in baseline["assets"]:
            old = (parent / (key + ".bin")).read_bytes()
            assert (folder / (key + ".bin")).read_bytes().startswith(old), key
            prior = np.fromfile(parent / (key + ".drop"), dtype="<i4")
            current_drop = np.fromfile(folder / (key + ".drop"), dtype="<i4")
            assert np.isin(prior, current_drop).all(), key
            if include_core:
                for suffix in (".bin", ".drop", ".json"):
                    assert (folder / (key + suffix)).read_bytes() == (parent / (key + suffix)).read_bytes()
    else:
        requested = landings(roads.sources()[0])
    expected = PILOT if plan == "output" else set(requested)
    assert set(done).isdisjoint(report["held"]) and set(done) | set(report["held"]) == expected
    assert sorted({key for row in done.values() for key in row["assets"]}) == report["assets"]
    before, after = {}, {}
    margins = []
    for key in report["assets"]:
        before[key], after[key] = read_delta(folder, key, source if extension else load)
        if include_core and key in additional:
            margins.extend([protect(before[key]), protect(after[key])])
        if key.startswith("X"):
            a, b = (sh.union_all(sh.polygons(t[:, :, :2])) for t in (before[key], after[key]))
            count = sum(key in row["assets"] for row in done.values())
            assert a.symmetric_difference(b).area < count * .0002, key

    # The hidden base collision and its streamed visual tiles are separate
    # assets. A byte comparison of their full xyz multisets catches an
    # unnoticed missing copy even when the two top surfaces look the same.
    for key in ("C314", "C320"):
        if key not in before:
            continue
        for layers in (before, after):
            stream = Counter(bytes(t) for part, tris in layers.items() if part.startswith(key + "_") for t in tris)
            assert Counter(map(bytes, layers[key])) == stream, key
    ground = Surface(surfaces(), np.asarray([requested[k].center for k in done]), 7)
    obstacles = blockers()
    poles = list(json.loads(layout.read_bytes())["poles"])
    total = 0
    for key, record in done.items():
        original = requested[key]
        shift = record.get("shift", 0)
        assert abs(shift) + .85 <= 1.1
        # The original Charles pilot always used the default shoulders.
        site = replace(original, center=original.center + shift * original.along,
                       extent=record.get("extent", original.extent))
        if extension:
            register(key, site, surveyed, artwork, include_core)
        try:
            profile(site, ground, obstacles)
        except ValueError as error:
            pole_tree, margin, _ = obstacles[0]
            hits = pole_tree.query(site.footprint(), predicate="dwithin", distance=margin)
            raise ValueError(key, str(error), [poles[i] for i in hits]) from error
        base, = [a for a in record["assets"] if a.startswith("C") and "_" not in a]
        finish, = [a for a in record["assets"] if a.startswith("X")]
        sets = []
        for role in (base, finish):
            tri = after[role]
            sets.append(tri[sh.intersects(sh.polygons(tri[:, :, :2]), site.footprint())])
        measured = verify_surface(site, ground, *sets)
        assert measured["samples"] == record["samples"]
        for field in ("grade", "along_curb", "lowered"):
            if plan == "output" and "extent" not in record and field != "lowered":
                # Legacy pilot receipts predate the all-triangle grade test.
                # Their sample-only maxima are lower bounds. verify_surface
                # above still enforces the current two 10% limits.
                assert measured[field] + 1.e-8 >= record[field], (key, field)
                continue
            assert np.isclose(measured[field], record[field]), (key, field)
        total += measured["samples"]
    assert current == sha256(layout.read_bytes()).hexdigest(), "Layout changed during verification"
    if include_core:
        assert set(report["assets"]) - set(baseline["assets"]) <= additional
        assert np.isclose(min(margins), min(row.get("square_clearance", np.inf) for row in done.values()))
        print("Minimum protected footprint distance", min(margins), "m")
    print(plan, len(done), "landings,", len(after), "packages,", total, "probes,",
          sum(map(len, before.values())), "removed,", sum(map(len, after.values())), "added")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", default="full", choices=["output", "expanded", "full", "extended", "trial", "core"])
    test(parser.parse_args().plan)
