"""Seed U02 once in Blender 5.2 background mode with -- --seed.

WC09 • Crown Jewelers crown2.jpg (undated), private local visual guide.
Original geometry and painted gray metal. No lettering or function inferred.
Edit CrownBox.blend directly. Keep T_Fred_CrownZinc.png beside it.
"""
from math import cos, pi, radians, sin
from pathlib import Path
import struct
import sys
import zlib

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / "Art/Library/Streetscape/CrownBox.blend"
MAP = FILE.with_name("T_Fred_CrownZinc.png")
X = -.272


def zinc():
    # Paint over folded sheet metal. Retain the zinc asset name and UVs.
    w,h = 256,512
    rng = np.random.default_rng(902)
    y,x = np.mgrid[:h,:w]
    def cloud(sx,sy):
        grid = rng.normal(size=(h//sy+2,w//sx+2))
        i,j,a,b = x//sx,y//sy,(x%sx)/sx,(y%sy)/sy
        return ((1-b)*((1-a)*grid[j,i]+a*grid[j,i+1]) +
                b*((1-a)*grid[j+1,i]+a*grid[j+1,i+1]))
    # Leave the sheen to the shader. Light vertical aging below the
    # projecting cap, with a narrow grime line along the folded lip.
    val = 144 + 1.35*cloud(77,192) + .62*cloud(5,106) + .65*rng.normal(size=(h,w))
    val -= 6*np.exp(-np.maximum(y-50,0)/18)*(y>=50) + 8*np.exp((y-h)/25)
    val -= 4*np.exp(-np.minimum(x,w-1-x)/8)
    rgb = np.stack([val,val+1,val+2],axis=2)
    def chunk(name,data):
        return (struct.pack('>I',len(data))+name+data+
                struct.pack('>I',zlib.crc32(name+data)))
    rows = b''.join(b'\0'+row.tobytes() for row in np.clip(rgb,55,220).astype(np.uint8))
    with MAP.open("xb") as dest:
        dest.write(b'\x89PNG\r\n\x1a\n')
        dest.write(chunk(b'IHDR',struct.pack('>2I5B',w,h,8,2,0,0,0)))
        dest.write(chunk(b'IDAT',zlib.compress(rows)))
        dest.write(chunk(b'IEND',b''))


def finish(suffix, color, rough, metal):
    mat = bpy.data.materials.new("M_Fred_Crown"+suffix)
    mat.diffuse_color = (*color,1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = mat.diffuse_color
    pins["Roughness"].default_value = rough
    pins["Metallic"].default_value = metal
    if suffix == "Zinc":
        mat["fred_texture"] = MAP.relative_to(ROOT).as_posix()
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(MAP))
        tex.image.filepath = "//"+MAP.name
        tex.location = (-560,340)
        mat.node_tree.links.new(tex.outputs["Color"],pins["Base Color"])
    return mat


class Case(Casting):
    def box(self,x,y,z,w,d,h,bevel,slot):
        # Eight-sided perimeter with folded vertical corners and eased ends.
        def loop(k,height):
            a,b = w/2-k,d/2-k
            c = bevel-k*.55
            perimeter = [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),
                         (a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
            return [(x+u,y+v,z+height) for u,v in perimeter]
        self.loft([loop(bevel,-h/2),loop(0,-h/2+bevel),
                   loop(0,h/2-bevel),loop(bevel,h/2)],slot)

    def front(self,x,z,steps,slot,n=24):
        self.loft([[(x+r*cos(2*pi*i/n),-d,z+r*sin(2*pi*i/n)) for i in range(n)]
                    for d,r in steps],slot)

    def attach(self,z):
        r = .096-.049*(1.42+z-.134)/7.476
        self.turn([(r-.003,z-.017),(r+.004,z-.017),(r+.006,z-.015),
                   (r+.006,z+.015),(r+.004,z+.017),(r-.003,z+.017)],32,slot=2)
        self.box(-.102,0,z,.025,.099,.074,.002,2)
        self.box(-.096,0,z,.026,.039,.04,.002,1)
        self.front(-.102,z,[(.049,.009),(.054,.009),(.055,.007)],1,6)

    def publish(self,materials):
        mesh = bpy.data.meshes.new("SM_Fred_CrownBox")
        mesh.from_pydata(self.xyz,[],self.faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(32))
        mesh.update()
        assert not mesh.validate()
        uv = mesh.uv_layers.new(name="Zinc")
        for face in mesh.polygons:
            if face.material_index:
                continue
            axis = max(range(3),key=lambda i:abs(face.normal[i]))
            for loop in face.loop_indices:
                x,y,z = mesh.vertices[mesh.loops[loop].vertex_index].co
                u = y if axis==0 else x-X
                v = y if axis==2 else z
                uv.data[loop].uv = .5+u/.36,.5+v/.854
        obj = bpy.data.objects.new(mesh.name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        stops = [*self.groups.values(),len(self.xyz)]
        for i,name in enumerate(self.groups):
            obj.vertex_groups.new(name=name).add(list(range(stops[i],stops[i+1])),1.,"REPLACE")
        obj["fred_collision"] = "none"
        obj["fred_id"] = "U02"
        obj["reference"] = "WC09"
        obj["offset_m"] = [0.,0.,1.42]
        obj.asset_mark()
        obj.asset_data.author = "Fredericksburg"
        obj.asset_data.description = "WC09 • Crown enclosure, pivot on post at 1.42 m. Face -Y, case toward -X."
        for tag in ("Streetscape","Utilities","U02"):
            obj.asset_data.tags.new(tag)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    zinc()
    p = Case()
    p.part("Lower bracket")
    p.attach(-.31)
    p.part("Upper bracket")
    p.attach(.31)
    p.part("Folded enclosure")
    p.box(X,.006,0,.34,.154,.818,.005,0)
    p.part("Top lip")
    p.box(X,-.006,.386,.350,.18,.075,.004,0)
    p.part("Face seam")
    p.box(X,-.072,-.029,.332,.012,.751,.002,1)
    p.part("Front sheet")
    p.box(X,-.08,-.029,.332,.014,.740,.003,0)
    p.part("Circular fitting")
    p.front(X,-.207,[(.086,.055),(.091,.055),(.096,.052),(.096,.042)],1,32)
    p.front(X,-.207,[(.095,.047),(.099,.049),(.109,.047),(.113,.043),
                    (.114,.035),(.110,.032)],4,32)
    p.front(X,-.207,[(.107,.033),(.111,.032),(.112,.027)],1,32)
    p.part("Blue plate")
    p.box(X+.106,-.088,-.326,.084,.004,.083,.001,3)
    for x in (X+.074,X+.138):
        p.front(x,-.326,[(.089,.0032),(.091,.0032),(.092,.002)],2,10)
    p.publish([finish("Zinc",(.31,.315,.32),.565,.41),
               finish("Recess",(.025,.027,.026),.56,.31),
               finish("Band",(.136,.137,.126),.48,.62),
               finish("Blue",(.018,.103,.346),.45,.18),
               finish("Rim",(.37,.289,.144),.39,.55)])
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (-.18,0,0)
            view.region_3d.view_distance = 1.47
            view.region_3d.view_rotation = Vector((-.41,1,-.12)).to_track_quat("-Z","Y")
            view.shading.color_type = "TEXTURE"
            view.overlay.show_overlays = False


if __name__=="__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    for file in (FILE,MAP):
        if file.exists():
            raise FileExistsError(f"Preserving editable source at {file}")
    FILE.parent.mkdir(parents=True,exist_ok=True)
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True,relative_remap=False)
