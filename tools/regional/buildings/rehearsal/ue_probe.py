"""Read-only UE commandlet. Check installed entries, slabs, roads and neighbors."""

import math
import os
import re
import struct
import sys
from copy import copy
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rehearsal import stage
from wolfe import ue_probe as wolfe

# R2-test/mesh_map.json (pinned by residential/site_evidence.py) records
# SiteBrick -> /Game/MarketSquare/Detail/M_MS_Brick on these terrain tiles.
BRICK_TILES = {"C1", "C2", "C314", "C315", "C320"}
ROAD = re.compile(r"/Game/World/(?:C3/)?(C\d+)/Meshes/(SM_WP_\1_road_block)_[0-9a-f]{16}")
TERRAIN = re.compile(r"/Game/World/(?:C3/)?(C\d+)/Meshes/(SM_WP_\1_terrain_block)_[0-9a-f]{16}")


def installed_walk(model, survey):
    """Translate the survey label only where every candidate tile uses the alias."""
    site = model["site"]
    if site["walk_material"] != "SiteBrick":
        return model
    source = survey[site["id"]]
    assert source["walk_material"] == site["walk_material"]
    tiles = set(source["tiles"])
    if tiles and tiles <= BRICK_TILES:
        return dict(model, site=dict(site, walk_material="M_MS_Brick"))
    return model


def entries(ref, model, contacts, mesh):
    design, site = model["design"], model["site"]
    pads = {s["door"]: s for s in design["landings"]}
    joints = {p["door"]: p["joint"] for p in contacts["paths"]}
    keys = {d["id"] for d in design["doors"]}
    assert keys == pads.keys() == contacts["stairs"].keys() and joints.keys() <= keys
    assert len(keys) == len(design["doors"]) == len(design["landings"]) > 0
    assert len(joints) == len(contacts["paths"]) and site["ref"] == ref
    for i, d in enumerate(design["doors"], 1):
        key = d["id"]
        pad = pads[key]
        assert d["yaw"] == pad["yaw"]
        joint = joints.get(key)
        assert bool(joint) == (contacts["stairs"][key]["surface"] == "walk")
        assert not joint or d["side"] == "front" and d["yaw"] == 0
        # A front-facing door can still be yard-only. Do not bridge missing
        # sidewalks, or measure a yard walk from a nominal sidewalk station.
        door = dict(d, landing={"tread": 0.32, **d["landing"]})
        e = wolfe.Entry(site, door, pad, mesh)
        if not joint:
            e.front = False
            length = 100 * contacts["stairs"][key]["length_m"]
            assert length > wolfe.RADIUS + 3
            e.start = e.toe + length
        assert e.start > e.toe and e.start > 50
        yield f"{ref}-{i}", e, joint


def post_margins(trace, entry, record):
    """Measure post bases on a front landing before checking clear tread margins."""
    if entry.door["yaw"] != 0:
        return []
    x, y, z = entry.door["loc"]
    out = entry.landing["depth"] - entry.door["landing"]["tread"] / 2
    width = entry.landing["extent"] / 2
    clear, contacts = width, []
    for left, front, low, right, back, top in (
        record.get("courses", {}).get("collars", {}).get("boxes", [])
    ):
        if not (front <= y - out <= back and abs(low - z + 0.012) < 1e-5):
            continue
        for sign in (-1, 1):
            side = sign * (width - 0.04)
            if left <= x + side <= right:
                assert not left <= x <= right
                edge = min(abs(left - x), abs(right - x))
                hit = entry.floor(trace, out * 100, side * 100)
                assert hit and hit.mesh == entry.mesh
                assert abs(hit.point[2] - entry.origin[2] - (top - z) * 100) < 0.1
                contacts.append(
                    {
                        "side_cm": side * 100,
                        "clear_cm": edge * 100,
                        "collar_height_cm": (top - low) * 100,
                    }
                )
                clear = min(clear, edge)
    if contacts:
        # The original rays and their contact heights stay in the report.
        # Recheck 4 cm in from the actual clear edge on both sides.
        assert clear * 100 - 4 > wolfe.RADIUS + max(wolfe.LANES)
        entry.landing = dict(entry.landing, extent=2 * clear)
    return contacts


def street(trace, site, meshes):
    """Sample the frontage, independently of the presence of a paved approach."""
    samples = []
    a, b = site["front_span"]
    for t in (0.25, 0.5, 0.75):
        x = a + t * (b - a)
        row = {}
        for name, y in (("road", site["curb_y"] - 1.2), ("walk", sum(site["walk"]) / 2)):
            hit = trace(wolfe.xyz(site, x, y, 5), wolfe.xyz(site, x, y, -5), material=True)
            row[name] = hit._asdict() if hit else None
        samples.append(row)
    roads = sum(1 for r in samples if r["road"] and "road" in r["road"]["actor"].lower())
    walks = sum(
        1 for r in samples if r["walk"] and site["walk_material"] in (r["walk"]["material"] or "")
    )
    blocked = any(h and h["mesh"] in meshes for r in samples for h in r.values())
    return {"samples": samples, "road_hits": roads, "walk_hits": walks, "obstructed": blocked}


def asphalt(hit):
    if not hit or hit.material != "MI_3M_Asphalt":
        return False
    road = ROAD.fullmatch(hit.mesh)
    return road is not None and hit.actor == road.group(2)


def curb_bevel(trace, entry, side, out):
    """Measure an isolated gutter-to-curb rise at 1 mm. Only a packaged walk can confirm it."""
    hits = [entry.floor(trace, out - i / 10, side, material=True) for i in range(-100, 101)]
    if not all(hits):
        return None
    terrain = TERRAIN.fullmatch(hits[100].mesh)
    if not terrain or any(h.mesh != hits[100].mesh or h.actor != terrain[2] for h in hits):
        return None
    limit = math.cos(math.radians(wolfe.ANGLE))
    steep = [i for i, h in enumerate(hits) if h.normal_z < limit]
    if 100 not in steep:
        return None
    a, b = steep[0], steep[-1] + 1
    if b - a != len(steep) or len(steep) > 10 * wolfe.INTERVAL:
        return None
    if any(h.material != "MI_3M_Gutter" for h in hits[:a]) or any(
        h.material != "MI_3M_Curb" for h in hits[a:]
    ):
        return None
    z = [h.point[2] for h in hits]
    rise = z[b] - z[a - 1]
    # Keep the entire local relief within the walker's rise over one probe interval.
    if not 0 < rise or max(z) - min(z) > wolfe.INTERVAL * math.tan(math.radians(wolfe.ANGLE)):
        return None
    if any(z[i + 1] < z[i] for i in range(a, b - 1)):
        return None
    return {"out_cm": out, "span_cm": len(steep) / 10, "rise_cm": rise,
            "min_normal_z": min(h.normal_z for h in hits)}


def from_road(trace, entry, approach):
    """Extend a front yard test to the asphalt. Preserve each intervening support."""
    e = copy(entry)
    assert not e.front and e.door["side"] == "front"
    if stage.PRODUCTION:
        # A long yard can descend more than the local stair probe reaches.
        # Match the lower limit of street() on this route only.
        e.floor_depth = 100 * (5 + e.door["loc"][2])
    e.start = 100 * (e.door["loc"][1] - e.site["curb_y"]) + 120
    if e.start <= entry.start + wolfe.RADIUS:
        # A short frontage invalidates this route, not the rest of the survey.
        return dict(approach, approach="street", routes={}, surfaces={}, transitions=[],
                    issues=[f"insufficient street clearance: {e.start - entry.start:.1f} cm"])
    issues = []
    start = e.floor(trace, e.start, 0, material=True)
    if not asphalt(start):
        # The survey straightens the curb across the facade. At a bend or
        # recessed bay, project along the same door axis to the first asphalt
        # within 3 m, then start 1.2 m into it. Never skip the intervening yard.
        for extra in range(wolfe.INTERVAL, 301, wolfe.INTERVAL):
            if asphalt(e.floor(trace, e.start + extra, 0, material=True)):
                e.start += extra + 120
                start = e.floor(trace, e.start, 0, material=True)
                break
    if not asphalt(start):
        issues.append(f"missing street start: {start}")
    else:
        for side in (-wolfe.RADIUS - max(wolfe.LANES), wolfe.RADIUS + max(wolfe.LANES)):
            margin = e.floor(trace, e.start, side, material=True)
            if not asphalt(margin):
                issues.append(f"missing street start at margin {side} cm")
            elif abs(margin.point[2] - start.point[2]) > wolfe.MAX_RISE:
                issues.append(f"street start exceeds walker rise at margin {side} cm")
    transitions, previous = [], None
    for i in range(math.ceil(e.start - e.toe)):
        hit = e.floor(trace, e.start - i, 0, material=True)
        if not hit:
            issues.append(f"uncovered street transition at {i} cm")
            continue
        if hit.mesh != previous:
            transitions.append({"at": i, "mesh": hit.mesh, "material": hit.material})
            previous = hit.mesh

    def inspect_curb(side, out):
        if entry.start + 10 < out < e.start - 10:
            return curb_bevel(trace, e, side, out)

    routes = {
        str(side): wolfe.route(trace, e, side, issues, None,
                               inspect_curb=inspect_curb if stage.PRODUCTION else None)
        for side in wolfe.LANES
    }
    return dict(
        approach,
        routes=routes,
        approach="street",
        issues=issues,
        transitions=transitions,
        surfaces={"start": start._asdict() if start else None, "yard": approach["surfaces"]["start"]},
    )


def neighbours(trace, plans, installed, new):
    """Test local roof collision on unchanged near owners, including held sites."""
    result = {}
    for label, plan in plans.items():
        expected = installed["batches"][label]["mesh"].split(".")[0]
        assert plan["roof_probes"].keys() <= set(plan["retained"])
        for key, (x, y, z) in plan["roof_probes"].items():
            hit = trace((x, y, z + 10), (x, y, z - 10))
            above = trace((x, y, z + 1500), (x, y, z - 1))
            assert key not in result
            match = bool(
                hit
                and hit.mesh == expected
                and hit.actor == label
                and abs(hit.point[2] - z) < 0.1
                and not (above and above.mesh in new)
            )
            result[key] = {
                "batch": label,
                "target": [x, y, z],
                "match": match,
                "hit": hit._asdict() if hit else None,
                "upper": above._asdict() if above else None,
            }
    assert result or (stage.PRODUCTION and not any(p["roof_probes"] for p in plans.values()))
    return result


def tree_checks(trace, trunks):
    result = []
    for label, x, y, z, r in trunks:
        a = trace((x + r + 15, y, z), (x, y, z))
        b = trace((x - r - 15, y, z), (x, y, z))
        result.append(
            {
                "actor": label,
                "center": [x, y, z],
                "radius": r,
                "hits": [h.actor if h else None for h in (a, b)],
                "match": all(h and h.actor == label for h in (a, b)),
            }
        )
    return result


def trunk_clearances(bounds, trunks):
    """Conservative horizontal clearance to each installed mesh, including paths."""
    if not trunks:
        return {}
    clearances = {}
    for mesh, (center, extent) in bounds.items():
        clearances[mesh] = min(
            math.hypot(max(0, abs(x - center[0]) - extent[0]), max(0, abs(y - center[1]) - extent[1]))
            - radius
            for _, x, y, _, radius in trunks
        )
    return clearances


def check_areas(manifest, plans):
    if stage.PRODUCTION:
        # Distant neighborhoods should not require loading the intervening city.
        # Include every untouched roof tested on each affected regional actor.
        for label, plan in plans.items():
            points = [r["pivot"] for r in manifest.values() if r["batch"] == label]
            points.extend(plan["roof_probes"].values())
            xs, ys, _ = zip(*(points or [plan["pivot"]]))
            yield min(xs) - 6000, max(xs) + 6000, min(ys) - 6000, max(ys) + 6000
    else:
        ring = stage.read(stage.LOCK)["ring_en_m"]
        xs, ys = zip(*[(100 * x, -100 * y) for x, y in ring])
        yield min(xs) - 1500, max(xs) + 1500, min(ys) - 1500, max(ys) + 1500


def probe_actors(u, labels, areas):
    """Resolve by object path, including hidden actors with unset labels at the origin."""
    wp = u.WorldPartitionBlueprintLibrary
    descs = []
    for d in wp.get_actor_descs():
        b = d.bounds
        if d.native_class == u.WorldPartitionHLOD.static_class():
            continue
        if str(d.label) in labels or any(
            b.min.x <= xmax and b.max.x >= xmin and b.min.y <= ymax and b.max.y >= ymin
            for xmin, xmax, ymin, ymax in areas
        ):
            descs.append(d)
    wanted = {str(d.label) for d in descs}
    assert labels <= wanted, labels - wanted
    wp.load_actors([d.guid for d in descs])
    for d in descs:
        actor = u.find_object(None, str(d.actor_path))
        assert actor and actor.get_package().get_name() == str(d.actor_package), d.actor_path
        label = actor.get_actor_label()
        assert str(d.label) in ("None", label), (d.actor_path, d.label, label)
        yield label, actor


def load(u, meshes, manifest, plans):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(stage.LEVEL)
    labels = plans.keys()
    areas = list(check_areas(manifest, plans))

    def inside(x, y):
        return any(l <= x <= r and b <= y <= t for l, r, b, t in areas)

    owners, bounds, trunks = {}, {}, []
    for label, actor in sorted(probe_actors(u, labels, areas), key=lambda pair: pair[0]):
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh or c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION:
                continue
            c.static_mesh.get_num_triangles(0)  # Finish async compilation before cold traces.
            assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN) == (
                c.get_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY)
            ), label
            mesh = c.static_mesh.get_path_name().split(".")[0]
            if mesh in meshes:
                assert mesh not in owners and label in labels
                owners[mesh] = actor
                center, extent, _ = u.SystemLibrary.get_component_bounds(c)
                bounds[mesh] = (center.to_tuple(), extent.to_tuple())
                assert any(xmin < center.x - extent.x < center.x + extent.x < xmax and
                           ymin < center.y - extent.y < center.y + extent.y < ymax
                           for xmin, xmax, ymin, ymax in areas)
            if label.startswith("R8dTrunk_"):
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    x, y, z = t.translation.to_tuple()
                    if inside(x, y):
                        trunks.append((label, x, y, z, 50 * t.scale3d.x))
    assert owners.keys() == meshes and (trunks or stage.PRODUCTION), (len(owners), len(trunks))
    source = stage.BASE / "trunks.bin"
    assert (
        stage.common.sha(source) == "7c0e7af0e667edcdf95cf55779d8b0cf3d2c231d6b4c5b3ad735ce5e41c6a6ef"
    )
    expected = {
        (round(x), round(y)): (x, y, z, 50 * sx)
        for x, y, z, sx, _, _ in struct.iter_unpack("<6d", source.read_bytes())
        if inside(x, y)
    }
    actual = {(round(x), round(y)): (x, y, z, r) for _, x, y, z, r in trunks}
    assert len(trunks) == len(actual) and expected.keys() == actual.keys()
    assert all(math.dist(actual[k], expected[k]) < 0.05 for k in actual)
    return owners, trunks, bounds


def main():
    import unreal as u

    assert __debug__ and os.environ["M9_MODE"] == "probe"
    path = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert path == stage.TRIAL
    manifest, plans, signature = stage.inputs()
    installed = stage.read(stage.OUT / "verify.json")
    assert installed == stage.read(stage.OUT / "install.json") and installed["input_sha"] == signature
    models = stage.read(stage.GEOMETRY / "entries.json")
    survey = stage.read(stage.TRANSFER / "sites.json") if stage.PRODUCTION else None
    contacts = stage.read(stage.GEOMETRY / "contacts.json")
    descriptions = stage.read(stage.TRANSFER / "descriptions.json")
    assert manifest.keys() == models.keys() == contacts.keys() == installed["sites"].keys()
    meshes = {ref: r["mesh"].split(".")[0] for ref, r in installed["sites"].items()}
    new = set(meshes.values())
    assert len(new) == len(meshes)
    owners, trunks, bounds = load(u, new, manifest, plans)
    trace = wolfe.query(u, u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world())
    doors, streets, street_doors = {}, {}, {}
    for ref, model in models.items():
        if survey is not None:
            model = installed_walk(model, survey)
        site = model["site"]
        assert site["id"] == manifest[ref]["id"] and site["ref"] == ref
        assert math.dist(wolfe.xyz(site, 0, 0, 0), manifest[ref]["pivot"]) < 0.001
        streets[ref] = street(trace, site, new)
        for key, e, joint in entries(ref, model, contacts[ref], meshes[ref]):
            assert owners[e.mesh].get_actor_label() == manifest[ref]["batch"]
            margins = post_margins(trace, e, descriptions[site["id"]])
            result = wolfe.door_check(trace, e, owners[e.mesh], joint)
            doors[key] = dict(
                result,
                ref=ref,
                role=e.door.get("role", "entry"),
                post_margins=margins,
                approach="sidewalk" if joint else "yard",
            )
            if not joint and e.door["side"] == "front":
                street_doors[key + "-street"] = from_road(trace, e, doors[key])
                for side, route in street_doors[key + "-street"]["routes"].items():
                    if route and "curb_pending_packaged_walk" in route:
                        u.log(f"{key}-street side {side}: curb slope requires packaged walk at both speeds")
    nearby = neighbours(trace, plans, installed, new)
    trees = tree_checks(trace, trunks)
    clearance = trunk_clearances(bounds, trunks)
    failures = [k for k, d in doors.items() if d["issues"]]
    failures.extend(k for k, d in street_doors.items() if d["issues"])
    failures.extend(k for k, row in nearby.items() if not row["match"])
    failures.extend(k for k, row in streets.items() if row["obstructed"])
    failures.extend(t["actor"] for t in trees if not t["match"])
    report = {
        "input_sha": signature,
        "level": stage.LEVEL,
        "doors": doors,
        "street_doors": street_doors,
        "streets": streets,
        "neighbours": nearby,
        "trunks": trees,
        "trunk_clearance_lower_cm": {
            ref: round(clearance[mesh], 2) if mesh in clearance else None for ref, mesh in meshes.items()
        },
        "failures": failures,
    }
    stage.write(stage.OUT / "probe.json", report)
    u.log(f"{stage.PROFILE} probe {len(doors)} doors, {len(trees)} trunks, {len(nearby)} retained owners")
    assert not failures, failures


if __name__ == "__main__":
    main()
