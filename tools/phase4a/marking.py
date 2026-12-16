"""M01/M02. Fit visual paint to the original 3M4 street transfer.

Run placements() for junctions.py. The Blender seed uses the same frames
and clips the paint to each change of grade. Edit Marking.blend thereafter.
All paint lengths, widths and spacing are estimates from the 4A survey.
"""
from collections import defaultdict
import json
from math import hypot

import layout

SITE = layout.ROOT/'Saved/phase3m4/site'
LIFT = .002
STRIPE = '/Game/MarketSquare/Streets/3M2/MI_3M_Stripe'


def layouts():
    """Each group has a placement pivot on its first piece of paint.

    Bounds in street metres are (u min, v min, u max, v max). The broken
    dividers follow the roughly 3 m marks and 12 m pitch seen in W17.
    """
    def edges(crossing):
        # Frame the existing stripe ends, leaving 2 mm clear and no double
        # coverage. Use the actual count and centre of the two gutter lips.
        axis = crossing['axis']
        a, b = crossing['lips']
        cross_axis = 1 if axis=='u' else 0
        center = (a[cross_axis]+b[cross_axis])/2
        half = ((crossing['stripes']-1)*crossing['stripe_pitch']+.40)/2
        for sign in (-1, 1):
            start = crossing['station']+sign*1.102
            lo, hi = sorted((start, start+sign*.11))
            yield ((lo, center-half, hi, center+half) if axis=='u'
                   else (center-half, lo, center+half, hi))

    refs = dict(William_Caroline=('WC','WC02'), William_Princess_Anne=('WP','WP08'),
                George_Caroline=('CG','CG03'), George_Princess_Anne=('GP','GP05'))
    for tile in json.loads((SITE/'report.json').read_bytes())['tiles']:
        corner, obs = refs[tile['name'].replace(' ', '_')]
        # shop1 shows the Caroline frame. The George ladder at CG is obscured.
        rectangles = [r for c in tile['crossings'] if corner!='CG' or c['axis']=='v'
                      for r in edges(c)]
        yield ('M01_'+corner, 'CrossingEdges'+corner, obs,
               'Fine transverse edges beside the retained bars.', rectangles)

    def dashes(start, count):
        for i in range(count):
            x = round(start+12.10*i, 2)
            yield x, round(x+3.05, 2)

    # Arrival bars only. William and Caroline run toward the Crown corner.
    # The WP photos support the outgoing dashed lines, not a second stop.
    yield ('M02_W', 'WilliamLanes', 'WC02 W17 W20 WP08',
           'Arrival toward Caroline. Divider spacing estimated from 218 aerial.',
           [(12.52,-5.18,13.07,4.02)] +
           [(a,-.31,b,-.19) for a,b in dashes(18.72,6)])
    yield ('M02_C', 'CarolineLanes', 'WC02 C18',
           'Arrival toward William. Some of the divider is in shadow.',
           [(-4.58,13.15,4.33,13.70)] +
           [(-.185,a,-.065,b) for a,b in dashes(18.1,8)])
    yield ('M02_P', 'PrincessAnneLanes', 'GP05 WP08 P06',
           'Arrival at the church. First dash beyond plaza crossing.',
           [(95.56,107.16,105.02,107.71)] +
           [(100.24,a,100.36,b) for a,b in dashes(15.77,8)])
    # Traffic toward Caroline uses +v side of George, toward Princess Anne -v.
    yield ('M02_G', 'GeorgeStops', 'CG03 GP05 G08',
           'Two inbound half bars. Ends partly obscured. Centreline unresolved.',
           [(12.58,120.99,13.12,126.24), (86.97,115.83,87.51,120.81)])


class Road:
    """Only unpainted asphalt is a permitted support. Index it in street metres."""
    def __init__(self):
        data = json.loads((SITE/'site.json').read_bytes())
        m = next(m for m in data['meshes'] if m['name']=='SM_3M_Junction')
        xyz = list(map(layout.local, m['vertices']))
        self.cells = defaultdict(list)
        for face, slot in zip(m['faces'], m['slots'], strict=True):
            if m['materials'][slot]!='Asphalt':
                continue
            tri = tuple(xyz[i] for i in face)
            if layout.signed(*tri) <= 1e-10:
                continue
            x,y,_ = zip(*tri)
            for cell in self.cover((min(x),min(y),max(x),max(y))):
                self.cells[cell].append(tri)

    @staticmethod
    def cover(rect):
        u, v, x, y = rect
        return ((i,j) for i in range(int(u),int(x)+1) for j in range(int(v),int(y)+1))

    def z(self, u, v):
        for a,b,c in self.cells[int(u),int(v)]:
            area = layout.signed(a,b,c)
            s,t = layout.signed((u,v),b,c)/area,layout.signed(a,(u,v),c)/area
            if min(s,t,1-s-t)>=-1e-7:
                return 10+s*a[2]+t*b[2]+(1-s-t)*c[2]
        raise ValueError(f'No bare asphalt at {(u,v)}')

    def pieces(self, rect):
        """Convex plan intersections with Z interpolated along the clipped edges."""
        count = 0.
        for tri in dict.fromkeys(t for cell in self.cover(rect) for t in self.cells[cell]):
            poly = list(tri)
            for axis, bound in enumerate(rect):
                k = axis%2
                inside = 1 if axis<2 else -1
                clip = []
                for p,q in zip(poly,poly[1:]+poly[:1]):
                    a,b = inside*(p[k]-bound),inside*(q[k]-bound)
                    if a>=0:
                        clip.append(p)
                    if a*b<0:
                        clip.append(tuple(x+(y-x)*a/(a-b) for x,y in zip(p,q)))
                poly = clip
            if len(poly)<3:
                continue
            area = sum(layout.signed(poly[0],p,q) for p,q in zip(poly[1:],poly[2:]))/2
            if area>1e-10:
                count += area
                yield poly
        u,v,x,y = rect
        assert abs(count-(x-u)*(y-v))<1e-6, (rect,count)


def placements(groups=None, road=None):
    road = road or Road()
    rows = []
    for key, name, refs, note, rectangles in groups or layouts():
        a,b,c,d = rectangles[0]
        u,v = round((a+c)/2,6),round((b+d)/2,6)
        z = round(road.z(u,v),5)
        delta = .025
        slope = [round((road.z(u+x,v+y)-road.z(u-x,v-y))/(2*delta),7)
                 for x,y in ((delta,0),(0,delta))]
        rows.append(dict(id=key, mesh='SM_Fred_'+name, position=[u,v,round(z+LIFT,5)],
                         yaw=0, ground_z=z, surface='Asphalt', slope=slope,
                         folder=layout.FOLDERS[key[4]], observation=refs.split(),
                         confidence='Medium' if key!='M02_G' else 'Low', estimate=note))
    return rows


def frame(row):
    """Local basis used by place.angle at zero yaw. Keep residual grades in mesh."""
    du,dv = row['slope']
    xx, zz = hypot(1,du), hypot(1,du,dv)
    return ((1/xx,0,du/xx),
            (-du*dv/(xx*zz), xx/zz, dv/(xx*zz)),
            (-du/zz,-dv/zz,1/zz))
