"""Market Square 3G exterior proxies, in the local metre frame of square.py.

2022 USGS / VGIN source shells retain their placement and collision. Positions
of lamps and signs follow Wiley's 2018 reverse view and the January 2026 ARB
packet aerial. The tree rows and service elevations follow Wilson's Oct 2022
views, the museum overview and the June 2026 Free Press photographs. These
were local visual references only. All shapes are original estimates, with no
photographs, exhibition graphics or lettering embedded in the meshes.

The UE importer reads the material and mesh contract without NumPy.
"""
from math import cos, pi, sin
from random import Random


PALETTE = {
    "plaster": (.695, .681, .617), "timber": (.16, .102, .062),
    "hedge": (.077, .159, .043), "leaf": (.164, .263, .064),
    "glass": (.047, .097, .117), "masonry": (.29, .113, .073),
}
RECORDS = {
    "SM_MarketTrunks": "timber", "SM_MarketCrowns": "hedge",
    "SM_MarketSunLeaves": "leaf", "SM_MarketAlleyLamps": "rail",
    "SM_MarketLanternGlass": "plaster", "SM_MarketBenches": "rail",
    "SM_MarketBins": "rail", "SM_MarketLecterns": "rail",
    "SM_MarketLecternPanels": "glass", "SM_MarketContextTrim": "plaster",
    "SM_MarketContextOpenings": "glass", "SM_MarketContextIron": "rail",
    "SM_MarketContextStack": "masonry", "SM_MarketContextPlant": "blocks",
}
VISUAL_ONLY = {"SM_MarketCrowns", "SM_MarketSunLeaves", "SM_MarketLanternGlass"}
WALL_COLORS = {
    "SM_Church_Hall": "plaster", "SM_Church_Annex": "plaster",
    "SM_Church_West": "plaster", "SM_Alley_South_Gable": "masonry",
    "SM_Alley_South_Low": "tiers", "SM_Caroline_01": "tiers",
    "SM_William_04_Rear": "masonry", "SM_William_05": "tiers",
    "SM_William_06": "masonry", "SM_William_West_Rear": "plaster",
    "SM_William_West": "tiers",
}


class Batch:
    """One material and one collision policy per mesh, retaining prop families."""
    def __init__(self, name, transform):
        self.name = name
        self.xyz = transform
        self.vertices = []
        self.faces = []

    def shell(self, loops):
        # Keep separate solids topologically distinct even where posts meet.
        rings = []
        for loop in loops:
            first = len(self.vertices)
            self.vertices.extend(self.xyz(*p) for p in loop)
            rings.append(list(range(first, first+len(loop))))
        for end in (rings[0][::-1], rings[-1]):
            self.faces.extend([end[0], end[i-1], end[i]] for i in range(2, len(end)))
        for lo, hi in zip(rings, rings[1:]):
            assert len(lo) == len(hi)
            for i in range(len(lo)):
                self.faces += [[lo[i-1], lo[i], hi[i]], [lo[i-1], hi[i], hi[i-1]]]

    def box(self, x, X, y, Y, z, Z, slope=0.):
        assert x < X and y < Y and z < Z
        self.shell([[(x,y,h), (X,y,h+slope), (X,Y,h+slope), (x,Y,h)] for h in (z,Z)])

    def taper(self, profile, sides=8):
        """A z-ordered chain of circular sections with optional lean."""
        angles = [2*pi*i/sides for i in range(sides)]
        self.shell([[(x+r*cos(a), y+r*sin(a), z) for a in angles] for x,y,z,r in profile])

    def finish(self):
        return dict(name=self.name, kind=RECORDS[self.name], vertices=self.vertices,
                    faces=self.faces, visible=True, collision=self.name not in VISUAL_ONLY)


def trees(site, batches):
    """Eight provisional broadleaf trees, two tones and open branching at eye level."""
    trunk, shade, sun = [batches[k] for k in ("Trunks", "Crowns", "SunLeaves")]
    rng = Random(313)
    rand = rng.uniform

    def lobe(mesh, x, y, z, rx, ry, rz):
        # Small, irregular polygonal crowns leave gaps for shafts of light.
        angle = rand(0, 2*pi)
        loops = []
        for level, scale in [(-.93, .38), (-.37, .94), (.34, 1.), (.92, .42)]:
            angle += .21
            loop = []
            for i in range(7):
                a = angle + i*2*pi/7
                r = scale*rand(.88, 1.11)
                loop.append((x+rx*r*cos(a), y+ry*r*sin(a), z+rz*(level+rand(-.06,.06))))
            loops.append(loop)
        mesh.shell(loops)

    for column, sizes in [(0, (1., .88, 1.06, .91)), (-1, (.96, 1.1, 1., .83))]:
        y = site.COL_CENTERS[column]
        for x, scale in zip(site.ROW_CENTERS, sizes):
            z = site.court_grade(x, y)
            fork = (x+rand(-.1,.1), y+rand(-.1,.1), z+rand(1.95,2.3))
            crown = (x+rand(-.25,.25), y+rand(-.25,.25), z+2.2+2.58*scale)
            trunk.taper([(x,y,z-.09,.141), (x,y,z+.27,.103), (*fork,.08), (*crown,.036)])
            lobe(shade if rng.random() < .45 else sun, *crown, 1.4*scale, 1.27*scale, 1.56*scale)
            rotation = rand(0,2*pi)
            for j in range(6):
                a = rotation + j*2*pi/6 + rand(-.23,.23)
                d = rand(.86,1.43)*scale
                tip = (x+d*cos(a), y+d*sin(a), z+2.22+scale*rand(1.04,2.07))
                trunk.taper([(*fork,.046), (*tip,.021)], 5)
                lobe(sun if rng.random() < .42 else shade, *tip, rand(.75,1.13)*scale,
                     rand(.71,1.12)*scale, rand(.79,1.08)*scale)


def fixtures(site, batches):
    """Estimates from the reverse view. Keep the central third of the entry clear."""
    lamps, panes, seat, bins, signs, faces = [batches[k] for k in
        ("AlleyLamps", "LanternGlass", "Benches", "Bins", "Lecterns", "LecternPanels")]
    extra = [(site.ROW_CENTERS[0]-.65, site.COL_CENTERS[i]+dy) for i, dy in [(1,-.65),(5,.65)]]
    street = (90.83,59.02)
    extra.append(street)
    for x,y in [*extra, *site.LAMPS]:
        z = 19.79 if (x,y)==street else site.court_grade(x, y)
        if (x,y) in extra:
            lamps.taper([(x,y,z+h,r) for h,r in
                         [(-.05,.18),(.10,.18),(.15,.13),(.52,.10),(.60,.065),
                          (2.90,.05),(3.,.17),(3.36,.23),(3.52,.065),(3.60,.04)]])
        # Light-colored panes over the tapered core, with the black ribs left visible.
        for i in range(8):
            def endpoints(h):
                r = .175+h/6
                a,b = i*pi/4, (i+1)*pi/4
                return [(x+r*((1-t)*cos(a)+t*cos(b)), y+r*((1-t)*sin(a)+t*sin(b)), z+3+h)
                        for t in (.09,.91)]
            v = len(panes.vertices)
            panes.vertices.extend(site.world(*p) for p in endpoints(.03)+endpoints(.33))
            panes.faces.extend([[v,v+1,v+3],[v,v+3,v+2]])
    for y,offset in [(34.59, 1.36), (52.81, -1.36)]:
        z = site.court_grade(56.,y)
        seat.box(55.77,56.25,y-.94,y+.94,z+.37,z+.44)
        for k in range(3):
            h = z+.49+.124*k
            seat.box(55.75,55.81,y-.94,y+.94,h,h+.09)
        for c in (y-.85, y+.85):
            seat.box(55.77,55.84,c-.025,c+.025,z-.08,z+.86)
            seat.box(56.12,56.19,c-.025,c+.025,z-.08,z+.64)
            seat.box(55.78,56.22,c-.039,c+.039,z+.61,z+.66)
        b = y+offset
        z = site.court_grade(56., b)
        bins.taper([(56.,b,z+h,r) for h,r in
                    [(-.06,.222),(.66,.289),(.67,.31),(.73,.31),(.735,.22)]], 12)
    for y in (39.12, 48.28):
        z = site.court_grade(55.75, y)
        for c in (y-.434, y+.434):
            signs.box(55.70,55.78,c-.032,c+.032,z-.09,z+.898)
        signs.box(55.46,56.04,y-.553,y+.553,z+.787,z+.847,.235)
        faces.box(55.50,56.,y-.51,y+.51,z+.856,z+.873,.235*.50/.58)


def context(batches):
    """Small additions to the actual stepped 2B roofs and matching wall planes.

    All elevations are in NAVD88. Use inherited shell boundaries here, including
    their slight skews, so the openings meet the existing walls in oblique views.
    """
    trim, glass, iron, brick, plant = [batches["Context"+kind] for kind in
                                      ("Trim", "Openings", "Iron", "Stack", "Plant")]

    def window(x, y, z, sign, w=.9, h=1.45):
        # sign is the direction away from the wall along v.
        def relief(batch, dx, width, bottom, height, depth):
            a,b = sorted((y-sign*.03,y+sign*depth))
            batch.box(x+dx-width/2, x+dx+width/2, a,b,z+bottom,z+bottom+height)
        relief(trim,0,w+.148,-.08,h+.16,.052)
        relief(glass,0,w,0,h,.062)
        relief(trim,0,w+.22,-.11,.092,.135)
        relief(trim,0,w+.03,h*.48,.055,.074)

    # St. George's annex. A raised base closes the sliver at the foot of the
    # inherited wall, outside the ramp and its new handrail. Keep a long step
    # between the two eaves. The existing church model already has its spire.
    trim.box(54.95,77.61,58.79,59.54,13.8,17.11)
    trim.box(54.95,70.66,58.83,59.09,22.53,22.76)
    trim.box(70.81,77.60,59.30,59.57,21.74,21.95)
    trim.box(77.69,90.31,58.575,58.87,22.18,22.39)
    for x in (56.23,59.29,62.35,65.41,68.47):
        for z in (17.66,20.30):
            window(x,59.,z,-1,.92,1.56)
    for x in (72.10,74.15,76.18):
        window(x,59.47,18.92,-1,.83,1.49)
    for x in (79.32,83.15,87.33):
        window(x,58.76,20.03,-1,.89,1.58)
    for x,y,z,Z in [(55.16,58.9,17.07,22.63),(70.39,58.9,17.04,22.68),
                    (77.30,59.37,17.08,21.88),(89.97,58.66,19.27,22.32)]:
        iron.box(x-.041,x+.041,y-.054,y+.107,z,Z)
    # Princess Anne gable and chimney, visible above the street barrier.
    trim.box(80.26,81.03,62.61,63.18,24.4,26.74)
    trim.box(80.21,81.08,62.56,63.23,26.69,26.83)
    glass.box(90.26,90.31,61.75,62.86,19.20,22.06)
    trim.box(90.23,90.38,61.63,62.98,22.03,22.19)
    glass.box(90.25,90.32,59.45,60.31,20.45,21.89)

    # Looking back to Caroline, the square sees the eave of the gabled
    # neighbor and the smaller windows on the lower adjoining return.
    brick.box(45.99,46.89,51.67,52.40,21.70,23.34)
    brick.box(45.92,46.96,51.61,52.46,23.30,23.47)
    iron.box(50.31,50.53,44.58,52.71,18.69,18.86)
    iron.box(50.39,50.51,44.80,44.90,13.75,18.72)
    iron.box(50.32,50.44,52.46,52.56,13.97,18.72)
    iron.box(50.34,50.46,46.00,47.52,13.87,16.96)
    glass.box(50.43,50.48,46.11,47.41,16.41,16.86)
    iron.box(50.34,50.49,45.92,47.60,16.96,17.08)
    for y in (49.,50.6):
        glass.box(50.32,50.415,y-.39,y+.39,15.71,16.70)
        trim.box(50.29,50.49,y-.45,y+.45,15.61,15.73)
    for y in (53.9,56.03,58.19):
        edge = 50.338-.0117*(y-52.7)
        trim.box(edge-.04,edge+.035,y-.53,y+.53,16.79,18.34)
        glass.box(edge-.01,edge+.052,y-.46,y+.46,16.88,18.25)
        trim.box(edge-.01,edge+.064,y-.485,y+.485,17.49,17.55)
        iron.box(edge-.03,edge+.031,y-.40,y+.40,14.18,14.95)
    # Downspouts and wall lamps on the low south wall of the alley.
    iron.box(9.39,42.57,44.49,44.7,16.19,16.34)
    for x in (12.3,26.2,41.9):
        iron.box(x-.052,x+.052,44.49,44.63,11.65,16.25)
    for x in (16.80,23.47,30.14,36.81):
        iron.box(x-.05,x+.05,44.21,44.64,15.96,16.04)
        iron.taper([(x,44.23,15.82,.18),(x,44.23,16.01,.057)])
        trim.taper([(x,44.23,15.72,.086),(x,44.23,15.83,.124)])

    # William service backs. Reuse the four different inherited roof heights.
    for x,X,y,z in [(46.7,53.5,26.34,20.60),(53.5,61.3,26.35,21.85),
                    (61.3,68.4,26.36,22.06),(68.4,74.33,26.37,20.52)]:
        pitch = -.161*(X-x) if x==68.4 else 0.
        trim.box(x,X,y-.05,y+.125,z-.17,z+.035,pitch)
        iron.box(x+.22,x+.31,y-.03,y+.105,14.,z-.06)
        if x<68.4:
            for i in (1,2,3):
                window(x+i*(X-x)/4,y,z-2.35,1,.82,1.31)
            glass.box(x+1.91,x+3.,y-.07,y+.061,14.,17.36)
            trim.box(x+1.8,x+3.12,y-.03,y+.148,17.32,17.47)
            plant.box(X-2.33,X-.84,y-1.98,y-.57,z+.04,z+.84)
            iron.box(X-2.22,X-.95,y-.62,y-.54,z+.39,z+.72)
    trim.box(68.46,74.29,26.36,26.48,18.80,19.10,-.71)
    glass.box(71.67,72.97,26.34,26.50,15.45,18.15)
    brick.box(72.98,74.31,26.30,26.53,15.44,19.67,-.21)
    brick.box(74.23,74.55,24.58,26.50,15.46,19.49)
    trim.box(73.12,74.26,26.50,26.58,18.37,19.21,-.18)
    trim.box(74.25,74.61,24.51,26.57,19.40,19.58)


def dress(source):
    import square as site
    assert WALL_COLORS.keys() <= source.keys()
    batches = {name.removeprefix("SM_Market"): Batch(name, site.world) for name in RECORDS}
    trees(site, batches)
    fixtures(site, batches)
    context(batches)
    return [m.finish() for m in batches.values()]
