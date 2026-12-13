"""Greybox connections to Princess Anne and William, independent of Old Town Hall.

Heights from the public-domain December 2022 USGS scan via the 2B transfer.
Passage topology from the museum drone view, Wilson's 2022 ramp, Wiley's
2018 intersection and the owner's end photographs. Photos for local visual
comparison only. All measurements of steps, gates and planting are estimates.
"""
from square import local, np, side_grade, world, Surface

# Recover the two sides of the 2B sidewalk exactly. The walkable stair width
# between the detailed museum and the church is only about 2.31 m.
START, FINISH = 82.5, 89.5
FOOT, GOING, COUNT, BASE, RISE = 83.35, .34, 16, 16.96, .17
TOP = BASE + COUNT*RISE
DIVIDER = 57.56
CHURCH_WALL_RAIL = 58.68


class Piece(Surface):
    def __init__(self, name, kind):
        super().__init__(name)
        self.kind = kind

    def finish(self):
        return dict(name=self.name,kind=self.kind,vertices=list(self.ids),faces=self.faces,
                    collision=True,visible=True)

    def box(self,x,X,y,Y,z,Z,dx=0.,dy=0.):
        """Closed box, with an optional grade in local u or v."""
        assert x<X and y<Y and z<Z
        pts = [world(a,b,c+d) for c in (z,Z)
               for a,b,d in ((x,y,0),(X,y,dx),(X,Y,dx+dy),(x,Y,dy))]
        for face in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.polygon(*(pts[i] for i in face))

    def post(self,x,y,z,Z,w=.046):
        self.box(x-w/2,x+w/2,y-w/2,y+w/2,z,Z)


def passage(sidewalk, steps, threshold):
    """Excise the smooth 2B passage. Stair treads supply real collision."""
    a = np.array(sidewalk['vertices'])
    t = np.array(sidewalk['faces'])
    uvz = local(a)
    u,v,_ = uvz.T
    x,y,_ = uvz[t].mean(axis=1).T
    inside = (x>START)&(x<FINISH)&(y>55.30)&(y<58.80)
    assert inside.sum()==56
    index, ids = np.unique(t[~inside],return_inverse=True)
    sidewalk.update(vertices=a[index].tolist(),faces=ids.reshape(-1,3).tolist())

    def seam(x):
        indices, = np.where((abs(u-x)<.001)&(v>55.29)&(v<58.81))
        assert len(indices)==5
        return [tuple(a[i]) for i in indices[np.argsort(v[indices])]]

    def at(x,z):
        return [world(x,b,z) for b in np.linspace(55.3,58.8,5)]

    def join(mesh, one, two):
        for i in range(4):
            mesh.polygon(one[i],two[i],two[i+1],one[i+1])

    prev = seam(START)
    for i in range(COUNT):
        x = FOOT+i*GOING
        lower, upper = at(x,BASE+RISE*i), at(x,BASE+RISE*(i+1))
        join(steps,prev,lower)
        join(steps,lower,upper)
        prev = upper
    join(threshold,prev,seam(FINISH))


def church_ironwork(iron, wall):
    # Wall rail on the ramp beside the court. Its counterpart lives in the
    # original 3F rail mesh. Stop both before the crosswalk and buttress.
    posts = [55.35,56.6,57.9,59.15,60.6,62.1,63.6,65.1,66.6,68.1,69.3,70.25,71.55,72.82]
    y = CHURCH_WALL_RAIL
    for x in posts:
        z = side_grade(x,57.3)
        iron.post(x,y,z-.06,z+.89)
    for a,b in zip(posts,posts[1:]):
        z = side_grade(a,57.3)
        # Offset the beam joints by a fraction of the post width so their
        # independent end caps sit inside the iron.
        iron.box(a-.004,b+.004,y-.025,y+.025,z+.87,z+.92,side_grade(b,57.3)-z)

    # Sloping plastered masonry at the transition from ramp to cobbles.
    a,b = 76.92,77.38
    profile = [(58.08,16.33),(58.88,16.33),(58.88,19.24),(58.08,17.04)]
    ends = [[world(u,v,z) for v,z in profile] for u in (a,b)]
    wall.polygon(*ends[0][::-1])
    wall.polygon(*ends[1])
    for i in range(4):
        wall.polygon(ends[0][i-1],ends[0][i],ends[1][i],ends[1][i-1])

    # A dividing rail up the steps and transverse ironwork on the museum half.
    # Both openings on the church half remain clear. Their status and widths
    # are uncertain. Do not close the full passage or imply an unlocked gate.
    bottom,top = 83.10,88.93
    iron.box(bottom,top,DIVIDER-.028,DIVIDER+.028,BASE+.90,BASE+.96,TOP-BASE)
    for x in np.linspace(bottom,top,6):
        z = BASE+(TOP-BASE)*(x-bottom)/(top-bottom)
        iron.post(x,DIVIDER,z-.19,z+.93,.05)
    for x,z in [(bottom,BASE),(top,TOP)]:
        iron.post(x,56.51,z-.08,z+.98,.063)
        for h in (.18,.90):
            iron.box(x-.023,x+.023,56.49,DIVIDER,z+h,z+h+.045)
        for v in np.linspace(56.62,57.45,7):
            iron.post(x,v,z+.20,z+.92,.023)

    # Street-end cycle stand with the offset return visible in the owner's view.
    x = 89.53
    for v in [56.59,57.48]:
        iron.post(x,v,19.61,20.55)
    for v in [56.93,57.14]:
        iron.post(x,v,19.93,20.55,.042)
    for y,Y,h in [(56.57,56.95,20.53),(57.12,57.5,20.53),(56.91,57.16,19.91)]:
        iron.box(x-.021,x+.021,y,Y,h,h+.042)


def william(beds, iron, fence, planting, supports):
    # No changes to the Hall mesh. The support posts connect to its existing
    # canopy soffit and stand on the raised walk, clear of the lower route.
    for x in (80.387,82.813):
        supports.post(x,25.962,16.84,19.116,.055)
    # Service pocket between the existing canopy path and stair. Leave the
    # sightline along the lower bypass and the full street flight clear.
    for i in range(4):
        a = 83.15+1.68*i
        h = [17.39,17.84,18.46,19.10][i]
        beds.box(a,a+1.68,24.37,26.55,16.64-.01*i,h)
        planting.box(a+.07,a+1.61,24.48,26.46,h-.05,h+.16)
        for j in range(3):
            x = a+.34+.49*j
            planting.post(x,24.90,h+.04,h+.48+.09*((i+j)%3),.52)
    # Timber enclosure at the back of the planting bed, with grouped boards.
    for i in range(18):
        x = 83.42+.268*i
        z = 17.15+.18*int(i/3)
        fence.box(x,x+.256,25.45,25.55,z,z+1.56+.045*(i%3))
    for i in range(6):
        y = 25.55+.245*i
        fence.box(83.38,83.47,y,y+.233,17.17,18.76+.045*(i%3))
    # Offset from the flight so neither rail intersects the stair faces.
    for y in (20.53,24.19):
        iron.box(86.37,90.63,y-.027,y+.027,17.755,17.81,1.76)
        for x in np.linspace(86.42,90.58,5):
            z = 16.86+1.76*(x-86.37)/4.26
            iron.post(x,y,z-.14,z+.92)
    # Museum-side handrail near the street, visible around the upper wing.
    iron.box(90.49,90.55,24.36,27.06,19.52,19.574,dy=.40)
    for y in (24.40,25.72,26.96):
        z = 18.62+.4*(y-24.36)/2.70
        iron.post(90.52,y,z-.13,z+.93)

    # The low brick retaining beds step upward alongside William. The straight
    # northeast sidewalk at u=92 remains outside the retaining wall.
    for i in range(5):
        y = 10.4+2*i
        h = 17.59+.32*i
        beds.box(89.08,90.54,y,y+2.,16.53-.01*i,h)
        planting.box(89.22,90.34,y+.12,y+1.88,h-.025,h+.075)
        for j in range(4):
            planting.post(89.62+.35*(j%2),y+.38+.40*j,h+.04,h+.22+.065*((i+j)%3),.47)


def add_routes(records):
    meshes = [Piece(name,kind) for name,kind in [
        ('SM_ChurchPassage','blocks'),('SM_ChurchThreshold','landing'),
        ('SM_ChurchIron','rail'),('SM_ChurchBase','plaster'),
        ('SM_WilliamBeds','tiers'),('SM_WilliamRail','rail'),
        ('SM_WilliamFence','timber'),('SM_WilliamHedge','hedge'),
        ('SM_HallCanopyPosts','rail')]]
    passage(next(r for r in records if r['name']=='SM_Sidewalk'),*meshes[:2])
    church_ironwork(*meshes[2:4])
    william(*meshes[4:])
    records.extend(m.finish() for m in meshes)
