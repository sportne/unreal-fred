"""Seed M03 once in Blender 5.2 with -- --seed. Edit MarkingParking.blend.

W17 W18 WP08 W20 C18 P06 P22 are private comparisons. See the 4A survey
source register for dates and reuse terms. No imagery in the geometry.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marking
import marking_parking
from marking_seed import LIB, ROOT, finish, paint

QA = ROOT/'Saved/phase4a2/marking_parking'


class ParkingRoad(marking.Road):
    def pieces(self, strip):
        if len(strip)==4:
            yield from super().pieces(strip)
            return
        # Clip the two slanted plaza ticks against the same grade triangles
        # as the longitudinal stripe. They lean toward the plaza at the curb.
        a,b,c,d,shift = strip
        assert shift<0
        area = 0.
        for poly in super().pieces((a,b+shift,c,d)):
            for direction, bound in ((1,b),(-1,d)):
                def side(p):
                    # The diagonal passes exactly through two box corners.
                    return round(direction*(p[1]-bound-shift*(c-p[0])/(c-a)),10)
                clip = []
                for p,q in zip(poly,poly[1:]+poly[:1]):
                    x,y = side(p),side(q)
                    if x>=0:
                        clip.append(p)
                    if x*y<0:
                        clip.append(tuple(u+(v-u)*x/(x-y) for u,v in zip(p,q)))
                poly = clip
            if len(poly)>=3:
                area += sum(marking.layout.signed(poly[0],p,q)
                            for p,q in zip(poly[1:],poly[2:]))/2
                yield poly
        assert abs(area-(c-a)*(d-b))<1e-6


def seed(path):
    if path.exists() and path.parent!=QA:
        raise FileExistsError('Preserving '+str(path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'M03 | Parking limits'
    scene.unit_settings.system = 'METRIC'
    white = finish()
    yellow = bpy.data.materials.new('M_Fred_CrownYellow')
    yellow.diffuse_color = (.69,.475,.089,1)
    shader = yellow.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = yellow.diffuse_color
    shader.inputs['Roughness'].default_value = .77
    road = ParkingRoad()
    for group,row in zip(marking_parking.layouts(),marking_parking.placements(),strict=True):
        mat = yellow if row['id']=='M03_W_Dashes' else white
        paint(road,row,group[-1],mat)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((0,0,-1)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective = 'ORTHO'
            view.region_3d.view_distance = 125
            view.overlay.show_overlays = False
            view.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=True,compress=True)


if __name__ == '__main__':
    if '--draft' in sys.argv:
        QA.mkdir(exist_ok=True,parents=True)
        seed(QA/'draft.blend')
    elif '--seed' in sys.argv:
        seed(LIB/'MarkingParking.blend')
