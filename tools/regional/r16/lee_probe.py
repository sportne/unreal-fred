"""Refresh only Lee's CityBlocks instance inventory. UE Python commandlet.

The R15 city probe already supplies this information for the first build.
No packages are modified. The R16 StreetFinish actors are separate.
"""
import json
from pathlib import Path
import unreal as u


def main():
    root = Path(__file__).resolve().parents[3]
    assert __debug__ and "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == root
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level("/Game/World/Regional/L_RegionalStream")
    world = u.WorldPartitionBlueprintLibrary
    label = "CityBlocks_X98Y102"
    desc, = (d for d in world.get_actor_descs() if str(d.label) == label)
    world.load_actors([desc.guid])
    actor, = (a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
              if a.get_actor_label() == label)
    rows = {}
    for c in actor.get_components_by_class(u.InstancedStaticMeshComponent):
        points = []
        for i in range(c.get_instance_count()):
            p = c.get_instance_transform(i, True).translation
            if -48000 < p.x < -36000 and 56500 < p.y < 69000:
                points.append(p.to_tuple())
        if points:
            rows[c.get_name()] = dict(asset=c.static_mesh.get_path_name(), instances=points)
    assert rows
    dest = root/"Saved/R16/lee/actors.json"
    assert dest.resolve() == dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({label: dict(components=rows)}, allow_nan=False))


if __name__ == "__main__":
    main()
