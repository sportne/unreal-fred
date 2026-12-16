"""One-time Blender 5.2 D01 seed. Use -- --seed, then edit Inlet.blend.

CG05 Apartment List (undated), AG09 owner view received Dec 2026, WP09
Wiley / UMW 2018 and Famartin 2016 (CC BY-SA 4.0) are visual checks only.
Rights otherwise unverified. All geometry and weathering are original.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inlet
import utilities

ROOT = inlet.layout.ROOT
LIB = ROOT/'Art/Library/Streetscape'
QA = ROOT/'Saved/phase4a3/inlet'


def weathering(path):
    """Continuous UV strip from gutter edge through the mouth and over the cap."""
    rng = np.random.default_rng(40301)
    w, h = 2048, 512
    y,x = np.mgrid[:h,:w]

    def noise(dx,dy):
        a = rng.standard_normal((h//dy+2,w//dx+2))
        i, j = y//dy, x//dx
        u, v = x%dx/dx, y%dy/dy
        return ((1-v)*((1-u)*a[i,j]+u*a[i,j+1]) + v*((1-u)*a[i+1,j]+u*a[i+1,j+1]))

    def line(at,spread):
        return np.exp(-((y-at)/spread)**2)

    cloud = noise(119,81)
    scale = noise(13,13)
    grit = noise(2,2)
    grain = noise(1,1)
    streak = noise(7,110)
    stain = .34*cloud+.23*scale+.16*grit+.12*streak+.09*grain
    rust = (.22+stain+.28*line(237,19)+.35*line(468,9)).clip(0,1)
    rgb = np.array([71,73,72])+rust[...,None]*[53,0,-28]
    tone = 8*cloud+6*scale+9*grit+9*grain-17*(grit < -1.45)
    # Highlights on the worn front edge. Back return catches silt.
    tone += 23*line(264,4)+11*line(247,2)-25*line(278,1.7)
    tone += 17*line(467,3)-35*line(477,7)
    rgb += tone[...,None]
    black = np.array([9,9,10])+(2*streak+grain+1.5*scale)[...,None]
    sediment = np.array([62,48,33])+(9*cloud+12*grit+10*grain+23*(scale>1.1))[...,None]
    # Keep the inset almost black, with a weathered strip next to the pan.
    dark = black+(sediment-black)*np.exp(-((y/38)**2))[...,None]
    t = ((y-195)/20).clip(0,1)
    rgba = np.ones((h,w,4),dtype='f')
    rgba[:,:,:3] = (dark+(rgb-dark)*t[...,None]).clip(3,255)/255
    img = bpy.data.images.new('Inlet',width=w,height=h,alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = 'PNG'
    img.filepath_raw = str(path)
    img.save()
    bpy.data.images.remove(img)


def materials(path):
    image = bpy.data.images.load(str(path))
    image.filepath = '//'+path.name
    result = []
    for name,rough,metal in [('Cast',.66,.39), ('Throat',.99,0)]:
        mat = bpy.data.materials.new('M_Fred_Inlet'+name)
        mat['fred_texture'] = path.relative_to(ROOT).as_posix()
        graph = mat.node_tree
        shader = graph.nodes['Principled BSDF']
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        tex = graph.nodes.new('ShaderNodeTexImage')
        tex.location = (-480,210)
        tex.image = image
        graph.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        result.append(mat)
    return result


def rails(toe, top, pier):
    """Cross section in metres. -Y faces traffic, +Y recedes into the curb.

    Only the rolled nose and sill extend over the gutter. The recess stops
    just in front of the original face. The two returns enter solid grade.
    """
    front = -.017 if pier else -.002
    return [
        (-.037, toe-.0015), (-.031, toe+.003), (-.025, toe+.003),
        (front-.002, toe+.0025), (front, toe+.005),
        (front, top-.024), (front-.002, top-.022),
        (-.022, top-.022), (-.025, top-.019), (-.025, top-.001),
        (-.021, top+.002), (-.007, top+.0027), (.003, top+.0027),
        (.010, top+.0027), (.145, top+.005), (.150, top+.0048),
        (.154, top-.001),
    ]


def build(scene, at, spec, palette, index):
    row = spec.row(at)
    h = spec.length/2
    cuts = {-h, -h+.044, -h+.056, h-.056, h-.044, h}
    if spec.kind=='Braced':
        cuts.update((-.035,-.022,.022,.035))
    for knot in spec.breaks:
        cuts.add((1 if spec.street=='P' else -1)*(knot-spec.station))
    sections = sorted(cuts)
    xyz, faces, uvs, slots = [], [], [], []
    strips = []
    origin = row['position'][2]
    for x in sections:
        toe, top = spec.section(at,x)
        pier = abs(x)>=h-.044 or (spec.kind=='Braced' and abs(x)<=.022)
        profile = rails(toe-origin,top-origin,pier)
        strips.append(list(range(len(xyz),len(xyz)+len(profile))))
        xyz.extend((x,y-.08,z) for y,z in profile)

    def add(face,uv,slot=0):
        faces.append(face)
        uvs.extend(uv)
        slots.append(slot)

    # A single connected mesh. The mouth tapers into a cast return at
    # each cheek. Only CG05 includes the narrow intermediate brace.
    v = [9,17,25,45,51,177,182,207,215,244,258,273,286,295,465,473,483]
    for i,(a,b) in enumerate(zip(strips,strips[1:])):
        left, right = sections[i:i+2]
        x = (left+right)/2
        pier = abs(x)>h-.044 or (spec.kind=='Braced' and abs(x)<.022)
        u0, u1 = (.5+.63*t for t in (left,right))
        for j in range(len(v)-1):
            va, vb = v[j:j+2]
            if pier and j<7:
                va, vb = 293+.75*va, 293+.75*vb
            uv = [(u0,va/512),(u1,va/512),(u1,vb/512),(u0,vb/512)]
            add((a[j],b[j],b[j+1],a[j+1]),uv,int(not pier and j<7))

    for side in (0,-1):
        rim = strips[side]
        x,_,z = xyz[rim[0]]
        ring = rim+[len(xyz)]
        xyz.append((x,xyz[rim[-1]][1],z))
        if side:
            ring.reverse()
        add(ring,[(.5+xyz[k][1]*.63,.741+xyz[k][2]*.8) for k in ring])

    mesh = bpy.data.meshes.new(row['mesh'])
    mesh.from_pydata(xyz,[],faces)
    mesh.update()
    assert not mesh.validate()
    for m in palette:
        mesh.materials.append(m)
    for p,slot in zip(mesh.polygons,slots,strict=True):
        p.material_index = slot
    uv = mesh.uv_layers.new(name='Lip')
    for loop,value in zip(mesh.loops,uvs,strict=True):
        uv.uv[loop.index].vector = value
    obj = bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    for group,lo,hi in [('Sill',0,4),('Mouth',4,6),('Nose',6,11),('Cap',11,17)]:
        ids = [j for strip in strips for j in strip[lo:hi]]
        obj.vertex_groups.new(name=group).add(ids,1.,'REPLACE')
    obj.location = (0,(index-1)*.44,0)
    obj['fred_collision'] = 'none'
    obj['observation'] = spec.obs
    obj.asset_mark()
    obj.asset_data.description = 'D01 | '+spec.obs+' | Graded profile, X along curb, -Y toward lane.'
    obj.asset_data.author = 'Fredericksburg'
    for tag in ('D01','Streetscape','Drainage'):
        obj.asset_data.tags.new(tag)


def seed(dest):
    blend, png = dest/'Inlet.blend', dest/'T_Fred_Inlet.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving authored inlet and texture')
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'D01 | Curb slots'
    scene.unit_settings.system = 'METRIC'
    weathering(png)
    palette = materials(png)
    at = utilities.surface()
    for i,spec in enumerate(inlet.SLOTS):
        build(scene,at,spec,palette,i)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((.11,1,-.72)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 2.25
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__=='__main__':
    if '--draft' in sys.argv:
        seed(QA/'draft')
    elif '--seed' in sys.argv:
        seed(LIB)
