"""Check physical surfaces with selected actors loaded, independent of runtime streaming."""

import math

import unreal as u
from regional import MAP, ROOT, SOURCE, STOPS, read, selected, write


def check(wp):
    def trace(start, end, ignore):
        h = u.SystemLibrary.line_trace_single(
            wp.ED.get_editor_world(),
            start,
            end,
            u.TraceTypeQuery.ECC_VISIBILITY,
            False,
            ignore,
            u.DrawDebugTrace.NONE,
        )
        return h.to_dict()["hit_actor"].get_actor_label() if h else None

    def boundary(live):
        ignore = [a for k, a in live.items() if not k.endswith("barrier_block_hidden")]
        result = []
        for rec in wp.read(ROOT / "Saved/phase4c/c3/exits/final/ue.json"):
            for a, b in (("start", "end"), ("end", "start")):
                hit = trace(wp.pos(*rec[a]), wp.pos(*rec[b]), ignore)
                result.append(
                    {
                        "id": rec["id"],
                        "actual": hit,
                        "match": bool(hit) == (rec["expect"] == "hit"),
                    }
                )
        return result

    def surface(live, k):
        a = live[k]
        sm = a.static_mesh_component.static_mesh
        mesh, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            sm,
            u.DynamicMesh(),
            u.GeometryScriptCopyMeshFromAssetOptions(),
            u.GeometryScriptMeshReadLOD(),
        )
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        candidates = []
        for i in range(
            0, mesh.get_triangle_count(), max(1, mesh.get_triangle_count() // 64)
        ):
            valid, x, y, z = mesh.get_triangle_positions(i)
            if not valid:
                continue
            normal = (y - x).cross(z - x)
            if normal.length() > 0.1:
                candidates.append(
                    (
                        normal.length(),
                        i,
                        a.get_actor_location() + (x + y + z) / 3,
                        normal / normal.length(),
                    )
                )
        _, i, p, n = max(candidates, key=lambda t: t[0])
        hit = trace(p - n * 20, p + n * 20, [v for v in live.values() if v != a])
        return {"label": k, "face": i, "pos": p.to_tuple(), "match": hit == k}

    source = read("prepared")["actors"]
    # Warm barrier geometry before comparing the source and candidate exit rays.
    assert wp.L.load_level(SOURCE) and wp.package() == SOURCE
    live = wp.actors()
    for k in live:
        if k.endswith("barrier_block_hidden"):
            assert surface(live, k)["match"]
    expected = boundary(live)
    write("source_edge", expected)
    assert wp.L.load_level(MAP) and wp.package() == MAP
    W = u.WorldPartitionBlueprintLibrary
    d = {
        str(x.label): x
        for x in W.get_actor_descs()
        if x.is_spatially_loaded and not str(x.label).startswith("HLOD_Proxy/")
    }
    assert set(d) == {k for k, a in source.items() if a["spatial"]}
    last = set()
    report = []
    for _, x, y in STOPS:
        target = selected(source, x, y)
        if last - target:
            W.unload_actors([d[k].guid for k in last - target])
        W.load_actors([d[k].guid for k in target - last])
        live = wp.actors()
        actual = set(live) & set(d)
        u.log(
            "LOADED "
            + str(
                (
                    x,
                    y,
                    len(actual),
                    len(target),
                    len(actual - target),
                    len(target - actual),
                )
            )
        )
        rows = [surface(live, k) for k in sorted(target - last)]
        if not last:
            roads = [
                k for k in live if k.endswith("_road_block") and source[k]["collision"]
            ]
            rows.extend(surface(live, k) for k in roads)
        if not last:
            rows.extend(
                surface(live, k) for k in live if k.endswith("barrier_block_hidden")
            )
        exits = boundary(live)
        report.append(
            {
                "x": x,
                "y": y,
                "active": sorted(actual),
                "wanted": sorted(target),
                "surfaces": rows,
                "exits": exits,
            }
        )
        write("collision", report)
        last = target
    assert all(r["active"] == r["wanted"] for r in report)

    assert all(t["match"] for r in report for t in r["surfaces"])
    assert len(expected) == 6408
    assert all(r["exits"] == expected for r in report)
    assert [t["id"] for t in expected if not t["match"]] == ["X-RAMP-VGIN-737154/2/2"]
    wpdir = ROOT / "Saved/phase4c/c3"
    probes = wp.read(wpdir / "exits/final/probes.json")
    actual = {k: z for k, a, z, h in wp.read(wpdir / "ue/Final2/targets.json")["walk"]}
    summary = []
    target = "SM_WP_C399_barrier_block_hidden"
    ignore = [v for k, v in live.items() if k != target]
    for key, idx in [("X-RAMP-VGIN-737154", 2), ("X-ROAD-VGIN-353848", 1)]:
        a, b = probes["stops"][key]["segments"][idx]
        z = actual[key + "/" + str(idx) + "/2"] + 1
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        for d in [
            -0.5,
            -0.05,
            -0.005,
            0,
            0.000044,
            length * 0.5,
            length - 0.000044,
            length,
            length + 0.005,
            length + 0.05,
            length + 0.5,
        ]:
            x, y = a[0] + d * dx, a[1] + d * dy
            for direction in (-1, 1):
                for h in (z, 90.0):
                    p, q = (
                        wp.pos(x + t * direction * dy, y - t * direction * dx, h)
                        for t in (-1, 1)
                    )
                    hit = u.SystemLibrary.capsule_trace_single(
                        wp.ED.get_editor_world(),
                        p,
                        q,
                        35.0,
                        88.0,
                        u.TraceTypeQuery.ECC_VISIBILITY,
                        False,
                        ignore,
                        u.DrawDebugTrace.NONE,
                    )
                    summary.append(
                        {
                            "key": key,
                            "h": h,
                            "d": d,
                            "direction": direction,
                            "blocked": bool(
                                hit
                                and hit.to_dict()["hit_actor"].get_actor_label()
                                == target
                            ),
                        }
                    )
    write("capsules", summary)
    assert len(summary) == 88 and all(t["blocked"] for t in summary)
    u.log("COLLISION PASS")


def entrance(wp):
    """Check the Sophia approach at the centre and either side of the doorway."""
    assert wp.L.load_level(MAP) and wp.package() == MAP
    target = "SM_Regional02_0201"
    world = wp.ED.get_editor_world()
    actors = read("prepared")["actors"]
    active = selected(actors, 1864, -16711)
    assert target in active
    W = u.WorldPartitionBlueprintLibrary
    W.load_actors([d.guid for d in W.get_actor_descs() if str(d.label) in active])
    live = wp.actors()
    assert active <= live.keys()
    # Force the geometry reads before tracing a newly loaded cell.
    for name in (target, "SM_WP_C1_terrain_block", "SM_WP_C1_road_block"):
        sm = live[name].static_mesh_component.static_mesh
        geom, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            sm,
            u.DynamicMesh(),
            u.GeometryScriptCopyMeshFromAssetOptions(),
            u.GeometryScriptMeshReadLOD(),
        )
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        assert geom.get_triangle_count() > 0
    options = (u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE)

    def pos(out, side, z):
        return u.Vector(
            1864.125 + 0.8942 * out - 0.4476 * side,
            -16710.7833 - 0.4476 * out - 0.8942 * side,
            z,
        )

    def line(a, b):
        h = u.SystemLibrary.line_trace_single(world, a, b, *options)
        assert h, (a, b)
        hit = h.to_dict()
        return hit["hit_actor"].get_actor_label(), hit["impact_point"]

    def capsule(a, b):
        hit = u.SystemLibrary.capsule_trace_single(world, a, b, 35.0, 88.0, *options)
        return hit.to_dict()["hit_actor"].get_actor_label() if hit else None

    report = []
    for side in (-15, 0, 15):
        steps = []
        previous = None
        for out in range(400, 49, -10):
            name, impact = line(pos(out, side, 250), pos(out, side, -200))
            centre = pos(out, side, impact.z + 90)
            obstruction = capsule(previous, centre) if previous else None
            steps.append(
                {
                    "distance_cm": out,
                    "ground": name,
                    "z_cm": impact.z,
                    "blocked_by": obstruction,
                }
            )
            previous = centre
        # The ground slopes up towards the door. Follow that slope into
        # the threshold instead of testing a horizontal path into the ground.
        threshold, foot = line(pos(0, side, 40), pos(0, side, -200))
        closed = capsule(previous, pos(0, side, foot.z + 90))
        name, point = line(pos(50, side, previous.z), pos(-70, side, previous.z))
        report.append(
            {
                "offset_cm": side,
                "threshold_surface": threshold,
                "threshold_z_cm": foot.z,
                "approach": steps,
                "stop": closed,
                "door_hit": name,
                "door_xyz_cm": point.to_tuple(),
            }
        )
    write("entrance", report)
    assert all(r["stop"] == target == r["door_hit"] for r in report)
    assert all(
        not step["blocked_by"] and step["ground"] != target
        for r in report
        for step in r["approach"]
    )
