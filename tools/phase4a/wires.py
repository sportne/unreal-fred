"""Two U01 high runs along George, fitted to the reviewed U11 seats.

G07, AG03 and AG05. Owner views received Dec 2026 (captures unknown)
and undated Apartment List 900 Caroline photo are private visual guides.
Wire count, sag, diameter and terminations are estimates. No low drops.
"""
from math import asinh, cosh, hypot, sinh

RADIUS = .009
SEAT = .040
SAG = .60
STEPS = 64

# Street metres at the conductor centre. The beam bearings differ, so the
# two authored spans have different lengths and are not scaled instances.
SPANS = {
    'A': (-1, (29.449,113.27,22.52946), (52.588357,114.278516,26.23046)),
    'B': ( 1, (29.449,115.71,22.52946), (50.308772,114.969329,26.23046)),
}


def placements(at, rows):
    result = []
    for suffix,(side,start,end) in SPANS.items():
        hosts = ['U11_G_00'+n+'_Insulator'+suffix for n in ('1','2')]
        for name,target in zip(hosts,(start,end),strict=True):
            pin = rows[name]
            assert pin['mesh']=='SM_Fred_TimberInsulator' and pin['scale']==[1,1,1], name
            x,y,z = pin['position']
            assert (x,round(y+side*SEAT,6),round(z+.213,6))==target, (
                'Review the saved span after moving a pin',name)
        ground,mat = at(*start[:2])
        result.append(dict(id='U01_G_001_'+suffix, mesh='SM_Fred_WireGeorge'+suffix,
                           position=list(start), yaw=0, scale=[1,1,1], folder='George',
                           host=hosts[0], end_host=hosts[1], ground_z=ground, surface=mat,
                           observation=['G07','AG03','AG05'], confidence='Low',
                           estimate='High paired run between the two curb supports. Sag and ties inferred.'))
    return result


def catenary(start, end):
    """Unequal supports, fixed vertical drop below the chord at midspan."""
    dx,dy,rise = (b-a for a,b in zip(start,end,strict=True))
    length = hypot(dx,dy)
    lo,hi = length/4,length*100
    for _ in range(60):
        a = (lo+hi)/2
        half = length/(2*a)
        shift = asinh(rise/(2*a*sinh(half)))
        if a*cosh(shift)*(cosh(half)-1) > SAG:
            lo = a
        else:
            hi = a

    def point(t):
        z = a*(cosh(shift+(2*t-1)*half)-cosh(shift-half))
        return dx*t,dy*t,z

    assert abs(point(.5)[2]-(rise/2-SAG)) < 1e-8
    assert abs(point(1)[2]-rise) < 1e-8
    return length,point
