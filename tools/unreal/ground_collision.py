"""Validate and if requested migrate street ground collision to its visible mesh."""
import unreal as u


def ground_collision(migrate=False, folder='/Game/MarketSquare/Streets/3M4'):
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    paths = {'SM_Ground': '/Game/MarketSquare/Square/SM_Ground',
             'M_Ground': folder + '/SM_3M_Ground'}
    found = {}
    for actor in actors.get_all_level_actors():
        name = actor.get_actor_label()
        if name not in paths:
            continue
        assert name not in found, 'Duplicate ground actor'
        component = actor.static_mesh_component
        mesh = component.static_mesh
        assert mesh.get_path_name().split('.')[0] == paths[name]
        assert actor.get_actor_location().length() < .001 and actor.get_actor_rotation() == u.Rotator()
        assert actor.get_actor_scale3d() == u.Vector(1, 1, 1)
        assert component.is_visible() == (name == 'M_Ground')
        assert component.get_editor_property('hidden_in_game') == (name == 'SM_Ground')
        assert mesh.get_editor_property('body_setup').get_editor_property(
            'collision_trace_flag') == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        active = actor.get_actor_enable_collision()
        assert str(component.get_collision_profile_name()) == ('BlockAll' if active else 'NoCollision')
        assert (component.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION) == active
        found[name] = actor
    old, current = found['SM_Ground'], found['M_Ground']
    assert old.get_actor_enable_collision() != current.get_actor_enable_collision()
    if current.get_actor_enable_collision():
        return False
    assert migrate and __debug__, 'Run the street and main imports to enable the new ground collision'
    assert any(m.get_name() == 'MI_3M_Asphalt' for m in current.static_mesh_component.get_materials()), (
        'Regenerate the alley ground before migrating collision')
    # Only these two profiles change. The original surface stays hidden.
    for actor, enabled in ((old, False), (current, True)):
        actor.modify()
        actor.static_mesh_component.modify()
        actor.static_mesh_component.set_collision_profile_name('BlockAll' if enabled else 'NoCollision')
        actor.set_actor_enable_collision(enabled)
    ground_collision(folder=folder)
    return True
