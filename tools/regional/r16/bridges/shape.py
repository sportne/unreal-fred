"""Bridge-specific profile sweeps. All dimensions are metres, Z up."""
from collections import defaultdict
from hashlib import sha256
import numpy as np
from profiles import PIVOT, SCALE, OUT


DEST = "/Game/World/Regional/Bridges"
FORM = "/Game/MarketSquare/Streets/3M4/MI_3M_Concrete"
STOCK = {
    "greybox": "/Game/World/WilliamPilot/Materials/MI_WP_bridge_structure_5476bf9cc469da30",
    "formed": FORM,
    "deck": "/Game/World/Regional/StreetFinish/M_R16_Deck",
    "slab": "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab",
    "cast": "/Game/Streetscape/M_Fred_LanternCast",
    "opal": "/Game/Streetscape/M_Fred_LanternOpal",
}
# Linear tints, roughness and metalness on the stock R16 formed finish.
# Color and aggregate variation, relief and roughness use the existing maps.
MIX = {
    "Pearl": (.555, .531, .486, .85, 0),
    "Buff": (.376, .299, .210, .88, 0),
    "Aged": (.315, .231, .177, .91, 0),
    "Ballast": (.128, .132, .134, .94, 0),
    "Joint": (.176, .146, .121, .9, 0),
    "Waterline": (.102, .098, .074, .85, 0),
    "Oxide": (.132, .050, .032, .62, .15),
    "Girder": (.093, .138, .144, .65, .18),
    "Iron": (.047, .051, .050, .59, .32),
    "Silver": (.32, .333, .327, .45, .52),
    "PlatformEdge": (.86, .48, .041, .78, 0),
}
MATERIALS = dict(STOCK, **{k: DEST + "/MI_Bridge_" + k for k in MIX})


def intervals(a, b, pitch):
    return np.linspace(a,b,max(1, round((b-a)/pitch))+1)


def rectangle(y0,y1,z0,z1):
    return ((y0,z0),(y1,z0),(y1,z1),(y0,z1))


def fillet(y0,y1,z0,z1,c):
    return ((y0,z0),(y1,z0),(y1,z1-c),(y1-c,z1),(y0+c,z1),(y0,z1-c))


class Mesh:
    def __init__(self, tile):
        self.tile = tile
        self.faces = defaultdict(list)
        self.kept = None

    def tube(self, mat, rings, ends=True, sides=None):
        # The ring winds CCW about the direction of travel. Elide invisible
        # ends of balusters embedded in copings and connected sections.
        rows = np.asarray(rings)
        n = rows.shape[1]
        for a,b in zip(rows,rows[1:]):
            for i in range(n) if sides is None else sides:
                j = (i+1) % n
                self.faces[mat].extend(((a[i], a[j], b[j]), (a[i], b[j], b[i])))
        if ends:
            for ring in (rows[0,::-1],rows[-1]):
                for i in range(1,n-1):
                    self.faces[mat].append((ring[0],ring[i],ring[i+1]))

    def pack(self):
        materials = {}
        if len(self.kept):
            uv = np.broadcast_to([[0,0],[1,0],[0,1]],(*self.kept.shape[:2],2))
            materials[STOCK["greybox"]] = transfer(self.kept,uv)
        for name, faces in self.faces.items():
            xyz = np.array(faces)
            local = ((xyz-PIVOT[self.tile])*SCALE).astype("<f4")
            # One continuous planar projection per principal face direction.
            # The paving uses its distinct 4.5 x 3.5 m slab module.
            normal = np.abs(np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0]))
            axes = np.array([[1,2],[0,2],[0,1]])[normal.argmax(1)]
            uv = np.take_along_axis(xyz, axes[:,None,:], axis=2)
            uv[:,:,-1] *= -1
            uv /= (4.5,3.5) if name=="slab" else 1.5
            materials[MATERIALS[name]] = transfer(local,uv)
        raw = b"".join(materials[k].tobytes() for k in sorted(materials))
        key = "Bridge_" + self.tile
        (OUT / (key+".bin")).write_bytes(raw)
        return dict(slots=[[k,len(materials[k])] for k in sorted(materials)],
                    triangles=len(raw)//96,sha=sha256(raw).hexdigest())


def transfer(local,uv):
    rows = np.zeros((*local.shape[:2],8),dtype="<f4")
    rows[:,:,:3], rows[:,:,3:5] = local, uv
    assert np.isfinite(rows).all()
    n = np.cross(local[:,1]-local[:,0], local[:,2]-local[:,0])
    assert np.linalg.norm(n,axis=1).min() > .01, local[np.linalg.norm(n,axis=1).argmin()]
    return rows


class Frame:
    """Station axis and left normal. Project only onto XY, not deck grade."""
    def __init__(self, center, tangent):
        self.xy = np.array(center)
        self.t = tangent / np.linalg.norm(tangent)
        self.n = self.t[::-1] * [-1,1]

    def local(self, xyz):
        q = xyz[:,:2] - self.xy
        return np.column_stack([q@self.t,q@self.n,xyz[:,2]])

    def pos(self,s,y,z):
        x,n = self.xy+s*self.t+y*self.n
        return np.array([x,n,z])

    def post(self,mesh,mat,s,y,levels,segments=8):
        a = np.arange(segments)*2*np.pi/segments + np.pi/segments
        mesh.tube(mat,[[self.pos(s+r*np.cos(t),y+r*np.sin(t),z) for t in a]
                       for z,r in levels])


class Run:
    """A sloping local path or structural member between two deck edges."""
    def __init__(self,mesh,frame,base=lambda s: 0,grade=lambda s: 0):
        self.m = mesh
        self.f = frame
        self.base = base
        self.z = grade

    def sweep(self, mat, stations, profile, ends=True, sides=None):
        rings = []
        for s in stations:
            yz = profile(s) if callable(profile) else profile
            y,z = self.base(s),self.z(s)
            rings.append([self.f.pos(s,y+a,z+b) for a,b in yz])
        self.m.tube(mat,rings,ends,sides)

    def bar(self,mat,a,b,l,r,lo,hi,ends=True):
        assert a<b and l<r and lo<hi
        self.sweep(mat,(a,b),rectangle(l,r,lo,hi),ends)


class Deck:
    """The two original edge polylines, indexed by longitudinal station."""
    def __init__(self,frame,edges):
        self.f = frame
        self.data = {}
        self.panels = edges
        for side in (-1,1):
            samples = frame.local(np.asarray(edges[side]).reshape(-1,3))
            samples = np.unique(samples.round(5),axis=0)
            order = samples[:,0].argsort()
            # Two different VGIN records can end a few mm apart, or overlap
            # at the splice. Keep the break without a backwards micro-segment.
            rows = []
            for point in samples[order]:
                if rows and point[0] - rows[-1][0] < .3:
                    assert np.linalg.norm(point - rows[-1]) < 1.45
                    rows[-1] = .5*(rows[-1] + point)
                else:
                    rows.append(point)
            self.data[side] = np.asarray(rows).T
        self.a = min(v[0,0] for v in self.data.values())
        self.b = max(v[0,-1] for v in self.data.values())

    def value(self,s,side,index):
        data = self.data[side]
        return np.interp(s,data[0],data[index])

    def y(self,s,side=0):
        if side:
            return self.value(s,side,1)
        return .5*(self.y(s,-1)+self.y(s,1))

    def z(self,s,side=0):
        if side:
            return self.value(s,side,2)
        return .5*(self.z(s,-1)+self.z(s,1))

    def run(self,mesh,side=0):
        return Run(mesh,self.f,lambda s:self.y(s,side),lambda s:self.z(s,side))

    def stations(self,a,b,side):
        x = self.data[side][0]
        return [a,*x[(x>a+.025)&(x<b-.025)],b]

    def shell(self,mesh,a,b,depth=.38,mat="formed"):
        # Only the underside, sides and returns are new. The original road or
        # rail deck supplies the entire upper surface and all ground collision.
        points = intervals(a,b,5.4)
        rings = []
        for s in points:
            rings.append([self.f.pos(s,self.y(s,side)-side*.07,self.z(s,side)+h)
                          for side,h in ((-1,-depth),(1,-depth),(1,-.06),(-1,-.06))])
        mesh.tube(mat,rings,False,(0,1,3))
