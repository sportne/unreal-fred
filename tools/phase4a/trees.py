"""Seed the upright street tree once, then edit the library mesh in Blender.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/trees.py -- --seed
Omit --seed to inspect the saved asset. --draft works entirely under Saved/.

T01 adapts the 3I VaseForm/ElmForm branching and spray construction in
tools/phase3i/garden.py. All materials link to the original procedural maps.
Form references only: William 205/209/213, Caroline 911/917 (owner views
received 12 Dec 2026, capture dates unknown), Crown Jewelers crown0.jpg
(undated). Private comparison only. Summer habit, size and pruning estimated.
"""
import json
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "Art/Library/Streetscape"
SOURCE = ROOT / "Art/MarketSquare/3I/Planting.blend"
QA = ROOT / "Saved/phase4a1/planting"
NAME = "SM_Fred_StreetTree"
MATS = ["MSG_Bark", "MSG_Leaf"]
Z = V((0, 0, 1))


def radial(angle):
    return V((cos(angle), sin(angle), 0))


class Tree:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.uv = []
        self.groups = {}
        self.leaves = []
        self.rand = Random(493)

    def face(self, indices, uv, leaf=False):
        self.faces.append(indices)
        self.uv.extend(uv)
        self.leaves.append(leaf)

    def branch(self, path, radii, sides, phase):
        # Transport the cross section along each shoot. Split only the UVs.
        u = radial(phase)
        vtop = phase % 1
        repeat = min(1., max(.075, radii[0] * 8))
        for i, (p, radius) in enumerate(zip(path, radii, strict=True)):
            tangent = (path[min(i + 1, len(path)-1)] - path[max(i - 1, 0)]).normalized()
            u = (u - tangent * tangent.dot(u)).normalized()
            v = tangent.cross(u)
            start = len(self.verts)
            for j in range(sides):
                angle = tau * j / sides
                r = radius * (1 + .062*cos(5*angle+phase) + .04*sin(3*angle-phase))
                self.verts.append(p + r*(u*cos(angle) + v*sin(angle)))
            if i:
                bottom = vtop
                vtop += (path[i] - path[i-1]).length / 1.35
                for j in range(sides):
                    a, b = start+j, start+(j+1) % sides
                    left, right = repeat*j/sides, repeat*(j+1)/sides
                    self.face((a-sides, b-sides, b, a),
                              [(left,bottom), (right,bottom), (right,vtop), (left,vtop)])
            if i in (0, len(path)-1):
                order = list(range(sides)) if i else list(reversed(range(sides)))
                self.face([start+j for j in order],
                          [(.5+.3*cos(tau*j/sides), .5+.3*sin(tau*j/sides)) for j in order])

    def spray(self, origin, az, tilt, length, roll):
        # Embed the atlas stem (starts at v=.025 in each tile) in the twig.
        # Arch the blade along its midrib and fold its wings down.
        d = radial(az)*cos(tilt) + Z*sin(tilt)
        side = radial(az-tau/4)
        right = side*cos(roll) + side.cross(d)*sin(roll)
        up = right.cross(d)
        width = length*self.rand.uniform(.77, 1.04)
        sun = min(1., max(0., (origin.z-2.5)/4 + .20*(origin.xy.length-.9)))
        tile = self.rand.choices([0,1,2,3], [.55-.45*sun,.13+.26*sun,.04+.35*sun,.28-.16*sun])[0]
        sag = self.rand.uniform(.07,.22)
        for i, h in enumerate((0., .43, .76, 1.)):
            row = len(self.verts)
            bend = max(0., h-.43)**2 * sag * 3
            mid = origin + length*((h-.037)*d - bend*up)
            for j in (-1,0,1):
                self.verts.append(mid + width*(.5*j*right - abs(j)*(.065+.116*h)*up))
            high = .5*(tile//2+h)
            if i:
                for j in range(2):
                    k = row+j
                    x = .5*(tile%2)+.25*j
                    self.face((k-3,k-2,k+1,k), [(x,low),(x+.25,low),(x+.25,high),(x,high)], True)
            low = high

    def grow(self):
        rand = self.rand.uniform
        # Slight dogleg, flared foot, dominant central leader.
        trunk = [V(p) for p in [
            (0,0,-.062), (0,0,.025), (.009,.004,.145), (.014,.006,.35),
            (.017,-.004,.81), (.013,.015,1.44), (.038,.012,1.87),
            (.036,.009,2.13), (.017,.029,2.41), (.035,.067,2.96),
            (.077,.03,3.51), (.044,-.017,4.06), (.056,.018,4.64),
            (.132,-.027,5.29), (.136,-.079,5.91), (.084,.01,6.52), (.125,.057,6.99)]]
        self.branch(trunk, [.146,.125,.101,.09,.084,.078,.079,.073,.063,
                            .055,.046,.037,.029,.024,.019,.012,.005], 24, .67)
        for j in range(6):
            az = j*tau/6 + rand(-.25,.25)
            r = radial(az)
            self.branch([r*.057+Z*.21, r*.10+Z*.062, r*.147+Z*.022,
                         radial(az+.12)*rand(.21,.29)-Z*.012, radial(az+.21)*.35-Z*.043],
                        [.032,.043,.036,.022,.01], 10, az)
        # Small scars from the lifted crown.
        for i, az in [(4,-1.31), (5,2.03), (5,-.68), (6,-2.83)]:
            root = trunk[i]
            r = radial(az) + Z*.41
            self.branch([root+r*t for t in (.04,.073,.087,.093)],
                        [.027,.024,.020,.012], 12, az)
        self.groups["Stem and roots"] = range(len(self.verts))

        # Angular position, origin on trunk, reach and apex. Unequal forks
        # leave gaps between the main fans, especially at pedestrian height.
        limbs = [
            (-2.91,6.2,.52,2.86), (.21,6.9,.94,4.61), (2.15,7.3,1.20,5.45),
            (-1.23,7.8,.83,4.05), (-2.64,8.2,1.11,5.81), (.98,8.6,1.25,5.64),
            (-.45,9.3,1.14,5.10), (2.82,9.7,1.20,4.95), (1.87,10.1,.80,5.94),
            (-1.82,10.6,1.19,5.82), (.31,10.9,.90,6.35), (2.45,11.3,.94,6.53),
            (-.84,11.8,.97,6.05), (1.28,12.4,.74,6.51), (-2.30,12.8,.92,6.19),
            (-.22,13.3,.67,6.76), (2.63,13.9,.47,6.87), (-1.5,14.4,.43,6.74)]
        for idx, (angle, level, reach, top) in enumerate(limbs):
            first = len(self.verts)
            i = int(level)
            foot = trunk[i].lerp(trunk[i+1], level-i)
            count = max(4, round((top-foot.z)/.32))
            path = [foot]
            size = min(.038, .014+.011*(top-foot.z))*(1-.03*idx)
            for j in range(1,count+1):
                h = j/count
                az = angle + rand(-.11,.11)
                spread = reach*(1.43*h-.43*h*h) + rand(-.033,.033)
                path.append(foot + spread*radial(az) + Z*((top-foot.z)*h+rand(-.045,.045)))
            self.branch(path, [.004+(size-.004)*(1-j/count)**.94 for j in range(count+1)], 9, angle)
            for j in range(1,count+1):
                base = path[j]
                if base.z < 2.3 or (j == 1 and count > 5):
                    continue
                yaw = angle + (-1)**j * rand(.75,1.88)
                reach2 = rand(.22,.50) * (.63 if idx==0 else 1.)
                tip = base + radial(yaw)*reach2 + Z*rand(.08,.40)
                bend = base.lerp(tip,.47) + radial(yaw+1.57)*rand(-.07,.07) + Z*.05
                self.branch([base,bend,tip], [min(.012,size*.54),.006,.003], 6, yaw)
                for k, origin in enumerate((bend,tip,tip,base)):
                    az = yaw + (.95,-.51,.51,-1.34)[k] + rand(-.45,.45)
                    pitch = rand(-.34,.96) if k!=3 else rand(.78,1.48)
                    if origin.z < 2.9 or origin.xy.length > 1.3:
                        pitch = max(pitch,rand(.44,1.16))
                    self.spray(origin,az,pitch,rand(.39,.66),rand(-1.05,1.05))
                # Short lateral growth breaks up the gaps at the tips of
                # the long branches. The lower crotches stay clear.
                if base.z > 2.65:
                    self.spray(bend, yaw-.72, rand(.54,1.22), rand(.29,.46), rand(-.96,.96))
                    self.spray(base, angle+(-1)**j*.48, rand(.08,1.22), rand(.28,.51), rand(-1.,1.))
                    if j == count:
                        self.spray(base, angle, 1.17, .52, rand(-.72,.72))
            self.groups[f"Scaffold {idx+1:02}"] = range(first,len(self.verts))
        first = len(self.verts)
        for p in trunk[-3:]:
            for n in range(5):
                self.spray(p,2.4*n,rand(.66,1.44),rand(.40,.62),rand(-.9,.9))
        self.groups["Leader foliage"] = range(first,len(self.verts))


def seed(path):
    if path.exists() and path.parent != QA:
        raise FileExistsError(f"Preserving authored {path}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.name = "T01 | Upright street tree"
    tree = Tree()
    tree.grow()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(tree.verts, [], tree.faces)
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name="UVMap")
    for corner, coord in zip(uv.uv,tree.uv,strict=True):
        corner.vector = coord
    with bpy.data.libraries.load(str(SOURCE), link=True) as (_, data):
        data.materials = MATS.copy()
    for mat in data.materials:
        mesh.materials.append(mat)
    for face, leaf in zip(mesh.polygons, tree.leaves, strict=True):
        face.material_index = int(leaf)
        face.use_smooth = len(face.vertices) == 4
    obj = bpy.data.objects.new(NAME, mesh)
    scene.collection.objects.link(obj)
    for group, vertices in tree.groups.items():
        obj.vertex_groups.new(name=group).add(list(vertices),1.,'REPLACE')
    obj["fred_collision"] = "none"
    obj["source"] = "T01 | 3I summer planting adaptation. W04 W05 C07 C15 WC04. Size and pruning estimated."
    obj.asset_mark()
    obj.asset_data.description = "Upright summer street tree. Grade pivot, metres. Add trunk collision at placement."
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = V((-.25,1,-.03)).to_track_quat('-Z','Y')
            view.region_3d.view_location = (0,0,3.6)
            view.region_3d.view_distance = 10
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    path.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), relative_remap=True, compress=True)


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    obj = bpy.data.objects[NAME]
    mesh = obj.data
    assert mesh.name == NAME and obj.asset_data
    assert [m.name for m in mesh.materials] == MATS
    for mat in mesh.materials:
        assert mat.library.filepath.startswith("//") and not mat.is_missing
        tex = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
        assert Path(bpy.path.abspath(tex.filepath,library=tex.library)).is_file()
    assert not mesh.validate() and all(p.area > 1e-9 for p in mesh.polygons)
    uv = mesh.uv_layers.active.uv
    for tri in mesh.loop_triangles:
        a,b,c = [uv[i].vector for i in tri.loops]
        assert abs((b-a).cross(c-a)) > 1.e-10
    info = dict(blender=bpy.app.version_string, object=NAME,
                vertices=len(mesh.vertices), triangles=len(mesh.loop_triangles),
                size_m=list(obj.dimensions), max_z=max(v.co.z for v in mesh.vertices),
                min_leaf_z=min(mesh.vertices[i].co.z for p in mesh.polygons if p.material_index for i in p.vertices),
                max_radius_m=max(v.co.xy.length for v in mesh.vertices))
    print(info)
    (QA/(path.stem+".json")).write_text(json.dumps(info,indent=2))


if __name__ == "__main__":
    QA.mkdir(parents=True,exist_ok=True)
    destination = QA / "Draft.blend" if "--draft" in sys.argv else LIBRARY / "StreetTree.blend"
    if "--seed" in sys.argv or "--draft" in sys.argv:
        seed(destination)
    check(destination)
