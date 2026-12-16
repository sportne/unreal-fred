"""T02 broad street canopy. Seed once, then edit BroadTree.blend in Blender.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/broad.py -- --seed
Omit --seed to verify the asset. --draft writes only to Saved/phase4a1/broad.

Adaptation of 3I OpenForm, using the T01 folded spray and tapered branch
geometry. W04 and C07 (owner views received 12 Dec 2026, capture unknown)
inform the raised crown and paired stems. P19 (Sylvester, DHR, 2017) informs
the sideways growth. Private visual references only. All texture inputs are
from Planting.blend. Size, pruning and summer appearance are estimates.
"""
import json
from math import atan2, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
from trees import LIBRARY, MATS, ROOT, SOURCE, Tree, Z, radial

QA = ROOT / "Saved/phase4a1/broad"
NAME = "SM_Fred_BroadTree"


class BroadTree(Tree):
    def bough(self, path, sizes, sides, phase):
        # Interpolate at half stations to round the silhouette while keeping
        # exact attachment positions for all the smaller branches.
        smooth = [path[0]]
        radii = [sizes[0]]
        for i, p in enumerate(path[:-1]):
            a = path[max(0,i-1)]
            b = path[i+1]
            c = path[min(i+2,len(path)-1)]
            smooth.extend([((p+b)*9-a-c)/16,b])
            radii.extend([.5*(sizes[i]+sizes[i+1]),sizes[i+1]])
        self.branch(smooth,radii,sides,phase)

    def grow(self):
        self.rand.seed(8831)
        rand = self.rand.uniform
        foot = [V(p) for p in [
            (0,0,-.075), (0,0,.017), (.014,.007,.12), (.023,-.009,.33),
            (.027,-.019,.79), (.043,-.004,1.23), (.047,.02,1.73),
            (.033,.015,2.04), (.037,.012,2.28), (.094,-.012,2.54),
            (.138,-.033,2.84), (.225,-.142,3.15)]]
        right = foot[10:] + [V(p) for p in [
            (.337,-.26,3.62), (.327,-.391,4.04), (.582,-.457,4.52),
            (.705,-.619,5.07), (.878,-.609,5.58), (.925,-.493,6.19), (1.19,-.473,6.52)]]
        self.bough(foot+right[2:], [.243,.212,.18,.155,.146,.14,.131,.135,.142,.127,.114,
                                  .091,.083,.074,.06,.048,.039,.029,.019], 28, 2.1)
        for j in range(7):
            az = tau*j/7 + rand(-.18,.18)
            r = radial(az)
            out = radial(az+rand(-.25,.25))
            self.branch([r*.096+Z*rand(.31,.45), r*.154+Z*.133, r*.224+Z*.049,
                         out*rand(.28,.34)+Z*.013, out*rand(.36,.46)-Z*.045],
                        [.043,.064,.05,.036,.014], 11, az)
        # Old pruning scars below the major fork.
        for i, az, radius in [(4,1.31,.038), (5,-2.29,.033), (6,-.41,.050), (7,2.21,.041)]:
            r = radial(az)+Z*.29
            self.branch([foot[i]+r*t for t in (.085,.128,.146,.158)],
                        [radius*k for k in (1.13,1,.82,.56)], 15, az)
        self.groups["Base, roots and right leader"] = range(len(self.verts))

        # The long axis follows the curb. Build the substantial inner forks
        # first. Each daughter begins exactly on its parent's centreline.
        def arm(label, root, sizes, points):
            start = len(self.verts)
            path = [root] + [V(p) for p in points]
            self.bough(path, sizes, 16, rand(0,tau))
            self.groups[label] = range(start,len(self.verts))
            return path

        left = arm("Left leader", foot[7], [.105,.104,.098,.086,.076,.062,.051,.037,.022], [
            (-.093,.044,2.39), (-.174,.086,2.79), (-.212,.103,3.22),
            (-.384,.085,3.73), (-.533,.173,4.13), (-.682,.155,4.72),
            (-.834,.271,5.35), (-.79,.371,5.84)])
        # Small, healed removal at the back of the fork.
        self.branch([left[2]+V((0,t,.46*t)) for t in (.035,.09,.114)],
                    [.04,.033,.025], 14, rand(0,tau))
        west = arm("Left spreading bough", left[3], [.069,.063,.057,.049,.036,.021], [
            (-.54,-.017,3.54), (-.904,-.158,3.76), (-1.13,-.146,4.12),
            (-1.56,-.209,4.35), (-1.98,-.231,4.76)])
        east = arm("Right spreading bough", foot[9], [.081,.076,.068,.057,.047,.036,.022], [
            (.42,.114,2.93), (.621,.127,3.45), (.871,.163,3.85),
            (1.27,.357,4.17), (1.64,.396,4.72), (1.98,.457,5.04)])
        front = arm("Road bough", right[2], [.064,.056,.048,.04,.028,.02], [
            (.263,-.645,4.12), (-.045,-.932,4.48), (-.225,-1.212,4.96),
            (-.184,-1.584,5.23), (-.435,-1.807,5.67)])
        back = arm("Walk bough", left[4], [.056,.052,.046,.032,.02], [
            (-.341,.464,4.09), (-.229,.614,4.45), (-.342,.92,4.87), (-.318,1.12,5.22)])

        # Terminal points for separate, irregular fans of leaves.
        fans = [
            (west[2], [(-1.91,.21,3.53), (-1.47,-.48,3.92)]),
            (west[4], [(-2.51,.36,4.34), (-2.20,-.98,4.89)]),
            (west[5], [(-2.28,-.54,5.67), (-2.08,.53,5.49)]),
            (east[2], [(1.33,.77,3.51)]),
            (east[3], [(2.11,-.44,3.80), (1.54,-.57,4.04)]),
            (east[4], [(1.90,1.13,4.52)]),
            (east[5], [(2.46,-.30,4.78)]),
            (east[6], [(2.21,.51,5.83), (2.40,-.36,5.95)]),
            (back[2], [(-1.10,1.22,4.51), (.64,1.16,4.91)]),
            (back[4], [(-1.34,1.30,5.77), (.36,1.31,6.11), (-.26,1.23,6.29)]),
            (front[2], [(-1.21,-1.55,4.79), (1.04,-1.47,5.11)]),
            (front[4], [(.74,-1.95,5.78), (-1.10,-2.06,5.53)]),
            (front[5], [(-.64,-1.94,6.58), (-1.41,-1.77,6.18)]),
            (left[5], [(-1.41,.85,5.64), (-1.36,-.99,5.38)]),
            (left[6], [(-1.51,-.64,6.18)]),
            (left[7], [(-1.94,.69,6.35), (-1.41,.34,6.89)]),
            (left[8], [(-.37,-.46,7.24), (-.96,.47,7.09)]),
            (right[4], [(1.54,-1.43,5.57)]),
            (right[5], [(1.35,.49,6.11), (1.84,-1.43,6.03)]),
            (right[6], [(.59,-1.43,6.68), (1.78,-.84,6.79)]),
            (right[7], [(.39,.44,6.87)]),
            (right[8], [(1.16,.30,7.14), (.89,-.59,7.42)]),
            (west[3], [(-1.35,.73,4.12)]),
            (east[3], [(1.04,-.81,3.88)]),
            (left[7], [(-.77,-.79,6.85)]),
        ]
        for idx, (origin, tips) in enumerate(fans):
            start = len(self.verts)
            for tip in tips:
                self.fan(origin,V(tip))
            self.groups[f"Leaf fan {idx+1:02}"] = range(start,len(self.verts))

    def fan(self, start, end):
        rand = self.rand.uniform
        direction = end - start
        yaw = atan2(direction.y,direction.x)
        axis = radial(yaw+tau/4)
        count = max(4, round(direction.length/.276))
        path = [start]
        arc = rand(-.18,.18)
        for i in range(1,count):
            t = i/count
            path.append(start.lerp(end,t) + axis*(arc*sin(.5*tau*t)+rand(-.06,.06))
                        + Z*(.095*sin(.5*tau*t)+rand(-.052,.052)))
        path.append(end)
        self.branch(path,[.005+.019*(1-i/count) for i in range(count+1)], 8, yaw)
        for i, base in enumerate(path[1:],1):
            angle = yaw+(-1)**i*rand(.89,1.98)
            spoke = radial(angle)
            tilt = rand(-.19,.29) if base.z < 4 else rand(.06,.4)
            tip = base+spoke*rand(.25,.48)+Z*tilt
            bend = base.lerp(tip,.45)+radial(angle+.89)*rand(-.067,.067)+Z*.072
            self.branch([base,bend,tip],[.011,.007,.003],6,angle)
            for j, p in enumerate((base,bend,bend,tip,tip,tip)):
                az = angle+(-1.38,-.88,.76,-.53,.23,1.36)[j]+rand(-.49,.49)
                pitch = rand(-.46,1.28) if j else rand(.53,1.46)
                if p.z < 3.6 or (p.y < -1.23 and p.z < 5.12):
                    pitch = max(pitch,rand(.39,1.11))
                self.spray(p,az,pitch,rand(.43,.77),rand(-1.22,1.22))
            if i == count:
                for j in (-1,0,1):
                    self.spray(base,yaw+j*1.15,rand(.23,1.26),rand(.48,.73),rand(-1.,1.))


def seed(destination):
    if destination.exists() and destination.parent != QA:
        raise FileExistsError(f"Preserving authored {destination}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "T02 | Broad street tree"
    scene.unit_settings.system = 'METRIC'
    tree = BroadTree()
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
    for face, leaf in zip(mesh.polygons,tree.leaves,strict=True):
        face.material_index = int(leaf)
        face.use_smooth = len(face.vertices) == 4
    obj = bpy.data.objects.new(NAME,mesh)
    scene.collection.objects.link(obj)
    for group, vertices in tree.groups.items():
        obj.vertex_groups.new(name=group).add(list(vertices),1.,'REPLACE')
    obj["fred_collision"] = "none"
    obj["source"] = "T02 | 3I OpenForm adaptation. W04 C07 P19. Size and pruning estimated."
    obj.asset_mark()
    obj.asset_data.description = "Broad summer crown. Grade pivot, -Y road. Add trunk collision at placement."
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = V((-.25,1,-.03)).to_track_quat('-Z','Y')
            view.region_3d.view_location = (0,0,4.)
            view.region_3d.view_distance = 12
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(destination),relative_remap=True,compress=True)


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
    assert not mesh.validate()
    uv = mesh.uv_layers.active.uv
    for tri in mesh.loop_triangles:
        a,b,c = [uv[i].vector for i in tri.loops]
        assert tri.area > 1.e-10 and abs((b-a).cross(c-a)) > 1.e-10
    verts = [v.co for v in mesh.vertices]
    leaf = [p for p in mesh.polygons if p.material_index]
    bark = BVHTree.FromPolygons(verts,[p.vertices[:] for p in mesh.polygons if not p.material_index])
    # On the seed, each six-quad spray's midrib crosses a branch at .037.
    if "--seed" in sys.argv or "--draft" in sys.argv:
        for face in leaf[::6]:
            a,b = [verts[i] for i in face.vertices[1:3]]
            root = a.lerp(b,.037/.43)
            nearest,normal,_,dist = bark.find_nearest(root)
            assert dist < .0001 or normal.dot(root-nearest) <= 0, face.index
    info = dict(blender=bpy.app.version_string, object=NAME,
                vertices=len(mesh.vertices), triangles=len(mesh.loop_triangles),
                sprays=len(leaf)//6,
                size_m=list(obj.dimensions), limits=[[min(axis),max(axis)] for axis in zip(*verts)],
                min_leaf_z=min(verts[i].z for p in leaf for i in p.vertices),
                min_road_z=min(v.z for v in verts if v.y < -1.8),
                max_radius_m=max(v.xy.length for v in verts))
    print(info)
    (QA/(path.stem+".json")).write_text(json.dumps(info,indent=2))


if __name__ == "__main__":
    QA.mkdir(parents=True,exist_ok=True)
    destination = QA / "Draft.blend" if "--draft" in sys.argv else LIBRARY / "BroadTree.blend"
    if "--seed" in sys.argv or "--draft" in sys.argv:
        seed(destination)
    check(destination)
