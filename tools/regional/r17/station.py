"""R17 station only. Dimensions inferred from the references in README.md.
All longitudinal distances use R16 RR. Retain the published rail surface.
The canopy skin, elevator shells and Caroline sidewalk have separate recipes.
"""
import numpy as np
import station_fittings
from alignment import RR
from profiles import panels
from shape import Deck, Run, intervals, rectangle


def station_edges(mesh):
    keep = np.ones(len(mesh.kept), dtype=bool)
    edges = {-1: [], 1: []}
    for rows, pair in panels("C315", mesh.kept):
        q = RR.local(pair)
        s, y, z = q.mean(0)
        if -334.2 < s < -213.4 and abs(y) < 7 and 16.6 < z < 16.75:
            keep[rows] = False
            # Discard overlapping transverse caps at the NARN record join.
            if abs(q[1, 0] - q[0, 0]) > 1:
                edges[np.sign(y)].append(pair)
    deck = Deck(RR, edges)
    assert -334.2 < deck.a < -333.9 and -213.5 < deck.b < -213.3
    mesh.kept = mesh.kept[keep]
    return deck, int((~keep).sum())


def crossing(mesh, collision, d):
    # VGIN_RCL 354688. Asphalt s=-230.13..-219.93 at y=0,
    # moving 9.8 mm west per metre to the left of the tracks.
    for y in (-5.97, .01, 5.99):
        for offset in (-5.61, 0, 5.61):
            s = -225.03 - .0098*y + offset
            head = d.z(s) - 1.19
            for target in (mesh, collision):
                run = Run(target, RR)
                for mat, half, bottom, top in (
                    ("Aged", .43, 10.54, 11.57),
                    ("formed", .37, 11.56, 11.7),
                    ("Buff", .307, 11.69, head-.58),
                    ("formed", .39, head-.59, head-.44),
                    ("Buff", .49, head-.45, head-.21),
                    ("Pearl", .635, head-.22, head+.12),
                ):
                    run.bar(mat, s-half, s+half, y-half, y+half, bottom, top)
        d.run(mesh).bar("Buff", -233.5, -216.5, y-.45, y+.45, -1.21, -.51)
    # Longitudinal haunches and recessed soffit panels between the crossheads.
    run = d.run(mesh)
    for y in (-3.9, -1.99, 2, 3.92):
        run.bar("formed", -233.4, -216.6, y-.18, y+.18, -.96, -.53)
    for s in (-232.7, -225.03, -217.24):
        for y in (-4.93, 4.94):
            run.bar("Iron", s-.27, s+.27, y-.12, y+.12, -.69, -.54)
            run.bar("opal", s-.22, s+.22, y-.097, y+.097, -.733, -.68)


def arcade(mesh, collision, d, centers):
    # Short open arcades under the ends. Leave the high ground in the
    # middle clear and the outer walks at both crossings unobstructed.
    for y in (-5.95, 5.96):
        for target in (mesh, collision):
            run = d.run(target)
            for s in centers:
                run.bar("Buff", s-.44, s+.44, y-.4, y+.4, -6.27, -.42)
                run.bar("Aged", s-.51, s+.51, y-.47, y+.47, -6.28, -4.85)
                run.bar("formed", s-.5, s+.5, y-.49, y+.49, -2, -1.77)
            for a, b in zip(centers, centers[1:]):
                half = (b-a)/2-.41
                mid = (a+b)/2

                def soffit(s):
                    bottom = -.93 - .98*(1-np.sqrt(max(0, 1-((s-mid)/half)**2)))
                    return rectangle(y-.375, y+.375, bottom, -.38)

                run.sweep("Buff", mid-half*np.cos(np.linspace(0,np.pi,17)), soffit)


def parapet(mesh, collision, d, side):
    # The north canopy posts are only 11 cm inside the original edge.
    # Carry the coping out on a projecting cornice. Leave tower landings.
    y = -.01 if side < 0 else .28
    run = d.run(mesh, side)
    stations = d.data[side][0]
    for mat, l, r, bottom, top in (
        ("Buff", -.16, .16, -.89, .023),
        ("formed", -.21, .21, -.89, -.76),
        ("Joint", -.17, .17, -.385, -.31),
        ("Pearl", -.235, .49 if side > 0 else .235, -.29, .055),
    ):
        run.sweep(mat, stations, rectangle(l, r, bottom, top))
    gaps = [(-238.8,-235.3)] if side < 0 else [(-306.8,-304.6)]
    for a,b in ((stations[0], gaps[0][0]), (gaps[0][1], stations[-1])):
        path = d.stations(a,b,side)
        run.sweep("formed", path, rectangle(y-.135,y+.135,.04,.294))
        run.sweep("Pearl", path, rectangle(y-.16,y+.16,.89,1.085))
        d.run(collision,side).sweep("formed", path, rectangle(y-.14,y+.14,-.21,1.085))
        for i,s in enumerate(intervals(a+.14,b-.14,.555)):
            w = .134 if i%8 == 0 else .084
            run.bar("formed",s-w,s+w,y-w,y+w,.28,.91,False)


def canopy(mesh, collision, d):
    # Keep the twelve original posts. Pick up the first and last roof ribs
    # on each side, clear of the landings and on the same line as the posts.
    ends = (-312.62, -237.62)
    stations = [ends[0], *np.arange(-303.62,-240.,12.), ends[1]]
    for y, roof in ((-4.49,20.64),(6.4,20.15)):
        for s in stations:
            foot = d.z(s)
            for target in (mesh, collision):
                run = Run(target,RR)
                run.bar("Girder",s-.105,s+.105,y-.105,y+.105,foot-.06,roof+.04)
                run.bar("Iron",s-.16,s+.16,y-.16,y+.16,foot-.04,foot+.3)
            run = Run(mesh,RR)
            run.bar("Girder",s-1.41,s+1.41,y-.092,y+.092,roof-.145,roof+.025)
            if y > 0 and s in ends:
                # Match the crossarms under the extended north eave.
                run.bar("Girder",s-.082,s+.082,3.53,6.42,roof-.229,roof-.124)
            for sign in (-1,1):
                t = np.linspace(.04,1.53,10)
                ss = s+sign*(.034+1.21*(1-np.cos(t)))
                zz = roof-1.295+1.21*np.sin(t)
                rings = []
                for x,z,u in zip(ss,zz,t):
                    rings.append([RR.pos(x-sign*r*np.cos(u),y+w,z+r*np.sin(u))
                                  for w,r in rectangle(-.065,.065,-.053,.053)])
                mesh.tube("Girder",rings[::sign],False)
    return 2*len(stations)


def ballast(run, path):
    # A single bed from slab to slab. Roll both shoulders down to a shallow
    # trough between tracks, staying above the preserved rail deck throughout.
    # Small irregular facets break up the aggregate finish at grazing angles.
    rng = np.random.default_rng(315)
    offsets = np.array([0, .54, 1.12, 1.63, 2.49, 3.34, 3.93])
    heights = np.array([.027, .048, .078, .069, .059, .071, .051])
    y = np.r_[-offsets[:0:-1], offsets]
    z = np.r_[heights[:0:-1], heights]

    def profile(s):
        if s == path[0] or s == path[-1]:
            return [(w, -.015) for w in y[::-1]]
        dy = rng.uniform(-.14, .14, len(y))
        dy[[0,-1]] = 0
        dz = rng.uniform(-.017, .017, len(y))
        return list(zip(y+dy, z+dz))[::-1]

    stations = intervals(path[0]+.12, path[-1]-.12, 1.13)
    run.sweep("Ballast", [path[0], *stations, path[-1]], profile, False, range(len(y)-1))


def platform(mesh, collision, d):
    previous = None
    for a,b,depth in ((d.a,-316,.54),(-316,-292,.47),(-292,-254,.235),
                      (-254,-234,.47),(-234,d.b,.59)):
        if previous is not None:
            # Join exactly the two underside rings used by Deck.shell.
            # Wind toward the shallower bay, where the return is exposed.
            p,q,r,t = [
                RR.pos(a,d.y(a,side)-side*.07,d.z(a,side)-h)
                for side,h in ((-1,previous),(1,previous),(1,depth),(-1,depth))]
            mesh.faces["formed"].extend(((p,q,r),(p,r,t)))
        d.shell(mesh,a,b,depth,"formed")
        previous = depth

    # Match the canopy bays where the ground rises between the arcades.
    # Estimated C315 terrain heights at the foot of each edge pier.
    for y, grades in ((-5.95,(11.94,12.69,12.78,11.91)),
                      (5.96,(12.40,13.07,13.71,13.57))):
        for i,ground in enumerate(grades):
            s = -291.62 + 12*i
            head = d.z(s)-.235
            for target in (mesh,collision):
                run = Run(target,RR)
                for mat,w,h,lo,hi in (
                    ("Aged",.49,.435,ground-.65,ground+.35),
                    ("Buff",.38,.35,ground+.33,head-.39),
                    ("formed",.46,.40,head-.42,head-.22),
                    ("Buff",.64,.45,head-.24,head+.05),
                ):
                    run.bar(mat,s-w,s+w,y-h,y+h,lo,hi)


def build(mesh, collision):
    d, removed = station_edges(mesh)
    platform(mesh, collision, d)
    crossing(mesh, collision, d)
    arcade(mesh, collision, d, (-315,-308,-301,-294))
    arcade(mesh, collision, d, (-252,-246,-240,-234))
    posts = canopy(mesh, collision, d)
    station_fittings.roof(mesh)
    station_fittings.access(mesh, collision)
    run = d.run(mesh)
    path = sorted(set(np.concatenate([v[0] for v in d.data.values()]).round(2)))
    path = [s for i,s in enumerate(path) if not i or s-path[i-1]>.05]
    ballast(run, path)
    for side in (-1,1):
        parapet(mesh,collision,d,side)
        c = side*2.48
        # Keep the two long sleeper faces visible. Only the bottom is buried.
        tie = rectangle(c-1.24,c+1.24,.014,.129)
        for s in np.arange(d.a+.31,d.b-.2,.686):
            run.sweep("Iron",(s-.107,s+.107),tie,True,(1,2,3))
        for y in (c-.754,c+.754):
            run.sweep("Iron",path,rectangle(y-.049,y+.049,.12,.25))
            run.sweep("Silver",path,rectangle(y-.038,y+.038,.246,.301))
        run.sweep("slab",path,rectangle(*sorted((side*3.91,side*6.32)),-.04,.074))
        station_fittings.warning_course(run,path,side)
    return dict(removed=removed, piers=9, platform_piers=8, canopy_posts=posts, arch_bays=12)
