"""Caroline underpass. Generate both plans from the uncut terrain and CityBlocks
readbacks. See grade_ue.py. Coordinates follow the R16 rail frame in metres.
"""
from collections import defaultdict
from hashlib import sha256
import json
from check import ROOT, SCALE, PIVOT, RR, np, sh, heights

OUT = ROOT / "Saved/R17Grade"
BANK = ROOT / "Saved/R17Bank"
# At the piers the asphalt seam runs along s + .0089*y = -219.934.
# The wings taper back to the ends of the existing brick approaches.
END, ROOT_Y, FACE = 15.7, 6.1, -216.55
CURB, BRICK, SLAB, SOD = 1, 3, 4, 5


def wing(y):
    return FACE - max(0, abs(y)-ROOT_Y)*(.14 if y < 0 else .17)


def split(poly, distance):
    d = [distance(*p[:2]) for p in poly]
    if min(d) >= 0 or max(d) <= 0:
        return [poly]
    sides = [[], []]
    for i, b in enumerate(poly):
        a = poly[i-1]
        if d[i-1] * d[i] < 0:
            pt = a + d[i-1] / (d[i-1]-d[i]) * (b-a)
            for side in sides:
                side.append(pt)
        if d[i] <= 0:
            sides[0].append(b)
        if d[i] >= 0:
            sides[1].append(b)
    return [np.array(side) for side in sides]


def lower(s, y, z):
    # Preserve every toe height and both outer section boundaries. The edge
    # strip catches the small height difference between walk and carriageway.
    u = s + .0089*y + 219.934
    weight = np.clip(min((u-.004)/.18, (END-abs(y))/3.2,
                         (wing(y)+.46-s)/.19), 0, 1)
    target = 11.218 + .012*u + .034*max(0,abs(y)-9)
    return z + weight*(target-z)


class Cut:
    def __init__(self, folder, name):
        self.folder = folder
        spec = json.loads((folder / f"input/{name}.json").read_bytes())
        n = spec["uv_count"]
        # C315 terrain stores physical elevation. The CityBlocks surface
        # stores height relative to the game's 10 m datum.
        self.pivot = (PIVOT["C315"] if name == "C315" else
                      np.array(spec["origin_cm"])/SCALE + [0,0,10])
        self.data = (folder / f"input/{name}.bin").read_bytes()
        raw = np.frombuffer(self.data, "<f4").reshape(-1,19+6*n)
        self.slots = raw[:,0].view("<i4")
        xyz = raw[:,1:10].reshape(-1,3)/SCALE + self.pivot
        self.local = RR.local(xyz).reshape(-1,3,3)
        self.uv = raw[:,19:].reshape(-1,n,3,2).transpose(0,2,1,3).reshape(-1,3,2*n)
        self.drop = []
        self.add = defaultdict(list)

    def encode(self, slot, tri):
        pos = np.array([(RR.pos(*p[:3])-self.pivot)*SCALE for p in tri])
        pos = pos.astype("<f4").astype(float)
        normal = np.cross(pos[2]-pos[0], pos[1]-pos[0])
        assert np.linalg.norm(normal)>0, tri
        normal /= np.linalg.norm(normal)
        uv = tri[:,3:].reshape(3,-1,2).transpose(1,0,2)
        self.add[slot].append(np.r_[pos.flatten(),np.tile(normal,3),uv.flatten()].tolist())
        return normal[2]

    def cut(self, overlay=False):
        x,y = self.local[:,:,0], self.local[:,:,1]
        ids = np.where((x.max(1)>-220.3)&(x.min(1)<(FACE+.32 if overlay else -208))&
                       (y.max(1)>-END)&(y.min(1)<END))[0]
        for i in ids.tolist():
            k = int(self.slots[i])
            assert k in ((0,3) if overlay else (0,))
            pieces = [np.column_stack([self.local[i], self.uv[i]])]
            for v in [-END, -ROOT_Y, ROOT_Y, END]:
                pieces = [q for p in pieces for q in split(p, lambda s,y: y-v)]
            retained = []
            removed = False
            for p in pieces:
                if abs(p[:,1].mean()) >= END:
                    retained.append((k,p))
                    continue
                if overlay:
                    for q in split(p,lambda s,y: s-wing(y)-.21):
                        s,y = q.mean(0)[:2]
                        if s < wing(y)+.21:
                            removed = True
                        else:
                            retained.append((k,q))
                    continue
                removed = True
                parts = [p]
                for border in (lambda s,y: s+.0089*y+219.75,
                               lambda s,y: s-wing(y), lambda s,y: s-wing(y)-.27,
                               lambda s,y: s-wing(y)-.46, lambda s,y: s+208,
                               lambda s,y: abs(y)-7.17,
                               lambda s,y: abs(y)-12.5, lambda s,y: abs(y)-9):
                    parts = [r for q in parts for r in split(q,border)]
                for q in parts:
                    s,y = q.mean(0)[:2]
                    q[:,2] = [lower(*v[:3]) for v in q]
                    if s < wing(y):
                        material = CURB if s+.0089*y < -219.75 else BRICK
                        if material == BRICK:
                            world = np.array([RR.pos(*v[:3])[:2] for v in q])
                            uv = world @ np.array([[-1.,2.],[2.,1.]])/(np.sqrt(5)*2.4)
                        else:
                            uv = q[:,[1,0]]/1.5
                        q[:,3:] = uv-np.rint(uv.mean(0))
                    elif s< -208 and abs(y)<7.17:
                        material = SOD
                        q[:,3:] = q[:,:2]/4
                    else:
                        material = 0
                    retained.append((material,q))
            if removed:
                self.drop.append(i)
                for slot,q in retained:
                    for j in range(2,len(q)):
                        up = self.encode(slot,q[[0,j-1,j]])
                        assert up > 0

    def faces(self, k):
        xyz = np.array(self.add[k])[:,:9].reshape(-1,3)/SCALE+self.pivot
        return RR.local(xyz).reshape(-1,3,3)

    def save(self):
        plan = dict(source=sha256(self.data).hexdigest(),drop=self.drop,add=self.add)
        (self.folder/"plan.json").write_text(json.dumps(plan))
        print(self.folder.name,len(self.drop),"removed, added", {k:len(v) for k,v in self.add.items()})

def abutment(cut):
    """Estimated blind arches at the crosshead rhythm, battered wing ends."""
    def quad(slot, pts, outward):
        p = np.array(pts)
        n = np.cross(p[1]-p[0],p[2]-p[0])
        if n@outward < 0:
            p = p[::-1]
        # Unwrap each return in the plane of the face.
        axis = np.argmax(np.abs(outward))
        uv = np.delete(p, axis, axis=1) / ([4.5,3.5] if slot == SLAB else [1.75,1.75])
        uv -= np.rint(uv.mean(0))
        q = np.column_stack([p,uv])
        for tri in ([0,1,2],[0,2,3]):
            cut.encode(slot,q[tri])

    def band(slot, a,b, left,right, low,high, ends=(True,True)):
        # Linear sweeps along Caroline, values at the two end sections.
        rings = []
        for i,y in enumerate([a,b]):
            l,r,z,t = [np.broadcast_to(v,2)[i] for v in (left,right,low,high)]
            assert l < r and z < t
            rings.append([(l,y,z),(r,y,z),(r,y,t),(l,y,t)])
        u,v = rings
        if ends[0]:
            quad(slot,u,[0,-1,0])
        if ends[1]:
            quad(slot,v,[0,1,0])
        for i,normal in enumerate(([0,0,-1],[1,0,0],[0,0,1],[-1,0,0])):
            j = (i+1)%4
            quad(slot,[u[i],u[j],v[j],v[i]],normal)

    # Side abutment and end returns meet the soffit at 16.05 m. Keep the
    # shallow blind arches behind the two wing faces and out of the route.
    band(SLAB,-6.31,6.31,FACE+.22,-213.43,10.73,16.12)
    for mid in (-3.0,3.0):
        y = mid-2.58*np.cos(np.linspace(0,np.pi,19))
        z = 13.52+1.26*np.sin(np.linspace(0,np.pi,19))
        for i in range(len(y)-1):
            ends = (i==0,i==len(y)-2)
            band(SLAB,y[i],y[i+1],FACE,FACE+.26,z[i:i+2],16.09,ends)
            band(CURB,y[i],y[i+1],FACE-.042,FACE+.025,z[i:i+2]-.006,z[i:i+2]+.165,ends)
    for y in (-6.,0.,6.):
        band(SLAB,y-.43,y+.43,FACE-.04,FACE+.27,10.87,16.08)
        band(CURB,y-.50,y+.50,FACE-.112,FACE+.19,13.375,13.56)
        band(CURB,y-.51,y+.51,FACE-.133,FACE+.18,10.86,11.68)
    band(CURB,-6.37,6.37,FACE-.008,FACE+.25,10.76,11.48)

    for sign in (-1,1):
        a,b = sorted([sign*ROOT_Y, sign*END])
        x = np.array([wing(a),wing(b)])
        h = np.array([15.53 if abs(y)==ROOT_Y else (11.97 if y<0 else 11.62)
                      for y in (a,b)])
        band(SLAB,a,b,x,x+.47,10.89,h)
        band(CURB,a,b,x-.06,x+.53,h-.009,h+.164)
        # Short plinth and terminal block extending down into local grade.
        a,b = sorted([sign*(END-.42),sign*END])
        top = min(h)+.29
        mid = wing((a+b)/2)
        band(SLAB,a,b,mid-.089,mid+.58,10.93,top)
        band(CURB,a-.04,b+.04,mid-.133,mid+.624,top-.023,top+.097)


def main():
    ground, lawn = Cut(OUT,"C315"), Cut(BANK,"surface")
    ground.cut()
    lawn.cut(True)
    area = lambda pts: sh.area(sh.polygons(pts[:,:,:2])).sum()
    tiles = np.concatenate([ground.faces(k) for k in ground.add])
    assert abs(area(ground.local[ground.drop])-area(tiles)) < .01
    samples = np.array([(s,y) for s in np.arange(-219.49,-218.26,.04)
                        for y in np.arange(-15.69,15.7,.05)])
    z = heights(ground.faces(BRICK), samples, True)
    assert 11.21 < min(z) <= max(z) < 11.75
    # Neither the retained overlay nor the wall may intrude into the path.
    walk = sh.box(-219.48,-15.69,-218.29,15.69)
    for tri in (lawn.local[np.delete(np.arange(len(lawn.local)),lawn.drop)],
                lawn.faces(0), lawn.faces(3)):
        assert not sh.intersects(walk,sh.polygons(tri[:,:,:2])).any()
    start = {k:len(v) for k,v in ground.add.items()}
    abutment(ground)
    for k,v in ground.add.items():
        wall = ground.faces(k)[start.get(k,0):]
        assert not sh.intersects(walk,sh.polygons(wall[:,:,:2])).any()
    print("Walk height bounds",min(z),max(z),len(samples),"samples")
    ground.save()
    lawn.save()


if __name__ == "__main__":
    main()
