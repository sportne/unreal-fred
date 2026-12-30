"""Check actual packed geometry, pedestrian access and shared street ownership."""

import json
import sys
from importlib import import_module
from itertools import combinations
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from expansion import public, street, yards
else:
    from . import public, street, yards

GRID, kit, np, sh = public.GRID, public.kit, public.np, public.sh

# Independent service lanes and pedestrian paths well inside these sites.
# Their single surveyed boundary is not a sidewalk frontage.
INTERIOR_ONLY = {"IW", "JE", "JF", "JQ", "JS"}


def require(ok, key):
    if not ok:
        raise ValueError(key)


def meters(p):
    return np.asarray(p) / [100, -100, 100] + [0, 0, 10]


def check_ground(actors, group):
    meshes = group.geometry()
    require({r["mesh"] for r in actors.values()} >= meshes.keys(), "Unused shape")
    parts = {}
    for row in actors.values():
        path, name = row["mesh"], row["id"]
        if path not in meshes:
            asset = public.ROOT / "Content" / (path[6:] + ".uasset")
            require(asset.stat().st_size > 1024, "Missing " + path)
            continue
        role = row["role"]
        for faces in meshes[path].values():
            raw = np.concatenate(list(map(np.asarray, zip(*faces))), axis=2).astype(
                "<f4"
            )
            require(raw.shape == (len(faces), 3, 8) and np.isfinite(raw).all(), name)
            p = raw[:, :, :3]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            if role in (
                "pool terrace",
                "cemetery wall",
                "garden wall",
                "flagpole",
                "deck stripes",
                "fountain",
                "memorial",
                "grandstand",
                "billboard",
                "parking lights",
                "yard stock",
            ):
                require((np.linalg.norm(n, axis=1) > 0.001).all(), name)
                if role in ("cemetery wall", "garden wall", "billboard", "yard stock"):
                    require(
                        (np.sum(n * p.mean(1), axis=1).sum() < 0), "Reversed " + role
                    )
                continue
            if role == "open pad":
                require(len(faces) == 12 and (np.linalg.norm(n, axis=1) > 0.001).all(), name)
                require(np.sum(n * p.mean(1), axis=1).sum() < 0, "Reversed slab")
                xyz = meters(p + row["xyz_cm"])
                pad = sh.Polygon(group.DATA["pad"]).minimum_rotated_rectangle
                upper = xyz[np.isclose(xyz[:, :, 2], xyz[:, :, 2].max()).all(axis=1)]
                verify_area(sh.union_all(sh.polygons(upper[:, :, :2] @ GRID.T)), pad, name)
                grades = np.concatenate(
                    [z.ravel() for _, _, z in public._pieces(group.GROUND, pad, ["ground"])]
                )
                require(xyz[:, :, 2].min() < grades.min(), "Floating slab")
                require(0.065 < upper[0, 0, 2] - grades.max() < 0.12, "Buried slab")
                continue
            if role == "stone wall":
                require(
                    len(faces) == 12 and (np.linalg.norm(n, axis=1) > 0.001).all(), name
                )
                require(
                    (np.sum(n * p.mean(1), axis=1).sum() < 0), "Reversed stone wall"
                )
                xyz = meters(p + row["xyz_cm"]).reshape(-1, 3)
                plan = sh.MultiPoint(xyz[:, :2] @ GRID.T).convex_hull
                require(
                    plan.distance(group.lawns()) > 0.05,
                    "Stone wall encroaches on planting",
                )
                require(
                    (plan - group.yards()["I_Lot"]).area < 0.001,
                    "Wall beyond asphalt court",
                )
                require(
                    plan.distance(group.markings()["I_Lot"]) > 2, "Parking against wall"
                )
                continue
            batches = parts.setdefault(role, [])
            require((n[:, 2] < -0.001).all(), "Winding or collapsed face " + name)
            world = meters(p + row["xyz_cm"])
            centers = world.mean(1)
            if role == "curb apron":
                labels, lo, hi = ("Curb", "Gutter"), 0.001, 0.095
            elif role == "crossing":
                labels, lo, hi = ("Road", "Asphalt"), 0.0139, 0.0141
            elif role in ("parking paint", "loading paint", "field paint", "athletic paint"):
                labels, lo, hi = ("ground",), 0.0139, 0.0141
                centers = np.vstack([centers, world.reshape(-1, 3)])
            else:
                # C1/C2 overlap at independently rounded coordinates.
                labels, lo, hi = public.WALK, kit.LIFT - 0.0005, kit.LIFT + 0.0005
            top = np.max(
                [
                    public.central._heights(group.layers()[k], centers[:, :2])
                    for k in labels
                    if k in group.layers()
                ],
                axis=0,
            )
            dz = centers[:, 2] - top
            require(
                dz.min() >= lo and dz.max() <= hi,
                f"{name} offsets {dz.min():.6f} to {dz.max():.6f}",
            )
            batches.extend(sh.polygons(world[:, :, :2] @ GRID.T))
    plans = {}
    for key, faces in parts.items():
        plan = plans[key] = sh.union_all(faces)
        require(sh.area(faces).sum() - plan.area < 0.01, "Overlapping " + key)
        print(key, len(faces), "triangles", round(plan.area, 2), "m²")
    return plans


def verify_area(plan, expected, label):
    require((plan ^ expected).area < 0.008, "Missing or misplaced " + label)


def check_terrace(group, key, area, water, deck, waterline):
    from expansion import pool

    actor = next(row for row in group.placements() if row["id"] == key)

    def triangles(material):
        shapes = group.geometry()[actor["mesh"]][material]
        return meters(
            np.asarray([p for p, _, _ in shapes], dtype="<f4") + actor["xyz_cm"]
        )

    xyz = triangles(pool.PALETTE)
    level = xyz[np.all(np.isclose(xyz[:, :, 2], waterline), axis=1)]
    polygons = sh.polygons(level[:, :, :2] @ GRID.T)
    plan = sh.union_all(polygons)
    verify_area(plan, water, "waterline")
    require(sh.area(polygons).sum() - plan.area < 1e-4, "Water overlap")
    coping = area.buffer(0.075, join_style="mitre")
    require((coping & group.lawns()).area < 1e-5, "Planting on pool terrace")
    # Buffer winding is implementation-dependent. Verify exposed sides on
    # the actual packed mesh, including the fascia on each outside corner.
    xyz = triangles(public.GRAVEL)
    g = np.dstack((xyz[:, :, :2] @ GRID.T, xyz[:, :, 2]))
    sides = g[
        np.isclose(g[:, :, 2].max(1), deck) & np.isclose(g[:, :, 2].min(1), deck - 0.08)
    ]
    require(len(sides) == 2 * (len(coping.exterior.coords) - 1), "Missing pool coping")
    n = np.cross(sides[:, 1] - sides[:, 0], sides[:, 2] - sides[:, 0])
    t = sides.mean(1)[:, :2]
    d = n[:, :2] / np.linalg.norm(n[:, :2], axis=1)[:, None]
    require(
        sh.contains_xy(area, *(t - 0.12 * d).T).all()
        and not sh.contains_xy(area, *(t + 0.12 * d).T).any(),
        "Backwards pool coping",
    )
    samples = sh.get_coordinates(polygons) @ GRID
    height = public.central._heights(group.layers()["ground"], samples)
    require(
        np.isfinite(height).all() and max(height) < waterline - 0.02,
        "Ground through water",
    )
    for _, _, z in public._pieces(group.GROUND, water, ["ground"]):
        require(z.max() < waterline - 0.02, "Terrain intersects level surface")
    print("Basin", round(plan.area, 2), "m² at", waterline, "m")


def check_pool(group):
    from expansion import pool

    check_terrace(
        group, "YD_K_Pool", pool.terrace(), pool.outline(), pool.DECK, pool.WATER
    )
    steps = pool.step(0, 1.14, 1.06)
    require((steps & group.lawns()).area < 1e-5, "Planting on steps")
    toes = sh.get_coordinates(steps)[1:3] @ GRID
    rise = (
        pool.DECK - 3 * 0.1725 - public.central._heights(group.layers()["ground"], toes)
    )
    require(np.all((rise > 0.14) & (rise < 0.19)), "Terrace at grade")


def check_fence_clearance(ground, fences, clear):
    """A straight rear fence can leave a parcel along a tapering street."""
    if not fences:
        return
    roads = [ground.index(k) for k in ("Road", "Asphalt", "Gutter", "Curb")]
    # Low garden walls can occupy the inner edge of a broad paved walk.
    # Keep the continuous pedestrian strip clear through their full length.
    passage = sh.union_all([street.layout(b) for b in clear.values()])
    for kind, start, end in fences:
        radius = {"stone": 0.24, "brick": 0.115, "border": 0.093}.get(kind, 0.12)
        span = sh.LineString([start, end]).buffer(radius)
        require(
            not passage.intersects(span),
            f"Fence blocks walkway from {start} to {end}",
        )
        require(
            all(not len(r.query(span, predicate="intersects")) for r in roads),
            f"Fence on road from {start} to {end}",
        )


def check_paving(plans, group, roads, courts, previous_groups):
    check_fence_clearance(roads.ground, roads.data.get("fences"), roads.data["clear"])
    if INTERIOR_ONLY.intersection(roads.data["streets"]):
        require(not roads.data["walks"] and not roads.data["clear"], "Outlying walk")
        require(not roads.data["fixtures"], "Outlying fixture")
        require(set(plans) <= {"yard", "parking paint"}, "Outlying road surface")
        require(plans["yard"].area > 0, "Missing yard paving")
        walks = sh.Polygon()
    else:
        walks = plans["sidewalk"]
    yards_plan = plans["yard"] if roads.data["yards"] else sh.Polygon()
    paving = walks | yards_plan
    require((walks & yards_plan).area < 0.01, "Walk and yard overlap")
    require((roads.reserved() & paving).area < 0.001, "Earlier paving protected")
    require((roads.lawns() & paving).area < 0.01, "Lawn overlap")
    if "rackets" in roads.data:
        from expansion import parks

        spec = roads.data["rackets"]
        playing = parks.lines(spec)
        require(len(list(parks.courts(spec))) == 9, "Court count")
        verify_area(plans["field paint"], playing, "racket court markings")
        require(
            (playing - courts.yards()["BT_Surface"]).area < 0.001,
            "Court lines leave the blue surface",
        )
    if "monument" in roads.data:
        style, x, y = roads.data["monument"]
        base = sh.Point(x, y).buffer(1.65)
        require((base - paving).area < 0.001, "Monument without stone apron")
        if style == "statue":
            for side in (-1, 1):
                for end in (-1, 1):
                    pt = sh.Point(x + side * 11.92, y + end * 11.98)
                    require(pt.distance(walks) < 0.6, "Disconnected memorial path")
    if "athletics" in roads.data:
        from expansion import athletics

        field, court = athletics.markings(roads.data["athletics"])
        verify_area(plans["field paint"], field | court, "field markings")
        require((field - roads.lawns()).area < 0.001, "Lawn missing under field")
        require(
            (court - courts.yards()["AS_Hoops"]).area < 0.001, "Court line off asphalt"
        )
    if "pavilion" in roads.data:
        # The perimeter is bent and has no rectangular clear-strip proxy.
        _, outline = roads.data["walks"]["AHN"]
        perimeter = street.layout(outline)
        require(
            perimeter.geom_type == "Polygon" and len(perimeter.interiors) == 1,
            "Disconnected island walkway",
        )
        verify_area(walks, perimeter, "island perimeter")
        apron = group.yards()["AH_Apron"]
        require((apron - yards_plan).area < 0.002, "Island stone apron incomplete")
        for t in np.deg2rad(np.linspace(118, 242, 8)):
            column = np.array([-484, -138]) + 9.4 * np.array([np.cos(t), np.sin(t)])
            require(
                apron.contains(sh.Point(column).buffer(0.59)),
                "Pavilion column outside apron",
            )
    for face, bounds in roads.data["clear"].items():
        # Earlier front paths at the inside edge of the sidewalk are kept
        # separately. Their no-overlap reservations were checked above.
        gap = street.layout(bounds) - walks - roads.reserved()
        require(gap.buffer(-0.0008).is_empty, f"Walk break at {face}, {gap.bounds}")
    for key, marks in courts.markings().items():
        require((marks - courts.yards()[key]).area < 1e-6, "Paint beyond " + key)
        # Check complete stall footprints before union hides crossed rows.
        spec = courts.data["yards"][key]
        rows = [
            yards.stalls(*r, width=spec.get("stripe_width", 0.1)).convex_hull
            for r in spec.get("parking", [])
        ]
        for a, b in combinations(rows, 2):
            require(a.disjoint(b), "Intersecting parking rows in " + key)
    for tag, role in (("parking", "parking paint"), ("sport", "athletic paint")):
        wanted = sh.union_all([
            region for key, region in courts.markings().items()
            if ("parking" in courts.data["yards"][key]) == (tag == "parking")
        ])
        drawn = plans.get(role, sh.Polygon())
        verify_area(drawn, wanted, role)
        require((drawn - yards_plan).area < 0.001, "Off yard " + role)
    apron_width = sum(hi - lo for _, lo, hi in courts.data["aprons"].values())
    require(
        abs(plans.get("curb apron", sh.Polygon()).area - 0.47 * apron_width) < 0.002,
        "Apron widths",
    )
    require(plans.get("curb apron", sh.Polygon()).disjoint(paving), "Apron overlap")
    crossing = sh.union_all(
        [
            street.ladder(*item)
            for entries in roads.data["crossings"].values()
            for item in entries
        ]
    )
    verify_area(plans.get("crossing", sh.Polygon()), crossing, "crossing")
    require(sh.union_all(group.footprints("Stripe")).disjoint(crossing), "Old stripe")
    from blocks.charles import street as charles
    from blocks.hanover import street as hanover

    for prev in (charles, hanover):
        previous = sh.union_all(list(prev.walks().values()))
        require((previous & paving).area < 0.001, "Previously paved street")
        require(prev.lane_marks().disjoint(crossing), "Prior lane paint")
        for entries in prev.DATA["crossings"].values():
            for item in entries:
                require(
                    prev.ladder(*item).disjoint(crossing), "Already marked crossing"
                )
    for key, (_, x, y) in kit.layout()["crossings"].items():
        require(kit._bars(key, x, y).disjoint(crossing), "Blocks01 crossing")
    for other in previous_groups:
        require(
            (paving & sh.union_all(list(other.walks().values()))).area < 0.001,
            "Earlier expansion walk",
        )
        for entries in other.DATA["crossings"].values():
            for item in entries:
                require(street.ladder(*item).disjoint(crossing), "Repeated crossing")
    return paving


def entrances(paving, buildings):
    approaches = []
    for key, door in buildings.entrances():
        point = door.origin[:2] @ GRID.T
        out = door.n @ GRID.T
        along = np.array([-out[1], out[0]])
        fore = kit.rect(point, along, out, door.w / 2, door.depth, door.depth + 1.2)
        require((fore - paving).area < 0.001, f"Approach without paving {key} {point}")
        approaches.append(
            kit.rect(point, along, out, door.w / 2 + 0.25, 0, door.depth + 8)
        )
    return approaches


def check_seat(row, actors, roads):
    key, kind, x, y = row
    xy, _, out = roads.frame(key, x, y)
    center = meters(actors["Street_" + key]["xyz_cm"])
    require(np.linalg.norm(xy - center[:2]) < 1e-5, "Fixture moved " + key)
    datum = roads.ground.surface(xy)[0] + kit.LIFT
    shoe = actors.get("Street_" + key + "_Shoe")
    if shoe:
        z = meters(shoe["xyz_cm"])[2]
        angle = np.deg2rad(shoe["rotation"][1])
        c, s = np.cos(angle), np.sin(angle)
        size = np.array(shoe["scale"])
        t = np.arange(48) * np.pi / 24
        rim = np.column_stack([np.cos(t), np.sin(t)]) * 0.187
        q = xy + rim * size[:2] @ np.array([[c, -s], [s, c]])
        base = z + (rim @ [-0.052037, 0.166537]) * size[2]
        levels = np.array([roads.ground.surface(pt)[0] for pt in q]) + kit.LIFT
        require((base - levels).max() < 0.005 * size[2], "Floating shoe " + key)
        datum = z + 0.04 * size[2]
    require(-0.021 < center[2] - datum < 0.00001, "Pedestal height " + key)
    if kind == "sign":
        mount = center + [0, 0, 2.32]
        for suffix, point in [
            ("_Mount", mount),
            ("_Plate", mount + np.r_[0.052 * out, 0]),
        ]:
            part = actors["Street_" + key + suffix]
            require(
                np.linalg.norm(meters(part["xyz_cm"]) - point) < 1e-5, "Sign " + key
            )


def check_fixtures(actors, walks, doors, roads, buildings, plants):
    fixtures = roads.data["fixtures"]
    if set(roads.data["streets"]) & {"EP", "EQ", "ER"}:
        # Retain Elm and Germania. EQ replaces only the two-part C320 shell,
        # with an entrance at the new canopy. These lots have no new lamps.
        # Keep pavement paint clear of the installed envelopes, including decks.
        if "EQ" in roads.data["streets"]:
            require(set(buildings.TARGETS) == {"VGIN:2320211"}, "Court replacement")
            require(len(doors) == 1, "Missing canopy entrance")
        else:
            require(buildings.PROTECTED and not buildings.TARGETS, "Adoption changed")
            require(not doors, "Recheck adopted entrances")
        require(not fixtures, "Fixture on adopted site")
        if "preserve" in plants.DATA:
            retained = sh.union_all([sh.Polygon(p) for p in plants.DATA["preserve"]])
        else:
            from expansion.southfronts import publication, TILES

            name, faces = publication()[0]["VGIN:2320211"]
            _, x, y = TILES[name]
            retained = sh.union_all(
                [sh.Polygon((np.asarray(t)[:, :2] + [x, y]) @ GRID.T) for _, t, _ in faces]
            )
        require(retained.area > 100, "Missing adopted footprints")
        for key, stripes in yards.Yards(roads).markings().items():
            require(retained.distance(stripes) > 0.3, "Paint on adopted site " + key)
        return
    meshes = buildings.geometry()
    open_lot = bool(set(roads.data["streets"]) & {"BM", "BR", "BS", "CP", "EM"})
    pieces = [
        meters(
            np.asarray(
                [p for slot in meshes[a["mesh"]].values() for p, _, _ in slot],
                dtype="<f4",
            )
            + a["xyz_cm"]
        )
        for a in buildings.placements()
        if a["role"] == "exterior"
    ]
    require(bool(pieces) or open_lot, "Missing exterior meshes")
    triangles = np.concatenate(pieces) if pieces else np.empty((0, 3, 3))
    index = sh.STRtree(sh.convex_hull(sh.polygons(triangles[:, :, :2] @ GRID.T)))
    if "KL" in roads.data["clear"]:
        lane = sh.box(-126, 242.06, -114, 243.56)
        ids = index.query(lane, predicate="intersects")
        require(
            not len(ids) or triangles[ids, :, 2].min() > 21.85,
            "Lewis house obstruction",
        )
    raw = np.fromfile(public.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    old = raw[:, :2] / [100, -100]
    old = old[sh.contains_xy(roads.ground.district().buffer(20), *old.T)] @ GRID.T
    trees = sh.MultiPoint([*old, *[(u, v) for _, u, v, *_ in plants.DATA["trees"]]])
    gaps = []
    for row in fixtures:
        key, kind, x, y = row
        check_seat(row, actors, roads)
        center = sh.Point(x, y)
        if "rail_clearance" in roads.data:
            rail = sh.LineString(roads.data["rail_clearance"])
            require(center.distance(rail) > 10.5, "Railway clearance " + key)
        radius = street.PARTS[kind][2]
        out = np.asarray(roads.out[key.partition("_")[0]])
        lane = kit.rect(
            np.array([x, y]),
            np.array([-out[1], out[0]]),
            out,
            max(radius, street.PARTS[kind][1]) + 0.35,
            -radius - 1.2,
            radius,
        )
        floor = (
            walks | roads.park() if "_Park" in key and "park" in roads.data else walks
        )
        if kind == "bench" and "_Garden" in key:
            floor = sh.union_all(
                [
                    sh.Point(x, y).buffer(r, quad_segs=10)
                    for spec in roads.data["yards"].values()
                    if "seat" in spec
                    for x, y, r in [spec["seat"]]
                ]
            )
        require((lane - floor).area < 1e-4, "Incomplete paving behind " + key)
        require(trees.is_empty or lane.distance(trees) > 0.57, "Tree by " + key)
        ids = index.query(lane, predicate="intersects")
        datum = roads.ground.surface([x, y] @ GRID)[0] + kit.LIFT
        require(
            not len(ids) or triangles[ids, :, 2].min() > datum + 2.15,
            "Blocked lane " + key,
        )
        require(
            open_lot
            or index.geometries[index.nearest(center)].distance(center)
            > max(radius, 0.32),
            "Building " + key,
        )
        if doors:
            gap = sh.distance(center, doors).min() - radius
            require(gap > 0, "Door approach " + key)
            gaps.append(gap)
        else:
            require("pavilion" in roads.data or open_lot, "Missing door list")
        for other, tag, u, v in fixtures:
            if other != key:
                require(
                    lane.distance(sh.Point(u, v)) > street.PARTS[tag][2],
                    "Blocked " + key,
                )
    print(
        len(fixtures),
        "fixtures,",
        len(doors),
        "entrances, minimum clearance",
        round(min(gaps), 3) if gaps else "n/a",
        "m",
    )
    row = fixtures[0]
    key = "Street_" + row[0]
    raised = actors[key] | {"xyz_cm": np.array(actors[key]["xyz_cm"]) + [0, 0, 20]}
    try:
        check_seat(row, actors | {key: raised}, roads)
    except ValueError as error:
        require(str(error) == "Pedestal height " + row[0], "Unexpected error")
    else:
        raise AssertionError("Suspended fixture passed")


def check(group, roads, courts, buildings, plants, previous_groups=()):
    actors = {r["id"]: r for r in group.placements()}
    require(len(actors) == len(group.placements()), "Duplicate ID")
    json.dumps(actors, allow_nan=False)
    plans = check_ground(actors, group)
    paving = check_paving(plans, group, roads, courts, previous_groups)
    doors = entrances(paving, buildings)
    if INTERIOR_ONLY.intersection(roads.data["streets"]):
        require(doors and len(actors) == len(group.geometry()), "Unverified yard access")
    else:
        check_fixtures(actors, plans["sidewalk"], doors, roads, buildings, plants)
    print(len(actors), "placements,", len(group.geometry()), "shapes")


# Earlier neighbors only. H has the original standalone public module.
NEIGHBORS = {
    "HW": "HJ HK",
    "HX": "GU GV HD",
    "HY": "",
    "HS": "BT DD DE DF DG DI DU DV EA EC ED EI EJ EL EQ EW EY FB FC FD FE FF FG FH FV GC GD GE GF GN",
    "HT": "DB DC DP EY EZ FA FJ FS FT FU HN",
    "HU": "FU FV FZ GA GJ GK GL GM HN HT",
    "HV": "HQ",
    "HZ": "CW CX FI",
    "IA": "CX",
    "IB": "CY IA",
    "IC": "CA CY IB",
    "ID": "BC BD BK BX DQ",
    "IE": "BX CW FI HZ",
    "IF": "DQ DR",
    "IG": "DQ DR DS IF",
    "IH": "BM CA",
    "II": "BA X IH",
    "IJ": "P II",
    "IK": "J IJ",
    "IL": "AQ T IK",
    "IM": "BJ BW IL",
    "IN": "CT CV IM",
    "IO": "HY",
    "IP": "HQ HV",
    "IQ": "HR IP",
    "IR": "HR IQ",
    "IS": "FJ FK FM FN HT",
    "IT": "FN IS",
    "IU": "FK FL",
    "IV": "HM",
    "IW": "",
    "IX": "FP FQ",
    "IY": "HO",
    "IZ": "HO IY",
    "JA": "HO IZ",
    "JB": "",
    "JC": "JB",
    "JD": "HJ HK HL",
    "JE": "",
    "JF": "",
    "JG": "EO",
    "JH": "BJ",
    "JI": "FI",
    "JJ": "GB HU",
    "JK": "GE GG",
    "JL": "IY",
    "JM": "HT HU",
    "JN": "GR GT GU",
    "JO": "GP GU GW",
    "JP": "GU GW HA",
    "JQ": "ET",
    "JR": "GT",
    "JS": "IR",
    "GY": "GW GX",
    "GZ": "GW GX GY",
    "HA": "GW GZ",
    "HB": "GY GZ HA",
    "HC": "GZ HA HB",
    "HD": "",
    "HE": "",
    "HF": "",
    "HG": "GX GY HE",
    "HH": "GI",
    "HI": "GH GI HF HH",
    "HJ": "",
    "HK": "HJ",
    "HL": "HJ HK",
    "HM": "",
    "HN": "FU",
    "HO": "",
    "HP": "",
    "HQ": "",
    "HR": "",
    "FS": "FA",
    "FT": "FS",
    "FU": "FT",
    "FV": "EZ FA FB FC FS FT FU",
    "FW": "FV",
    "FX": "FC FW",
    "FY": "FD FX",
    "FZ": "FE FY",
    "GA": "FF FZ",
    "GB": "FG GA",
    "GC": "EB EC ED",
    "GD": "ED GC",
    "GE": "FH",
    "GF": "GE",
    "GG": "FG FH GB GE",
    "GH": "",
    "GI": "",
    "GJ": "FV FW",
    "GK": "FV FW FX GJ",
    "GL": "FW FX FY GK",
    "GM": "FX FY FZ GL",
    "GN": "EW",
    "GO": "EW GN",
    "GP": "EU EW GO",
    "GQ": "EU EV EW GP",
    "GR": "EU EV EX GQ",
    "GS": "EV EX GR",
    "GT": "GR GS",
    "GU": "GP GQ GR GT",
    "GV": "GT GU",
    "GW": "GN GO GU",
    "GX": "GN GO GW",
    "FI": "",
    "FJ": "DP DQ",
    "FK": "DQ FJ",
    "FL": "FK",
    "FM": "FK FL",
    "FN": "FM",
    "FO": "",
    "FP": "FO",
    "FQ": "FP",
    "FR": "FO FQ",
    "EY": "CZ DA DB",
    "EZ": "EY",
    "FA": "EZ",
    "FB": "",
    "FC": "FB",
    "FD": "FC",
    "FE": "FD",
    "FF": "FE",
    "FG": "FF",
    "FH": "FG",
    "ES": "EN EO ER",
    "ET": "EO ES",
    "EU": "EQ ER ES",
    "EV": "ES ET EU",
    "EW": "EQ ER EU",
    "EX": "ES ET EV",
    "EO": "CV DT DZ EE EK EN",
    "EP": "EL EM EN",
    "EQ": "EP EN",
    "ER": "EN EO EP EQ",
    "EE": "DY DZ",
    "EF": "DX DY DZ EE",
    "EG": "DW DX DY EF",
    "EH": "DW DX EG",
    "EI": "DW EH",
    "EJ": "DV DW EH EI",
    "EK": "EE EF EG",
    "EL": "EF EG EH EI EK",
    "EM": "EK EL",
    "EN": "EK EM",
    "DT": "BU BV CQ CR CS CU CV",
    "DU": "CQ CR DT",
    "DV": "DT DU",
    "DW": "DV",
    "DX": "DT DV DW",
    "DY": "DT DV DX",
    "DZ": "DT DY",
    "EA": "BT CJ DH",
    "EB": "CJ DH DI EA",
    "EC": "DH DI EB",
    "ED": "EA EB EC",
    "DJ": "CK CL DB DC",
    "DK": "CK CL CM DJ",
    "DL": "CL CM CN DK",
    "DM": "CM CN DL",
    "DN": "DJ DK",
    "DO": "DK DL DM DN",
    "DP": "DC DJ DM DN DO",
    "DQ": "BP CN CO DM DO DP",
    "DR": "DQ",
    "DS": "DQ DR",
    "CZ": "CD CE CF",
    "DA": "CC CD CE CZ",
    "DB": "CC CD CK DA",
    "DC": "CC CK DB",
    "DD": "CE CF CG CZ",
    "DE": "CF CG CH DD",
    "DF": "CG CH CI DE",
    "DG": "CH CI CJ DF",
    "DH": "CI CJ DG",
    "DI": "DG DH",
    "CW": "BX BY",
    "CX": "BX BY BZ CW",
    "CY": "BY BZ CA CX",
    "CP": "BE BS BT",
    "CQ": "BS BT BE BF BG BU CP",
    "CR": "CQ",
    "CS": "BU BV BW",
    "CT": "BV BW CS",
    "CU": "CS CT",
    "CV": "CS CT CU",
    "CF": "AS BQ CE",
    "CG": "BQ CF",
    "CH": "BQ BT CG",
    "CI": "BQ BT CH",
    "CJ": "BT CI",
    "CK": "CB CC",
    "CL": "CB CK",
    "CM": "CB CL",
    "CN": "CM",
    "CO": "CB BO BP CL CM CN",
    "CB": "AS AY BN BO",
    "CC": "AS AY BN CB",
    "CD": "AS CC",
    "CE": "AS BQ CD",
    "BX": "BK",
    "BY": "BK BL BX",
    "BZ": "BK BL BM BY",
    "CA": "BL BM BZ",
    "BQ": "AS AI AJ AK AL",
    "BR": "AL AR BQ",
    "BS": "AR BE BR",
    "BT": "AL AR BE BQ BR BS",
    "BU": "BF BG BH",
    "BV": "BG BH BI BU",
    "BW": "BH BI BJ BV",
    "BK": "BB AZ",
    "BL": "BB AZ BA BK",
    "BM": "AZ BA BL",
    "BN": "AS AY AW AX",
    "BO": "BN AW AX BD",
    "BP": "BO AX BD",
    "BE": "AR AM",
    "BF": "AR AM AN BE",
    "BG": "AM AN AO BF",
    "BH": "AN AO AP BG",
    "BI": "AO AP AQ BH",
    "BJ": "AP AQ BI",
    "AV": "AU Y",
    "AW": "AS AT AU",
    "AX": "AT AU AW AV",
    "AY": "AS AT AW",
    "AZ": "Y W X",
    "BA": "W X AZ",
    "BB": "Y W AZ AU AV BA",
    "BC": "AV BB",
    "BD": "AV AX BB BC AU",
    "AR": "AL AM AE",
    "AS": "AC AH AI AJ",
    "AT": "AC N Q Y AS",
    "AU": "AT Q Y",
    "AM": "AL AE V",
    "AN": "AM AE V U",
    "AO": "AN V U S",
    "AP": "AO U S T",
    "AQ": "AP S T",
    "AH": "AC AA",
    "AI": "AA AB AF AH",
    "AJ": "AI AF AG",
    "AK": "AJ AF AG",
    "AL": "AG AK AD AE",
    "AA": "M L",
    "AB": "AA L R",
    "AC": "AA M N",
    "AD": "AB R V",
    "AE": "AD V",
    "AF": "AB AA",
    "AG": "AD AF",
    "I": "",
    "J": "I",
    "K": "I",
    "L": "",
    "M": "H L",
    "N": "H M",
    "O": "H",
    "P": "O",
    "Q": "H N O",
    "R": "K L",
    "U": "K R",
    "V": "R U",
    "S": "I J U",
    "T": "I J S",
    "W": "O P",
    "X": "O P W",
    "Y": "Q O W",
}


def main(block="H"):
    if block == "H":
        from expansion import buildings, plants, yards

        check(public, street.SITE, yards.SITE, buildings, plants)
        return
    if block not in NEIGHBORS:
        raise ValueError("Unknown block " + block)

    def module(prefix, name):
        return import_module("expansion." + prefix.lower() + name)

    group = module(block, "public")
    if block == "JR":
        # The open shelter stands in grass beyond the end of the street.
        require(not group.placements() and not group.geometry(), "Shelter paving")
        require(not group.walks() and not group.yards(), "Shelter street")
        require(not list(module(block, "fronts").entrances()), "Unexpected shelter entry")
        print("No street changes at open shelter")
        return
    if block == "JG":
        # The plinth and its field are separate from any street work.
        actors = group.placements()
        require(len(actors) == 1 and actors[0]["role"] == "open pad", "Riverbank paving")
        check_ground({actors[0]["id"]: actors[0]}, group)
        require(not group.walks() and not group.yards(), "Riverbank street")
        require(not list(module(block, "fronts").entrances()), "Unexpected entry")
        print("No street changes at riverbank plinth")
        return
    neighbors = [
        street if earlier == "H" else module(earlier, "public")
        for earlier in NEIGHBORS[block].split()
    ]
    if block in ("AV", "BC"):
        require(
            not group.DATA["fixtures"] and not group.DATA["yards"],
            "Road return must stay clear",
        )
        rows = group.placements()
        actors = {r["id"]: r for r in rows}
        require(len(actors) == len(rows), "Duplicate return")
        plans = check_ground(actors, group)
        check_paving(plans, group, group.STREET, group.COURT, neighbors)
        print(len(rows), "walk sections")
        return
    check(
        group,
        group.STREET,
        group.COURT,
        module(block, "fronts"),
        module(block, "plants"),
        neighbors,
    )
    if block == "K":
        check_pool(group)
    elif "pools" in group.DATA:
        from expansion import pool

        for key, spec in group.DATA["pools"].items():
            check_terrace(
                group, key, *pool.backyard_plan(spec), spec["deck"], spec["level"]
            )
    elif block == "Q":
        from expansion import gardens

        for key, area, water, deck, waterline, _ in gardens.pools():
            check_terrace(group, key, area, water, deck, waterline)


if __name__ == "__main__":
    main(*sys.argv[1:])
