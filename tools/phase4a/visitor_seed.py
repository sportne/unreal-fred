"""N22 visitor board. Seed only once with Blender 5.2 background -- --seed.

Edit Visitor.blend directly thereafter. See visitor.md for sources.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from reg_seed import finishes
from signs_mount import Mount
from visitor import FILE, HEIGHT, PNG, WIDTH, check_atlas


def bar(p,x,z,w,h,front,back,r,mat=1):
    # Y runs from the street to the brickwork. Trim the corners and ends.
    loops = []
    for y,d in [(front,.6*r),(front+r,0),(back-r,0),(back,.6*r)]:
        a,b,t = w/2-d,h/2-d,r-d*.5
        loops.append([(x+i,y,z-j) for i,j in [
            (a-t,b),(-a+t,b),(-a,b-t),(-a,-b+t),
            (-a+t,-b),(a-t,-b),(a,-b+t),(a,b-t)]])
    p.loft(loops,mat)


def coat_edge(rim):
    rim.use_nodes = True
    rim.diffuse_color = (.014,.042,.114,1.)
    pins = rim.node_tree.nodes['Principled BSDF'].inputs
    pins['Base Color'].default_value = rim.diffuse_color
    pins['Roughness'].default_value = .44
    pins['Metallic'].default_value = .23


def seed():
    check_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    p = Mount()
    p.part('Folded face')
    bar(p,0,0,WIDTH,HEIGHT,-.140,-.107,.006,2)
    p.slots[0] = 0
    for sign in (-1,1):
        z = .847*sign
        p.part(f'Carrier {sign:+}')
        bar(p,0,z,6.425,.081,-.108,-.056,.005)
        for i,x in enumerate((-2.90,-.97,.97,2.90)):
            p.part(f'Wall shoe {sign:+} {i+1}')
            bar(p,x,z,.164,.214,-.016,.005,.004)
            bar(p,x,z,.097,.101,-.057,-.015,.003)
            for side in (-1,1):
                p.pin(x,z+side*.078,[(-.026,.010),(-.024,.012),(-.015,.012)],6)
    face,alloy = finishes('Visitor',PNG)
    alloy.diffuse_color = (.109,.113,.114,1.)
    alloy.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = alloy.diffuse_color
    rim = bpy.data.materials.new('M_Fred_VisitorEdge')
    coat_edge(rim)
    p.publish('VisitorBoard',(0,0,0),'W16 • 218 William • original visitor illustration',
              [face,alloy,rim])
    obj = bpy.data.objects['SM_Fred_SignVisitorBoard']
    mesh = obj.data
    obj.name = mesh.name = 'SM_Fred_VisitorBoard'
    obj['fred_id'] = 'N22'
    obj['wall'] = 'SM_3L_William_West'
    obj['reference'] = 'W16'
    obj['artwork'] = 'tools/phase4a/visitor.json'
    obj.asset_data.tags.remove(obj.asset_data.tags['N02'])
    obj.asset_data.tags.new('N22')
    uv = mesh.uv_layers.new(name='Visitor')
    assert mesh.polygons[0].normal.y < -.999
    for face in mesh.polygons:
        axis = max(range(3),key=lambda i: abs(face.normal[i]))
        for idx in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[idx].vertex_index].co
            if face.index == 0:
                uv.data[idx].uv = (.5+x/WIDTH,.5+z/HEIGHT)
            else:
                a,b = [(y,z),(x,z),(x,y)][axis]
                uv.data[idx].uv = (.5+a/7,.5+b/7)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_distance = 7.4
            view.region_3d.view_rotation = Vector((0,1,0)).to_track_quat('-Z','Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False


if __name__=='__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Seed only in Blender background mode with -- --seed')
    if FILE.exists():
        raise FileExistsError(f'Preserving {FILE}')
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True,relative_remap=False)
