"""Estimated station fittings in the R16 railway frame, metres NAVD88."""
import numpy as np
from alignment import RR
from shape import Run, intervals, rectangle


def access(mesh, collision):
    # Land on the brick faces of BL 2316724 and 2316714. The door panels
    # are set back from these planes. Only the exposed edges need rails.
    top = 16.72
    foot = 11.56
    a,b = -248.3,-238.8
    rise = (top-foot)/30
    tread = (b-a)/30
    for target in (mesh,collision):
        r = Run(target, RR)

        posts = set()

        def guard(x,u,y,v,z,end=None):
            end = z if end is None else end
            if target is collision:
                r.sweep("Girder",[x,u],lambda s: rectangle(y,v,
                        z+(end-z)*(s-x)/(u-x)-.1,z+(end-z)*(s-x)/(u-x)+1.09))
                return
            for h in (.14,.58,1.04):
                r.sweep("Girder",[x,u],lambda s: rectangle(y,v,
                        z+(end-z)*(s-x)/(u-x)+h,z+(end-z)*(s-x)/(u-x)+h+.05))
            # Thin rails running across the track normal need posts
            # along y, the others along s.
            for t in intervals(0,1,.85/max(u-x,v-y)):
                s = x+.03+t*(u-x-.06)
                w = y+.03+t*(v-y-.06)
                base = z+t*(end-z)
                key = (round(s,4), round(w,4), round(base,4))
                if key in posts:
                    continue
                posts.add(key)
                r.bar("Girder",s-.033,s+.033,w-.033,w+.033,base-.12,base+1.05)

        r.bar("formed",b,-235.3,-9.61,-6.35,top-.42,top)
        guard(-235.36,-235.3,-9.61,-6.48,top)
        guard(b,b+.06,-6.94,-6.48,top)
        r.bar("formed",-306.8,-304.6,6.37,9.62,16.32,16.75)
        for x in (-306.8,-304.66):
            guard(x,x+.06,6.5,9.62,16.75)
        for x,y,z in ((-305.7,8.77,16.4),(-235.86,-8.83,16.38),(-239.1,-8,16.27)):
            r.bar("Buff",x-.25,x+.25,y-.25,y+.25,10.8,z)
            r.bar("formed",x-.34,x+.34,y-.42,y+.42,z-.44,z+.01)

        # Continuous inclined collision avoids catching a capsule on nosings.
        slope = Run(target, RR, grade=lambda s: foot+(s-a)*rise/tread)
        slope.bar("formed",a,b,-9.14,-6.86,-.36,.075 if target is collision else 0)
        if target is mesh:
            for i in range(30):
                s = a+i*tread
                z = foot+(i+1)*rise
                r.bar("slab",s,s+tread,-9.13,-6.87,z-rise-.03,z)
        for y in (-9.09,-6.97):
            guard(a,b,y-.03,y+.03,foot+.07,top)
            slope.bar("Buff",a,b,y-.075,y+.075,-.51,.19)
        guard(b,b+.06,-9.61,-9.06,top)


def roof(mesh):
    # Skin SM_Keep_C315_building_provisional_block_0. The north proxy stops
    # at the posts. Carry the inboard eave over the waiting area, as in STV.
    for z,loop,tris in (
        (20.637,[(-314.55,-5.782),(-288.796,-5.907),(-288.808,-8.139),
          (-279.515,-8.181),(-279.517,-8.859),(-270.429,-8.900),
          (-270.425,-8.235),(-237.744,-8.378),(-237.748,-9.600),
          (-235.312,-9.558),(-235.278,-2.552),(-314.535,-2.193)],
          [(10,11,1),(8,9,7),(4,5,6),(1,2,3),(0,1,11),(10,7,9),
           (3,4,6),(10,1,6),(6,7,10),(3,6,1)]),
        (20.146,[(-314.529,3.38),(-235.250,3.38),(-235.242,8.008),
          (-276.623,8.007),(-314.520,8.012)],[(0,1,3),(1,2,3),(3,4,0)])):
        for h,mat in ((-.024,"Pearl"),(.418,"Silver")):
            for tri in tris:
                mesh.faces[mat].append(tuple(RR.pos(*loop[i],z+h)
                                             for i in (tri if h>0 else tri[::-1])))
        for p,q in zip(loop,loop[1:]+loop[:1]):
            t = np.subtract(q,p)
            t /= np.linalg.norm(t)
            n = t[::-1]*[-1,1]
            for mat,w,lo,hi in (("Girder",.032,-.032,.42),
                                ("Silver",.066,.34,.45),("Iron",.049,-.059,.007)):
                mesh.tube(mat,[[RR.pos(*(point+n*r),z+h)
                                for r,h in rectangle(-w,w,lo,hi)]
                               for point in (p-w*t,q+w*t)])
        for s in np.arange(-312.62,-236,3.):
            l,r = (3.40,7.98) if z<20.5 else (
                -5.74 if s<-288.8 else -8.10,-2.56)
            Run(mesh,RR).bar("Girder",s-.045,s+.045,l,r,z-.124,z-.015)
        if z < 20.5:
            Run(mesh,RR).bar("Girder",-314.50,-235.28,3.50,3.66,z-.19,z-.015)
            for s in np.arange(-303.62,-240.,12.):
                Run(mesh,RR).bar("Girder",s-.082,s+.082,3.53,6.42,z-.225,z-.12)


def warning_course(run, path, side):
    # The yellow edge in the platform photographs catches the light in
    # short panels. Carry the joints on a single dark backing strip.
    lo, hi = sorted((side*3.935, side*4.325))
    run.sweep("Joint", path, rectangle(lo,hi,.069,.081))
    stations = intervals(path[0],path[-1],1.22)
    for a,b in zip(stations,stations[1:]):
        span = [a+.006, *(s for s in path if a+.025<s<b-.025), b-.006]
        run.sweep("PlatformEdge",span,rectangle(lo,hi,.08,.087),False,(2,))
