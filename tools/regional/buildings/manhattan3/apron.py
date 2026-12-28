"""Finish a moved entry's grade check where R3 dirt leaves off at R2 hardscape."""

from functools import lru_cache

from sites import ROLLOUT, ROOT, digest, load, np, require, sh

R2 = "8706cb3e05c2cfa1c141c83af6eb94da7ece0ec58a466d30ad4cab03cb14b126"
WALK = ("SiteBrick", "SiteSlab")


@lru_cache(maxsize=4)
def surfaces(tiles):
    """Read the installed top surfaces for the corridor, including adjoining tiles."""
    path = ROLLOUT / "R2-test/mesh_map.json"
    require(digest(path) == R2, "Different R2 surfaces")
    data = load(path)
    result = []
    for tile in tiles:
        for kind in ("terrain", "road"):
            obj = data.get(f"SM_WP_{tile}_{kind}_block")
            if not obj:
                continue
            ref = obj["readback"]
            source = ROOT / ref["path"]
            require(digest(source) == ref["sha256"], "Changed pavement")
            faces = np.fromfile(
                source,
                dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", (6,))],
            )
            for slot, name in enumerate(obj["labels"]):
                if name not in (*WALK, "Road", "Asphalt"):
                    continue
                local = faces["xyz"][faces["slot"] == slot]
                xyz = (local + np.array(obj["actor_origin_ue_cm"])) / [
                    100,
                    -100,
                    100,
                ] + [0, 0, 10]
                result.append((name, xyz, sh.STRtree(sh.polygons(xyz[:, :, :2]))))
    return result


def paved_end(plan, a, b, origin, frame, grade):
    """Shorten a street-centre ray to the near walk. Do not extrapolate across gaps."""
    require(plan.get("context", {}).get("tile"), "No regional pavement context")
    world = np.array([a, b]) @ frame.T + origin
    ray = sh.LineString(world)
    index = load(ROLLOUT / "R3/grade/index.json")
    tiles = tuple(
        sorted(
            {
                rec["area"]
                for rec in index.values()
                if not rec["far"] and sh.box(*rec["xy"]).distance(ray) < 1
            }
        )
    )
    parts = surfaces(tiles)
    hits = []
    for name, xyz, tree in parts:
        ids = tree.query(ray, predicate="intersects")
        if not ids.size:
            continue
        xy = sh.get_coordinates(sh.intersection(tree.geometries[ids], ray))
        hits.append((float(np.min(np.linalg.norm(xy - world[0], axis=1))), name))
    distance = ray.length
    if hits and min(hits)[1] in WALK:
        distance = min(distance, min(hits)[0] + 0.35)
    require(distance > 0.05, "No approach segment")
    endpoint = a + (b - a) * (distance / ray.length)

    def height(p):
        point = p @ frame.T + origin
        try:
            z = grade([p])[0]
            # Independently verify each last sample. The R3 dirt edge and
            # the R2 road edge were quantized in different local frames.
            if np.linalg.norm(p - b) <= 0.56:
                for name, _, tree in parts:
                    if (
                        name in ("Asphalt", "Road")
                        and tree.query(
                            sh.Point(point), predicate="dwithin", distance=0.005
                        ).size
                    ):
                        return z, name + " edge"
            return z, "Terrain"
        except ValueError as err:
            if str(err) != "terrain gap":
                raise
        values, names = [], set()
        for name, xyz, tree in parts:
            # A road edge can support the very last shoulder sample. Never use
            # road or gutter triangles to bridge a missing run through the yard.
            if name not in WALK and np.linalg.norm(p - b) > 0.62:
                continue
            for face in xyz[tree.query(sh.Point(point), predicate="intersects")]:
                n = np.cross(face[1] - face[0], face[2] - face[0])
                if abs(n[2]) > 1e-10:
                    values.append(face[0, 2] - n[:2] @ (point - face[0, :2]) / n[2])
                    names.add(name)
        require(
            values and len(names) == 1 and max(values) - min(values) < 0.002,
            "Missing or mixed approach surfaces",
        )
        return min(values), names.pop()

    return endpoint, height


def run_grade(heights, materials, distance):
    """Separate a discrete final road-edge step on each actual crossing."""
    rises = abs(np.diff(heights, axis=0))
    lip = None
    if materials is not None:
        on_road = np.isin(materials, ("Asphalt", "Road", "Asphalt edge", "Road edge"))
        require(not on_road[:-1].any(), "Road inside the approach")
        crossing = on_road[-1]
        if len(rises) > 2 and crossing.any():
            lip = float(rises[-1, crossing].max())
            require(lip <= 0.11, "High transition at road edge")
            rises[-1, crossing] = 0
    return float(rises.max() * len(rises) / distance), lip
