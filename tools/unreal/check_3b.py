"""Validate the isolated textured 922–924 actor, then walk the route both ways.

Run with the editor visible and Play stopped. Reports go to Saved/phase3b/ue.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
PILOT = runpy.run_path(str(ROOT / "tools/unreal/import_3b.py"))
OUT = ROOT / "Saved/phase3b/ue"


def check_material():
    mat = PILOT["existing"]("M_BrickField", u.Material)
    color = PILOT["existing"]("T_BrickField_C", u.Texture2D)
    normal = PILOT["existing"]("T_BrickField_N", u.Texture2D)
    mel, mp = u.MaterialEditingLibrary, u.MaterialProperty
    assert mel.get_num_material_expressions(mat) == 2
    assert set(mel.get_material_used_textures(mat)) == {color, normal}
    for prop, tex, channel in ((mp.MP_BASE_COLOR, color, "RGB"), (mp.MP_ROUGHNESS, color, "A"),
                               (mp.MP_NORMAL, normal, "RGB")):
        node = mel.get_material_property_input_node(mat, prop)
        assert node.get_editor_property("texture") == tex
        assert str(mel.get_material_property_input_node_output_name(mat, prop)) == channel
    assert color.srgb and not color.compression_no_alpha and not normal.srgb and not normal.flip_green_channel
    assert color.compression_settings == u.TextureCompressionSettings.TC_DEFAULT
    assert normal.compression_settings == u.TextureCompressionSettings.TC_NORMALMAP
    for tex in [color, normal]:
        assert tex.address_x == tex.address_y == u.TextureAddress.TA_WRAP
        assert not tex.never_stream and not tex.virtual_texture_streaming
        assert tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
        source = PILOT["SOURCE"].with_name(tex.get_name() + ".png")
        assert u.EditorAssetLibrary.get_metadata_tag(tex, PILOT["TAG"]) == hashlib.sha256(source.read_bytes()).hexdigest()
    return mat


def check_openings(actor, items):
    """Trace all alley inserts and one wall patch from outside, checking the first blocking surface."""
    offsets = {"SM_ServiceDoor": (.48, 1), "SM_ArchedSash": (.50, .61),
               "SM_SixLight": (.76, .42), "SM_Grille": (.75, .30)}
    tests = [(item["mesh"], item["position"][1] - offsets[item["mesh"]][0],
              item["position"][2] + offsets[item["mesh"]][1]) for item in items if item["mesh"] in offsets]
    tests.append(("SM_C922_AlleyShell", 10.25, 1.8))
    counts = Counter()
    for name, y, z in tests:
        def point(x):
            return u.MathLibrary.transform_location(actor.get_actor_transform(), u.Vector(x, -100*y, 100*z))
        hit = u.SystemLibrary.line_trace_single(actor.get_world(), point(-60), point(60),
                                               u.TraceTypeQuery.ECC_VISIBILITY, True, [], u.DrawDebugTrace.NONE)
        assert hit and hit.to_dict()["hit_actor"] == actor, (name, y, z)
        found = hit.to_dict()["hit_component"].static_mesh.get_name()
        assert found == name, (name, y, z, found)
        counts[name] += 1
    return counts


def check():
    io = u.EditorLoadingAndSavingUtils
    model, data, palette, meshes = PILOT["prepare"]()
    assert not model.EDITOR.get_game_world() and not model.LEVEL.is_in_play_in_editor()
    assert not io.get_dirty_map_packages() and not io.get_dirty_content_packages()
    assert model.LEVEL.load_level(model.MAP)
    actors = model.ACTORS.get_all_level_actors()
    assert not model.OLD.intersection({a.get_actor_label() for a in actors})
    actor, = [a for a in actors if a.get_actor_label() == model.BP]
    assert actor.get_class().get_path_name().split(".")[0] == model.BASE + "/" + model.BP
    assert actor.get_actor_enable_collision()
    parts = actor.get_components_by_class(u.StaticMeshComponent)
    assert Counter(c.static_mesh.get_path_name().split(".")[0] for c in parts) == Counter(
        model.mesh_path(i["mesh"]) for i in data["instances"])
    palette["BrickField"] = check_material()
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    details = {}
    for record in data["meshes"]:
        name = record["name"]
        mesh = model.ASSETS.load_asset(model.mesh_path(name))
        slots = [palette[record["materials"][i]] for i in sorted(set(record["slots"]))]
        assert mesh.get_num_sections(0) == len(slots)
        assert mesh.get_num_triangles(0) == len(record["faces"])
        assert all(mesh.get_material(i) == mat for i, mat in enumerate(slots))
        if name in PILOT["WALLS"]:
            assert model.ASSETS.get_metadata_tag(mesh, model.TAG) == model.digest(record)
            settings = editor.get_lod_build_settings(mesh, 0)
            assert settings.get_editor_property("use_full_precision_u_vs")
            assert settings.get_editor_property("use_mikk_t_space") and settings.get_editor_property("recompute_tangents")
            assert editor.get_num_uv_channels(mesh, 0) == 1
            body = mesh.get_editor_property("body_setup")
            assert body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            details[name] = dict(slots=[mat.get_name() for mat in slots], triangles=mesh.get_num_triangles(0),
                                 uv0="float32", tangents="MikkTSpace", collision="complex_as_simple")
    assert set(details) == PILOT["WALLS"]
    for part in parts:
        assert part.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION and part.get_editor_property("visible")
        assert not part.get_editor_property("override_materials")
    info = dict(map=model.MAP, source_sha256=hashlib.sha256(PILOT["SOURCE"].read_bytes()).hexdigest(),
                actor=model.BP, components=len(parts), meshes=len(data["meshes"]), reused_meshes=len(meshes),
                unique_triangles=sum(len(m["faces"]) for m in data["meshes"]),
                placed_triangles=sum(c.static_mesh.get_num_triangles(0) for c in parts),
                placed_sections=sum(c.static_mesh.get_num_sections(0) for c in parts),
                trace_hits=check_openings(actor, data["instances"]), walls=details)
    u.SystemLibrary.execute_console_command(model.EDITOR.get_editor_world(), "MAP CHECK")
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "reload.json").write_text(json.dumps(info, indent=2))
    walk = PILOT["script"]("walk_2b")
    walk.MAP, walk.REPORT = model.MAP, OUT / "walk.json"
    walk.LEGS = [("forward", 0, 1), ("forward", 1, 2), ("reverse", 2, 1), ("reverse", 1, 0)]
    walk.Loop().start()


if __name__ == "__main__":
    check()
