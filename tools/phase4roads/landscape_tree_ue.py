"""Commandlet helper. The caller loads the staged partition and saves external actors."""
import hashlib
import json
from pathlib import Path
import unreal as u

BASE = Path(__file__).resolve().parents[2] / 'Saved/landscape1'
OUT = BASE/'trees/overhang'
E = u.EditorAssetLibrary
A = u.get_editor_subsystem(u.EditorActorSubsystem)
PREFIX = 'LandscapeTrees_'
V = u.Vector


def read(key):
    return json.loads((OUT/(key+'.json')).read_bytes())


def guard():
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root == (BASE/'world/region').resolve(), root
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert '/L_RegionalStream.' in world.get_path_name(),world.get_path_name()
    for stem,key in [('placements','authored'),('proxy','proxy')]:
        assert hashlib.sha256((OUT/(stem+'.json')).read_bytes()).hexdigest()==read('audit')[key]


def patch(actor, spec):
    sm = actor.root_component.static_mesh
    assert sm.get_name().startswith(spec['mesh']+'_')
    signature = read('audit')['proxy']
    if E.get_metadata_tag(sm,'LandscapeTreePreview') == signature:
        assert sm.get_num_triangles(0)==spec['retained']
        return
    assert sm.get_num_triangles(0)==spec['original'] or E.get_metadata_tag(sm,'LandscapeTreePreview')
    previous=sm.get_material(0)
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices=[V(100*x,-100*y,100*z) for x,y,z in spec['vertices']]
    b.triangles=[u.IntVector(i,i+1,i+2) for i in range(0,len(spec['vertices']),3)]
    b.uv0=[u.Vector2D(0,0),u.Vector2D(1,0),u.Vector2D(0,1)]*spec['retained']
    dyn=u.DynamicMesh()
    dyn.append_buffers_to_mesh(b)
    dyn.set_per_face_normals()
    assert dyn.get_triangle_count()==spec['retained']
    opts=u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals=False
    opts.enable_recompute_tangents=True
    opts.emit_transaction=False
    _,status=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,sm,opts,u.GeometryScriptMeshWriteLOD())
    assert status==u.GeometryScriptOutcomePins.SUCCESS
    assert sm.get_num_triangles(0)==spec['retained'] and sm.get_material(0)==previous
    E.set_metadata_tag(sm,'LandscapeTreePreview',signature)
    assert E.save_loaded_asset(sm,False)


def materials(install):
    out=[]
    for key in ['M_MSG_Bark','M_MSG_Leaf']:
        src=u.load_asset('/Game/MarketSquare/StreetLife/'+key)
        if src.get_editor_property('used_with_instanced_static_meshes'):
            out.append(src)
            continue
        path='/Game/LandscapeTrial/'+key
        if E.does_asset_exist(path):
            mat=u.load_asset(path)
        else:
            assert install
            mat=E.duplicate_asset(src.get_path_name().split('.')[0],path)
            assert mat
        if install and not mat.get_editor_property('used_with_instanced_static_meshes'):
            mat.set_editor_property('used_with_instanced_static_meshes',True)
            assert E.save_loaded_asset(mat,False)
        assert mat.get_editor_property('used_with_instanced_static_meshes')
        out.append(mat)
    return out


def groups(rows):
    by_mesh={}
    for r in rows:
        xy=[r['x']*100,-r['y']*100]
        z=100*(r['z']-10)
        t=u.Transform(location=V(*xy,z),rotation=u.Rotator(yaw=r['yaw_deg']),scale=V(*r['scale']))
        by_mesh.setdefault((r['area'],r['mesh']),[]).append((r['id'],t))
        radius=r['trunk_m']
        col=u.Transform(location=V(*xy,z+105),rotation=u.Rotator(),scale=V(radius*2,radius*2,2.1))
        by_mesh.setdefault((r['area'],'Cylinder'),[]).append((r['id'],col))
    return by_mesh


def add(label,source,sm,transforms,hidden,mats):
    # A static ISM added to a plain actor reloaded at the origin while the
    # actor retained its nonzero pivot. Keep both frames at world zero.
    a=A.spawn_actor_from_class(u.Actor,V(0,0,0),u.Rotator())
    a.set_actor_label(label)
    a.set_editor_property('tags',[u.Name('LandscapePreviewTrees')])
    a.set_editor_property('enable_auto_lod_generation',False)
    a.set_editor_property('is_spatially_loaded',source.get_editor_property('is_spatially_loaded'))
    s=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    handle=s.k2_gather_subobject_data_for_instance(a)[0]
    h,err=s.add_new_subobject(u.AddNewSubobjectParams(parent_handle=handle,new_class=u.InstancedStaticMeshComponent))
    assert not str(err),str(err)
    c=lib.get_associated_object(lib.get_data(h))
    a.root_component.set_mobility(u.ComponentMobility.STATIC)
    c.set_mobility(source.root_component.get_editor_property('mobility'))
    if not hidden:
        for i,m in enumerate(mats):
            c.set_material(i,m)
    c.set_static_mesh(sm)
    c.set_collision_profile_name('BlockAll' if hidden else 'NoCollision')
    c.set_cast_shadow(not hidden)
    c.set_visibility(not hidden,True)
    c.set_hidden_in_game(hidden,True)
    a.set_actor_enable_collision(hidden)
    assert a.get_actor_location().length()<.001 and c.get_world_location().length()<.001
    c.add_instances(transforms,True,False,False)
    assert c.get_instance_count()==len(transforms)
    return a


def process(install):
    guard()
    spec=read('proxy')
    actors={a.get_actor_label():a for a in A.get_all_level_actors()}
    source=actors[spec['mesh']]
    if install:
        patch(source,spec)
    assert source.root_component.static_mesh.get_num_triangles(0)==spec['retained']
    if not install:
        snapshot={}
        for label,a in actors.items():
            if label.startswith(PREFIX):
                c,=a.get_components_by_class(u.InstancedStaticMeshComponent)
                instances=[]
                for i in range(c.get_instance_count()):
                    t=c.get_instance_transform(i,True)
                    instances.append(dict(pos=t.translation.to_tuple(),scale=t.scale3d.to_tuple(),
                                          rot=t.rotation.rotator().to_tuple(),local=c.get_instance_transform(i,False).translation.to_tuple()))
                snapshot[label]=dict(origin=a.get_actor_location().to_tuple(),component=c.get_world_location().to_tuple(),
                                     instances=instances)
        c=source.root_component
        snapshot['proxy']=dict(visible=c.is_visible(),hidden=c.get_editor_property('hidden_in_game'),
            actor_hidden=source.get_editor_property('hidden'),origin=c.get_world_location().to_tuple(),
            triangles=c.static_mesh.get_num_triangles(0),sections=c.static_mesh.get_num_sections(0),
            material=c.get_material(0).get_path_name())
        (OUT/'reload.json').write_text(json.dumps(snapshot,indent=2))
        assert snapshot['proxy']['visible'] and not snapshot['proxy']['hidden'] and not snapshot['proxy']['actor_hidden']
    mats=materials(install)
    report={}
    for (area,mesh),pairs in groups(read('placements')['placements']).items():
        label=PREFIX+area+'_'+mesh
        hidden=mesh=='Cylinder'
        sm=u.load_asset(('/Engine/BasicShapes/' if hidden else '/Game/Streetscape/')+mesh)
        assert sm,mesh
        transforms=[t for _,t in pairs]
        if install:
            if label in actors:
                assert actors[label].actor_has_tag('LandscapePreviewTrees')
                assert A.destroy_actor(actors[label])
            a=add(label,actors['SM_WP_'+area+'_trees_pass'],sm,transforms,hidden,mats)
        else:
            a=actors[label]
        c,=a.get_components_by_class(u.InstancedStaticMeshComponent)
        assert a.get_actor_location().length()<.001 and c.get_world_location().length()<.001,label
        assert c.static_mesh==sm and c.get_instance_count()==len(pairs)
        assert c.is_visible()!=hidden and a.get_actor_enable_collision()==hidden
        assert str(c.get_collision_profile_name())==('BlockAll' if hidden else 'NoCollision')
        if not hidden:
            assert [c.get_material(i) for i in range(2)]==mats
        for i,t in enumerate(transforms):
            live=c.get_instance_transform(i,True)
            assert (t.translation-live.translation).length()<.05,(label,i,t.translation,live.translation)
            assert (t.scale3d-live.scale3d).length()<.0001,label
            assert t.rotation.rotator().is_near_equal(live.rotation.rotator(),.01),label
        report[label]=dict(count=len(pairs),ids=[k for k,_ in pairs],collision=hidden,
                          spatial=a.get_editor_property('is_spatially_loaded'))
    f=OUT/('installed.json' if install else 'verified.json')
    f.write_text(json.dumps(report,indent=2))
    return report


def install():
    return process(True)


def verify():
    return process(False)
