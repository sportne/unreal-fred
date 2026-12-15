"""Opaque, solar-weighted shading for two roles on C3 map components only."""
import hashlib
import json
import re
import unreal as u

TINT={'trees':[.112,.168,.082],'water':[.0243,.07425,.108]}


def signature(role):
    recipe=['SolarFill1',role,TINT[role]]
    return hashlib.sha256(json.dumps(recipe,separators=(',',':')).encode()).hexdigest()


def name(role):
    return 'M_WP_C3_'+role+'_'+signature(role)[:16]


def model(env,s,kind):
    wp,core=env['wp'],env['core']
    if s.dry:
        m=core.transient(s,u.Material,name(kind))
    else:
        assert wp.BASE=='/Game/World/C3' and wp.package()==wp.MAP==env['MAP']
        m=wp.create(name(kind),u.Material,u.MaterialFactoryNew)
    lib=u.MaterialEditingLibrary
    mp=u.MaterialProperty
    shade=s.palette['M_WP_'+kind]
    water=kind=='water'
    if water:m.set_editor_property('two_sided',True)
    def node(name,x,y,**kw):
        e=lib.create_material_expression(m,getattr(u,'MaterialExpression'+name),x,y)
        for k,v in kw.items():e.set_editor_property(k,v)
        return e
    def color(rgb,x,y):return node('Constant3Vector',x,y,constant=u.LinearColor(*rgb,1))
    def connect(src,dst,pin=''):assert lib.connect_material_expressions(src,'',dst,pin),pin
    def op(name,x,y,a,b):
        e=node(name,x,y)
        connect(a,e,'A')
        connect(b,e,'B')
        return e
    def assign(e,pin):assert lib.connect_material_property(e,'',pin)
    def clamp(e,x,y):
        q=node('Saturate',x,y)
        connect(e,q)
        return q
    assign(color(shade[:3],-400,-340),mp.MP_BASE_COLOR)
    assign(node('Constant',-300,-120,r=shade[3]),mp.MP_ROUGHNESS)
    assign(node('Constant',-300,-245,r=shade[4]),mp.MP_METALLIC)
    sun=node('CollectionParameter',-1400,420,collection=u.load_asset('/Game/MarketSquare/Sky/MPC_MS_Sky'),parameter_name='Solar')
    day=clamp(op('DotProduct',-990,460,sun,color((0,0,1.3333),-1290,610)),-760,510)
    if water:
        fac=node('OneMinus',-1040,70)
        connect(node('TwoSidedSign',-1330,70),fac)
    else:
        fac=clamp(op('DotProduct',-1010,70,node('PixelNormalWS',-1310,30),color((.2,.18,-1.10),-1320,170)),-790,75)
    intensity=op('Multiply',-510,130,day,fac)
    assign(op('Multiply',-220,100,color(TINT[kind],-520,310),intensity),mp.MP_EMISSIVE_COLOR)
    lib.recompile_material(m)
    if not s.dry:
        wp.store_asset(m,signature(kind))
    return m


def targets(s,live):
    result={}
    for k,a in live.items():
        match=re.fullmatch(r'SM_WP_C[0-9]+_(trees|water)_pass',k)
        if not match:
            continue
        role=match[1]
        c=a.static_mesh_component
        assert c.get_num_materials()==1 and c.static_mesh.get_material(0)==s.mats['M_WP_'+role],k
        assert not a.get_actor_enable_collision() and c.is_visible()
        result[k]=role
    assert len(result)==27 and set(result.values())==TINT.keys()
    return result


def bind(env,s,reg):
    wp=env['wp']
    record=reg.get('daylight')
    live=wp.actors()
    roles=targets(s,live)
    s.daylight,s.overrides=None,{}
    if record:
        assert record['roles']==roles and set(record['materials'])==TINT.keys()
        for role,path in record['materials'].items():
            label=name(role)
            assert path==env['BASE']+'/Materials/'+label+'.'+label
            mat=u.load_asset(path)
            assert isinstance(mat,u.Material) and str(wp.E.get_metadata_tag(mat,'WP_Fingerprint'))==signature(role)
            assert mat.get_editor_property('two_sided')==(role=='water')
            s.overrides[role]=mat
        s.daylight=record
    verify(env,s)


def verify(env,s):
    live=env['wp'].actors()
    roles=targets(s,live)
    for k,role in roles.items():
        c=live[k].static_mesh_component
        assert c.get_material(0)==s.overrides.get(role,c.static_mesh.get_material(0)),k


def install(env,s):
    assert not s.daylight and not s.overrides
    wp=env['wp']
    live=wp.actors()
    roles=targets(s,live)
    for role in TINT:
        assert not wp.E.does_asset_exist(env['BASE']+'/Materials/'+name(role))
    s.overrides={role:model(env,s,role) for role in TINT}
    for k,role in roles.items():
        a=live[k]
        c=a.static_mesh_component
        if not s.dry:
            a.modify()
            c.modify()
        c.set_material(0,s.overrides[role])
    s.daylight=dict(roles=roles,materials={k:v.get_path_name() for k,v in s.overrides.items()})
    verify(env,s)

