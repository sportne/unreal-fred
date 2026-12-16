"""U06 rectangular access covers in brick. Dimensions and service unknown.

The broad pale slabs face 902 and Court of Shoppes. A smaller, weathered
insert sits outside the blue display. The separate plate at 216 William
is downhill of the orange door. Its uphill neighbour belongs to W13.
"""
from collections import defaultdict
import json

import layout
import marking


class Brick(marking.Road):
    """Reuse the 3M4 triangle clipper across the junction and walk seam."""
    def __init__(self):
        self.cells = defaultdict(list)
        site = json.loads((marking.SITE/'site.json').read_bytes())
        for m in site['meshes']:
            if m['name'] not in ('SM_3M_Junction','SM_3M_Sidewalk'):
                continue
            vertices = list(map(layout.local,m['vertices']))
            for face, slot in zip(m['faces'],m['slots'],strict=True):
                if m['materials'][slot]!='SiteBrick':
                    continue
                tri = tuple(vertices[i] for i in face)
                if layout.signed(*tri)<=1e-10:
                    continue
                x,y,_ = zip(*tri)
                for cell in self.cover((min(x),min(y),max(x),max(y))):
                    self.cells[cell].append(tri)


# Width along the street, depth, nominal frame width.
SIZES = {'Slab':(.94,1.44,.145), 'Small':(.40,.54,.033), 'Wall':(1.46,.80,.117)}


def insert(at,key,mesh,u,v,yaw,w,d,obs,note,fitted=False):
    def ground(x,y):
        z,mat = at(u+x,v+y)
        assert mat=='SiteBrick', (key,mat)
        return z

    z = ground(0,0)
    a,b = (w/2,d/2) if yaw==0 else (d/2,w/2)
    du = round((ground(a,0)-ground(-a,0))/(2*a),7)
    dv = round((ground(0,b)-ground(0,-b))/(2*b),7)
    for i in range(-6,7):
        for j in range(-6,7):
            x,y = a*i/6,b*j/6
            error = abs(ground(x,y)-z-du*x-dv*y)
            # Wall plates carry the local changes of slope in the mesh.
            assert fitted or error<.0001, (key,error)
    return dict(id=key, mesh='SM_Fred_'+mesh, position=[u,v,round(z+.0025,5)],
                ground_z=z, surface='SiteBrick', yaw=yaw, slope=[du,dv],
                folder=layout.FOLDERS[key[4]], observation=obs.split(),
                confidence='Medium', estimate=note)


def placements(at=None):
    if at is None:
        from utilities import surface
        at = surface()
    slab = SIZES['Slab'][:2]
    rows = [
        insert(at,'U06_C_001','PlateSlab',7.50,105.03,-90,*slab,'C02',
               '902 Caroline. Framed slab behind the tree, toward the raised entry.'),
        insert(at,'U06_C_002','PlateSmall',6.25,99.99,-90,*SIZES['Small'][:2],'C08',
               'Dark weathered insert facing the 904 blue storefront edge. Type unclear.'),
        insert(at,'U06_C_003','PlateSlab',6.91,63.27,90,*slab,'C16',
               'Pale framed slab outside Court of Shoppes, beyond the lamp. Far seam cropped.'),
        insert(at,'U06_W_001','PlateWall',63.32,8.095,0,*SIZES['Wall'][:2],'W19 W13',
               '216 William. Solid panel under the display downhill of the orange door.',True),
    ]
    # The Jewel Box rectangle overlaps the W07 view already represented
    # by U03_W_003. Only the cropped second frame at the bin is added.
    row = insert(at,'U03_W_004','LidPlate',60.56,6.31,0,.385,.572,'W19',
                 'Curb frame near the bin. Lower half cropped, round center inferred.')
    rows.append(dict(row,scale=[1.1,1.1,1],confidence='Low'))
    return rows
