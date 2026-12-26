"""R8b native distance test. Stage R5a plus eight verified R8a assets, never run on a release."""
import json
import os
from pathlib import Path
import unreal as u

here = Path(__file__).resolve().parents[3] / 'Saved/regional-rollout/R8perf'
assert __debug__ and Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==here/'region'
def read(rel):
    return json.loads((here/rel).read_bytes())

assert read('stage.json')['independent'] and len(read('inputs.json'))==8
mode = os.environ['R8B_MODE']
assert mode in ('install','verify')
install = mode == 'install'
cut, end = 7000, 8000
old = 'StemXYZ_11000_55000'
key = 'R8b_StemXYZ_'+str(cut)
E, M, W = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.WorldPartitionBlueprintLibrary
base = '/Game/RegionalVegetation/'
cards = base+'Intermediate/'
level = '/Game/World/Regional/L_RegionalStream'


def only(seq, cls):
    found = [n for n in seq if isinstance(n,cls)]
    assert len(found)==1, (seq,cls)
    return found[0]


def handoff(kind):
    mat = u.load_asset((cards if kind=='Mid' else base)+'M_Tree_'+kind)
    assert E.get_metadata_tag(mat, 'Handoff') == (old if install else key)
    def inputs(n):
        return [i for i in M.get_inputs_for_material_expression(mat,n) if i]
    opacity = M.get_material_property_input_node(mat,u.MaterialProperty.MP_OPACITY_MASK)
    weight = opacity if kind=='Bark' else inputs(opacity)[1]
    assert isinstance(weight,u.MaterialExpressionVertexInterpolator)
    src, = inputs(weight)
    if install:
        mat.modify()
        if kind=='Mid':
            # Replace the band mask with a single lower bound. Reuse the existing
            # instance-space stem and the exact same distance test as near leaves.
            assert isinstance(src,u.MaterialExpressionSubtract)
            src = inputs(src)[0]
            assert M.connect_material_expressions(src,'',weight,'')
    if kind!='Mid':
        assert isinstance(src,u.MaterialExpressionOneMinus)
        src, = inputs(src)
    assert isinstance(src,u.MaterialExpressionFloor)
    ratio = only(inputs(only(inputs(src),u.MaterialExpressionSaturate)),u.MaterialExpressionDivide)
    if install:
        assert ratio.get_editor_property('const_b')==11000
        ratio.set_editor_property('const_b',float(cut))
        E.set_metadata_tag(mat,'Handoff',key)
        assert E.save_loaded_asset(mat,False)
    assert ratio.get_editor_property('const_b')==cut
    dist = only(inputs(ratio),u.MaterialExpressionDistance)
    only(inputs(dist),u.MaterialExpressionCameraPositionWS)
    only(inputs(dist),u.MaterialExpressionTransformPosition)
    return mat


mats = {k:handoff(k) for k in ('Leaf','Bark','Mid')}
records = read('../R5a/verified.json') | read('../R5a/verified_far.json')
assert len(records)==3865
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(level)
descs = {str(d.label):d for d in W.get_actor_descs() if str(d.label).startswith(('R5Tree_','R5Far_'))}
assert len(descs)==1342 and {r['actor'] for r in records.values()}==set(descs)
W.load_actors([d.guid for d in descs.values()])
actors = {a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
          if a.get_actor_label() in descs}
assert set(descs)==set(actors)
packages, seen, bytag = [], set(), {}
counts = dict(near=0, cards=0, trunks=0)
for label,a in actors.items():
    near = label.startswith('R5Tree_')
    assert a.actor_has_tag('R5Forest') and not a.get_editor_property('hidden')
    assert a.get_editor_property('is_spatially_loaded')==near and a.get_actor_enable_collision()==near
    if install:
        a.modify()
        packages.append(a.get_package())
    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
        tag = str(c.get_editor_property('component_tags')[0])
        r = records[tag]
        assert tag not in seen and r['actor']==label and r['source']==a.get_path_name()
        seen.add(tag)
        assert c.get_instance_count()==r['count'] and c.get_attach_parent()==a.root_component
        if install or near:
            assert c.static_mesh.get_path_name()==r['mesh']
        if r['collision']:
            assert near and str(c.get_collision_profile_name())=='BlockAll' and c.get_editor_property('hidden_in_game')
            counts['trunks']+=r['count']
            continue
        bytag[tag]=c
        if install:
            c.modify()
        if near:
            assert [c.get_material(i) for i in range(2)]==[mats['Bark'],mats['Leaf']]
            if install:
                c.set_cull_distances(cut,end)
            assert c.get_editor_property('instance_end_cull_distance')==end
            counts['near']+=r['count']
        else:
            sm = u.load_asset(cards+r['mesh'].split('.')[-1].replace('SM_Far_','SM_Mid_'))
            if install:
                c.set_static_mesh(sm)
                c.set_material(0,mats['Mid'])
                c.set_cast_shadow(True)
            assert c.static_mesh==sm and sm.get_num_triangles(0)==14 and c.get_material(0)==mats['Mid']
            assert c.get_editor_property('instance_end_cull_distance')==0
            counts['cards']+=r['count']
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        assert c.get_editor_property('cast_shadow') and not c.get_editor_property('hidden_in_game') and c.is_visible()
assert len(seen)==len(records) and set(counts.values())=={337813}
if install:
    assert len(packages)==1342 and u.EditorLoadingAndSavingUtils.save_packages(packages,False)
else:
    for tag,c in bytag.items():
        if tag.startswith('R5Far_'):
            continue
        other=tag.replace('R5Tree_','R5Far_',1)
        assert records[tag]['ids']==records[other]['ids']
        for j in range(c.get_instance_count()):
            t,v=c.get_instance_transform(j,True),bytag[other].get_instance_transform(j,True)
            assert (t.translation-v.translation).length()<.1
            assert (t.scale3d-v.scale3d).length()<.0001
            assert t.rotation.rotator().is_near_equal(v.rotation.rotator(),.01)
result = dict(mode=mode,checked=len(seen),counts=counts,cut_cm=cut,cull_cm=end)
(here/(mode+'.json')).write_text(json.dumps(result,indent=2))
u.log('R8b '+str(result))
