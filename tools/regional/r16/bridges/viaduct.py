"""Railroad river crossing, five large open-spandrel concrete arches."""
from shape import Run, rectangle, intervals
import numpy as np


def trackwork(mesh,d,a,b):
    run=d.run(mesh)
    stations=intervals(a,b,4.4)
    for side in (-1,1):
        # Narrow maintenance rail with masonry coping, not a roadway wall.
        edge=d.run(mesh,side)
        edge.sweep("Aged",stations,rectangle(-.162,.162,-1.19,.203))
        edge.sweep("Joint",stations,rectangle(-.194,.194,-.407,-.266))
        for h in (.61,.983):
            edge.sweep("Iron",stations,rectangle(-.035,.035,h,h+.047))
        for s in intervals(a,b,2.98)[:-1]:
            edge.bar("Iron",s-.037,s+.037,-.044,.044,.17,1.03,False)
        walk=sorted((side*4.52,side*6.439))
        run.sweep("Aged",stations,rectangle(*walk,-.15,.061))
        # Two tracks, transverse sleepers and paired bright railheads.
        c=side*2.48
        run.sweep("Ballast",stations,[(c-2.335,-.026),(c+2.335,-.026),
                                    (c+1.87,.149),(c-1.87,.149)])
        for s in np.arange(a+.3,b-.15,.686):
            run.sweep("Waterline",(s-.112,s+.112),rectangle(c-1.28,c+1.28,.121,.224),sides=(1,2,3))
        for t in (-.754,.754):
            u=c+t
            run.sweep("Iron",stations,rectangle(u-.062,u+.062,.20,.316))
            run.sweep("Silver",stations,rectangle(u-.04,u+.04,.312,.378))


def pedestal(mesh,d,s,spring):
    run=Run(mesh,d.f)
    cap=d.z(s)
    arc=np.linspace(-np.pi/2,np.pi/2,11)
    def ring(z,r):
        return [d.f.pos(s+sign*r*np.sin(t),sign*(5.94+r*np.cos(t)),z)
                for sign in (1,-1) for t in arc[::-1]]
    mesh.tube("Joint",[ring(-3.8,1.75),ring(spring-.26,1.75)])
    mesh.tube("Aged",[ring(spring-.27,1.83),ring(spring,1.83),ring(spring+.17,1.67)])
    run.bar("Aged",s-1.63,s+1.63,-6.23,6.23,spring+.147,spring+.5)
    run.bar("Aged",s-.74,s+.74,-6.166,6.166,spring+.49,cap-.84)
    for sign in (-1,1):
        y=6.33*sign
        run.bar("Aged",s-.412,s+.412,y-.275,y+.275,spring+.37,cap-1.25)
        run.bar("Aged",s-1.28,s+1.28,y-.59,y+.59,cap-1.42,cap+.83)
        run.bar("Buff",s-1.37,s+1.37,y-.642,y+.642,cap+.80,cap+.94)
        run.bar("Joint",s-.94,s+.94,y-.606,y+.606,cap-.96,cap+.38)
        run.bar("Aged",s-.824,s+.824,y-.628,y+.628,cap-.87,cap+.298)
        for k in (-.8,.8):
            run.bar("Joint",s+k-.177,s+k+.177,y-.41,y+.41,cap-1.83,cap-1.407)


def arch(mesh,d,a,b,spring):
    """Elliptic intrados and extrados. Open spandrels go through the width."""
    mid=(a+b)/2
    radius=(b-a)/2-1.48
    lower=spring+.42
    rise=13.87-lower
    def ring(theta):
        row=[]
        for offset,y in ((0,-6.17),(0,6.17),(1,6.17),(1,-6.17)):
            s=mid-(radius+.88*offset)*np.cos(theta)
            z=lower+(rise+.945*offset)*np.sin(theta)
            row.append(d.f.pos(s,y,z))
        return row
    mesh.tube("Aged",[ring(t) for t in np.linspace(0,np.pi,33)],False)
    run=Run(mesh,d.f)
    # Longest columns at the springings; short slots over the crown.
    for s in np.linspace(a+.05,b-.05,11)[1:-1]:
        u=(abs(s-mid)+.29)/(radius+.88)
        z=lower+(rise+.945)*np.sqrt(1-u*u)
        run.bar("Aged",s-.28,s+.28,-6.096,6.096,z-.078,d.z(s)-.79,False)


def viaduct(meshes,d):
    # The full deck is 280 m in C2/C3. Stations approximate the 2021 side
    # image, dated survey and NARN rail line, not a measured arch schedule.
    limits=[d.a,-52.,18.,d.b]
    for k,a,b in zip(("C315","C2","C321"),limits,limits[1:]):
        m=meshes[k]
        d.shell(m,a,b,1.057,"Aged")
        trackwork(m,d,a,b)
    stations=[-90.,-54.,-18.,18.,54.,90.,122.]
    def owner(s):
        return meshes["C315" if s<-52 else "C2" if s<18 else "C321"]
    for s in stations:
        pedestal(owner(s),d,s,1.0)
    for a,b in zip(stations,stations[1:]):
        arch(owner((a+b)/2),d,a,b,1.0 if b<100 else 4.5)
    # The west end crosses streets under shallower slab approaches. Keep
    # the existing Sophia crossing free of supports and preserve its grade.
    for s in (-114,-102,134):
        run=Run(owner(s),d.f)
        run.bar("Aged",s-.55,s+.55,-5.87,5.87,-1,d.z(s)-1.25)
        run.bar("Buff",s-.89,s+.89,-6.27,6.27,d.z(s)-1.81,d.z(s)-.86)
