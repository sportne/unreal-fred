"""Reload the 922–924 review map. Verify the assembly and walk the alley both ways."""
from pathlib import Path
from collections import Counter
import importlib.util
import json
import hashlib
import unreal as u

def script(name):
    path=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/"tools/unreal"/(name+".py")
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def check():
    model=script('import_3a')
    assert not model.EDITOR.get_game_world()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    assert model.LEVEL.load_level(model.MAP)
    actors=model.ACTORS.get_all_level_actors()
    assert not model.OLD.intersection({a.get_actor_label() for a in actors})
    actor,=[a for a in actors if a.get_actor_label()==model.BP]
    bp_path=model.BASE+"/"+model.BP
    assert actor.get_class().get_path_name().split(".")[0]==bp_path
    parts=actor.get_components_by_class(u.StaticMeshComponent)
    data=json.loads(model.SOURCE.read_bytes())
    model.validate(data)
    palette,shared=model.library(data)
    expected=Counter(model.mesh_path(i["mesh"]) for i in data["instances"])
    assert Counter(c.static_mesh.get_path_name().split(".")[0] for c in parts)==expected
    shared_counts={model.SHARED[k]:expected[model.SHARED[k]] for k in shared}
    for record in data["meshes"]:
        mesh=model.ASSETS.load_asset(model.mesh_path(record["name"]))
        slots=[palette[record["materials"][i]] for i in sorted(set(record["slots"]))]
        assert mesh.get_num_sections(0)==len(slots)
        assert mesh.get_num_triangles(0)==len(record["faces"])
        assert all(mesh.get_material(i)==mat for i,mat in enumerate(slots)),record["name"]
    for c in parts:
        assert c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION and c.get_editor_property("visible")
        assert all(c.get_material(i)==c.static_mesh.get_material(i) for i in range(c.get_num_materials()))
    assert actor.get_actor_enable_collision()
    u.SystemLibrary.execute_console_command(model.EDITOR.get_editor_world(),"MAP CHECK")
    out=model.ROOT/"Saved/phase3"
    out.mkdir(exist_ok=True,parents=True)
    info=dict(map=model.MAP,source_sha256=hashlib.sha256(model.SOURCE.read_bytes()).hexdigest(),
              actor=actor.get_actor_label(),blueprint=bp_path,components=len(parts),meshes=len(data['meshes']),
              building_meshes=len(data["meshes"])-len(shared),
              shared_meshes=len(shared),shared_components=sum(shared_counts.values()),
              library_instances=shared_counts,material_folder=model.LIBRARY+"/Materials",
              materials=len(data['materials']),unique_triangles=sum(len(m['faces']) for m in data['meshes']),
              placed_triangles=sum(c.static_mesh.get_num_triangles(0) for c in parts))
    (out/'reload.json').write_text(json.dumps(info,indent=2))
    u.log('C922_RELOAD_OK')
    walk=script('walk_2b')
    walk.MAP=model.MAP
    walk.REPORT=out/'walk.json'
    walk.LEGS=[('forward',0,1),('forward',1,2),('reverse',2,1),('reverse',1,0)]
    walk.Loop().start()

if __name__=='__main__':
    check()
