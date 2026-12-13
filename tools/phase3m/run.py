"""Build and check a Market Square street transfer without Blender or Unreal."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT = HERE / "william_caroline.json"
BASE = "Art/MarketSquare-2B.json"
STUDY = "tools/phase3m/perimeter.json"
FILES = ("site.json", "report.json", "probes.json")
TILE_KEYS = {"u_street", "v_street", "u_extent", "v_extent", "widen",
             "stripe_legs", "ramp_legs", "profile", "finish", "tile_m"}
PROFILE = {"curb_height", "cap_width", "gutter_width", "gutter_slope",
           "return_radius", "crossing_offset", "crossing_width", "ramp_depth",
           "flare_length", "target_crossfall", "tie_length", "bevel",
           "stripe_width", "stripe_gap", "stripe_length", "crown_rise"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(data, allowed, context):
    require(isinstance(data, dict), f"{context} must be an object")
    unknown = sorted(set(data) - allowed)
    require(not unknown, f"Unrecognized {context} keys {unknown}")


def distinct(entries):
    result = {}
    for key, value in entries:
        require(key not in result, f"Duplicate JSON key {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=distinct)


def encode(obj):
    return json.dumps(obj, separators=(",", ":"), allow_nan=False).encode("utf8")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def numbers(values):
    return all(type(v) in (int, float) and math.isfinite(v) for v in values)


def source_path(name):
    require(isinstance(name, str) and name and not Path(name).anchor and ".." not in Path(name).parts,
            "Sources must be project-relative paths")
    path = (ROOT/name).resolve()
    require(path.is_relative_to(ROOT) and path.is_file(), f"Missing or external source {name}")
    return path


def validate_recipe(recipe, study):
    common = {"schema", "base", "study", "ue"}
    require(isinstance(recipe, dict) and type(recipe.get("schema")) is int
            and recipe["schema"] == 1, "Expected recipe schema 1")
    combined = "junctions" in recipe
    fields(recipe, common | ({"junctions", "continuous", "frontages"} if combined else TILE_KEYS), "recipe")
    continuous = recipe.get("continuous", False)
    require(type(continuous) is bool, "continuous must be true or false")
    if "frontages" in recipe:
        changes = recipe["frontages"]
        fields(changes, {"george_start", "alley_flare"}, "frontages")
        require(continuous and len(changes) == 2 and numbers(changes.values())
                and 8.91 <= changes["george_start"] <= 9.21 and 1.6 <= changes["alley_flare"] <= 3,
                "Frontages require a continuous block, a stop in the corner cell and a clear flare")
    if "ue" in recipe:
        ue = recipe["ue"]
        fields(ue, {"release", "site", "template"}, "UE")
        require(all(isinstance(ue.get(k), str) and ue[k] for k in ("release", "site", "template"))
                and re.fullmatch(r"3M(?:[2-9]|[1-9][0-9]+)", ue["release"])
                and ue["template"] == "/Game/MarketSquare/Streets/L_MarketSquare_3M1"
                and not Path(ue["site"]).anchor and Path(ue["site"]).name == "site.json"
                and (ROOT/ue["site"]).resolve().is_relative_to(ROOT/"Saved"),
                "UE needs release 3M2 or later, the 3M1 template and a site.json under Saved/")
    tiles = recipe["junctions"] if combined else [recipe]
    require(isinstance(tiles, list) and tiles, "Expected at least one junction")
    streets = {s["name"]: s for s in study["streets"]}
    bounds = []
    for tile in tiles:
        if combined:
            fields(tile, TILE_KEYS, "junction")
        axes = []
        for axis in "uv":
            street = streets.get(tile.get(axis + "_street"))
            require(street and street["axis"] == axis, f"Unknown or swapped {axis}_street")
            b = street["bands"]
            require(len(b) == 5 and numbers(b) and (sorted(b) in (b, b[::-1]))
                    and len(set(b)) == 5, "Street needs five ordered bands")
            axes.append(b)
        rect = []
        for axis, bands in zip("uv", reversed(axes)):
            limits = tile.get(axis + "_extent")
            require(isinstance(limits, list) and len(limits) == 2 and numbers(limits),
                    f"{axis}_extent needs two finite metre offsets")
            a, b = (bands[2] + n for n in limits)
            require(a <= min(bands) and max(bands) <= b,
                    f"{axis}_extent must cover both sidewalks at the intersection")
            rect.append((a, b))
        for prior in bounds:
            tolerance = 1e-6 if continuous else 0
            require(any(hi < x+tolerance or lo > y-tolerance for (lo, hi), (x, y) in zip(rect, prior)),
                    "Overlapping or touching junction extents")
        bounds.append(rect)
        for key in ("ramp_legs", "stripe_legs"):
            legs = tile.get(key)
            require(isinstance(legs, list) and len(set(legs)) == len(legs)
                    and set(legs) <= {"u+", "u-", "v+", "v-"}, f"Invalid or missing {key}")
        widen = tile.get("widen", {})
        fields(widen, {"amount", "full", "end"}, "widen")
        require(numbers(widen.values()) and widen.get("amount", 0) >= 0, "Invalid widening")
        if widen.get("amount"):
            require(0 <= widen["full"] < widen["end"] and widen["amount"] < abs(axes[0][1]-axes[0][2]),
                    "Widening needs a positive taper and room for roadway")
        profile = tile.get("profile", {})
        fields(profile, PROFILE, "profile")
        merged = {**study["trial"], **profile}
        values = [merged[k] for k in PROFILE if k in merged]
        require(numbers(values) and min(values) > 0, "Profile values must be finite and positive")
        require(merged["cap_width"] < merged["ramp_depth"] and
                merged["return_radius"] + merged["crossing_width"]/2 <= merged["crossing_offset"],
                "Ramp or crossing does not fit")
        finish = tile.get("finish", {})
        fields(finish, {"block", "block_u", "block_v", "far"}, "finish")
        require(set(finish.values()) <= {"SiteBrick", "SiteSidewalk", "Concrete"},
                "Use SiteBrick, SiteSidewalk or Concrete for walk finishes")
        sizes = tile.get("tile_m", {})
        fields(sizes, {"Asphalt", "Concrete", "Gutter", "Curb", "Stripe"}, "tile_m")
        require(numbers(sizes.values()) and all(v > 0 for v in sizes.values()), "Invalid tile size")
    if not continuous:
        return tiles
    require(len(tiles) == 4, "A continuous block needs four corners")
    # The sign of the block-facing sidewalk offset selects the inward arm.
    # Keep validation metadata separate from the recipe passed to streets.build.
    arms = {}
    result = []
    for tile, rect in zip(tiles, bounds):
        directions = {}
        for axis, other, (lo, hi) in zip("uv", "vu", rect):
            key = tile[axis+"_street"]
            bands = streets[tile[other+"_street"]]["bands"]
            direction = "+" if bands[0] > bands[2] else "-"
            directions[axis] = direction
            arms.setdefault(key, []).append((direction, hi if direction=="+" else lo))
        expected = {axis+sign for axis,sign in directions.items()}
        require(set(tile["ramp_legs"]) == set(tile["stripe_legs"]) == expected,
                "Each continuous corner needs both block-facing ramps and crossings")
        result.append(dict(tile, _joins=directions))
    require(len(arms) == 4, "Expected two streets on each axis")
    for key, ends in arms.items():
        require(len(ends) == 2 and ends[0][0] != ends[1][0]
                and abs(ends[0][1]-ends[1][1]) < 1e-6,
                f"Continuous extents must meet on {key}")
    return result


def reconstruct(base):
    """Reproduce just the approved sidewalk, omitting the unrelated court build."""
    for dep in ("tools/phase3f", "tools/phase3l", "Saved/research/lidar/packages"):
        path = str(ROOT/dep)
        if path not in sys.path:
            sys.path.append(path)
    try:
        import square
        import end_routes
        import site_detail
    except ImportError as exc:
        raise ValueError(f"{exc}. Install dependencies in tools/phase3m/README.md") from exc
    source = {m["name"]: m for m in base["meshes"]}
    require({"SM_Road", "SM_Sidewalk"} <= source.keys() and base["zero_navd88_m"] == 10,
            "Expected a 2B transfer with road, sidewalk and 10 m origin")
    walk = square.north_pad(square.join_boundary(source["SM_Sidewalk"]),
                            {k: square.Surface(k) for k in square.KINDS})
    end_routes.passage(walk, end_routes.Piece("SM_ChurchPassage", "blocks"),
                       end_routes.Piece("SM_ChurchThreshold", "landing"))
    sidewalk, _ = site_detail.ground_record(walk)
    site_detail.stair_cheek(sidewalk)
    return source["SM_Road"], sidewalk


def frontage_sources(base):
    """Reproduce the exact 3L.1 terrain beneath the existing building actors."""
    import square
    import site_detail
    source = {m["name"]: m for m in base["meshes"]}
    ground = square.north_pad(square.join_boundary(source["SM_Ground"]),
                              {k: square.Surface(k) for k in square.KINDS})
    ground = site_detail.ground_record(ground)[0]
    return ground, source["SM_Alley"]


def det(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def projected(mesh):
    v = mesh["vertices"]
    return .5 * math.fsum(det(v[a], v[b], v[c]) for a, b, c in mesh["faces"])


def check_geometry(mesh, report, tiles=None):
    """Independently measure the serialized patch, including packed UV precision."""
    points, uv = mesh["vertices"], mesh["uv0"]
    packed = [struct.unpack("ee", struct.pack("ee", *p)) for p in uv]
    start, minimum = 0, math.inf
    joins = {}
    for index, tile in enumerate(report["tiles"]):
        end = start + tile["new_faces"]
        edges, grades, materials = Counter(), {}, {}
        area, height = 0., math.inf
        for j in range(start, end):
            f = mesh["faces"][j]
            a, b, c = (tuple(points[i]) for i in f)
            edges.update(((a,b),(b,c),(c,a)))
            dz = det(a,b,c)
            require(dz > 1e-10 and det(*(uv[i] for i in f)) < -1e-10,
                    f"Folded or collapsed geometry / UVs in face {j}")
            minimum = min(minimum, -det(*(packed[i] for i in f)))
            area += dz/2
            dx = (b[1]-a[1])*(c[2]-a[2]) - (b[2]-a[2])*(c[1]-a[1])
            dy = (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2])
            h = math.hypot(dx,dy,dz) / max(math.dist(a,b), math.dist(b,c), math.dist(a,c))
            height = min(height, h)
            material = mesh["materials"][mesh["slots"][j]]
            if tiles and "_joins" in tiles[index]:
                for edge in ((a,b),(b,c),(c,a)):
                    materials[edge] = material
            if material != "Curb":
                grades[material] = max(grades.get(material, 0), 100*math.hypot(dx,dy)/dz)
        require(max(edges.values()) == 1 and
                sum((b,a) not in edges for a,b in edges) == tile["boundary_edges"],
                "Non-manifold patch or incorrect seam count")
        if materials:
            spec = tiles[index]
            for axis, sign in spec["_joins"].items():
                street = spec[axis+"_street"]
                end_station = tile[axis+"_extent"][int(sign=="+")]
                def on_cut(p):
                    x, y, _ = p
                    station = (-2*x-y if axis=="u" else x-2*y) / math.sqrt(5)
                    return abs(station-end_station) < .001
                chain = {(a,b):materials[a,b] for a,b in edges if (b,a) not in edges
                         and on_cut(a) and on_cut(b)}
                require({"Curb","Gutter","Asphalt"} <= set(chain.values()),
                        f"Tapered or incomplete midpoint on {street}")
                if street in joins:
                    require(joins.pop(street) == {(b,a):m for (a,b),m in chain.items()},
                            f"Position or surface mismatch at {street} midpoint")
                else:
                    joins[street] = chain
        require(height >= .001 and abs(height*1000-tile["min_triangle_altitude_mm"]) < .001,
                "Patch triangle altitude below 1 mm or inconsistent report")
        require(area > 0 and abs(tile["projected_m2"]-area) < .001, "Incorrect projected area")
        require(max(grades.values()) <= 20 and grades.keys() == tile["grades"].keys()
                and all(abs(tile["grades"][k]-value) < .01 for k,value in grades.items()),
                "Non-curb grade exceeds 20% or report disagrees with mesh")
        start = end
    require(not joins, "An internal street join has no partner")
    require(minimum > 1e-7 and abs(minimum-report["half_uv_min_det"]) < 1e-9,
            "UVs collapse after half precision packing or report is inconsistent")


def validate_outputs(folder, tiles):
    site, report, probes = (read(folder/name) for name in FILES)
    meshes = {m["name"]: m for m in site["meshes"]}
    actors = {i["name"]: i for i in site["instances"]}
    frontages = "frontages" in report
    count = 4 if frontages else 3
    if frontages:
        require("M_Ground" in actors and "SM_Ground" in site["disable_collision"],
                "Regraded street must replace original collision")
    require(len(meshes) == len(site["meshes"]) == count and len(actors) == len(site["instances"]) == count
            and {a["mesh"] for a in actors.values()} == set(meshes)
            and set(site["collision"]) == set(actors)
            and set(site["hide"]) == set(site["disable_collision"]),
            "Mesh, instance or collision set is inconsistent")
    for m in meshes.values():
        xyz, uv, names = m["vertices"], m["uv0"], m["materials"]
        require(len(xyz) == len(uv) > 0 and len(m["slots"]) == len(m["faces"]) > 0
                and set(names) <= set(site["materials"])
                and set(m["slots"]) == set(range(len(names))), f"Bad arrays or slots in {m['name']}")
        require(all(len(p) == 3 and numbers(p) for p in xyz)
                and all(len(t) == 2 and numbers(t) for t in uv), "Invalid vertex or texture coordinate")
        for face in m["faces"]:
            require(len(face) == len(set(face)) == 3 and
                    all(type(i) is int and 0 <= i < len(xyz) for i in face), "Invalid triangle indices")
    records = report["tiles"]
    require(len(records) == len(tiles) and all(t["cut_faces"] and t["new_faces"] and
            t["boundary_edges"] for t in records), "Missing cut, patch or seam report")
    require(sum(r["new_faces"] for r in records) == len(meshes["SM_3M_Junction"]["faces"]),
            "Junction mesh and report triangle counts disagree")
    check_geometry(meshes["SM_3M_Junction"], report, tiles)
    for tile, record in zip(tiles, records):
        require(record["name"] == tile["u_street"] + "_" + tile["v_street"],
                "Report does not match requested junction")
        crossings = {row["leg"]: row for row in record["crossings"]}
        require(set(crossings) == set(tile["stripe_legs"]) | set(tile["ramp_legs"]),
                "Unexpected or missing crossing")
        for leg, crossing in crossings.items():
            require(crossing["ramp"] == (leg in tile["ramp_legs"]) and
                    bool(crossing["stripes"]) == (leg in tile["stripe_legs"]),
                    f"Paint or ramp missing at {leg}")
    require(isinstance(probes, list) and probes and {p["tile"] for p in probes} ==
            {t["name"] for t in records}, "Missing per-junction probes")
    for p in probes:
        u, v, x, y, z0, z = (p[k] for k in ("u", "v", "x_cm", "y_cm", "old_z_cm", "new_z_cm"))
        require(numbers((u,v,x,y,z0,z)) and p["kind"] and
                math.hypot(x-100*(-2*u+v)/math.sqrt(5), y-100*(u+2*v)/math.sqrt(5)) < .2,
                "Invalid Unreal probe or inconsistent coordinate frame")
    return site, report, probes


def publish(stage, out, refresh):
    if not out.exists():
        stage.rename(out)
        return
    names = {*FILES, "manifest.json"}
    require(not out.is_symlink() and {p.name for p in out.iterdir()} == names
            and all(p.is_file() and not p.is_symlink() for p in out.iterdir()),
            f"Unexpected contents in {out}. Use a fresh --out folder")
    previous = read(out/"manifest.json")
    require(isinstance(previous, dict) and previous.get("generator") == "MarketSquareStreets"
            and previous.get("schema") == 1
            and previous.get("outputs") == {name:digest(out/name) for name in FILES}
            and read(out/"site.json").get("recipe_sha256") == previous.get("recipe_sha256"),
            f"Unrecognized or edited build in {out}. Use a fresh --out folder")
    if digest(out/"manifest.json") == digest(stage/"manifest.json"):
        return
    require(refresh, f"Different build in {out}. Use --refresh or choose a new --out folder")
    # Keep the old directory intact, on the same volume, until publication succeeds.
    prefix = f"{out.name}.prev-{previous['outputs']['site.json'][:12]}"
    backup = out.with_name(prefix)
    index = 1
    while backup.exists():
        index += 1
        backup = out.with_name(f"{prefix}-{index}")
    out.rename(backup)
    try:
        stage.rename(out)
    except BaseException:
        backup.rename(out)
        raise
    print(f"Archived previous build at {backup}")


def generate(path=DEFAULT, out=None, refresh=False):
    require(__debug__, "Run with Python assertions enabled")
    recipe = read(path)
    require(isinstance(recipe, dict), "Expected a JSON object")
    study_path = source_path(recipe.get("study", STUDY))
    study = read(study_path)
    tiles = validate_recipe(recipe, study)
    base_path = source_path(recipe.get("base", BASE))
    if out is None:
        if "ue" in recipe:
            out = (ROOT / recipe["ue"]["site"]).parent
        else:
            out = ROOT / "Saved/phase3m2/reuse" / path.stem
    require(not out.is_symlink() and not getattr(out, "is_junction", lambda: False)(),
            "Output cannot be a link or junction")
    out = out.resolve()
    names = {*FILES, "manifest.json"}
    if out.exists():
        require(out.is_dir() and {p.name for p in out.iterdir()} == names,
                f"Refusing to overwrite {out}. Choose another --out directory")
    base = read(base_path)
    road, walk = reconstruct(base)
    inputs = dict(base=digest(base_path), study=digest(study_path), walk=sha256(encode(walk)).hexdigest())
    recipe_sha = digest(path)
    args = {k:v for k,v in recipe.items() if k not in ("base","study")}
    args.update(_road=road, _walk=walk, _study=study)
    footprint = projected(road) + projected(walk)
    faces = len(road["faces"]) + len(walk["faces"])
    if "frontages" in recipe:
        ground, alley = frontage_sources(base)
        inputs.update(ground=sha256(encode(ground)).hexdigest(), alley=sha256(encode(alley)).hexdigest())
        args.update(_ground=ground, _alley=alley)
        footprint += projected(ground) + projected(alley)
        # Bisect three shared edges at the material stop, two faces per edge.
        faces += len(ground["faces"]) + len(alley["faces"]) + 6
    import streets
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".junction-", dir=out.parent) as tmp:
        stage = Path(tmp)/"site"
        stage.mkdir()
        streets.build(args, stage)
        site, report, probes = validate_outputs(stage, tiles)
        require(abs(sum(map(projected, site["meshes"])) - footprint) < .001,
                "Generated road and sidewalk footprint changed")
        require(sum(len(m["faces"]) for m in site["meshes"]) ==
                faces + report.get("frontages", {}).get("retaining_faces", 0)
                + sum(t["new_faces"]-t["cut_faces"] for t in report["tiles"]),
                "Incorrect source cut count")
        site["recipe_sha256"] = recipe_sha
        for name, data in zip(FILES, (site, report, probes)):
            (stage/name).write_bytes(encode(data))
        outputs = {name:digest(stage/name) for name in FILES}
        manifest = dict(generator="MarketSquareStreets", schema=1, recipe_sha256=recipe_sha,
                        inputs=inputs, outputs=outputs)
        (stage/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
        require({p.name for p in stage.iterdir()} == names, "Unexpected builder output")
        publish(stage, out, refresh)
    return out, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", type=Path, default=DEFAULT)
    parser.add_argument("--out", type=Path, help="Override the output folder for offline work.")
    parser.add_argument("--refresh", action="store_true",
                        help="Archive an intact prior street build when the verified result changes.")
    args = parser.parse_args()
    try:
        folder, manifest = generate(args.recipe, args.out, args.refresh)
    except (AssertionError, ValueError, TypeError, OSError, ImportError, KeyError, IndexError,
            ArithmeticError) as exc:
        parser.exit(1, f"Street transfer failed ({type(exc).__name__}): {exc}\n")
    print(f"Verified {folder}  {manifest['outputs']['site.json']}")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
