"""UE commandlet hooks for the isolated two-cell Roads 06 copy."""
from pathlib import Path
import importlib.util
import hashlib
import json
import unreal as u

HERE=Path(__file__).resolve()
BASE=HERE.parents[2]/'Saved/landscape6'
OUT=BASE/'trees'
spec=importlib.util.spec_from_file_location('landscape6_tree_lib',HERE.with_name('landscape_tree_ue.py'))
lib=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lib)
lib.BASE,lib.OUT=BASE,OUT
PREFIX='Landscape6Trees_'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def add(label,source,sm,transforms,hidden,mats,pivot):
    # Explicit attachment and relative identity are required at nonzero pivots.
    A=lib.A
    V=u.Vector
    a=A.spawn_actor_from_class(u.Actor,pivot,u.Rotator())
    a.set_actor_label(label)
    a.set_editor_property('tags',[u.Name('LandscapePreviewTrees')])
    a.set_editor_property('enable_auto_lod_generation',False)
    a.set_editor_property('is_spatially_loaded',True)
    s=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    helper=u.SubobjectDataBlueprintFunctionLibrary
    handle=s.k2_gather_subobject_data_for_instance(a)[0]
    h,err=s.add_new_subobject(u.AddNewSubobjectParams(parent_handle=handle,new_class=u.InstancedStaticMeshComponent))
    assert not str(err),str(err)
    c=helper.get_associated_object(helper.get_data(h))
    if c.get_attach_parent()!=a.root_component:
        rule=u.AttachmentRule.SNAP_TO_TARGET
        c.attach_to_component(a.root_component,'None',rule,rule,rule,False)
    assert c.get_attach_parent()==a.root_component
    c.set_relative_location(V(0,0,0),False,True)
    a.root_component.set_mobility(u.ComponentMobility.STATIC)
    c.set_mobility(u.ComponentMobility.STATIC)
    if not hidden:
        for i,m in enumerate(mats):
            c.set_material(i,m)
    c.set_static_mesh(sm)
    c.set_collision_profile_name('BlockAll' if hidden else 'NoCollision')
    c.set_cast_shadow(not hidden)
    c.set_visibility(not hidden,True)
    c.set_hidden_in_game(hidden,True)
    a.set_actor_enable_collision(hidden)
    assert (a.get_actor_location()-pivot).length()<.001 and (c.get_world_location()-pivot).length()<.001
    local=[u.Transform(location=t.translation-pivot,rotation=t.rotation.rotator(),scale=t.scale3d) for t in transforms]
    c.add_instances(local,True,False,False)
    assert c.get_instance_count()==len(transforms)
    return a


def process(install):
    root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root==(BASE/'world/region').resolve()
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert '/L_RegionalStream.' in world.get_path_name()
    audit=lib.read('audit')
    for filename,digest in audit['inputs'].items():
        assert sha(BASE/filename)==digest,filename
    assert sha(OUT/'placements.json')==audit['placements_sha']
    actors={a.get_actor_label():a for a in lib.A.get_all_level_actors()}
    sources={}
    retained={}
    for area,item in audit['proxies'].items():
        label=item['mesh']
        actor=sources[area]=actors[label]
        c=actor.root_component
        sm=c.static_mesh
        assert c.is_visible() and not c.get_editor_property('hidden_in_game')
        assert not actor.get_editor_property('hidden')
        if item['retired']:
            path=OUT/(area+'_proxy.json')
            assert sha(path)==item['sha']
            if install:
                # Adapt the checked 01 patch operation to each owning batch.
                original=lib.read
                try:
                    lib.read=lambda name:dict(proxy=item['sha']) if name=='audit' else original(name)
                    lib.patch(actor,json.loads(path.read_bytes()))
                finally:
                    lib.read=original
            assert lib.E.get_metadata_tag(sm,'LandscapeTreePreview')==item['sha']
        assert sm.get_num_triangles(0)==item['retained'] and sm.get_num_sections(0)==1
        retained[area]=dict(mesh=sm.get_path_name(),triangles=sm.get_num_triangles(0),
                            origin=c.get_world_location().to_tuple(),material=c.get_material(0).get_path_name())
    rows=lib.read('placements')['placements']
    sites=json.loads((BASE/'sites/sites.json').read_bytes())
    site_area={r['site']:r['area'] for r in rows}
    origin=lib.groups([dict(r,area=r['site']) for r in rows])
    visible=lib.groups([dict(r,area=r['site'],z=r['z']-r['sink_m']) for r in rows])
    mats=lib.materials(install)
    report={}
    if install:
        for name,actor in actors.items():
            if name.startswith(PREFIX):
                assert actor.actor_has_tag('LandscapePreviewTrees')
                assert lib.A.destroy_actor(actor)
    for key in origin:
        site,mesh=key
        label=PREFIX+site+'_'+mesh
        hidden=mesh=='Cylinder'
        pairs=origin[key] if hidden else visible[key]
        sm=u.load_asset(('/Engine/BasicShapes/' if hidden else '/Game/Streetscape/')+mesh)
        assert sm
        x,y=sites[site]['center']
        pivot=u.Vector(x*100,-y*100,0)
        if install:
            a=add(label,sources[site_area[site]],sm,[t for _,t in pairs],hidden,mats,pivot)
        else:
            a=actors[label]
        c,=a.get_components_by_class(u.InstancedStaticMeshComponent)
        assert a.get_editor_property('is_spatially_loaded'),label
        assert c.get_attach_parent()==a.root_component,label
        assert (a.get_actor_location()-pivot).length()<.001 and (c.get_world_location()-pivot).length()<.001,label
        assert c.static_mesh==sm and c.get_instance_count()==len(pairs)
        assert c.is_visible()!=hidden and a.get_actor_enable_collision()==hidden
        assert str(c.get_collision_profile_name())==('BlockAll' if hidden else 'NoCollision')
        if not hidden:
            assert [c.get_material(i) for i in range(2)]==mats
        for i,(_,t) in enumerate(pairs):
            live=c.get_instance_transform(i,True)
            assert (t.translation-live.translation).length()<.05,(label,i,t.translation,live.translation)
            assert (t.scale3d-live.scale3d).length()<.0001,label
            assert t.rotation.rotator().is_near_equal(live.rotation.rotator(),.01),label
        report[label]=dict(count=len(pairs),ids=[k for k,_ in pairs],collision=hidden,pivot=pivot.to_tuple(),
                           spatial=a.get_editor_property('is_spatially_loaded'))
    labels=[a.get_actor_label() for a in lib.A.get_all_level_actors() if a.get_actor_label().startswith(PREFIX)]
    assert sorted(labels)==sorted(report)
    path='installed' if install else 'verified'
    (OUT/(path+'.json')).write_text(json.dumps(report,indent=2))
    (OUT/(path+'_proxies.json')).write_text(json.dumps(retained,indent=2))
    return report


def install():
    return process(True)


def verify():
    return process(False)
