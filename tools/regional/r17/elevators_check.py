"""Check BL elevator faces, stops, threshold grades and the C315 landing join.

Run after elevators.py and R16 bridge generation. If the R17 grade survey
has been retained, also measure both pads against its original terrain.
"""
import json
from elevators import ROOT, OUT, SITES, MATS, PIVOT, SCALE, RR, np
from check import heights, sh


def surfaces(key):
    data = np.fromfile(OUT/(key+".bin"),"<f4").reshape(-1,8)
    xyz = data[:,:3]/SCALE+PIVOT
    return RR.local(xyz).reshape(-1,3,3)


def depth(triangles, x, y, z, sign):
    # Sample the opening from outside, across both leaves at five heights.
    tri = triangles[:,:,[0,2,1]]
    tri[:,:,2] = sign*(tri[:,:,2]-y)
    tri = tri[tri[:,:,2].min(1)>-2.0]
    samples = np.array([(x+u,z+h) for u in (-.574,-.121,.121,.574)
                        for h in (.183,.864,1.33,1.868,2.083)])
    np.testing.assert_allclose(heights(tri,samples,False), .281,atol=.001)


def main():
    bridge = np.array(json.loads((ROOT/"Saved/R17/collision.json").read_bytes()))
    deck = RR.local(bridge.reshape(-1,3)).reshape(-1,3,3)
    vis = np.concatenate([surfaces(key) for key in MATS if key!="solid"])
    solid = surfaces("solid")
    survey = ROOT/"Saved/R17Grade/input/C315.bin"
    if survey.exists():
        xyz = np.fromfile(survey,"<f4").reshape(-1,25)[:,1:10].reshape(-1,3)/SCALE+[1000,-1000,0]
        terrain = RR.local(xyz).reshape(-1,3,3)
    for identity,(_,_,y1,y2,x,upper,lower,roof) in SITES.items():
        side = np.sign(y1)
        for y,z,d in ((y1,upper,side),(y2,lower,-side)):
            for t in (vis,solid):
                depth(t,x,y,z,d)
            # Keep a clear path to each stop across the landing or apron.
            for t in (solid,deck):
                corridor = sh.box(x-.48,min(y,y-d*1.6),x+.48,max(y,y-d*1.6))
                mask = (t[:,:,2].min(1)<z+2.02)&(t[:,:,2].max(1)>z+.08)
                assert not sh.intersects(corridor,sh.polygons(t[mask,:,:2])).any()
            xy = np.array([(x+u,y-d*s) for u in (-.48,.48) for s in (.05,.67,1.37)])
            if y==y1:
                np.testing.assert_allclose(heights(deck,xy,True),z,atol=.002)
            elif survey.exists():
                edge = np.array([(x+u,y-d*1.637) for u in np.linspace(-1.2,1.2,27)])
                # Exclude the projecting little hood overhead.
                pad = solid[solid[:,:,2].max(1)<z+.01]
                gap = heights(pad,edge,True)-heights(terrain,edge,True)
                print(identity,"approach lip, m",gap.min().round(3),gap.max().round(3))
                assert gap.min()>0 and gap.max()<.055
            start = RR.pos(x,y-d*(3 if y==y1 else 4.6),z)
            end = RR.pos(x,y-d*.34,z)
            print(identity, "walk", start.round(4), end.round(4),
                  "camera", ((start-[0,0,8.41])*SCALE).round(1), -4, -116.11 if d>0 else 63.89)
    print("Both heights on both elevators passed")


if __name__ == "__main__":
    main()
