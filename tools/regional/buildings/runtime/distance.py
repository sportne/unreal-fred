"""Build the four Wolfe render LODs from their verified M6 Light placements.

Run after wolfe/geometry.py with desktop Python. The M5 descriptions supply
part identity, surface roles and opening dimensions lost in a raw mesh. Replay
the Light buffers first so a stale description cannot supply the second LOD.
Collision and the long-range regional proxies remain separate.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wolfe import geometry as g  # registers the R11 layout and numeric dependencies

# isort: split
from storefronts.form_parts import face
from urban import urban_roofs

np, require = g.np, g.require
LIGHT = g.OUT / "light"
OUT = g.ROLLOUT / "M7/far"


def opening(spec, parts, rows, casing):
    """Retain the aperture, reveals, sash widths and individual lights.

    Collapse each sash onto one plane. With pale frames, keep the depth of
    the glass. The dark sash at 317 and the black lights at 320 and 324 read
    from the front of their frames. Keep that edge where the color changes.
    """
    depth, half = spec["depth"], spec["width"] / 2
    colors = rows[spec["id"]]["overrides"]
    panes = [p[0][1] for slot, p, _ in parts if slot == "glass"]
    if panes and colors["pine"] == colors["dark"]:
        depth = sum(panes) / len(panes)
    for slot, points, uv in parts:
        if slot == "dark":  # both jambs and the head
            yield face(slot, [(x, depth if y else 0, z) for x, y, z in points])
        elif slot in ("glass", "pine") and len({p[1] for p in points}) == 1:
            yield slot, [(x, depth, z) for x, _, z in points], uv
        elif casing and slot in ("trim", "stone") and max(p[1] for p in points) < 0:
            # The bright casing line contrasts with the cream walls.
            yield slot, points, uv
    yield face(
        "stone", [(-half, 0, 0), (half, 0, 0), (half, depth, 0), (-half, depth, 0)]
    )
    if spec["kind"] == "door":
        (leaf,) = spec["leaf_ids"]
        paint = rows[leaf]["overrides"]["door"]
        w = spec["leaf_width"] / 2
        h = spec["leaf_height"] + rows[leaf]["loc"][2] - spec["loc"][2]
        yield face(
            paint, [(-w, depth, 0), (w, depth, 0), (w, depth, h), (-w, depth, h)]
        )


def cornice(spec):
    """Keep the outline of the chimney caps and low roof with one bevel."""
    x, y, right, back = spec["box"]
    points = [(x, y), (right, y), (right, back), (x, back)]
    cap = spec["cornice"]
    z = spec["top"]
    profile = [(0, z - cap["height"] / 2), (cap["depth"], z), (0, z)]
    return urban_roofs._molding(points, set(cap["sides"]), profile)


def fascia(parts):
    """Reduce each stepped Light overhang to a rake and a soffit.

    The four profile segments in residential/house_roofs._overhang each
    have two triangles. Preserve both outside roof and inside wall edges.
    Flush edges already have a single quad.
    """
    i = 0
    while i < len(parts):
        if len(parts[i][1]) == 4:
            yield parts[i]
            i += 1
            continue
        run = [p for _, p, _ in parts[i : i + 8]]
        require(len(run) == 8 and all(len(p) == 3 for p in run), "Unexpected roof rim")
        for j in range(0, 8, 2):
            a, b = run[j : j + 2]
            require(a[0] == b[0] and a[2] == b[1], "Disconnected rim diagonal")
            if j:
                require(run[j - 2][1:] == [a[0], b[2]], "Disconnected rim profile")
        left, right = run[0][0], run[1][2]
        a, b = run[6][1:]
        low, high = (*left[:2], a[2]), (*right[:2], b[2])
        yield face("trim", [left, low, high, right])
        yield face("trim", [low, a, b, high])
        i += 8


def select(parts, keep):
    """Filter whole native faces by their outward normal in the part frame."""
    for item in parts:
        a, b, c = np.asarray(item[1])[:3]
        if keep(*np.cross(b - a, c - a)):
            yield item


def simplify(row, parts, design, rows):
    key = row["id"]
    if "/leaf/" in key or "/ridge/" in key:
        # Each opening includes its own leaf. Omit the thin metal ridge.
        return ()
    if key.endswith("/cornice"):
        (spec,) = [
            r for r in design["roofs"] if key.endswith("/" + r["tag"] + "/cornice")
        ]
        return cornice(spec)
    if key.endswith("/fascia"):
        return fascia(parts)
    if "/steps/" in key:
        if "/step/" in key or key.endswith("/landing"):
            return select(parts, lambda x, y, z: y <= 0 and z >= 0)
        if "/nosing/" in key:
            return select(parts, lambda x, y, z: y < 0)
        # Preserve the silhouette of the side service rail.
        return select(parts, lambda x, y, z: x != 0 or y < 0 or z > 0)
    if "/opening/" in key:
        (spec,) = [r for r in design["windows"] + design["doors"] if r["id"] == key]
        return opening(spec, parts, rows, design["finishes"]["front"] == "cream")
    if row["mesh"].startswith("boards_"):
        # Keep the actual shutter box, replacing its strips with one paint.
        box = [("trim", p, uv) for slot, p, uv in parts if slot == "espresso"]
        return select(box, lambda x, y, z: y <= 0 and z == 0)
    if "/course/" in key:
        if "/frieze/" in key:
            return select(parts, lambda x, y, z: x > 0 or y < 0)
        if "/foundation/" in key:
            return select(parts, lambda x, y, z: x != 0 or z > 0)
        if "deck/" in key:
            return select(parts, lambda x, y, z: y <= 0 and z >= 0)
        if "posts/" in key and row["scale"][2] > max(row["scale"][:2]):
            return select(parts, lambda x, y, z: z == 0)
    if "/edge/" in key and "/return/" in key:
        return select(parts, lambda x, y, z: y <= 0 and z == 0)
    if key.endswith("/ledge"):
        return select(parts, lambda x, y, z: y <= 0 and z <= 0)
    if key.endswith("/gable"):
        # 319 has twin pediments. Retain outer metal slopes, painted front,
        # exposed ends and underside, dropping concealed layers at the wall.
        trim = (p for p in parts if p[0] == "trim")
        metal = (p for p in parts if p[0] == "iron")
        return [
            *select(trim, lambda x, y, z: y <= 0 and z <= 0),
            *select(metal, lambda x, y, z: y <= 0 and z >= 0),
        ]
    return parts


def build(model, kit, walks, near, source):
    raw, record = g.bake(model, "economy", kit, walks)
    require(record == near and raw == source, "Light replay mismatch")
    design = model["design"]
    openings = {r["id"] for r in design["windows"] + design["doors"]}
    rows = {r["id"]: r for r in model["economy"]}
    require(
        len(rows) == len(model["economy"]) and openings <= rows.keys(),
        "Missing part",
    )
    shapes = kit | model["definitions"]
    # M6 paint equivalents of the distant texture averages. Keep the tiled
    # brick at 317 where there is no red pigment, and all wall siding.
    paint = {"slate": "lead"}
    if "barn_red" in near["slots"]:
        paint["brick"] = "barn_red"
    batches = []
    for row in rows.values():
        parts = simplify(row, shapes[row["mesh"]], design, rows)
        for slot, xyz, uv in g.place(row, parts):
            batches.append((paint.get(slot, slot), xyz, uv))
    # The complete approach follows the slope, including the buried joint.
    batches.extend(walks)
    empty = {"site": model["site"], "far": [], "definitions": {}}
    raw, far = g.bake(empty, "far", {}, batches)
    require(set(far["slots"]) <= set(near["slots"]), "New distant material")
    require(far["triangles"] < near["triangles"] / 2, "Insufficient reduction")
    return raw, far


def models():
    """Rebuild from the tracked fits so design metadata matches the placements."""
    g.seal.verify()
    sites = g.context.load_sites()
    for stem, ref in g.SITES.items():
        fit = g.load(g.build.HERE / "fits" / (ref + ".json"))
        site = sites[fit["evidence"]["id"]]
        require(
            fit["family"] == "urban"
            and site["ref"] == ref
            and site["address"] == stem + " Wolfe",
            "Wrong Wolfe description",
        )
        yield stem, g.build.urban.assemble(site, fit)


def main():
    kit = g.stock()
    near = g.load(LIGHT / "manifest.json")
    require(near.keys() == g.SITES.keys(), "Wrong Wolfe selection")
    buffers, manifest = {}, {}
    for stem, model in models():
        walks, _ = g.paving(model, g.survey.surfaces(model["site"]))
        buffers[stem], manifest[stem] = build(
            model, kit, walks, near[stem], (LIGHT / (stem + ".bin")).read_bytes()
        )
    OUT.mkdir(parents=True, exist_ok=True)
    for stem, data in buffers.items():
        path = OUT / (stem + ".bin")
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
        print(stem, near[stem]["triangles"], "->", manifest[stem]["triangles"])
    path = OUT / "manifest.json"
    if not path.exists() or g.load(path) != manifest:
        path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
