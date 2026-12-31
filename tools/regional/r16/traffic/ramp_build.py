"""Make and measure local curb transfers from UE source-model readbacks."""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
import json

from ramp import CM, DATA, FLAT, START, REAR, OUT, PILOT, Surface, landings, load, np, roads, sh
from ramp_cut import cut, save
from network_ground import block_data, driveways, surfaces


# Further sites selected after comparing the held approaches with the
# first 45 successful cuts. Keep the 1.60 m opening within the 2.20 m paint
# envelope, avoid new packages and freeze the two already applied deltas.
# Values are along-curb shift (m), outer shoulder half-span (m), densification.
EXTRA = {
    "353260e_left": (.175, 1.26, False),
    "353260e_right": (-.175, 1.48, True),
    "353291s_left": (-.175, 1.26, True),
    "353540s_left": (0., 1.26, False),
    "353717s_right": (.175, 1.26, False),
    "353834e_right": (.175, 1.26, False),
    "353866e_right": (.175, 1.26, False),
}
FROZEN = ("C315", "X100Y102")


def world(tri, spec):
    return (tri["xyz"] + spec["origin_cm"]) / CM + [0, 0, 10]


def verify_surface(site, ground, base, finish):
    """Probe the opening in both directions, then measure all plane joins."""
    sample = np.linspace(-.8, .8, 25)
    depth = np.linspace(START + .002, REAR - .002, 137)
    points = site.world(np.stack(np.meshgrid(sample, depth, indexing="ij"), axis=-1).reshape(-1, 2))
    source, _ = ground.probe(points)
    target, _ = Surface([("terrain", base)], np.array([site.center])).probe(points)
    if not np.isfinite(target).all():
        raise ValueError("Ground gap")
    grid = target.reshape(len(sample), len(depth))
    grade = abs(np.diff(grid) / np.diff(depth)).max()
    cross = abs(np.diff(grid, axis=0) / np.diff(sample)[:, None]).max()
    # A narrow high-gradient triangle can fit between probe columns.
    # Ignore the shoulder flare beyond the central 1.6 m.
    window = sh.box(-.8, START + .002, .8, REAR - .002)
    for layer in (base, finish):
        triangles = sh.polygons(site.local(layer[:, :, :2]))
        active = layer[sh.area(sh.intersection(triangles, window)) > 1.e-8]
        if not len(active):
            raise ValueError("No interior faces")
        a, b, c = active.transpose(1, 0, 2)
        normal = np.cross(b - a, c - a)
        gradient = -normal[:, :2] / normal[:, 2:]
        grade = max(grade, abs(gradient @ site.out).max())
        cross = max(cross, abs(gradient @ site.along).max())
    # Screen for a gentle in-game approach. The existing street can itself
    # run on a grade. These limits do not certify a real accessible route.
    if grade > .10 or cross > .10 or abs(target - source).max() > .16:
        raise ValueError("Steep grade")
    lo, hi = clearance(base, finish)
    # Keep 5 mm visible separation even at a crossing of two cut edges.
    if lo < .005 or hi > .011:
        raise ValueError("Inconsistent walk clearance")
    return dict(grade=grade, along_curb=cross, lowered=(source-target).max(),
                clearance=[lo, hi], samples=len(points))


def clearance(base, finish):
    # Difference of two linear faces is linear inside each clipped polygon.
    # Test the corners including edge/edge crossings, not just input vertices.
    pa, pb = (sh.polygons(tri[:, :, :2]) for tri in (base, finish))
    a, b = sh.STRtree(pb).query(pa, predicate="intersects")
    xy, refs = sh.get_coordinates(sh.intersection(pa[a], pb[b]), return_index=True)
    if not len(xy):
        raise ValueError("No common finish")

    def heights(tri):
        normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        return tri[:, 0, 2] - np.sum((xy - tri[:, 0, :2]) * normal[:, :2], axis=1) / normal[:, 2]

    delta = heights(finish[b[refs]]) - heights(base[a[refs]])
    return delta.min(), delta.max()


def profile(site, ground, avoid):
    for tree, margin, label in avoid:
        if len(tree.query(site.footprint(), predicate="dwithin", distance=margin)):
            raise ValueError(label)
    section = np.linspace(-site.extent, site.extent, 29)
    depths = np.array([START, .29, .315, .365, .46, .52, .85, 1.24, REAR])
    xy = site.world(np.stack(np.meshgrid(section, depths, indexing="ij"), axis=-1).reshape(-1, 2))
    z, labels = ground.probe(xy)
    labels = labels.reshape(-1, len(depths))
    if not ((labels[:, :2] == "Gutter").all() and (labels[:, 2:5] == "Curb").all()
            and np.isin(labels[:, 5:], ["SiteSlab", "SiteBrick"]).all()):
        raise ValueError("Interrupted curb or walk")
    if not np.isfinite(z).all():
        raise ValueError("Incomplete grade")


class Sources:
    def __init__(self, specs, loader=load):
        self.specs = specs
        self.data = {}
        self.load = loader

    def patch(self, key, site):
        if key not in self.data:
            spec, tri = self.load(key)
            if any(spec[k] != v for k, v in self.specs[key].items()):
                raise ValueError("Unexpected package " + key)
            p = tri["xyz"][:, :, :2]
            self.data[key] = (spec, tri, p.min(1), p.max(1))
        spec, tri, low, high = self.data[key]
        bounds = np.array(site.footprint().bounds).reshape(2, 2) * CM[:2] - spec["origin_cm"][:2]
        lo, hi = bounds.min(0) - 1, bounds.max(0) + 1
        ids = np.flatnonzero((high[:, 0] >= lo[0]) & (low[:, 0] <= hi[0])
                            & (high[:, 1] >= lo[1]) & (low[:, 1] <= hi[1]))
        return spec, ids, tri[ids]


def surgery(site, ground, sources, owners):
    patches, base, render, finish = {}, [], [], []
    for key in owners:
        spec, idx, tri = sources.patch(key, site)
        overlay = key.startswith("X")
        drop, faces = cut(site, ground, spec, tri, overlay)
        if not len(drop):
            continue
        old = tri[drop]
        xyz = world(old, spec)
        if not np.isfinite(faces["uv"]).all():
            raise ValueError("Invalid texture coordinates")
        before = xyz.mean(1)
        delta = before[:, 2] - ground.probe(before[:, :2])[0]
        if not np.isfinite(delta).all() or abs(delta - (.008 if overlay else 0)).max() > .001:
            raise ValueError("Unverified layer")
        labels = {spec["labels"][i].split("/")[-1] for i in old["slot"]}
        allowed = {"MI_3M_SiteSlab", "M_MS_Brick", "MI_3M_Concrete", "MI_sidewalk"}
        if not overlay:
            allowed |= {"MI_3M_Gutter", "MI_3M_Curb"}
        if not labels <= allowed:
            raise ValueError("Non-walk material")
        patches[key] = (idx[drop], faces)
        group = finish if overlay else render if "_" in key else base
        group.append(world(faces, spec))
    if len(base) != 1 or len(finish) != 1:
        raise ValueError("Ambiguous or missing walk")
    if render or any(k in patches for k in ("C314", "C320")):
        if len(render) != 1 or sorted(map(bytes, render[0])) != sorted(map(bytes, base[0])):
            raise ValueError("Streamed surface differs")
    measure = verify_surface(site, ground, base[0], finish[0])
    return patches, measure


def blockers():
    layout = json.loads((DATA.parent / "layout.json").read_bytes())
    # The 32 mm sign post needs much less room than a mast base.
    poles = [sh.Point(p["xyz"][:2]).buffer(.14 if p["kind"] == "post" else .40)
             for p in layout["poles"].values()]
    return [(sh.STRtree(poles), .01, "Traffic pole"), (driveways(), .65, "Driveway"),
            (sh.STRtree(sh.points(block_data()[0])), .65, "Existing fixture")]


def build(mode):
    sites = landings(roads.sources()[0])
    owners = json.loads((OUT / "owners.json").read_bytes())
    sources = Sources(json.loads((OUT / "all_inputs.json").read_bytes()))
    requested = PILOT if mode == "pilot" else set(sites)
    ground = Surface(surfaces(), np.asarray([sites[k].center for k in sorted(requested)]), 7)
    layout_hash = sha256((DATA.parent / "layout.json").read_bytes()).hexdigest()
    avoid = blockers()
    held, done, by_asset = {}, {}, defaultdict(list)
    occupied = defaultdict(set)
    for key in sorted(requested, key=lambda k:(k not in PILOT, k in EXTRA and mode == "full", k)):
        shift = 0.
        options = [sites[key]]
        if mode == "full" and key in EXTRA:
            shift, extent, dense = EXTRA[key]
            assert abs(shift) + FLAT <= 1.1
            options = [replace(sites[key], center=sites[key].center + shift * sites[key].along,
                               extent=extent, dense=dense)]
        elif key not in PILOT:
            options.extend([replace(sites[key], extent=1.44), replace(sites[key], dense=True),
                            replace(sites[key], extent=1.31, dense=True)])
        for site in options:
            try:
                profile(site, ground, avoid)
                patches, metrics = surgery(site, ground, sources, owners[key])
                if any(occupied[k].intersection(drop) for k, (drop, _) in patches.items()):
                    raise ValueError("Shares another cut")
                break
            except ValueError as error:
                if key in PILOT or (mode == "full" and key in EXTRA):
                    raise
                reason = str(error)
        else:
            held[key] = reason
            continue
        for asset, (drop, faces) in patches.items():
            by_asset[asset].append((drop, faces))
            occupied[asset].update(drop)
        done[key] = dict(assets=sorted(patches), extent=site.extent, dense=site.dense, **metrics)
        if shift:
            done[key]["shift"] = shift
    target = OUT / {"pilot": "output", "all": "expanded", "full": "full"}[mode]
    if mode == "full":
        previous = json.loads((OUT / "expanded/results.json").read_bytes())
        assert set(done) == set(previous["completed"]) | set(EXTRA)
        assert sorted(by_asset) == previous["assets"]
        for key in FROZEN:
            drops, faces = zip(*by_asset[key])
            assert (OUT / "expanded" / (key + ".drop")).read_bytes() == np.sort(np.concatenate(drops)).astype("<i4").tobytes()
            assert (OUT / "expanded" / (key + ".bin")).read_bytes() == np.concatenate(faces).tobytes()
    assert layout_hash == sha256((DATA.parent / "layout.json").read_bytes()).hexdigest()
    for key, pieces in by_asset.items():
        drops, faces = zip(*pieces)
        save(target, key, sources.data[key][0], np.sort(np.concatenate(drops)), np.concatenate(faces))
    report = dict(completed=done, held=held, assets=sorted(by_asset))
    if mode == "full":
        report["layout_sha256"] = layout_hash
    (target / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(mode, len(done), "landings", len(by_asset), "assets", Counter(held.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--all", action="store_const", dest="mode", const="all")
    options.add_argument("--full", action="store_const", dest="mode", const="full")
    build(parser.parse_args().mode or "pilot")
