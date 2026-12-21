"""Complementary per-instance visibility in the isolated Landscape 07 level."""
import unreal as u
import struct
import hashlib

BASE='/Game/Landscape7'
E=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
MP=u.MaterialProperty
CUT=75000.
VERSION='TreeXY_750m_01'


def material(kind,install):
    far=kind=='Far'
    name='M_Tree_'+kind
    path=BASE+'/'+name
    if E.does_asset_exist(path):
        mat=u.load_asset(path)
        if E.get_metadata_tag(mat,'Handoff')==VERSION:
            assert mat.get_editor_property('blend_mode')==u.BlendMode.BLEND_MASKED
            assert mat.get_editor_property('used_with_instanced_static_meshes')
            return mat
        raise RuntimeError('Unrecognized prior handoff asset '+path)
    assert install
    if far:
        mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,BASE,u.Material,u.MaterialFactoryNew())
    else:
        mat=E.duplicate_asset('/Game/MarketSquare/StreetLife/M_MSG_'+kind,path)
    assert mat
    def node(type_,x,y,**props):
        n=M.create_material_expression(mat,getattr(u,'MaterialExpression'+type_),x,y)
        assert n,type_
        for k,v in props.items():n.set_editor_property(k,v)
        return n
    def link(n,end,pin,out=''):
        assert M.connect_material_expressions(n,out,end,pin),(n,end,pin)
    if far:
        rgb=node('VertexColor',-500,-200)
        assert M.connect_material_property(rgb,'',MP.MP_BASE_COLOR)
        mat.set_editor_property('two_sided',True)
        rough=node('Constant',-470,5,r=.83)
        assert M.connect_material_property(rough,'',MP.MP_ROUGHNESS)
    was_masked=mat.get_editor_property('blend_mode')==u.BlendMode.BLEND_MASKED
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
    mat.set_editor_property('used_with_instanced_static_meshes',True)
    # Compute one bit in the vertex shader. Every vertex in an instance
    # receives identical full-precision stem coordinates on both meshes.
    xy=node('AppendVector',-1610,560)
    for i,pin in enumerate(['A','B']):
        link(node('PerInstanceCustomData',-1890,480+i*170,data_index=i),xy,pin)
    cam=node('ComponentMask',-1610,840,r=True,g=True,b=False,a=False)
    link(node('CameraPositionWS',-1890,840),cam,'')
    dist=node('Distance',-1390,600)
    link(xy,dist,'A')
    link(cam,dist,'B')
    ratio=node('Divide',-1190,600,const_b=CUT)
    link(dist,ratio,'A')
    clamp=node('Saturate',-990,600)
    link(ratio,clamp,'')
    step=node('Floor',-820,600)
    link(clamp,step,'')
    interp=node('VertexInterpolator',-640,600)
    link(step,interp,'')
    mask=interp
    if not far:
        mask=node('OneMinus',-480,600)
        link(interp,mask,'')
    if was_masked:
        prev=M.get_material_property_input_node(mat,MP.MP_OPACITY_MASK)
        channel=M.get_material_property_input_node_output_name(mat,MP.MP_OPACITY_MASK)
        assert prev
        combined=node('Multiply',-235,540)
        link(prev,combined,'A',channel)
        link(mask,combined,'B')
        mask=combined
    assert M.connect_material_property(mask,'',MP.MP_OPACITY_MASK)
    # NullRHI import only serializes the graph. Compile during game validation.
    E.set_metadata_tag(mat,'Handoff',VERSION)
    assert E.save_loaded_asset(mat,False)
    return mat


def asset(out,key,row,mat,install):
    dst=BASE+'/SM_Far_'+key[8:]
    assert row['threshold_cm']==CUT
    if E.does_asset_exist(dst):
        sm=u.load_asset(dst)
    else:
        assert install
        data=(out/(key+'.far')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha']
        n=row['tri']
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=[u.Vector(*p) for p in struct.iter_unpack('<3f',data[:36*n])]
        buf.uv0=[u.Vector2D(0,0),u.Vector2D(1,0),u.Vector2D(0,1)]*n
        buf.vertex_colors=[u.LinearColor(*rgb,1) for rgb in struct.iter_unpack('<3f',data[36*n:]) for _ in range(3)]
        buf.triangles=[u.IntVector(i,i+1,i+2) for i in range(0,3*n,3)]
        dyn=u.DynamicMesh()
        dyn.append_buffers_to_mesh(buf)
        dyn.set_per_face_normals()
        opts=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_recompute_normals=False
        opts.enable_recompute_tangents=True
        opts.enable_collision=False
        sm,status=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,dst,opts)
        assert status==u.GeometryScriptOutcomePins.SUCCESS
        sm.set_material(0,mat)
        E.set_metadata_tag(sm,'ProxyInput',row['sha'])
        assert E.save_loaded_asset(sm,False)
    assert E.get_metadata_tag(sm,'ProxyInput')==row['sha']
    assert sm.get_material(0)==mat and sm.get_num_triangles(0)==row['tri']
    return sm

