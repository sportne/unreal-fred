"""Bake the four M5 Wolfe assemblies for the isolated regional preview.

Run with desktop Python after transfer/build.py --refs T04 T06 T07 T08.
Each site uses the regional02 buffer format, in UE cm relative to a world
pivot. Keep face winding across the Y reflection for UE per-face normals.
Bake the kit's object UV transform before converting V. The static meshes
then use the ordinary finishes without instance custom data.
"""

import json
import sys
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from manhattan.sites import ROLLOUT, ROOT, load, np, read, require, sh
from residential import site_evidence as survey
from transfer import build, context, seal
from urban import site_evidence

# manhattan.sites registers the R11 tools and local numeric dependencies.
# isort: split
from inspect_fit import axes

OUT = ROLLOUT / "Wolfe6/geometry"
SITES = {"317": "T04", "319": "T07", "320": "T08", "324": "T06"}
PROFILES = {"light": (), "mixed": ("320", "324"), "detailed": tuple(SITES)}
UE = np.array([100, -100, 100])


def stock():
    """The only two stock parts in these fits, including their original UVs."""
    meshes = load(ROLLOUT / "R9/kit/transfer.json")["meshes"]
    result = {}
    for key, digest in {
        "wall_unit": "be25a2300fb0fcdbfdde75c3670644ad14152995d0456d4bbc92485e4d49e4c8",
        "molding": "dbb2c726961defb98edebc5e0af0160552e8c8d6eb3a1829767382af85ed0f8e",
    }.items():
        rows = meshes[key]["tri"]
        require(sha256(json.dumps(rows).encode()).hexdigest() == digest, key)
        result[key] = []
        for mat, *points in rows:
            xyzuv = np.reshape(points, (3, 5))
            result[key].append((mat, xyzuv[:, :3], xyzuv[:, 3:]))
    return result


def triangulate(points):
    """Keep the concave ridge and cornice profiles, including their UV corners."""
    if len(points) == 3:
        return [(0, 1, 2)]
    if len(points) == 4:  # The M5 quads in this selection are convex.
        return [(0, 1, 2), (0, 2, 3)]
    normal = np.cross(points, np.roll(points, -1, axis=0)).sum(axis=0)
    xy = np.delete(points, np.argmax(abs(normal)), axis=1)
    outline = sh.Polygon(xy)
    require(outline.is_valid and outline.area > 0, "Invalid profile")
    indices = {tuple(p): i for i, p in enumerate(xy)}
    pieces = sh.constrained_delaunay_triangles(outline)
    require(len(pieces.geoms) == len(points) - 2, "Incomplete profile")
    result = []
    for tri in pieces.geoms:
        ids = [indices[p] for p in tri.exterior.coords[:-1]]
        if tri.exterior.is_ccw != outline.exterior.is_ccw:
            ids.reverse()
        result.append(ids)
    return result


def place(row, faces):
    """Yield the real kit faces in the M5 local frame, +Y toward the rear."""
    require(min(row["scale"]) > 0, row["id"])
    rotation = axes(row)
    for material, xyz, uv in faces:
        finish = row["overrides"].get(material, material)
        uv = np.asarray(uv)
        if finish.startswith("d_"):
            du, dv, u, v = row["wall_uv"]
            uv = uv * [du, dv] + [u, v]
            finish = finish[2:]
        points = np.asarray(xyz)
        faces_ix = triangulate(points)
        placed = (points * row["scale"]) @ rotation + row["loc"]
        yield finish, placed[faces_ix], uv[faces_ix]


def sidewalk_edge(slab, left, start, right, end):
    """Clip the Wolfe slab at the old approach and keep each break at its inner edge."""
    shapes = sh.polygons(slab[:, :, :2])
    patch = sh.union_all(shapes).intersection(sh.box(left, start, right, end))
    require(patch.geom_type == "Polygon" and not patch.interiors, "Broken sidewalk")
    xy = sh.get_coordinates(patch)[:-1]
    xy = xy[xy[:, 1] > start + 1e-6]
    xy = xy[xy[:, 0].argsort()]
    require(
        len(xy) >= 2
        and xy[0, 0] == left
        and xy[-1, 0] == right
        and np.all(np.diff(xy[:, 0]) > 0)
        and xy[:, 1].max() < end,
        "Incomplete sidewalk edge",
    )
    # Probe just inside the surface to avoid a roundoff miss on a triangle edge.
    return np.column_stack((xy, survey._heights(slab, xy - [0, 1e-6])))


def paving(model, layers):
    """Join each front stair to its own modeled slab on the sloping terrain.

    The M5 studio used a patch in a background plane. Here the proposed
    concrete has actual depth at the edges and stops just inside the riser.
    """
    site = model["site"]
    ground = np.concatenate(list(layers.values()))
    walks = []
    report = []
    for left, start, right, back in site["surround"]["paving"]:
        (pad,) = [
            p
            for p in model["design"]["landings"]
            if p["yaw"] == 0 and left < p["toe"][0] < right
        ]
        end = pad["toe"][1] + 0.01
        require(start < end <= back, "Path misses stair")
        xs = np.linspace(left, right, 101)
        slab = layers[site["walk_material"]]
        joint = sidewalk_edge(slab, left, start, right, end)
        boundary = np.interp(xs, joint[:, 0], joint[:, 1])
        width = np.column_stack((xs, boundary))
        sidewalk = survey._heights(slab, width - [0, 1e-6])
        seam = np.interp(xs, joint[:, 0], joint[:, 2])
        require(np.max(abs(seam - sidewalk)) < 0.0001, "Uneven sidewalk joint")

        # Meet the sidewalk flush, tuck the end underneath it, then blend
        # into the raised path over the first half metre toward the stair.
        count = int(np.ceil((end - boundary.min()) / 0.5))
        ys = np.linspace(joint[:, 1], end, count + 1)[1:]
        xy = np.column_stack((np.tile(joint[:, 0], count), ys.ravel()))
        z = survey._heights(ground, xy) + 0.014
        run = np.column_stack((xy, z)).reshape(count, len(joint), 3)
        buried = joint - [0, 0.008, 0.0015]
        inset = np.interp(xs, buried[:, 0], buried[:, 1])
        cover = survey._heights(slab, np.column_stack((xs, inset))) - np.interp(
            xs, buried[:, 0], buried[:, 2]
        )
        require(cover.min() > 0, "Exposed path end at sidewalk")
        grid = [buried, joint, *run]
        top, skirt = [], []
        edges = list(pairwise(buried))
        for front, rear in pairwise(grid):
            for (a, b), (d, c) in zip(pairwise(front), pairwise(rear), strict=True):
                top.extend([(a, b, c), (a, c, d)])
            edges.extend([(front[-1], rear[-1]), (rear[0], front[0])])
        low = np.array([0, 0, 0.06])
        for a, b in edges:
            skirt.extend([(a - low, b - low, b), (a - low, b, a)])
        top, skirt = np.array(top), np.array(skirt)
        walks.append(("cast", top, top[:, :, :2]))
        # Side UVs run along the strip, with height as their second axis.
        uv = skirt[:, :, [1, 2]]
        lip = 2 * (len(joint) - 1)
        uv[:lip] = skirt[:lip, :, [0, 2]]
        walks.append(("cast", skirt, uv))

        # Only the buried end and exact join should be at or below grade.
        probes = [(x, y) for x, y0 in width for y in np.linspace(y0 + 0.001, end, 101)]
        lift = survey._heights(top, probes) - survey._heights(ground, probes)
        require(lift.min() > 0 and lift.max() < 0.035, "Check path against grade")
        rise = pad["first"] - survey._heights(top, [(x, end - 0.01) for x in xs])
        require(rise.min() > 0 and rise.max() <= 0.22, "Check step above path")
        report.append(
            {
                "door": pad["door"],
                "joint": joint.tolist(),
                "old_overlap_mm": np.round(
                    (np.array([boundary.min(), boundary.max()]) - start) * 1000, 2
                ).tolist(),
                "overlap_mm": round(float((boundary - inset).max()) * 1000, 2),
                "min_embed_mm": round(float(cover.min()) * 1000, 2),
                "lift_mm": np.round([lift.min() * 1000, lift.max() * 1000], 2).tolist(),
                "rise_m": np.round([rise.min(), rise.max()], 4).tolist(),
                "probes": len(probes),
                "walk_hits": len(sidewalk),
            }
        )
    return walks, report


def foundation(model, layers, kit):
    """Check bottoms of the actual walls, decks, steps and buried post bases."""
    probes, bottom = [], []
    bases = (
        "/steps/landing",
        "/steps/step/",
        "/course/foundation/",
        "/course/porch_deck/",
        "/course/deck/",
        "/course/side_posts/",
    )
    for row in model["economy"]:
        wall = row["mesh"] == "wall_unit" and row["loc"][2] < 0
        if not wall and not any(token in row["id"] for token in bases):
            continue
        tri = np.concatenate([xyz for _, xyz, _ in place(row, kit[row["mesh"]])])
        pts = tri.reshape(-1, 3)
        z = min(pts[:, 2])
        footprint = sh.MultiPoint(pts[pts[:, 2] == z, :2]).convex_hull
        xy = sh.get_coordinates(footprint.segmentize(0.08))
        probes.extend(xy)
        bottom.extend([z] * len(xy))
    grade = survey._heights(np.concatenate(list(layers.values())), probes)
    cover = grade - bottom
    require(cover.min() > 0, "Exposed foundation foot")
    return {"probes": len(probes), "min_cover_m": round(float(cover.min()), 4)}


def bake(model, tier, kit, walks):
    site = model["site"]
    a, b = site["frame"]["right"]
    require(abs(np.hypot(a, b) - 1) < 1e-9, "Invalid site orientation")
    pivot = (np.asarray(site["frame"]["origin"]) - [0, 0, 10]) * UE
    orient = np.array([[a, b, 0], [-b, a, 0], [0, 0, 1]])
    shapes = kit | model["definitions"]
    batches = []
    for row in model[tier]:
        require(row["site"] == site["id"], "Wrong site")
        batches.extend(place(row, shapes[row["mesh"]]))
    batches.extend(walks)
    batches.sort(key=lambda t: t[0])
    slots = sorted({k for k, _, _ in batches})
    ids = np.concatenate(
        [np.full(len(xyz), slots.index(k), "<i4") for k, xyz, _ in batches]
    )
    xyz = np.asarray(np.concatenate([v for _, v, _ in batches]) @ orient * UE, "<f4")
    uv = np.concatenate([t for _, _, t in batches]).astype("<f4")
    uv[:, :, 1] = 1 - uv[:, :, 1]
    normals = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    require(np.isfinite(xyz).all() and np.isfinite(uv).all(), "Nonfinite geometry")
    require((np.linalg.norm(normals, axis=1) > 1e-6).all(), "Degenerate face")
    # The regional02 reference uses constant UVs for some solid colors.
    if tier != "previous":
        require(
            (abs(np.linalg.det(np.diff(uv, axis=1))) > 1e-10).all(), "Collapsed UVs"
        )
    raw = xyz.tobytes() + uv.tobytes() + ids.tobytes()
    require(len(raw) == 64 * len(ids), "Bad mesh buffer")
    return raw, {
        "id": site["id"],
        "tier": tier,
        "pivot": pivot.tolist(),
        "slots": slots,
        "triangles": len(ids),
        "sha": sha256(raw).hexdigest(),
    }


def main():
    seal.verify()
    kit = stock()
    sites = context.load_sites()
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    links = read("Saved/roads6/plan/region.json", pins)["links"]
    inputs, checks = {}, {}
    for stem, ref in SITES.items():
        fit = load(HERE.parent / "transfer/fits" / (ref + ".json"))
        model = load(build.OUT / (stem + ".json"))
        original = sites[fit["evidence"]["id"]]
        require(
            model == json.loads(json.dumps(build.assemble(original, fit))),
            "Stale fit " + stem,
        )
        site = model["site"]
        require(site["address"] == stem + " Wolfe" and site["ref"] == ref, "Wrong site")
        layers = survey.surfaces(site)
        walks, paths = paving(model, layers)
        checks[stem] = {
            "street": site_evidence._street(site, links),
            "paths": paths,
            "stairs": site_evidence._landings(site, layers, model),
            "foundation": foundation(model, layers, kit),
            "path_triangles": sum(len(xyz) for _, xyz, _ in walks),
        }
        for tier in ("economy", "detailed"):
            inputs[stem, tier] = bake(model, tier, kit, walks)

    for profile, detailed in PROFILES.items():
        folder = OUT / profile
        folder.mkdir(parents=True, exist_ok=True)
        manifest = {}
        for stem in SITES:
            tier = "detailed" if stem in detailed else "economy"
            raw, manifest[stem] = inputs[stem, tier]
            path = folder / (stem + ".bin")
            if not path.exists() or path.read_bytes() != raw:
                path.write_bytes(raw)
        path = folder / "manifest.json"
        if not path.exists() or load(path) != manifest:
            path.write_text(json.dumps(manifest, indent=2) + "\n")
        print(profile, sum(m["triangles"] for m in manifest.values()), "triangles")
    (OUT / "contacts.json").write_text(
        json.dumps(checks, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
