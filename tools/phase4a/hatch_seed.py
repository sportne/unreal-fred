"""Blender 5.2 U08 seed. Use -- --seed once. Edit Hatch.blend thereafter.

W13 original art. Private visual checks against Bill Freehling's 18 Nov
2024 Free Press image and an undated Galvin's listing. Capture dates and
rights unverified. No source pixels or invented labels and hinges.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import hatch
from plates_seed import fitted, ROOT, LIB

QA = ROOT/'Saved/phase4a3/hatch'
W, D = hatch.WIDTH/2, hatch.DEPTH/2
SIDE, FRONT, BACK = W-.112, -D+.135, D-.046


def draw(path):
    """Water marks, scratches and edge wear on a solid sheet in a pale seat."""
    h,w = 1024,2048
    j,i = np.mgrid[:h,:w]
    x,y = ((i+.5)/w-.5)*2.1*W, ((j+.5)/h-.5)*2.1*D
    rng = np.random.default_rng(40308)

    def noise(dx,dy):
        a = rng.standard_normal((h//dy+2,w//dx+2))
        u,v = i//dx,j//dy
        s,t = i%dx/dx,j%dy/dy
        return ((1-t)*((1-s)*a[v,u]+s*a[v,u+1])+t*((1-s)*a[v+1,u]+s*a[v+1,u+1]))

    def mix(a,b,t):
        return a+(b-a)*t.clip(0,1)[...,None]

    def band(t,r):
        return np.exp(-(t/r)**2)

    cloud,fleck,pit,grain = noise(148,104),noise(14,11),noise(3,2),noise(1,1)
    edge = np.minimum(W-abs(x),D-abs(y))
    seam = np.minimum.reduce((SIDE-abs(x),y-FRONT,BACK-y))
    stain = .21*cloud+.15*noise(39,32)+.085*fleck+.053*pit
    grit = 6*fleck+8*pit+11*grain+22*(grain>1.55)-23*(pit< -1.38)
    stone = mix(np.array([177,170,151]),np.array([107,106,99]),.36+stain)
    stone += (grit+6*noise(8,5)-32*band(edge,.014))[...,None]
    # The 2024 view catches the sky. The reverse photo reads as dark
    # brown metal. Let reflection follow the viewing direction in game.
    rust = stain+.08+.38*band(seam,.063)+.2*band(BACK-y,.14)
    body = mix(np.array([101,100,96]),np.array([124,74,48]),rust)
    tone = .48*grit+5*noise(109,2)+2*noise(1,72)+6*cloud
    tone += 13*band(seam-.021,.002)-9*band(seam-.018,.002)
    # Fine overlapping scuffs in the part nearest foot traffic.
    for _ in range(56):
        cx,cy = rng.uniform(-SIDE,SIDE),rng.uniform(FRONT,.24)
        length = rng.uniform(.012,.115)
        slope = rng.uniform(-.55,.55)
        sx = slice(max(0,int((.5+(cx-2*length)/(2.1*W))*w)),
                   min(w,int((.5+(cx+2*length)/(2.1*W))*w)))
        dx = x[:,sx]-cx
        dist = y[:,sx]-cy-slope*dx-.33*dx*dx
        tone[:,sx] += band(dx,length)*(22*band(dist,.0014)-11*band(dist-.002,.0012))
    body += tone[...,None]
    body += (29*band(seam-.006,.003))[...,None]
    rgb = mix(stone,body,(seam+.004)/.007)
    rgb *= (1-.81*band(seam+.0005*pit,.005)-.39*band(edge,.005))[...,None]
    rgba = np.ones((h,w,4),dtype='f')
    rgba[:,:,:3] = rgb.clip(4,255)/255
    image = bpy.data.images.new('Hatch',width=w,height=h,alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = str(path)
    image.file_format = 'PNG'
    image.save()
    bpy.data.images.remove(image)


def finishes(path):
    image = bpy.data.images.load(str(path))
    image.filepath = '//'+path.name
    for name,rough,metal in [('Sheet',.47,.66),('Surround',.86,0),('Rolled',.38,.72)]:
        mat = bpy.data.materials.new('M_Fred_Hatch'+name)
        mat['fred_texture'] = path.relative_to(ROOT).as_posix()
        graph = mat.node_tree
        shader = graph.nodes['Principled BSDF']
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        tex = graph.nodes.new('ShaderNodeTexImage')
        tex.location = (-480,210)
        tex.image = image
        graph.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        yield mat


def panel():
    """Form one unbroken leaf, a turned rim and recessed dark perimeter."""
    xyz,faces,tags = [],[],[]

    def ring(a,b,c,mm,label,slot):
        first = len(xyz)
        for i,(x,y) in enumerate(((-a,b),(a,b),(a,c),(-a,c))):
            xyz.append((x,y,mm/1000))
            if first:
                j,k = first+i,first+(i+1)%4
                faces.append((j,k,k-4,j-4))
                tags.append((label,slot))

    ring(SIDE-.021,FRONT+.021,BACK-.021,.22,None,0)
    faces.append((0,1,2,3))
    tags.append(('Sheet',0))
    ring(SIDE-.009,FRONT+.009,BACK-.009,.46,'Fold',0)
    ring(SIDE-.005,FRONT+.005,BACK-.005,.18,'Fold',2)
    ring(SIDE-.002,FRONT+.002,BACK-.002,-1.03,'Rebate',2)
    ring(SIDE+.004,FRONT-.004,BACK+.004,-1.03,'Rebate',0)
    ring(SIDE+.009,FRONT-.009,BACK+.009,-.27,'Seat',1)
    ring(W-.008,-D+.008,D-.008,-.27,'Frame',1)
    ring(W-.004,-D+.004,D-.004,-.55,'Frame',1)
    ring(W,-D,D,-4.5,'Turn',1)
    return xyz,faces,tags


def seed(dest):
    blend,png = dest/'Hatch.blend',dest/'T_Fred_Hatch.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving the authored hatch and finish')
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'U08 | 218 William corner hatch'
    scene.unit_settings.system = 'METRIC'
    row, = hatch.placements()
    xyz,faces,tags = panel()
    xyz,xy,faces,refs = fitted(hatch.plates.Brick(),row,xyz,faces)
    mesh = bpy.data.meshes.new(row['mesh'])
    mesh.from_pydata(xyz,[],faces)
    mesh.update()
    assert not mesh.validate()
    draw(png)
    for m in finishes(png):
        mesh.materials.append(m)
    groups = {}
    for p,k in zip(mesh.polygons,refs,strict=True):
        label,p.material_index = tags[k]
        groups.setdefault(label,set()).update(p.vertices)
    uv = mesh.uv_layers.new(name='Hatch')
    for loop in mesh.loops:
        x,y = xy[loop.vertex_index]
        uv.uv[loop.index].vector = (.5+x/(2.1*W),.5+y/(2.1*D))
    obj = bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    for label,indices in groups.items():
        obj.vertex_groups.new(name=label).add(sorted(indices),1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['observation'] = 'W13'
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = 'U08 | 218 William. X along curb. Fitted to the corner display.'
    for tag in ('U08','Streetscape','Utilities'):
        obj.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((.2,.65,-1)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 2.3
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__=='__main__':
    if '--draft' in sys.argv:
        seed(QA/'draft')
    elif '--seed' in sys.argv:
        seed(LIB)
