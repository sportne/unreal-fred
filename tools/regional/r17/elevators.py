"""Desktop transfer of VGIN 2316714 and 2316724 for elevators_ue.py.

Local metres, NAVD88. Projected onto the R16 rail frame from installed BL
batch 0197 (up to 5 cm of skew squared off). Retain the adjoining low wing.
STV's 2024 project photographs inform the brick, grouped dark transoms,
louvers and pierced cream parapet. Original geometry only. Opening layouts,
door furniture and awnings are estimates. These are closed exterior doors.
"""
from hashlib import sha256
import json
from check import ROOT, RR, SCALE, np
from shape import Mesh, Run, transfer

OUT = ROOT / "Saved/R17Elevators"
PIVOT = np.array([287., -790., 13.])
KIT = "/Game/MarketSquare/Exteriors_3L1/MI_3L_"
BRIDGE = "/Game/World/Regional/Bridges/MI_Bridge_"
MATS = dict(
    brick="/Game/Fredericksburg/Library/Masonry/CarolineBrick/M_BrickField",
    limestone=KIT+"Ivory", metal=BRIDGE+"Silver", green=BRIDGE+"Girder",
    black=BRIDGE+"Iron", glass="/Game/Fredericksburg/Library/Materials/MI_DarkGlass",
    slab="/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab",
    solid=KIT+"Stone",
)
# ID: west, east, platform face, street face, elevator centre, two thresholds,
# roof. The ground thresholds clear the high corner of each sloping apron.
SITES = {
    2316714: (-308.29, -298.84, 9.60, 16.78, -305.70, 16.75, 11.96, 24.272),
    2316724: (-239.16, -234.15, -9.59, -13.33, -236.84, 16.72, 11.86, 21.854),
}


class Face:
    """Right, into the wall, up. Coordinates measured from the outside face."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.a = np.asarray(a)
        axis = np.subtract(b, a)
        self.w = np.linalg.norm(axis)
        self.t = axis / self.w
        self.n = [-self.t[1], self.t[0]]
        self.b = Run(mesh, self).bar

    def pos(self, x, d, z):
        return RR.pos(*(self.a + x*self.t + np.multiply(d, self.n)), z)

    def wall(self, mat, top, openings):
        # One exterior skin, partitioned around the actual openings.
        def panel(x0, x1, z0, z1):
            assert x0 < x1 and z0 < z1
            a, b, c, d = [self.pos(x, 0, z) for x, z in
                          ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
            self.mesh.faces[mat].extend([(a,b,c),(a,c,d)])
            self.mesh.faces["solid"].extend([(a,b,c),(a,c,d)])

        start = 0
        for a, b, lo, hi, depth in sorted(openings):
            panel(start, a, 10.48, top)
            panel(a, b, 10.48, lo)
            panel(a, b, hi, top)
            # A recessed stop at each opening, including the closed leaves.
            self.b("solid", a, b, depth, depth+.07, lo, hi)
            for x, y in ((a-.08,a), (b,b+.08)):
                self.b("solid", x,y, .001,depth, lo,hi)
            for z, t in ((hi,hi+.08), (lo-.08,lo)):
                self.b("solid", a,b, .001,depth, z,t)
            start = b
        panel(start, self.w, 10.48, top)

    def light(self, x, width, z, height, panes, louver=False):
        # Multi-light, recessed industrial glazing or machine-room grille.
        a, b = x-width/2, x+width/2
        h = z+height
        for l, r in ((a-.035,a+.068), (b-.068,b+.035)):
            self.b("green", l,r, -.024,.209,z,h)
        for lo, hi in ((z,z+.071),(h-.071,h)):
            self.b("green", a+.06,b-.06, -.021,.21,lo,hi)
        self.b("black" if louver else "glass", a,b,.164,.20,z+.04,h-.04)
        if louver:
            for t in np.arange(z+.092, h-.074, .103):
                Run(self.mesh,self).sweep("metal", (a+.05,b-.05),
                                          ((.005,t),(.17,t+.057),(.17,t+.083),(.005,t+.026)))
        else:
            for s in np.linspace(a,b,panes+1)[1:-1]:
                self.b("green", s-.032,s+.032, .052,.168,z+.053,h-.053)
            self.b("green", a+.061,b-.061, .063,.171,h-.494,h-.443)
            self.b("limestone", a-.087,b+.087, -.096,.187,z-.103,z)
        return a,b,z,h,.164

    def apron(self, x, z, north):
        # Slope to within 5.5 cm of the samples from C315 at the outside edge.
        # The threshold stays level across the full width of the door.
        ends = (11.93,11.78) if north else (11.86,11.72)
        for mat in ("slab","solid"):
            rings = []
            for u, v in zip((x-1.21,x+1.21), ends):
                rings.append([self.pos(u,d,h) for d,h in
                              ((-1.64,z-.36),(.02,z-.36),(.02,z-.005),(-1.64,v))])
            self.mesh.tube(mat, rings)

    def door(self, x, z, upper, north):
        b = self.b
        # Returns, reveal beads, steel inset frame, dark perimeter gasket.
        for s in (-1,1):
            def pair(l, r):
                return sorted((x+s*l, x+s*r))
            b("limestone", *pair(.838,1.022), -.069,.292,z-.19,z+2.962)
            b("green", *pair(.733,.854), .078,.316,z,z+2.896)
            b("metal", *pair(.659,.74), .206,.318,z,z+2.278)
            b("black", *pair(.715,.732), .195,.213,z,z+2.264)
            b("metal", *pair(.009,.646), .281,.311,z+.022,z+2.202)
            b("green", *pair(.158,.183), .276,.284,z+.167,z+2.118)
            b("black", *pair(.026,.643), .277,.284,z+.086,z+.103)
        b("black", x-.728,x+.728, .313,.351,z,z+2.271)
        b("metal", x-.725,x+.725, .202,.324,z+2.214,z+2.31)
        b("green", x-.755,x+.755, .072,.319,z+2.297,z+2.493)
        b("glass", x-.743,x+.743, .177,.32,z+2.476,z+2.886)
        for i in (-.38,0,.38):
            b("green", x+i-.021,x+i+.021, .102,.189,z+2.482,z+2.888)
        b("green", x-.825,x+.825, .069,.304,z+2.828,z+2.893)
        b("limestone", x-1.083,x+1.083, -.099,.331,z+2.88,z+3.075)
        b("metal", x-.85,x+.85, -.033,.286,z-.062,z+.014)
        for d in (.135,.179):
            b("black", x-.682,x+.682,d,d+.013,z+.011,z+.016)
        # Direction indicators and call station, pointing toward the other floor.
        for center, depth, y, w, h in ((x,.072,2.392,.21,.076),(x+.931,-.069,1.13,.065,.162)):
            b("metal", center-w,center+w,depth-.027,depth+.009,z+y-h,z+y+h)
            b("black", center-w+.011,center+w-.011,depth-.034,depth-.026,z+y-h+.011,z+y+h-.011)
            sign = -1 if upper else 1
            for i in range(5):
                width = .009*(5-i)
                mid = y+(i-2)*sign*.014
                b("limestone",center-width,center+width,depth-.04,depth-.033,
                  z+mid-.007,z+mid+.007)
        if upper:
            if north:
                # The existing platform canopy stops just short of the landing.
                b("green", x-1.204,x+1.204,-1.65,.044,20.061,20.49)
                b("metal", x-1.246,x+1.246,-1.66,.057,20.488,20.555)
                b("solid", x-1.21,x+1.21,-1.65,.027,20.061,20.555)
        else:
            self.apron(x,z,north)
            for s in (-1,1):
                c = x+s*.974
                Run(self.mesh,self).sweep("green",(c-.05,c+.05),(
                    (-1.061,z+3.124),(.012,z+2.613),(.012,z+2.731),(-1.061,z+3.242)))
                b("green", c-.044,c+.044,-1.226,.04,z+3.085,z+3.226)
            b("green",x-1.317,x+1.317,-1.266,.044,z+3.162,z+3.285)
            b("metal",x-1.341,x+1.341,-1.284,.055,z+3.28,z+3.326)
            b("solid",x-1.317,x+1.317,-1.266,.044,z+3.162,z+3.326)
        return x-.85,x+.85,z,z+2.891,.281


def build(mesh, identity):
    west,east,y1,y2,x,upper,lower,roof = SITES[identity]
    south,north = sorted((y1,y2))
    large = identity==2316714
    corners = [(west,south),(east,south),(east,north),(west,north)]
    for i,(a,b) in enumerate(zip(corners, corners[1:]+corners[:1])):
        f = Face(mesh,a,b)
        holes = []
        if i%2==0:
            platform = a[1]==y1
            u = abs(x-a[0])
            holes.append(f.door(u,upper if platform else lower,platform,large))
            if large:
                if platform:
                    holes.append(f.light(6.36,3.16,upper+.461,2.41,5))
                else:
                    holes.append(f.light(4.31,1.28,lower+.49,2.31,2))
        else:
            if large:
                for c in (1.86,5.32):
                    holes.append(f.light(c,2.17,upper+.346,2.531,3))
            else:
                holes.append(f.light(f.w/2,.982,roof-2.161,.903,0,True))
        if large and i%2==0:
            # Vent is above the door bay. Give it its own cut in the upper wall.
            f.wall("brick",20.898,holes)
            for c in (2.38,7.07):
                f.light(c,1.034,21.54,1.128,0,True)
            for l,r,lo,hi in ((0,f.w,20.898,21.54),(0,f.w,22.668,roof-.76),
                              (0,1.863,21.54,22.668),(2.897,6.553,21.54,22.668),
                              (7.587,f.w,21.54,22.668)):
                f.b("brick",l,r,0,.224,lo,hi)
            f.b("solid",0,f.w,.01,.228,20.898,roof-.76)
        else:
            f.wall("brick",roof-.76,holes)
        if large:
            extra = .055 if i%2==0 else -.055
            f.b("limestone", -extra,f.w+extra,-.055,.028,16.193,16.372)
        # Recessed parapet panels and regular vertical piers over a projecting cornice.
        f.b("limestone",-.13,.325,-.13,.317,roof-.39,roof+.166)
        for c in np.linspace(.47,f.w-.47,round((f.w-.94)/.244)+1):
            f.b("limestone",c-.056,c+.056,-.105,.092,roof-.415,roof+.083)
    run = Run(mesh,RR)
    for mat,w,z,t in (("limestone",.074,-.819,-.65),("limestone",.163,-.65,-.571),
                      ("limestone",.252,-.571,-.438),("limestone",.123,-.438,-.368),
                      ("black",-.065,-.368,0),("solid",.135,-.821,.132)):
        run.bar(mat,west-w,east+w,south-w,north+w,roof+z,roof+t)
    for j,(a,b) in enumerate(zip(corners,corners[1:]+corners[:1])):
        f = Face(mesh,a,b)
        f.b("limestone",.318,f.w-.308,-.126,.123,roof-.031,roof+.077)


def export():
    mesh = Mesh("elevators")
    for identity in SITES:
        build(mesh,identity)
    OUT.mkdir(parents=True,exist_ok=True)
    desc = {}
    assert mesh.faces.keys()==MATS.keys()
    for name, rows in sorted(mesh.faces.items()):
        xyz = np.array(rows)
        local = xyz-PIVOT
        p = RR.local(xyz.reshape(-1,3)).reshape(xyz.shape)
        n = abs(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]))
        axes = np.array([[1,2],[0,2],[0,1]])[n.argmax(1)]
        uv = np.take_along_axis(p,axes[:,None,:],axis=2)
        uv[:,:,-1] *= -1
        uv /= (2.532,2.448) if name=="brick" else (4.5,3.5) if name=="slab" else 1.5
        raw = transfer(local*SCALE,uv)
        raw[:,:,5:7] = local[:,:,:2]
        (OUT/(name+".bin")).write_bytes(raw.tobytes())
        desc[name] = [MATS[name],len(rows),sha256(raw.tobytes()).hexdigest()]
    (OUT/"manifest.json").write_text(json.dumps(desc,indent=2))
    print({k:d[1] for k,d in desc.items()})


if __name__ == "__main__":
    export()
