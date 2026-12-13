"""Blender 5.2: blender -b --factory-startup --python-exit-code 1 -P tools/phase3l/blender.py

Build changed 3M.1 assets, then reopen and compare every asset to source.
Pass -- --rebuild to write all assemblies even when identical to 3L.2.
Pass -- --test to exercise the transfer on block_plain.json under Saved.
"""
from pathlib import Path
import json
import sys
import os

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/'Art'
SAVED = ROOT/'Saved/phase3m1/detail'
PREVIOUS = ROOT/'Saved/phase3l2'
TEST = '--test' in sys.argv
OUT = SAVED/'scratch' if TEST else ART/'MarketSquare/3L'
SWATCHES = {
    'Glass': (.084,.15,.167,.125,.32), 'LightGlass': (.132,.22,.239,.13,.36),
    'BlueGlass': (.096,.168,.193,.15,.35), 'DarkGlass': (.057,.103,.115,.16,.30),
    'DisplayGlass': (.047,.086,.102,.19,.29), 'DisplayDark': (.025,.045,.056,.21,.28),
    'DisplayLight': (.088,.145,.159,.17,.30),
    'BrickField': (.265,.09,.06,.92,0), 'SlateField': (.112,.132,.148,.75,0),
    'SiteGround': (.27,.34,.24,.87,0), 'SiteSidewalk': (.55,.50,.43,.81,0),
    'SiteBrick': (.34,.143,.091,.84,0),
}


def material(key,value):
    m = bpy.data.materials.new(key)
    tree = m.node_tree
    shader = tree.nodes['Principled BSDF']
    paint = isinstance(value,dict) and 'paint' in value
    finish = value.get('finish') if isinstance(value,dict) else None
    if finish:
        rgb = value['tint']
    elif paint:
        rgb = [*value['paint'],.82,0]
        value='BrickField'
    else:
        rgb = value if isinstance(value,list) else SWATCHES[value]
    m.diffuse_color=(*rgb[:3],1)
    shader.inputs['Base Color'].default_value=(*rgb[:3],1)
    shader.inputs['Roughness'].default_value=rgb[3]
    shader.inputs['Metallic'].default_value=rgb[4]
    if not finish and value not in ('BrickField','SlateField','SiteBrick'):
        return m
    def node(kind,x,y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    def texture(suffix,space,y):
        if finish:
            base='MarketSquare/3L/Surfaces/T_'+finish+'_'
        elif value=='SiteBrick':
            base='MarketSquare/Surfaces/T_MS_Brick_'
        else:
            base='Phase3B/T_BrickField_' if value=='BrickField' else 'OldTownHall/T_OTH_SlateField_'
        path=ART/(base+suffix+'.png')
        tex=node('TexImage',-1180,y)
        tex.image=bpy.data.images.load(str(path),check_existing=True)
        tex.image.filepath='//'+os.path.relpath(path,OUT).replace('\\','/')
        tex.image.colorspace_settings.name=space
        tex.image.alpha_mode='CHANNEL_PACKED'
        return tex
    color=texture('C','sRGB',375)
    dx=texture('N','Non-Color',-10)
    out=color.outputs['Color']
    if paint:
        # Same parameterization as the UE painted brick instance family.
        levels=node('VectorMath',-838,480)
        levels.operation='MULTIPLY_ADD'
        levels.inputs[1].default_value=(.7,.7,.7)
        levels.inputs[2].default_value=(.79,.79,.79)
        tint=node('VectorMath',-650,465)
        tint.operation='MULTIPLY'
        tint.inputs[1].default_value=rgb[:3]
        tree.links.new(out,levels.inputs[0])
        tree.links.new(levels.outputs[0],tint.inputs[0])
        out=tint.outputs[0]
    rough=color.outputs['Alpha']
    if finish:
        dye=node('VectorMath',-802,456)
        dye.operation='MULTIPLY'
        dye.inputs[1].default_value=tuple(2*v for v in rgb[:3])
        grain=node('Math',-621,230)
        grain.operation='MULTIPLY'
        grain.use_clamp=True
        grain.inputs[1].default_value=2*rgb[3]
        tree.links.new(out,dye.inputs[0])
        tree.links.new(rough,grain.inputs[0])
        out,rough=dye.outputs[0],grain.outputs[0]
    tree.links.new(out,shader.inputs['Base Color'])
    tree.links.new(rough,shader.inputs['Roughness'])
    flip=node('VectorMath',-830,-30)
    flip.operation='MULTIPLY_ADD'
    flip.inputs[1].default_value=(1,-1,1)
    flip.inputs[2].default_value=(0,1,0)
    normal=node('NormalMap',-560,-30)
    tree.links.new(dx.outputs['Color'],flip.inputs[0])
    tree.links.new(flip.outputs[0],normal.inputs['Color'])
    tree.links.new(normal.outputs['Normal'],shader.inputs['Normal'])
    return m


def build(rec,ins,materials,write=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.scene.unit_settings.system='METRIC'
    name=rec['name']
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(rec['vertices'],[],rec['faces'])
    for k in rec['materials']:
        mesh.materials.append(material(k,materials[k]))
    uv=mesh.uv_layers.new(name='UVMap')
    coords=[]
    for face in rec['faces']:
        for i in face:
            u,v=rec['uv0'][i]
            coords.extend((u,1-v))
    uv.data.foreach_set('uv',coords)
    mesh.polygons.foreach_set('material_index',rec['slots'])
    mesh.update()
    assert not mesh.validate(verbose=True),name
    error=0.
    if 'normals' in rec:
        mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons))
        mesh.normals_split_custom_set_from_vertices(rec['normals'])
        mesh.update()
        # The packed split-normal encoding can differ slightly from float
        # input at narrow bevels. Check its angular error separately from
        # the write/read comparison so rounding never masks file changes.
        encoded=[n.vector.copy() for n in mesh.corner_normals]
        error=max((n-Vector(rec['normals'][loop.vertex_index])).length
                  for n,loop in zip(encoded,mesh.loops))
        assert error<.00349,(name,error)  # under 0.2 degrees
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob['origin_enu_navd88_m']=ins['position']
    script='site_detail' if name.startswith('SM_3L_Site_') else 'build'
    ob['asset_source']=f'3M.1 procedural exterior. Rebuild with tools/phase3l/{script}.py'
    ob.asset_mark()
    ob.asset_data.description='Fredericksburg exterior study in metres. Place using origin_enu_navd88_m.'
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.context.view_layer.update()
    direction = (2.4,.2,.68) if 'Caroline' in name or 'Alley' in name else (-.11,2.4,.72)
    if 'George' in name or 'Church' in name:
        direction=(-2.1,-1.8,.82)
    for area in bpy.context.screen.areas:
        if area.type!='VIEW_3D':
            continue
        view=area.spaces.active
        view.shading.color_type='MATERIAL'
        view.region_3d.view_rotation=Vector(direction).to_track_quat('Z','Y')
        view.region_3d.view_distance=max(ob.dimensions)*1.2
        view.region_3d.view_location=sum((Vector(p) for p in ob.bound_box),Vector())/8
    path=OUT/(name.removeprefix('SM_3L_')+'.blend')
    write=write or not path.exists()
    if write:
        bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    saved=bpy.data.objects[name]
    assert saved.asset_data and len(bpy.context.scene.objects)==1
    assert max(abs(a-b) for a,b in zip(saved['origin_enu_navd88_m'],ins['position']))<.00001
    mesh=saved.data
    assert len(mesh.vertices)==len(rec['vertices']) and len(mesh.polygons)==len(rec['faces'])
    assert list(mesh.materials.keys())==rec['materials']
    assert [p.material_index for p in mesh.polygons]==rec['slots']
    assert all(tuple(f.vertices)==tuple(r) for f,r in zip(mesh.polygons,rec['faces']))
    assert max((p.co-Vector(q)).length for p,q in zip(mesh.vertices,rec['vertices']))<.00001
    snap=[0.]*len(coords)
    mesh.uv_layers.active.data.foreach_get('uv',snap)
    assert max(abs(a-b) for a,b in zip(coords,snap))<.00001
    if 'normals' in rec:
        assert mesh.has_custom_normals
        assert len(encoded)==len(mesh.corner_normals)
        assert max((a-b.vector).length for a,b in zip(encoded,mesh.corner_normals))<.00001
    for tex in bpy.data.images:
        if tex.source=='FILE' and tex.filepath:
            assert tex.filepath.startswith('//') and Path(bpy.path.abspath(tex.filepath)).is_file(),tex.filepath
    return dict(filename=path.name,written=write,vertices=len(mesh.vertices),triangles=len(mesh.polygons),normal_encoding_error=error,
                sections=len(mesh.materials),bytes=path.stat().st_size)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=SAVED/('block_plain.json' if TEST else 'block.json')
    report=[]
    site=ROOT/'Saved/phase3l1/site/site.json'
    for package,prior in ((source,PREVIOUS/'detail/block.json'),(site,site)):
        data=json.loads(package.read_bytes())
        baseline=json.loads(prior.read_bytes()) if prior.exists() else {}
        old={m['name']:m for m in baseline.get('meshes',[])}
        placements={i['mesh']:i for i in data['instances']}
        for rec in data['meshes']:
            ins=placements[rec['name']]
            unchanged=(rec==old.get(rec['name']) and ins in baseline['instances'] and
                       all(data['materials'][k]==baseline['materials'].get(k) for k in rec['materials']))
            write=TEST or '--rebuild' in sys.argv or not unchanged
            report.append(build(rec,ins,data['materials'],write))
    (OUT if TEST else SAVED).joinpath('blender_check.json').write_text(json.dumps(report,indent=2))
    print('Reopened and matched',len(report),'assemblies.')


if __name__=='__main__':
    main()
