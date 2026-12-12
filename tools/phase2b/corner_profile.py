"""Reproduce the original 2A-to-2B comparison before the wall corrections."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/p) for p in ("tools/phase2a","Saved/research/lidar/packages","Saved/phase2a/packages")]
import numpy as np
from scipy.spatial import cKDTree
import terrain as T
from PIL import Image, ImageDraw, ImageFont


def meshz(meshes):
    layers = {"SM_Ground","SM_Road","SM_Alley","SM_Square","SM_Sidewalk","SM_StairRamps"}
    vertices = np.vstack([m["vertices"] for m in meshes if m["name"] in layers])
    dist,ids = cKDTree(vertices[:,:2] @ T.AXES.T).query(T.GRID)
    assert dist.max() < 0.001
    return vertices[ids,2]


def elev(xy,z):
    return T.surface(np.atleast_2d(xy),z)


a = np.load(ROOT/"Saved/research/lidar/returns.npy")
uv = a[:,:2] @ T.AXES.T
g = (a[:,3]==2) & (a[:,4]==0) & ((a[:,6].astype(int)&4)==0)
import surfaces
z0 = meshz(json.loads((ROOT/"Saved/phase2a/ground.json").read_bytes())["meshes"])
z1 = meshz(surfaces.build(original=True)["meshes"])
probe = np.argmin(np.linalg.norm(T.GRID-[50.25,30],axis=1))
drop = z0[probe]-z1[probe]
print("NAVD88 meters, study and playable", z0[probe], z1[probe])
print("Nearest ground return", cKDTree(uv[g]).query(T.GRID[probe])[0])
W,H=1240,570
im=Image.new("RGB",(W,H),"#faf9f5")
d=ImageDraw.Draw(im)
ink="#153641"; gray="#526a6b"; orange="#bd4a1a"; teal="#00857c"
def txt(x,y,v,size=20,col=ink,b=False,anchor="la"):
 d.text((x,y),v,font=ImageFont.truetype("segoeuib.ttf" if b else "segoeui.ttf",size),fill=col,anchor=anchor)
def sx(u):return 92+108*(u-45.5)
def sy(z):return 455-98*(z-12)
txt(36,18,"Market Square  /  Inside corner north of the alley",32,ink,True)
txt(37,68,"Ground profile looking across the gap between low and high returns",21,gray)
txt(38,119,"NAVD 88 (m)",17,gray)
p=uv[g];z=a[g,2]
m=(p[:,0]>=45.5)&(p[:,0]<=55.5)&(abs(p[:,1]-30)<=.7)
ids=np.argsort(p[m,0]);us=p[m,0][ids];i=np.argmax(np.diff(us))
d.rectangle([sx(us[i]),154,sx(us[i+1]),455],fill="#efeae0")
for zt in [12,13,14,15]:
 y=sy(zt);d.line([(sx(45.5),y),(sx(55.5),y)],fill="#d7dbd4",width=2);txt(72,y,str(zt),19,gray,anchor="rm")
for arr,col in [(z0,teal),(z1,orange)]:
 U=np.r_[45.5,T.U[(T.U>45.5)&(T.U<55.5)],55.5]
 d.line([(sx(t),sy(elev([t,30],arr)[0])) for t in U],col,width=5)
for u,w in zip(p[m,0],z[m]):
 x,y=sx(u),sy(w);d.ellipse([x-5,y-5,x+5,y+5],fill=ink,outline="#faf9f5")
for x,color,label in [(398,ink,"LiDAR returns"),(645,teal,"2A terrain"),(867,orange,"2B playable terrain")]:
 if x==398:d.ellipse([x,124,x+10,134],fill=color)
 else:d.line([x,129,x+31,129],color,width=5)
 txt(x+42,129,label,20,color,True,"lm")
x=sx(50.25)
for val in (z0[probe],z1[probe]):
 y=sy(val);d.ellipse([x-6,y-6,x+6,y+6],fill=orange if val<14 else teal)
d.line([x,sy(14.5055)+7,x,sy(13.88059)-7],ink,2)
txt(x-18,sy(14.72),f"{drop:.3f} m",19,ink,True,"rm")
d.line([x-12,sy(14.72),x+3,sy(14.72),x+3,sy(14.5)],ink,1)
txt((sx(us[i])+sx(us[i+1]))*.5,422,f"{us[i+1]-us[i]:.2f} m gap in this strip",18,gray,True,"mm")
txt(92,466,"Lower side toward Caroline",20,ink,True)
txt(1172,466,"Higher side toward the square",20,ink,True,"ra")
txt(92,520,"10 m section through a 1.4 m wide strip of USGS ground returns. Elevations are from the December 2022 survey.",18,gray)
output = ROOT / "docs/phase2b/corner-profile.png"
output.parent.mkdir(parents=True, exist_ok=True)
im.save(output)
