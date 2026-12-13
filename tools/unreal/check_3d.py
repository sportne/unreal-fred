"""Verify the isolated Old Town Hall study and exercise the two-way block walk.

Run with Play stopped, edits saved and editor visible. The report uses the
existing 2B walker and does not alter movement settings or any source package.
"""
import hashlib
import json
from pathlib import Path
import runpy

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
HALL = runpy.run_path(str(ROOT / "tools/unreal/import_3d.py"))
OUT = ROOT / "Saved/phase3d4/ue"
STREET = HALL["street"]


def finish(model, key, values):
    if key not in HALL["MAP_KEYS"]:
        mat = model.load("MI_" + key)
        assert model.ASSETS.get_metadata_tag(mat, model.TAG) == model.digest(values)
        return mat
    mat = model.load("M_" + key)
    color, normal = (model.load("T_" + key + kind) for kind in ("_C", "_N"))
    assert set(u.MaterialEditingLibrary.get_material_used_textures(mat)) == {color, normal}
    assert color.srgb and not color.compression_no_alpha and not normal.srgb and not normal.flip_green_channel
    assert normal.compression_settings == u.TextureCompressionSettings.TC_NORMALMAP
    for tex in (color, normal):
        assert tex.address_x == tex.address_y == u.TextureAddress.TA_WRAP
        assert not tex.never_stream and not tex.virtual_texture_streaming
        assert tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
        source = HALL["SOURCE"].with_name(tex.get_name() + ".png")
        sig = hashlib.sha256(source.read_bytes()).hexdigest()
        assert model.ASSETS.get_metadata_tag(tex, model.TAG) == sig
    return mat


def contacts(actor, data):
    world = actor.get_world()

    def probe(start, end, ignored=()):
        hit = u.SystemLibrary.line_trace_single(world, STREET(*start), STREET(*end),
                                               u.TraceTypeQuery.ECC_VISIBILITY, True, list(ignored),
                                               u.DrawDebugTrace.NONE)
        assert hit, (start, end)
        rec = hit.to_dict()
        return rec["hit_actor"], rec["hit_component"].static_mesh.get_name(), rec["impact_point"]

    def grade(x, y, ignored=(), top=20.5):
        target, mesh, point = probe((x, y, top), (x, y, 10.), ignored)
        return (round(10 + point.z / 100, 4), mesh)

    hits = []
    def facade(y, z, expected, depth=None):
        hit_actor, name, point = probe((78., y, z), (81., y, z))
        assert hit_actor == actor and name == "SM_OTH_" + expected, (name, y, z, expected)
        # Depth from the stone wall separates visible glass from the projecting trim.
        offset = (point - STREET(78., y, z)).length()/100 + 78. - data["origin"][0]
        if depth is not None:
            assert abs(offset - depth) < .002, (name, y, z, offset, depth)
        hits.append(dict(mesh=name, v=y, z=z, depth_m=round(offset, 4)))

    thresholds, edges = {}, {}
    sample = data["sample"]
    for i, v in enumerate(sample["bay_centers"], 1):
        door = i in sample["door_bays"]
        tag = "PanelDoor" if door else "RoundHeadSash"
        facade(v, 18.65, tag, .365 if door else .407)
        facade(v, 20.425, "AquiaArch")
        facade(v, 22.65, "TallSash")
        if i in (3, 4, 5, 6):
            facade(v, 26.75, "TallSash")
        front, apron = grade(79.55, v)
        ground, surface = grade(79.40, v, [actor])
        assert apron == "SM_OTH_Foundation" and surface != apron, (i, front, apron, ground, surface)
        assert 0 < front-ground < .35, (i, front, ground)
        edges[i] = dict(apron=front, ground=ground, rise=round(front-ground, 4))
        if door:
            # Reach the glazing above the door, between two radial bars.
            facade(v + .12, 19.61, tag, .407)
            facade(v - .436, 18.097, tag, .344)
            facade(v - .436, 17.90, "ArcadePull" if i == 3 else tag)
            sill = sample["door_z"][int(i == 6)]
            landing, material = grade(79.915, v)
            buried, base = grade(80.03, v, [actor])
            assert abs(landing-sill) < .002 and material == apron
            assert 0 <= sill-buried < .2
            thresholds[i] = dict(door=sill, landing=landing, underlying_ground=buried, surface=base)

    paths = {}
    for label, v in (("north", 22.5), ("south", 57.5)):
        row = []
        for x in (79.7, 82., 85., 87., 90.45):
            z, material = grade(x, v)
            wall, name, impact = probe((x, v, z+1.45), (x, 41.75, z+1.45))
            assert wall == actor and name in {"SM_OTH_Foundation", "SM_OTH_Arcade", "SM_OTH_Envelope",
                                              "SM_OTH_NorthEnd", "SM_OTH_SouthEnd", "SM_OTH_StreetWall"}, (label, name)
            offset = (STREET(x, v, z+1.45) - impact).length()/100
            assert offset > .5, (label, offset)
            row.append(dict(u=x, v=v, terrain=material, ground=z, distance_to_wall_m=round(offset, 3)))
        paths[label] = row

    # Check actual collision surfaces at openings, including recessed glass.
    ends, front, steps = {}, [], []
    for end, sign in (("North", 1), ("South", -1)):
        def inset(y, z, depth, upper=False):
            x = 14.70 if not upper else 7.35
            v = 41.75 - sign*x
            start = (79.6+y, v-sign, z)
            target, mesh, point = probe(start, (79.6+y, v+sign, z))
            expected = "SM_OTH_" + end + ("UpperGable" if upper else "End")
            dist = (STREET(*start)-point).length()/100-1
            assert target == actor and mesh == expected and abs(dist-depth)<.002, (mesh, start, dist)
            return dict(mesh=mesh, u=start[0], z=z, recess_m=round(dist, 4))

        v = 41.75 - sign*14.70
        openings = [inset(2., 18.4, .295 if sign > 0 else .32)]
        for y in (3.85, 7.15):
            openings.append(inset(y, 25.50, .142))
            openings.append(inset(y, 29.69, .142, True))
        if sign < 0:
            openings.extend(inset(y, 22.42, .142) for y in (2., 9.))
        else:
            top, awning = grade(81.6, 26.55)
            assert awning == "SM_OTH_Awning" and abs(top-20.366)<.003, (top, awning)
        landing, name = grade(81.6, v-.05*sign, top=18.)
        sill, _ = grade(81.6, v+.28*sign, top=18.)
        ground, _ = grade(81.6, v-.15*sign, [actor])
        assert name == "SM_OTH_" + end + "End"
        assert abs(landing-17.055)<.002 and 0 <= sill-landing < .03 and 0 < landing-ground < .17
        ends[end] = dict(openings=openings, landing=landing, sill=sill, ground=ground)

    def street_face(x, z, expected):
        v = 41.75-x
        target, mesh, point = probe((92.1, v, z), (90.1, v, z))
        assert target == actor and mesh == "SM_OTH_" + expected, (x, z, mesh)
        dist = (STREET(92.1, v, z)-point).length()/100-1.5
        front.append(dict(mesh=mesh, v=v, z=z, recess_m=round(dist, 4)))

    for x in (-13.32, -11.05, -5.56, -2.78, 2.78, 5.56, 11.05, 13.32):
        street_face(x, 22.37, "StreetSash")
        street_face(x, 20.18, "StreetVents")
    for x in (-5.56, -2.78, 0, 2.78, 5.56):
        street_face(x, 26.47, "StreetSash")
    for x in (-8.64, 0, 8.64):
        for z in (21.95, 23.31):
            street_face(x+.25, z, "StreetDoor" if not x else "WingDoor")
        landing, mesh = grade(91.28, 41.75-x, top=21.3)
        sill, _ = grade(90.64, 41.75-x, top=21.3)
        assert mesh == "SM_OTH_StreetSteps" and abs(landing-20.73)<.002 and 0 < sill-landing < .05
        for direction in ((-1, 1) if not x else (-1,) if x > 0 else (1,)):
            count = 6 if x > 0 else 5
            start = x + 1.08*direction
            heights = [landing]
            for i in range(count):
                center = start + (i+.5)*.3*direction
                height, name = grade(91.28, 41.75-center, top=21.3)
                assert name == mesh, (center, name)
                heights.append(height)
            bottom, ground_mesh = grade(91.28, 41.75-center-.24*direction, top=21.3)
            assert ground_mesh != mesh
            heights.append(bottom)
            assert all(.11 < a-b < .23 for a,b in zip(heights, heights[1:])), heights
            steps.append(dict(x=x, direction=direction, sill=sill, heights=heights))
    return dict(facade=hits, apron=edges, thresholds=thresholds, sides=paths,
                gables=ends, street=front, street_flights=steps)


def check(walk=True):
    model, pilot, data, palette = HALL["prepare"]()
    io = u.EditorLoadingAndSavingUtils
    assert not model.EDITOR.get_game_world() and not model.LEVEL.is_in_play_in_editor()
    assert not io.get_dirty_map_packages() and not io.get_dirty_content_packages()
    assert model.LEVEL.load_level(model.MAP)
    actors = model.ACTORS.get_all_level_actors()
    assert not HALL["OLD"].intersection({a.get_actor_label() for a in actors})
    retained, = [a for a in actors if a.get_actor_label() == pilot.BP]
    assert retained.get_class().get_path_name().split(".")[0] == HALL["CAROLINE"] + "/" + pilot.BP
    assert len(retained.get_components_by_class(u.StaticMeshComponent)) == 52
    actor, = [a for a in actors if a.get_actor_label() == model.BP]
    assert actor.get_class().get_path_name().split(".")[0] == model.BASE + "/" + model.BP
    assert actor.get_actor_enable_collision()
    assert (actor.get_actor_location() - STREET(*data["origin"])).length() < .1
    assert abs((actor.get_actor_rotation().yaw+116.565051+180) % 360 - 180) < .01
    parts = actor.get_components_by_class(u.StaticMeshComponent)
    expected = {"OTH_" + model.identifier(i["name"]): i for i in data["instances"]}
    assert len(parts) == len(expected)
    for part in parts:
        item = expected[part.get_name()]
        assert part.static_mesh.get_path_name().split(".")[0] == model.BASE + "/" + item["mesh"]
        assert (part.get_editor_property("relative_location") - model.local(*item["position"])).length() < .1
        assert abs((part.get_editor_property("relative_rotation").yaw+item["yaw"]+180) % 360 - 180) < .01
        assert part.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION and part.get_editor_property("visible")
        assert not part.get_editor_property("override_materials")
    for key, values in data["materials"].items():
        if key not in palette:
            palette[key] = finish(model, key, values)
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for record in data["meshes"]:
        mesh = model.load(record["name"])
        assert model.ASSETS.get_metadata_tag(mesh, model.TAG) == model.digest(record)
        slots = [palette[record["materials"][i]] for i in sorted(set(record["slots"]))]
        assert mesh.get_num_sections(0) == len(slots)
        assert mesh.get_num_triangles(0) == len(record["faces"])
        assert all(mesh.get_material(i) == mat for i, mat in enumerate(slots))
        settings = editor.get_lod_build_settings(mesh, 0)
        assert settings.get_editor_property("use_full_precision_u_vs")
        assert mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    result = dict(map=model.MAP, source_sha256=hashlib.sha256(HALL["SOURCE"].read_bytes()).hexdigest(),
                  actor=model.BP, components=len(parts), meshes=len(data["meshes"]),
                  materials=len(palette), caroline=retained.get_actor_label(),
                  unique_triangles=sum(len(m["faces"]) for m in data["meshes"]),
                  placed_triangles=sum(p.static_mesh.get_num_triangles(0) for p in parts),
                  placed_sections=sum(p.static_mesh.get_num_sections(0) for p in parts),
                  checks=contacts(actor, data))
    u.SystemLibrary.execute_console_command(model.EDITOR.get_editor_world(), "MAP CHECK")
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "reload.json").write_text(json.dumps(result, indent=2))
    if walk:
        route = pilot.script("walk_2b")
        route.MAP = model.MAP
        route.REPORT = OUT / "walk.json"
        route.Loop().start()
    return result


if __name__ == "__main__":
    check()
