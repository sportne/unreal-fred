"""Prepare the playable 2B transfer file without modifying the 2A study."""
from pathlib import Path
from math import sqrt,cos,sin,pi
import json

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Saved/phase2b"
ART = ROOT / "Art/MarketSquare-2B.json"


def read(path):
    return json.loads(path.read_bytes())["meshes"]


def xyz(u,v,z):
    return [round((-2*u+v)/sqrt(5),5),round((-u-2*v)/sqrt(5),5),round(z,5)]


def uv(p):
    return ((-2*p[0]-p[1])/sqrt(5), (p[0]-2*p[1])/sqrt(5))


class Batch:
    def __init__(self):
        self.parts = {}

    def face(self, kind, *coords):
        mesh = self.parts.setdefault(kind, dict(name="SM_"+kind, kind=kind, vertices=[], faces=[]))
        offset = len(mesh["vertices"])
        mesh["vertices"].extend(xyz(*p) for p in coords)
        mesh["faces"].extend([[offset, offset+i, offset+i+1] for i in range(1,len(coords)-1)])

    def box(self,kind,a,b,c,d,z,t):
        bottom = [(a,c,z),(b,c,z),(b,d,z),(a,d,z)]
        top = [(*p[:2],t) for p in bottom]
        self.face(kind,*bottom[::-1])
        self.face(kind,*top)
        for i in range(4):
            self.face(kind,bottom[i-1],bottom[i],top[i],top[i-1])


def surround(surfaces):
    # Carry the measured outer edges into the scenery, holding the final
    # grade constant perpendicular to each edge. All four corners are flat.
    out = Batch()
    nodes = {tuple(v) for m in surfaces if m["collision"] for v in m["vertices"]}
    corners = {}
    for axis,edge,end in [(0,-11,-60),(0,111.6,161),(1,-11,-60),(1,132,181)]:
        line = sorted((uv(p)[1-axis],p[2]) for p in nodes if abs(uv(p)[axis]-edge)<.001)
        for q,z in [line[0],line[-1]]:
            if not axis:
                corners[edge,round(q)] = z
        for (q,z),(r,t) in zip(line,line[1:]):
            a,b=sorted([edge,end])
            mid=(q+r)/2
            if axis==0:
                coords=[(a,q,z),(b,q,z),(b,r,t),(a,r,t)]
                streets=((-6.25,5.75),(115,127.15))
            else:
                coords=[(q,a,z),(r,a,t),(r,b,t),(q,b,z)]
                streets=((-5.5,5.25),(94.75,105.85))
            kind="RoadExtension" if any(c<mid<d for c,d in streets) else "Apron"
            out.face(kind,*coords)
    for (u,v),z in corners.items():
        a,b=sorted([u,-60 if u<0 else 161])
        c,d=sorted([v,-60 if v<0 else 181])
        out.face("Apron",(a,c,z),(b,c,z),(b,d,z),(a,d,z))
    # The walk includes both sidewalks and the intersections, with context beyond.
    for a,b,c,d in [(-15,-14,-16,137),(115,116,-16,137),(-15,116,-15,-14),(-15,116,135,136)]:
        out.box("WalkLimit",a,b,c,d,3,30)
    # Temporary collision only. The lower pocket is enclosed on three sides
    # and has no verified exit. Stop at the upper lip until field review.
    out.box("WalkLimit",49.65,50.25,26,31.8,10,18)
    out.parts["WalkLimit"]["visible"]=False
    return list(out.parts.values())


def museum():
    # Schematic lower arcade and upper bays for judging scale from the alley.
    out=Batch()
    a,b=79.09,79.69
    spring=18.04
    band=20.12
    spacing=29.16/8
    w=1.355
    centers=[26.05+spacing*(i+.5) for i in range(8)]
    last=26.05
    for i,y in enumerate(centers):
        out.box("Arcade",a,b,last,y-w,15.8,band)
        last=y+w
        arc=[(y-w*cos(pi*j/14),spring+w*sin(pi*j/14)) for j in range(15)]
        for (l,h),(r,k) in zip(arc,arc[1:]):
            out.face("Arcade",(a,l,h),(a,l,band),(a,r,band),(a,r,k))
            out.face("Arcade",(a,l,h),(a,r,k),(b,r,k),(b,l,h))
        out.box("Infill",79.43,79.65,y-w,y+w,15.85,19.54)
        door=i in (2,5)
        out.box("Recess",79.38,79.445,y-.55,y+.55,16.36 if door else 17.16,18.83)
    out.box("Arcade",a,b,last,55.21,15.8,band)
    out.box("Coping",79.01,79.69,26.02,55.24,band,band+.17)
    for start,end,count,rows in [(26.1,34.4,2,1),(34.4,49.1,5,2),(49.1,55.2,2,1)]:
        for i in range(count):
            y=start+(i+.5)*(end-start)/count
            for j in range(rows):
                bottom=21.23+j*4.28
                out.box("Coping",79.36,79.66,y-.695,y+.695,bottom,bottom+2.46)
                out.box("Recess",79.315,79.37,y-.565,y+.565,bottom+.12,bottom+2.34)
    for m in out.parts.values():
        m['collision']=m['kind'] in ('Arcade','Infill')
    return list(out.parts.values())


def prepare():
    surfaces=read(SRC/"surfaces.json")
    buildings=read(ROOT/"Saved/phase2a/buildings.json")
    context=read(SRC/"context.json")
    items=surfaces+buildings+context+surround(surfaces)+museum()
    for item in items:
        if not item['name'].startswith('SM_'):
            item['name']='SM_'+item['name']
        item.setdefault('visible',True)
        item.setdefault('collision',True)
        item.pop("evidence",None)
        item.pop("confidence",None)
        if item["kind"] in ("museum","church","building","context"):
            roof=[]
            for i,ids in enumerate(item["faces"]):
                a,b,c=[item["vertices"][j] for j in ids]
                if (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])>1e-7:
                    roof.append(i)
            item["roof"]=roof
    assert len({m["name"] for m in items})==len(items)
    views=json.loads((ROOT/"Saved/phase2a/review.json").read_bytes())["views"]
    data=dict(zero_navd88_m=10, meshes=items, views=views)
    ART.write_text(json.dumps(data,separators=(",",":"),allow_nan=False),encoding="utf8")
    print(len(items),"meshes",sum(len(m["faces"]) for m in items),"triangles")


if __name__=="__main__":
    prepare()
