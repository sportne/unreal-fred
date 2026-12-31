"""Extend the first R16 curb pass using immutable, pre-edit source triangles.

Run --survey before additional UE exports, then run without arguments to
write the combined plan. All new data goes under ramp/extended. The full
plan is read-only and its face additions remain an exact binary prefix.
For the outlying streets of C1 use --core --survey then --core. Both
commands preserve the first extension. The new plan uses a regional copy
of the C1 terrain with an explicit exclusion around the handmade streets.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
import json

from ramp import (DATA, OUT, PILOT, REAR, START, Landing, Surface, dtype, frame,
                  landings, load, np, packages, roads, sh, surfaces)
from network_ground import GRID, block_data
from ramp_build import Sources, blockers, profile, surgery, world
from ramp_cut import save


EXT = OUT / "extended"
FULL = OUT / "full"
CORE = EXT / "core"
# Same Blocks01 rectangle as roads_check.protected. Keep an additional
# broad margin. Neither the perimeter nor its handmade corners may move.
SQUARE = sh.transform(sh.box(-107, -128, 7, 7), lambda xy: xy @ GRID)


def read(file):
    return json.loads(file.read_bytes())


def inventory(links, include_core=False):
    """Recover the actual earlier paint line, not just the estimated station.

    network.previous assigns a crossing to an arm at the projected station
    on its first chord. At a skew, projecting the painted center out to each
    curb separately gives a different station for each landing.
    """
    sites = landings(links, include_core)
    surveyed = dict(sites)
    artwork, excluded = {}, []
    data = read(DATA / "markings.json")
    old = block_data()[2]
    arms = {a["id"]: a for j in read(DATA / "junctions.json")["junctions"] for a in j["arms"]}
    for aid, rows in data["prior"].items():
        row, = rows
        arm = arms[aid]
        link = links[arm["rcl"]]
        line = sh.LineString(link["xy"][::1 if aid.endswith("s") else -1])
        start, direction = np.array(line.coords[0]), np.array(arm["out"])
        station = row["station"]
        match = [(p, tangent) for p, tangent, half in old
                 if round((p - start) @ direction, 3) == station and
                 np.linalg.norm(p - start - station * direction) < 3 and abs(tangent @ direction) > .8]
        if len(match) != 1:
            raise ValueError(f"Ambiguous original crossing {aid}")
        p, tangent = match[0]
        origin, along, right = frame(line, station)
        for side, sign in (("right", 1), ("left", -1)):
            if row["access"][side]["status"] != "raised curb":
                continue
            key = aid + "_" + side
            assert key not in sites
            edge = origin + sign * right * (link["width"] / 2)
            if not include_core and abs(edge).max() <= 253:
                excluded.append(key)
                continue
            original = Landing(key, edge, along, sign * right)
            # Allow space for recentering plus a shoulder. The actual cut
            # still uses the much narrower profile and owner checks.
            surveyed[key] = replace(original, extent=2.3)
            adjusted = station
            for _ in range(3):
                center, axis, normal = frame(line, adjusted)
                point = center + sign * normal * (link["width"] / 2)
                adjusted += (p - point) @ tangent / (axis @ tangent)
            sites[key] = Landing(key, point, axis, sign * normal)
            artwork[key] = (p, tangent)
    assert len(artwork) + len(excluded) == 189
    return sites, surveyed, artwork, excluded


def survey(core=False):
    sites, surveyed, artwork, excluded = inventory(roads.sources()[0], core)
    folder, parent = (CORE, EXT) if core else (EXT, OUT)
    if core:
        existing = read(EXT / "owners.json")
        surveyed = {k: replace(v, extent=2.3) for k, v in surveyed.items() if k not in existing}
        assert len(surveyed) == 35
    owners, assets = packages(surveyed)
    original = read(parent / "all_inputs.json")
    if core:
        assert original.keys().isdisjoint(assets)
        assets.update(original)
    else:
        assert all(assets.get(k) == v for k, v in original.items())
    additional = {k: v for k, v in assets.items() if k not in original}
    if core:
        assert set(additional) == {"C1", "X99Y99", "X99Y100", "X100Y99", "X100Y100"}
    else:
        assert all(k.startswith(("X", "C314_", "C320_")) for k in additional)
    folder.mkdir(parents=True, exist_ok=True)
    # Do not silently replace a package inventory already used in UE.
    files = {"owners": owners, "all_inputs": assets, "additional": additional}
    if not core:
        files["inputs"] = {k: assets[k] for k in set().union(*(owners[i] for i in PILOT))}
    for name, value in files.items():
        target = folder / (name + ".json")
        if target.exists():
            assert read(target) == value, target
        else:
            target.write_text(json.dumps(value, sort_keys=True, indent=2))
    print(len(sites), "landings,", len(artwork), "earlier,", len(excluded), "inside core,",
          len(additional), "additional exports")


def source(key):
    if key in read(OUT / "all_inputs.json"):
        return load(key)
    if key in read(EXT / "additional.json"):
        return load(key, EXT / "input")
    assert key in read(CORE / "additional.json")
    return load(key, CORE / "input")


def protect(triangles):
    """Check complete removed and new triangles, including long end pieces."""
    distance = sh.distance(sh.polygons(triangles[:, :, :2]), SQUARE).min()
    if distance < 80.:
        raise ValueError("Protected handmade street")
    return distance


def register(key, site, surveyed, artwork, core=False):
    if not core and abs(site.center).max() <= 253:
        raise ValueError("Protected core")
    if core and site.footprint().distance(SQUARE) < 80.:
        raise ValueError("Protected handmade street")
    if key not in artwork:
        return
    p, tangent = artwork[key]
    # Keep all of the usable 1.6 m within the original 2.2 m paint line.
    section = np.array([[s, t] for s in (-.8, .8) for t in (START, REAR)])
    if np.max(abs((site.world(section) - p) @ tangent)) > 1.1:
        raise ValueError("Skew outside crossing")
    original = surveyed[key]
    old_frame = original.local(np.array(site.footprint().exterior.coords))
    if abs(old_frame[:, 0]).max() > original.extent:
        raise ValueError("Outside owner search")


def options(original):
    for shift in (0., .175, -.175, .24, -.24):
        for width, dense in ((1.55, False), (1.44, False), (1.31, True),
                             (1.26, False), (1.48, True), (1.26, True)):
            yield shift, replace(original, center=original.center + shift * original.along,
                                 extent=width, dense=dense)


def baseline(folder, previous, pieces, occupied):
    for key in previous["assets"]:
        meta = read(folder / (key + ".json"))
        spec, tri = source(key)
        assert meta["input_sha256"] == spec["sha256"] and meta["input_count"] == len(tri)
        drops = (folder / (key + ".drop")).read_bytes()
        faces = (folder / (key + ".bin")).read_bytes()
        assert sha256(drops).hexdigest() == meta["drop_sha256"]
        assert sha256(faces).hexdigest() == meta["sha256"]
        ids = np.frombuffer(drops, "<i4")
        additions = np.frombuffer(faces, dtype(spec["uv_count"]))
        assert len(ids) == meta["drop_count"] and len(additions) == meta["count"]
        pieces[key].append((ids, additions))
        occupied[key].update(ids)


def build(trial, core=False):
    sites, surveyed, artwork, excluded = inventory(roads.sources()[0], core)
    folder, parent = (CORE, EXT / "output") if core else (EXT, FULL)
    owners = read(folder / "owners.json")
    previous = read(parent / "results.json")
    done = previous["completed"].copy()
    if core:
        assert set(sites) - set(done) - set(previous["held"]) == set(owners)
        assert previous["layout_sha256"] == sha256((DATA.parent / "layout.json").read_bytes()).hexdigest()
    else:
        assert set(sites) == set(owners) == set(done) | set(previous["held"]) | set(artwork)
    sources = Sources(read(folder / "all_inputs.json"), source)
    ground = Surface(surfaces(), np.asarray([site.center for site in sites.values()]), 7)
    layout = DATA.parent / "layout.json"
    pinned = sha256(layout.read_bytes()).hexdigest()
    avoid = blockers()
    pieces, occupied = defaultdict(list), defaultdict(set)
    baseline(parent, previous, pieces, occupied)
    held = previous["held"].copy() if core else {}
    for key in sorted(set(owners) - set(done)):
        issues = Counter()
        for shift, site in options(sites[key]):
            try:
                register(key, site, surveyed, artwork, core)
                profile(site, ground, avoid)
                patches, metrics = surgery(site, ground, sources, owners[key])
                if core:
                    assert "C1" in patches
                    margins = []
                    for k, (drop, faces) in patches.items():
                        spec, original = sources.data[k][:2]
                        margins.extend([protect(world(original[drop], spec)), protect(world(faces, spec))])
                    metrics["square_clearance"] = min(margins)
                if any(occupied[k].intersection(drop) for k, (drop, _) in patches.items()):
                    raise ValueError("Shares another cut")
            except ValueError as err:
                issues[str(err).split(" 0.")[0]] += 1
                continue
            except FileNotFoundError:
                if not trial:
                    raise
                issues["Awaiting source"] += 1
                break
            for k, (drop, faces) in patches.items():
                pieces[k].append((drop, faces))
                occupied[k].update(drop)
            done[key] = dict(assets=sorted(patches), shift=shift, extent=site.extent, dense=site.dense,
                             earlier=key in artwork, **metrics)
            break
        if key not in done:
            held[key] = issues.most_common(1)[0][0]
    assert sha256(layout.read_bytes()).hexdigest() == pinned
    report = dict(completed=done, held=held, protected=sorted(excluded), assets=sorted(pieces),
                  layout_sha256=pinned,
                  full_sha256=sha256((FULL / "results.json").read_bytes()).hexdigest())
    if core:
        report["extended_sha256"] = sha256((parent / "results.json").read_bytes()).hexdigest()
    target = folder / ("trial" if trial else "output")
    for key, group in pieces.items():
        drops, faces = zip(*group)
        source_spec = sources.data[key][0] if key in sources.data else source(key)[0]
        save(target, key, source_spec, np.sort(np.concatenate(drops)), np.concatenate(faces))
    (target / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(len(done), "total,", len(set(done) & set(artwork)), "earlier,",
          len(set(done) & set(previous["held"])), "recovered,", len(pieces), "assets")
    print(Counter(held.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--survey", action="store_true")
    mode.add_argument("--trial", action="store_true")
    parser.add_argument("--core", action="store_true")
    args = parser.parse_args()
    if args.survey:
        survey(args.core)
    else:
        build(args.trial, args.core)
