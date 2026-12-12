"""Build the generated Unreal 5.9 walking study. Run with Play stopped."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
BASE = "/Game/MarketSquare/Greybox"
MAP = BASE + "/L_MarketSquare_2B"
SOURCE = ROOT / "Art/MarketSquare-2B.json"
REPORT = ROOT / "Saved/phase2b/import-report.json"
# Reuse the foundation actor and color helpers in a private module instance.
spec = importlib.util.spec_from_file_location("greybox_helpers", ROOT/"tools/unreal/import_block.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
helper.BASE = BASE
ASSETS, LEVEL, ACTORS, EDITOR = helper.ASSETS, helper.LEVEL, helper.ACTORS, helper.EDITOR
V, R = u.Vector, u.Rotator
COLORS = {
    "ground": (.27,.34,.24), "road": (.16,.19,.2), "sidewalk": (.55,.50,.43),
    "alley": (.48,.28,.18), "square": (.53,.30,.195), "stairs": (.68,.62,.51),
    "museum": (.53,.25,.146), "church": (.55,.31,.195), "building": (.71,.59,.435),
    "roof": (.15,.20,.225), "slate": (.09,.15,.17), "context": (.51,.53,.49),
    "Apron": (.42,.445,.38), "RoadExtension": (.16,.19,.2), "WalkLimit": (.2,.2,.2),
    "Arcade": (.59,.515,.396), "Coping": (.82,.765,.645), "Recess": (.058,.094,.117),
    "Infill": (.76,.684,.554),
    "sand": (.55,.44,.335), "putty": (.64,.62,.55), "mist": (.4,.45,.47),
    "brick": (.49,.31,.24), "warm": (.565,.515,.455),
}
CACHE = {}
WALKER_NAME = "BP_MarketWalker"
WALKER_DEFAULTS = {"walking_speed":450.0, "walking_acceleration":1600.0, "walking_friction":8.0}


def walker_class():
    """Set the inherited component defaults, which ArchVis reapplies as the view turns."""
    path = BASE + "/" + WALKER_NAME
    if ASSETS.does_asset_exist(path):
        bp = ASSETS.load_asset(path)
    else:
        factory = u.BlueprintFactory()
        factory.set_editor_property("parent_class",u.load_class(None,"/Script/ArchVisCharacter.ArchVisCharacter"))
        bp = u.AssetToolsHelpers.get_asset_tools().create_asset(WALKER_NAME,BASE,u.Blueprint,factory)
    assert bp and bp.generated_class(), path
    motion = u.get_default_object(bp.generated_class()).character_movement
    assert WALKER_NAME in motion.get_path_name(), motion.get_path_name()
    for key,value in WALKER_DEFAULTS.items():
        if motion.get_editor_property(key)!=value:
            motion.set_editor_property(key,value)
    assert ASSETS.save_loaded_asset(bp,False)
    return bp.generated_class()


def place_walker():
    cls = walker_class()
    spawn=V((-2*6.7+7)*100/math.sqrt(5),(6.7+2*7)*100/math.sqrt(5),390)
    facing=R(yaw=63.43495)
    existing=[a for a in ACTORS.get_all_level_actors() if a.get_actor_label()=="MS_Walker"]
    assert len(existing)<=1
    if existing and existing[0].get_class()!=cls:
        # Only migrate the generated native character in the 2B level.
        assert existing[0].get_class().get_name()=="ArchVisCharacter"
        new_actor=helper.actor("MS_Walker_Upgrade",cls,spawn,facing)
        assert new_actor.get_class()==cls
        assert ACTORS.destroy_actor(existing[0])
        new_actor.set_actor_label("MS_Walker")
    walker=helper.actor("MS_Walker",cls,spawn,facing)
    walker.set_actor_location_and_rotation(spawn,facing,False,True)
    walker.set_editor_property("auto_possess_player",u.AutoReceiveInput.PLAYER0)
    return walker


def material(kind):
    if kind not in CACHE:
        CACHE[kind] = helper.color_material(kind, COLORS[kind])
    return CACHE[kind]


def style(record):
    k = record["kind"]
    n = sum(map(ord,record["name"]))
    if k=="building":
        return ("building","putty","brick","sand")[n%4]
    if k=="context":
        return ("context","mist","warm")[n%3]
    if record["name"]=="SM_Church_Spire":
        return "slate"
    return k


def build_mesh(rec, z0):
    name = rec["name"]
    path = BASE + "/" + name
    sig = hashlib.sha256(json.dumps([3,z0,rec],sort_keys=True).encode()).hexdigest()
    asset = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else None
    changed = not asset or ASSETS.get_metadata_tag(asset,"MS_Source")!=sig
    wall = material(style(rec))
    roof = material("slate" if rec["kind"] in ("church","museum") else "roof") if rec.get("roof") else None
    if changed:
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [V(100*x,-100*y,100*(z-z0)) for x,y,z in rec["vertices"]]
        buf.uv0 = [u.Vector2D(x+.37*z,y+.53*z) for x,y,z in rec["vertices"]]
        buf.triangles = [u.IntVector(*f) for f in rec["faces"]]
        mesh = u.DynamicMesh()
        mesh.append_buffers_to_mesh(buf)
        mesh.set_per_face_normals()
        assert mesh.get_triangle_count()==len(rec["faces"]),name
        if roof:
            mesh.enable_material_i_ds()
            for i in rec["roof"]:
                assert mesh.set_triangle_material_id(i,1,False)[1],name
        if asset:
            opts=u.GeometryScriptCopyMeshToAssetOptions()
            opts.enable_recompute_normals=False
            _,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
                mesh,asset,opts,u.GeometryScriptMeshWriteLOD())
        else:
            opts=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_collision=True
            opts.collision_mode=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            opts.enable_recompute_normals=False
            asset,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
        assert result==u.GeometryScriptOutcomePins.SUCCESS,name
        asset.set_material(0,wall)
        if roof:
            if len(asset.get_editor_property("static_materials"))<2:
                asset.add_material(roof)
            asset.set_material(1,roof)
        ASSETS.set_metadata_tag(asset,"MS_Source",sig)
        assert ASSETS.save_loaded_asset(asset,False),name
    assert asset.get_num_triangles(0)==len(rec["faces"]),name
    if roof:
        assert asset.get_num_sections(0)==2,(name,asset.get_num_sections(0))
    a = helper.actor(name,u.StaticMeshActor,V())
    # Generated meshes carry world-space vertices. Reimports must keep identity.
    if a.get_actor_location().length()>.001 or a.get_actor_rotation()!=R() or a.get_actor_scale3d()!=V(1,1,1):
        a.set_actor_location_and_rotation(V(),R(),False,True)
        a.set_actor_scale3d(V(1,1,1))
    part = a.static_mesh_component
    part.set_static_mesh(asset)
    part.set_material(0,wall)
    if roof:
        part.set_material(1,roof)
    # The profile is restored on level load and can override a transient flag.
    part.set_collision_profile_name("BlockAll" if rec["collision"] else "NoCollision")
    a.set_actor_enable_collision(rec["collision"])
    assert (part.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION)==rec["collision"],name
    part.set_visibility(rec["visible"],True)
    part.set_hidden_in_game(not rec["visible"],True)
    part.set_cast_shadow(rec["visible"])
    a.set_folder_path("2B/"+rec["kind"])
    assert a.get_actor_location().length()<.01
    return changed


def begin():
    if EDITOR.get_game_world():
        raise RuntimeError("Stop Play before rebuilding")
    if EDITOR.get_editor_world().get_path_name().split(".")[0]!=MAP:
        if u.EditorLoadingAndSavingUtils.get_dirty_map_packages():
            raise RuntimeError("Save existing map edits before switching levels")
        if ASSETS.does_asset_exist(MAP):
            assert LEVEL.load_level(MAP)
        else:
            assert LEVEL.new_level(MAP,False)
    assert EDITOR.get_editor_world().get_path_name().split(".")[0]==MAP
    data=json.loads(SOURCE.read_bytes())
    assert data["zero_navd88_m"]==10
    records=data["meshes"]
    assert len({r["name"] for r in records})==len(records)
    known = {r["name"] for r in records}
    stale = [a.get_actor_label() for a in ACTORS.get_all_level_actors()
             if a.get_actor_label().startswith("SM_") and a.get_actor_label() not in known]
    if stale:
        raise RuntimeError("Review unexpected static meshes before rebuilding: "+str(stale))
    return records


def finish(records,changed):
    place_walker()
    sun=helper.actor("MS_Sun",u.DirectionalLight,V(0,0,4000),R(pitch=-46,yaw=203))
    light=sun.light_component
    light.set_mobility(u.ComponentMobility.MOVABLE)
    light.set_intensity(5.0)
    light.set_atmosphere_sun_light(True)
    light.set_dynamic_shadow_distance_movable_light(17000)
    helper.actor("MS_Atmosphere",u.SkyAtmosphere,V())
    fog=helper.actor("MS_Haze",u.ExponentialHeightFog,V(0,0,300))
    fog.component.set_editor_property("fog_density",.035)
    fog.component.set_editor_property("start_distance",2600)
    sky=helper.actor("MS_Sky",u.SkyLight,V(0,0,3000))
    sky.light_component.set_mobility(u.ComponentMobility.MOVABLE)
    # Approximate warm reflected light in the alley and on the shaded stair.
    sky.light_component.set_lower_hemisphere_color(u.LinearColor(.16,.155,.145,1))
    sky.light_component.set_intensity(1.65)
    sky.light_component.recapture_sky()
    ACTORS.select_nothing()
    EDITOR.set_level_viewport_camera_info(V(1250,3990,348),R(yaw=153.435,pitch=5))
    assert LEVEL.save_current_level()
    labels=[a.get_actor_label() for a in ACTORS.get_all_level_actors()]
    assert all(labels.count(rec["name"])==1 for rec in records)
    report=dict(map=MAP,source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                meshes=len(records),triangles=sum(len(r["faces"]) for r in records),
                updated=len(changed),hidden=[r["name"] for r in records if not r["visible"]],
                no_collision=[r["name"] for r in records if not r["collision"]])
    REPORT.parent.mkdir(exist_ok=True,parents=True)
    REPORT.write_text(json.dumps(report,indent=2))
    u.log("MS_2B_IMPORT_OK")
    return report


def run():
    records=begin()
    changed=[rec["name"] for rec in records if build_mesh(rec,10)]
    return finish(records,changed)


if __name__=="__main__":
    run()
