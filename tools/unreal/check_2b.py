"""Reload the saved greybox and compare actor settings with the transfer file."""
from pathlib import Path
import json
import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
MAP = "/Game/MarketSquare/Greybox/L_MarketSquare_2B"


def run():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    level = u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert not world.get_game_world() and not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert level.load_level(MAP)
    assert world.get_editor_world().get_path_name().split(".")[0]==MAP
    u.SystemLibrary.execute_console_command(world.get_editor_world(),"MAP CHECK")
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    [walker]=[a for a in actors if a.get_actor_label()=="MS_Walker"]
    assert walker.get_class().get_name()=="BP_MarketWalker_C"
    movement={k:walker.character_movement.get_editor_property(k) for k in
              ("walking_speed","walking_acceleration","walking_friction")}
    assert movement==dict(walking_speed=450,walking_acceleration=1600,walking_friction=8),movement
    data = json.loads((ROOT/"Art/MarketSquare-2B.json").read_bytes())["meshes"]
    relevant = [a for a in actors if a.get_actor_label().startswith("SM_")]
    indexed = {a.get_actor_label():a for a in relevant}
    assert len(relevant)==len(indexed)==len(data)
    for m in data:
        name=m["name"]
        a=indexed[name]
        part=a.static_mesh_component
        assert a.get_actor_enable_collision()==m["collision"],name
        assert (part.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION)==m["collision"],name
        assert part.get_editor_property("visible")==m["visible"],name
        assert part.get_editor_property("hidden_in_game")!=m["visible"],name
        assert a.get_actor_location().length()<.01 and a.get_actor_scale3d()==u.Vector(1,1,1),name
        assert a.get_actor_rotation()==u.Rotator(),name
    result=dict(map=MAP,checked=len(data),walker=movement,collision_disabled=sorted(
        a.get_actor_label() for a in relevant if not a.get_actor_enable_collision()),
        hidden=sorted(a.get_actor_label() for a in relevant
                      if a.static_mesh_component.get_editor_property("hidden_in_game")))
    (ROOT/"Saved/phase2b").mkdir(exist_ok=True,parents=True)
    (ROOT/"Saved/phase2b/reload-report.json").write_text(json.dumps(result,indent=2))
    return result


if __name__=="__main__":
    run()
