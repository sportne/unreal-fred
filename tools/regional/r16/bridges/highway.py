"""Soffits, girder systems and pier facings fitted to regional decks."""
from profiles import piers
from shape import Frame, Run, rectangle, fillet, intervals
import numpy as np
import shapely as sh


def girders(m,d,a,b,count,color,depth,*,inset=.86,edge=True):
    """Slab edge sits outside the old sheet. Recess the girder under it."""
    d.shell(m,a,b)
    for side in ((-1,1) if edge else ()):
        run=d.run(m,side)
        stations=d.stations(a,b,side)
        # Thin dark drip line below the deck. Parapet plinth covers top.
        run.sweep("formed",stations,rectangle(-.18,.18,-.455,.028))
        run.sweep("Joint",stations,rectangle(-.14,.14,-.51,-.45))
    for j,k in enumerate(np.linspace(-1,1,count)):
        def offset(s):
            return d.y(s)+k*((d.y(s,1)-d.y(s,-1))/2-inset)
        run=Run(m,d.f,offset,lambda s:d.z(s))
        outside=j==0 or j==count-1
        stations=intervals(a,b,6.5 if outside else 11)
        # Two convex pieces avoid a non-convex end polygon on each girder.
        run.sweep(color,stations,rectangle(-.062,.062,-depth+.075,-.31))
        run.sweep(color,stations,rectangle(-.22,.22,-depth,-depth+.086))
        if outside:
            run.sweep(color,stations,rectangle(-.2,.2,-.494,-.35))
            for s in intervals(a,b,5.4)[1:-1]:
                run.bar(color,s-.032,s+.032,-.192,.192,-depth+.08,-.46,True)
    # Cross frames between main girders, set back from the flanges.
    for s in intervals(a,b,10.6)[1:-1]:
        width=(d.y(s,1)-d.y(s,-1))/2-inset
        run=d.run(m)
        run.bar(color,s-.09,s+.09,-width,width,-depth+.23,-.32,False)


def pier(mesh,f,z,bottom,half,stem,head,depth,tint="formed",*,core=False):
    """Wide wall pier with projecting cutwaters, bearing seat and cap.

    A 35 mm skin surrounds an existing collision pier on Chatham or VA 3.
    The original core continues above the seat into the deck. Its broad
    faces are masked by the transverse diaphragm between the girders.
    """
    x,y=stem,half
    beam=z-depth
    run=Run(mesh,f)
    if core:
        run.bar("Joint",-x-.07,x+.07,-y-.055,y+.055,beam-.07,z-.18)
    run.bar(tint,-x,x,-y,y,bottom,beam-.9)
    run.bar(tint,-x-.16,x+.16,-head,head,beam-1.03,beam-.19)
    run.bar("formed",-x-.23,x+.23,-head-.065,head+.065,beam-.23,beam-.085)
    run.bar("Iron",-x+.11,x-.11,-head+.12,head-.12,beam-.10,beam+.05)
    # Reinforced ends and foot. Faceted corners prevent a flat ribbon of
    # concrete at the waterline and break up the head-on silhouette.
    for side in (-1,1):
        e=side*(y-.23)
        run.bar(tint,-x-.098,x+.098,e-.40,e+.40,bottom,beam-.98)
    if bottom<1.19:
        run.bar("Waterline",-x-.195,x+.195,-y-.32,y+.32,bottom,1.23)
        run.bar("Joint",-x-.152,x+.152,-y-.27,y+.27,1.22,1.50)


def original_piers(meshes):
    for tile in ("C399","C315","C314"):
        for key,points in piers(tile):
            link=int(key.split(":")[2])
            if tile=="C399":
                depth,head,owner=1.64,7.83,"C1" if points[:,0].mean()<250 else "C2"
            elif link in (354605,354691):
                depth,head,owner=1.85,4.91,"C315"
            elif link in (353640,626098) and points[:,0].mean()<0:
                depth,head,owner=1.48,3.29,"C315"
            else:
                continue
            rect=sh.minimum_rotated_rectangle(sh.MultiPoint(points[:,:2]))
            u=np.diff(np.array(rect.exterior.coords),axis=0)
            n=u[np.linalg.norm(u,axis=1).argmax()]
            f=Frame(rect.centroid.coords[0],np.array([n[1],-n[0]]))
            local=f.local(points)
            x,y=np.abs(local[:,:2]).max(0)
            assert .69<x<.86 and 2.4<y<6.1
            z=points[:,2].max()
            pier(meshes[owner],f,z,points[:,2].min()-.08,y+.035,x+.035,head,depth,core=True)


def highway_edges(mesh,d,side):
    """Follow original panels including all four short VA 3 guard returns.

    Projecting sorted points onto the girder axis alone loses the local
    reversals at NorthOuter and SouthInner. Separate return frames preserve
    those joins and maintain outward facing normals through the bends.
    """
    panels=[pair[np.argsort(pair[:,:2]@d.f.t)] for pair in d.panels[side]]
    panels.sort(key=lambda p: p[:,:2].mean(0)@d.f.t)
    path=[]
    def along(path):
        rows=d.f.local(np.array(path)).T
        assert np.diff(rows[0]).min()>0
        run=Run(mesh,d.f,lambda s:np.interp(s,rows[0],rows[1]),
                lambda s:np.interp(s,rows[0],rows[2]))
        return run,rows[0]
    for p,q in panels:
        if not path:
            path.append(p)
        delta=p-path[-1]
        gap=np.linalg.norm(delta[:2])
        if gap>.33:
            assert gap<1.26
            yield along(path)
            f=Frame(path[-1][:2],delta[:2])
            run=Run(mesh,f,grade=lambda s:path[-1][2]+s*delta[2]/gap)
            yield run,[0.,gap]
            for end in (path[-1],p):
                join=Run(mesh,Frame(end[:2],d.f.t),grade=lambda s:end[2])
                join.bar("formed",-.176,.176,-.18,.18,-.436,.867)
                join.sweep("Buff",(-.187,.187),fillet(-.186,.186,.861,.927,.016))
            path=[p]
        elif gap>.003:
            path.append(p)
        path.append(q)
    yield along(path)


def highway(m,d,main):
    depth=1.85 if main else 1.48
    girders(m,d,d.a,d.b,4 if main else 3,"Girder",depth,edge=False)
    for side in (-1,1):
        for run,stops in highway_edges(m,d,side):
            run.sweep("formed",stops,rectangle(-.18,.18,-.455,.028))
            run.sweep("Joint",stops,rectangle(-.14,.14,-.51,-.45))
            # Tapered barrier with a narrow toe to preserve the white stripe.
            run.sweep("formed",stops,[(-.175,-.028),(.175,-.028),(.175,.12),
                                      (.102,.37),(.085,.82),(-.085,.82),(-.102,.37),(-.175,.12)])
            run.sweep("Buff",stops,fillet(-.098,.098,.81,.902,.022))
            for s in intervals(stops[0],stops[-1],11)[1:-1]:
                run.bar("Joint",s-.012,s+.012,-.115,.115,.356,.852)
                run.bar("Silver",s-.069,s+.069,-.119,.119,.62,.718)
    if main:
        # The existing C315 pier set covers only the eastern spans. Continue
        # the rhythm across the floodplain, keeping the two decks distinct.
        for s in ((770,805) if d.z(893)<15 else (775,814)):
            frame=Frame(d.f.pos(s,d.y(s),0)[:2],[1,(d.y(s+1)-d.y(s-1))/2])
            pier(m,frame,d.z(s),-2.4,3.38,.77,4.82,depth)





def abutment(mesh,deck,s,foot=None):
    """Concrete end seats. Leave the southern US 1 underpass open."""
    width=(deck.y(s,1)-deck.y(s,-1))/2
    frame=Frame(deck.f.pos(s,deck.y(s),0)[:2],deck.f.t)
    run=Run(mesh,frame)
    z=deck.z(s)
    run.bar("Joint",-.34,.34,-width+.16,width-.16,z-1.98,z-.194)
    if foot is not None:
        run.bar("formed",-.612,.612,-width+.26,width-.26,foot,z-1.862)
        run.bar("Buff",-.696,.696,-width+.14,width-.14,z-2.18,z-1.87)
