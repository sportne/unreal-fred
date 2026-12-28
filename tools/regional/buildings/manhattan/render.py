"""Render paired off-line Blender studies, without opening or modifying authored files.

blender -b -t 12 --factory-startup --python-exit-code 1 -P render.py -- develop front
Use test front, test angle and test entry for the blind sample.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ROLL = ROOT / "Saved/regional-rollout"
M = ROLL / "Manhattan"
sys.path[:0] = [str(HERE.parent / "r9"), str(ROOT / "tools/phase4b/residential")]
import blender as kit
from parts9 import additions


def load(p):
    return json.loads(p.read_bytes())


def setup(width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.seed = 31
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .76)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 96
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Open sky")
    tree = scene.world.node_tree
    bg = tree.nodes.get("Background")
    bg.inputs["Strength"].default_value = .82
    # Use the same blue sky and warmer horizon in all views.
    tex = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    remap = tree.nodes.new("ShaderNodeMapRange")
    remap.inputs[1].default_value = -.52
    remap.inputs[2].default_value = .05
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.32,.57,.90,1)
    ramp.color_ramp.elements[1].color = (.95,.96,.91,1)
    tree.links.new(tex.outputs["Normal"],split.inputs[0])
    tree.links.new(split.outputs[2],remap.inputs[0])
    tree.links.new(remap.outputs[0],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bg.inputs[0])
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy = 3.5
    sun.data.angle = .081
    sun.data.color = (1.,.935,.815)
    bpy.ops.object.camera_add()
    scene.camera = cam = bpy.context.object
    cam.data.clip_start = .08
    cam.data.clip_end = 250
    return scene, cam, sun


def make_kit():
    dest = M / "swatches"
    dest.mkdir(exist_ok=True)
    palette = kit.textures(dest) if not (dest/"brick.png").exists() else kit.materials(dest)
    parts = {name:kit.mesh(name,g,palette) for name,g in additions().items()}
    kit.material("brick",palette)
    for key, color in [("turf",(.24,.306,.195,1)), ("apron",(.42,.387,.33,1)),
                       ("asphalt",(.138,.145,.157,1))]:
        mat = bpy.data.materials.new(key)
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = color
        node.inputs["Roughness"].default_value = .91
        # A soft matte ground makes it easier to see first-step contacts.
        noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 23
        coord = mat.node_tree.nodes.new("ShaderNodeTexCoord")
        ramp = mat.node_tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = tuple(.80*v for v in color[:3])+(1,)
        ramp.color_ramp.elements[1].color = tuple(1.14*v for v in color[:3])+(1,)
        t = mat.node_tree.links
        t.new(coord.outputs["Object"],noise.inputs[0])
        t.new(noise.outputs["Fac"],ramp.inputs[0])
        t.new(ramp.outputs[0],node.inputs[0])
    return palette,parts


def mesh(scene,name,tri,material):
    vs = np.ascontiguousarray(tri,dtype=np.float32).reshape(-1,3)
    m = bpy.data.meshes.new(name)
    m.from_pydata(vs.tolist(), [], np.arange(len(vs)).reshape(-1,3).tolist())
    m.materials.append(bpy.data.materials[material])
    o = bpy.data.objects.new(name,m)
    scene.collection.objects.link(o)
    return o


def detail_mesh(scene, rows, palette):
    verts = np.array([r[1:] for r in rows])
    obj = mesh(scene,"Earlier study",verts,"apron")
    m = obj.data
    names = list(dict.fromkeys(p[0] for p in rows))
    for name in names:
        m.materials.append(kit.material(name,palette))
    m.polygons.foreach_set("material_index", np.array([names.index(r[0])+1 for r in rows],np.int32))
    uvs = np.empty((*verts.shape[:2],2),np.float32)
    for i,(row,v) in enumerate(zip(rows,verts)):
        normal = np.cross(v[1]-v[0],v[2]-v[0])
        uvs[i] = np.delete(v,np.abs(normal).argmax(),axis=1)/kit.TILE.get(row[0],(1,1))
    m.uv_layers.new(name="UVMap").data.foreach_set("uv",uvs.ravel())
    m.update()
    return [obj]


def assemble(scene, rows, palette, parts):
    if isinstance(rows,dict):
        return detail_mesh(scene, rows["tri"],palette)
    objects = []
    for p in rows:
        obj = bpy.data.objects.new(p["id"],parts[p["mesh"]])
        scene.collection.objects.link(obj)
        obj.location = p["loc"]
        obj.rotation_euler.z = math.radians(p["yaw"])
        obj.scale = p["scale"]
        for slot in obj.material_slots:
            if slot.name in p["overrides"]:
                m = kit.material(p["overrides"][slot.name],palette)
                slot.link = "OBJECT"
                slot.material = m
        if "wall_uv" in p:
            u,v,a,b = p["wall_uv"]
            obj["uv_scale"] = [u,v,1.]
            obj["uv_offset"] = [a,b,0.]
        objects.append(obj)
    return objects


def plane(scene, z, label):
    r = 110.
    return mesh(scene,"Datum",[[[-r,-r,z],[r,-r,z],[r,r,z]],
        [[-r,-r,z],[r,r,z],[-r,r,z]]],label)


def surface(scene, data, center):
    plan = data["plan"]
    homes = data["kind"] == "house"
    label = "turf" if homes else "apron"
    if not plan.get("context"):
        return [plane(scene,0,label)]
    context = []
    # Retain measured slopes. The material is deliberately neutral. Fill roads
    # from the matching base publication where terrain was cut for them.
    x,y = center[:2]
    def nearby(tris):
        mins = tris[:,:,:2].min(1)
        maxs = tris[:,:,:2].max(1)
        return tris[((maxs>=[x-53,y-53]) & (mins<=[x+53,y+53])).all(axis=1)]
    surfaces = load(ROLL / "R2-test/mesh_map.json")
    for name, tile in load(ROLL / "R3/grade/index.json").items():
        x0,y0,x1,y1 = tile["xy"]
        if not x0-54 < x < x1+54 or not y0-54 < y < y1+54:
            continue
        tri = nearby(np.load(ROOT/tile["xyz"]["path"],mmap_mode="r"))
        if len(tri):
            context.append(mesh(scene,"Terrain",tri,label))
            if name in surfaces and surfaces[name].get("readback"):
                rec = surfaces[name]
                raw = np.memmap(ROOT / rec["readback"]["path"], mode="r",
                    dtype=[("slot","<i4"),("xyz","<f4",(3,3)),("uv","<f4",(6,))])
                for slot, mat in enumerate(rec["labels"]):
                    if mat=="Terrain":
                        continue
                    tri = nearby((raw["xyz"][raw["slot"]==slot].astype(float)
                            + rec["actor_origin_ue_cm"])/[100,-100,100]+[0,0,10])
                    if len(tri):
                        item=mesh(scene,mat,tri,"apron")
                        if mat=="SiteBrick":
                            item.data.materials[0]=bpy.data.materials["brick"]
                            uv=tri[:,:,:2]/kit.TILE["brick"]
                            item.data.uv_layers.new(name="UVMap").data.foreach_set("uv",
                                np.ascontiguousarray(uv,dtype=np.float32).ravel())
                        context.append(item)
            road = name.replace("_terrain_block","_road_block")
            pub = load(ROOT/tile["publish"])
            actor = next((v for v in pub["instances"] if v["mesh"]==road),None)
            if actor is None or actor["yaw"]!=0:
                continue
            raw = next(v for v in pub["meshes"] if v["name"]==road)
            tri = nearby(np.array(raw["vertices"])[raw["faces"]]+actor["position"])
            if len(tri):
                context.append(mesh(scene,"Road",tri,"asphalt"))
    return context


def frame(scene,cam,sun,data,groups,angle):
    door, = [p for p in data["old"] if p["mesh"]=="fitted_door"]
    a = math.radians(door["yaw"])
    along = np.array([math.cos(a),math.sin(a),0])
    front = np.array([math.sin(a),-math.cos(a),0])
    up = np.array([0.,0.,1.])
    scene.view_layers[0].update()
    v = []
    for name,group in groups.items():
        for o in group:
            if name=="detail" and isinstance(data["detail"],dict):
                pts = np.array([list(p.co) for p in o.data.vertices])
                v.extend(pts[pts[:,1]<3.5])
            else:
                v.extend([list(o.matrix_world @ Vector(p)) for p in o.bound_box])
    at = np.asarray(door["loc"])
    vs = np.asarray(v)-at
    # Fit the whole front and visible roof, with room for the ground contact.
    close = (vs @ front) > -max(3.8,-.47*np.min(vs@front))
    floor = max(data["plan"]["ground"]-at[2]-.23, -1.9)
    floor = min(floor,-.42)
    verts = vs[vs[:,2] >= floor]
    low, high = (vs[close] @ along).min(),(vs[close] @ along).max()
    top = (vs[close] @ up).max()
    target = at+along*((low+high)/2)+up*((top+floor)*.49)
    view = .0 if angle=="front" else (.50 if angle=="angle" else -.46)
    direction = front*math.cos(view)+along*math.sin(view)
    sun.rotation_euler = Vector(-front*.85 + along*.46 - up).to_track_quat("-Z","Y").to_euler()
    cam.data.lens = 40 if angle=="front" else 35
    cam.data.sensor_width=36
    cam.data.shift_y=0
    dist = max(4., (high-low)*.95, (top-floor)*1.12)
    z = at[2]+floor+1.68
    if angle=="entry":
        target = at+up*1.49
        dist = 6.0 + min(2.7,max(0.,max(vs@front)))
    elif angle=="angle":
        z = at[2]+max(2.8,top*.62)
    for _ in range(40):
        pos = target + dist*direction
        pos[2] = z
        cam.location = pos.tolist()
        # Keep vertical lines straight for direct architectural comparisons.
        cam.rotation_euler = Vector(-direction).to_track_quat("-Z","Y").to_euler()
        cam.data.shift_y = (target[2]-z)*cam.data.lens/(36*dist)
        scene.view_layers[0].update()
        if angle=="entry":
            break
        proj = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),
                x=scene.render.resolution_x,y=scene.render.resolution_y) @ cam.matrix_world.inverted()
        points = np.vstack([verts+at,at+[0,0,floor]])
        vp = np.column_stack([points,np.ones(len(points))]) @ np.array(proj).T
        xy = vp[:,:2]/vp[:,3,None]
        if angle=="angle":
            # Center deeper plan shapes while keeping the actual front prominent.
            mid = (xy[:,0].min()+xy[:,0].max())/2
            if abs(mid)>.025:
                right = np.cross(up,direction)
                target += right * mid*dist*18/cam.data.lens
                continue
        if vp[:,3].min() > 0 and np.abs(xy).max() < .921:
            break
        dist *= 1.047
    else:
        raise ValueError("Camera failed to frame " + data["name"])
    return {"location":list(cam.location),"rotation":list(cam.rotation_euler),
            "shift_y":cam.data.shift_y,"lens":cam.data.lens,"door":door["loc"]}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("set",choices=["develop","test"])
    parser.add_argument("angle",choices=["front","angle","entry"])
    parser.add_argument("ids",nargs="*")
    parser.add_argument("--width",type=int,default=1240)
    parser.add_argument("--samples",type=int,default=7)
    parser.add_argument("--out",default="frames")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start with an empty background session")
    scene,cam,sun=setup(args.width,args.samples)
    palette,parts=make_kit()
    dest=M/args.out/args.set
    dest.mkdir(parents=True,exist_ok=True)
    files = [M/args.set/(i+".json") for i in args.ids] if args.ids else sorted((M/args.set).glob("*.json"))
    if not files:
        raise ValueError("No drafts")
    for f in files:
        data=load(f)
        groups={k:assemble(scene,data[k],palette,parts) for k in ("old","new","detail") if k in data}
        spec=frame(scene,cam,sun,data,groups,args.angle)
        context=surface(scene,data,spec["door"])
        # Render every version in a single scene, changing visibility only.
        for k in groups:
            for other,objs in groups.items():
                for obj in objs:
                    obj.hide_render=(k!=other)
            scene.render.filepath=str(dest/f"{f.stem}-{args.angle}-{k}.jpg")
            bpy.ops.render.render(write_still=True)
        (dest/f"{f.stem}-{args.angle}.json").write_text(json.dumps(spec))
        for obj in context+sum(groups.values(),[]):
            m=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if m.users==0 and m.name not in parts:
                bpy.data.meshes.remove(m)


if __name__=="__main__":
    main()
