"""The Chatham promenade and older US 1 bridge rail families."""
from profiles import piers
from shape import Frame, Run, intervals, rectangle, fillet
from highway import girders, pier
import numpy as np


def lamp(run,s):
    """Fluted silhouette of the downtown lantern, with existing night lens."""
    mesh,f = run.m,run.f
    y,z = run.base(s),run.z(s)
    def turn(mat,profile,n=8):
        f.post(mesh,mat,s,y,[(z+h,r) for h,r in profile],n)
    turn("cast",[(1.145,.153),(1.24,.153),(1.33,.098),(1.51,.089),
                 (1.6,.067),(3.98,.048),(4.0,.108),(4.11,.104),(4.16,.175)])
    turn("opal",[(4.155,.145),(4.44,.203),(4.57,.202)],6)
    turn("cast",[(4.56,.244),(4.616,.244),(4.77,.085),(4.85,.057),(4.91,.016)],6)
    for k in range(6):
        angle=(k+.5)*np.pi/3
        def hoop(h,r):
            x=s+r*np.cos(angle)
            v=y+r*np.sin(angle)
            return [f.pos(x+u,v+w,z+h) for u,w in rectangle(-.014,.014,-.014,.014)]
        mesh.tube("cast",[hoop(4.15,.143),hoop(4.465,.203),hoop(4.59,.209)],False)


def curb(run,stations,side,width,plaza):
    def path(s):
        # Keep the overlook within the real collision edge. Flare the low
        # curb into the shoulder instead of adding an unsupported platform.
        return width + (.42*np.clip((7-abs(s))/3,0,1) if plaza else 0)
    def inner(s):
        return -side*path(s)
    def ramp(s):
        return np.clip((s-stations[0])/1.5,0,1) if side==1 else 1
    def paving(s):
        return rectangle(*sorted((0,inner(s))),-.038,.016+.048*ramp(s))
    def border(s):
        return fillet(inner(s)-.082,inner(s)+.082,-.034,.030+.113*ramp(s),.021)
    run.sweep("slab",stations,paving)
    run.sweep("Pearl" if plaza else "formed",stations,border)


def rail(run,stations,modern,lanterns=(),overlook=False):
    """Open rail with a chamfered coping, recessed pickets and plinth."""
    m= "Pearl" if modern else "Buff"
    top=1.094 if modern else 1.024
    run.sweep(m,stations,rectangle(-.157,.157,-.04,.294))
    run.sweep(m,stations,fillet(-.18,.18,.27,.353,.026))
    run.sweep(m,stations,fillet(-.172,.172,top-.217,top,.029))
    a,b=stations[0],stations[-1]
    points=sorted([a,*lanterns,b])
    for s in points:
        lit=s in lanterns
        half=.52 if lit else .316
        run.bar(m,s-half,s+half,-.238,.238,-.428,top+.044)
        run.sweep(m,(s-half-.036,s+half+.036),fillet(-.258,.258,top+.041,top+.119,.024))
        if lit:
            lamp(run,s)
    for start,end in zip(points,points[1:]):
        a0=start+(.52 if start in lanterns else .316)
        b0=end-(.52 if end in lanterns else .316)
        # The older cast rail is broken by heavier, more frequent pilasters.
        posts=intervals(a0,b0,6.0 if modern else 3.75)
        widths=np.full(len(posts),.16 if modern else .183)
        widths[[0,-1]]=0
        if overlook and a0<0<b0:
            # The framed overlook posts replace the nearest two pilasters.
            # Align both with the ends of the full-width walk and refit
            # the picket bays to the wider supports.
            middle=np.flatnonzero(abs(posts)<5)
            assert len(middle)==2
            posts[middle]=(-4,4)
            widths[middle]=.29
        for s,post in zip(posts[1:-1],widths[1:-1]):
            if post==.29:
                run.bar(m,s-post,s+post,-.258,.258,-.522,1.16)
                run.bar("formed",s-.22,s+.22,-.273,.273,.468,1.005)
            else:
                run.bar(m,s-post,s+post,-.199,.199,.035,top+.051)
        for i,(x,y) in enumerate(zip(posts,posts[1:])):
            left=x+widths[i]
            right=y-widths[i+1]
            step=.337 if modern else .347
            w=.081 if modern else .089
            for s in intervals(left,right,step)[1:-1]:
                run.bar(m,s-w,s+w,-.113,.113,.328,top-.193,False)


def chatham(meshes,d):
    # Lamp standards centered between the nine existing piers. Their location
    # and lantern proportions are inferred, not a street lighting survey.
    piers_s=[]
    for _,points in piers("C399"):
        x=d.f.local(points)[:,0]
        piers_s.append((x.min()+x.max())*.5)
    limits=[d.a,*piers_s,d.b]
    lights=[(a+b)*.5 for a,b in zip(limits,limits[1:])]
    # One continuous sweep across C1/C2. Partition at structural bays, not
    # at X=250 where the two original clipping planes cross the balusters.
    for j,(a,b) in enumerate(zip((d.a,piers_s[4]),(piers_s[4],d.b))):
        mesh=meshes[("C1","C2")[j]]
        girders(mesh,d,a,b,6,"Oxide",1.64)
    for side in (-1,1):
        a,b=d.data[side][0,[0,-1]]
        # One continuous railing per actor. The crossing remains always loaded
        # and there is no second end pier at the splice.
        run=d.run(meshes["C1" if side==1 else "C2"],side)
        stations=d.stations(a,b,side)
        if side<0:
            stations=sorted([*stations,-7,-4,4,7])
            curb(run,stations,side,2.36,True)
        rail(run,stations,True,lights,overlook=side<0)
        # Short bearing blocks project under the deck edge at each support.
        for s in piers_s:
            # Hide the inboard ledge below the raised promenade.
            run.bar("formed",s-.32,s+.32,-.221,.221,-.57,.018 if side<0 else .089)


def us1(meshes,d,join,median):
    # FHWA Route 0001: 14 spans, longest 36.6 m. Approximate the schedule
    # between regional road limits. There were no old C320 river piers.
    for key,deck in (("C320",d),("C326",join)):
        mesh=meshes[key]
        girders(mesh,deck,deck.a,deck.b,6,"Girder",1.827)
        for side in (-1,1):
            a,b=deck.data[side][0,[0,-1]]
            run=deck.run(mesh,side)
            stations=deck.stations(a,b,side)
            if deck is d:
                # The first two metres on the southbound bank have strong
                # crossfall. Start on the supported grade with a low ramp.
                pave=stations if side<0 else [-374.,-372.5,*[s for s in stations if s>-372.475]]
                curb(run,pave,side,1.198,False)
            rail(run,stations,False)
    for s in np.linspace(d.a,join.b,15)[1:-1]:
        deck=d if s<0 else join
        mesh=meshes["C320" if s<0 else "C326"]
        f=Frame(deck.f.pos(s,deck.y(s),0)[:2],deck.f.t)
        pier(mesh,f,deck.z(s),-3.8,5.52,.81,7.43,1.827,"Buff")
    # Return each original shoulder to the adjusted US 1 edge at station
    # zero. Only the sides are connected; the through lanes stay fully open.
    run=d.run(meshes["C320"])
    for side in (-1,1):
        lo,hi=sorted((d.y(0,side),join.y(0,side)))
        run.bar("Buff",-.16,.16,lo-d.y(0),hi-d.y(0),-.438,.898)
        run.bar("formed",-.19,.19,lo-d.y(0),hi-d.y(0),.89,1.016)
    start,stop=median.a,median.b
    run=median.run(meshes["C326"])
    def profile(s):
        w=.072+(median.y(s,1)-median.y(s,-1))*.5
        return fillet(-w,w,-.182,.974,.028)
    run.sweep("formed",intervals(start,stop,1.6),profile)
    run.bar("Silver",start-.029,start+.113,-.077,.077,.49,.80)
