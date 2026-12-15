"""Self-contained offline WebGL2 viewer for the coarse greybox: docs/phase4c/review/greybox_viewer.html (+ greybox_data.js).

python tools/phase4c/viewer.py [greybox_dir]
No network, no external libraries. Terrain is resampled to a 30 m lattice for the viewer only; other layers come from the tiles.
"""
import base64
import json
import sys
from pathlib import Path

import common  # noqa: F401
from common import DOCS, OUT, np
from grid import dem_grid
from preview import lin_to_local  # noqa: F401
import preview

RV = DOCS / "review"
KEEP = {"road", "rail", "water", "building", "building_provisional", "trees", "backdrop"}


def main():
    gdir = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "greybox"
    P, I, C = [], [], []
    off = 0
    # terrain 30 m from the shared 10 m local grid
    z, B, step = dem_grid(10)
    k = 3
    zz = z[::k, ::k]
    H, W = zz.shape
    xs = B[0] + step / 2 + np.arange(W) * step * k
    ys = B[3] - step / 2 - np.arange(H) * step * k
    X, Y = np.meshgrid(xs, ys)
    zz = np.where(np.isfinite(zz), zz, 0)
    P.append(np.column_stack([X.ravel(), Y.ravel(), zz.ravel()]))
    r, c = np.meshgrid(np.arange(H - 1), np.arange(W - 1), indexing="ij")
    a = (r * W + c).ravel(); b = a + 1; d = a + W; e = d + 1
    I.append(np.column_stack([a, d, b, b, d, e]).reshape(-1, 3))
    tcol = np.where(zz.ravel()[:, None] < 2.0, [40, 70, 95], [92, 104, 72])
    C.append(tcol)
    off = len(P[0])
    counts = {"terrain_30m": int(len(I[0]))}
    for p in sorted((gdir / "tiles").glob("T_*.json")):
        for m in json.loads(p.read_bytes())["meshes"]:
            if m["kind"] not in KEEP or not m["faces"]:
                continue
            v = np.asarray(m["vertices"], float); f = np.asarray(m["faces"], np.int64)
            col = np.array(m["color"]) * 255
            if m["kind"] == "road":
                v = v.copy(); v[:, 2] += 0.3
            P.append(v); I.append(f + off); C.append(np.tile(col, (len(v), 1)))
            off += len(v)
            counts[m["kind"]] = counts.get(m["kind"], 0) + len(f)
    # authored block (read-only reference)
    from preview import ROOT, read_json
    b2 = read_json(ROOT / "Art/MarketSquare-2B.json"); site = read_json(ROOT / "Saved/phase3m4/site/site.json")
    hidden = set(site["hide"]); inst = {i["mesh"]: np.array(i["position"]) for i in site["instances"]}
    # Owner D4: authored block + streets + legacy SM_RoadExtension fixed (blue); SM_Apron and all 2B context
    # silhouettes are replaced by generated terrain / buildings (not drawn)
    srcs = [(np.asarray(m["vertices"]), m["faces"]) for m in b2["meshes"] if m["visible"] and m["name"] not in hidden and m["kind"] not in ("context", "Apron")]
    srcs += [(np.asarray(m["vertices"]) + inst.get(m["name"], 0), m["faces"]) for m in site["meshes"]]
    # river: ESTIMATED bed depth shown by the terrain itself (walkable, owner D3); the water surface is drawn
    # semi-opaque by colour only in this viewer
    # playable edge as a 2 m cyan band (far shore = edge), visualisation only
    import dem
    import shapely as sh
    from shapely.geometry import shape
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    ring = sh.segmentize(bd["playable_draft"].exterior, 25.0)
    xy = np.asarray(ring.coords)[:, :2]
    zr = dem.best(xy)
    zr = np.where(np.isfinite(zr), zr, 0)
    n = len(xy)
    ev = np.vstack([np.column_stack([xy, zr]), np.column_stack([xy, zr + 2.0])])
    k = np.arange(n - 1)
    ef = np.vstack([np.column_stack([k, k + 1, n + k + 1]), np.column_stack([k, n + k + 1, n + k])])
    P.append(ev); I.append(ef + off); C.append(np.tile([0, 220, 255], (len(ev), 1)))
    off += len(ev)
    counts["playable_edge_band"] = int(len(ef))
    for v, faces in srcs:
        v = preview.lin_to_local(v)
        f = np.asarray([(q[0], q[j], q[j + 1]) for q in faces for j in range(1, len(q) - 1)], np.int64)
        P.append(v); I.append(f + off); C.append(np.tile([70, 110, 230], (len(v), 1)))
        off += len(v)
        counts["authored"] = counts.get("authored", 0) + len(f)
    P = np.vstack(P); I = np.vstack(I).astype(np.uint32); C = np.vstack(C).clip(0, 255).astype(np.uint8)
    q = np.column_stack([np.round(P[:, 0] * 2), np.round(P[:, 1] * 2), np.round(P[:, 2] * 10)]).clip(-32767, 32767).astype(np.int16)
    js = ("window.GB={pos:'%s',col:'%s',idx:'%s',n:%d,counts:%s};" %
          (base64.b64encode(q.tobytes()).decode(), base64.b64encode(C.tobytes()).decode(),
           base64.b64encode(I.tobytes()).decode(), len(I), json.dumps(counts)))
    (RV / "greybox_data.js").write_text(js)
    (RV / "greybox_viewer.html").write_text(HTML, encoding="utf-8")
    print("viewer triangles", len(I), "data MB", round(len(js) / 1e6, 1), counts)


HTML = r"""<!doctype html><html><head><meta charset="utf-8"><title>Phase 4C greybox viewer (DRAFT, offline)</title>
<style>body{margin:0;overflow:hidden;font:13px system-ui,Arial}#hud{position:absolute;left:8px;top:8px;background:#000a;color:#fff;padding:8px;border-radius:4px;max-width:440px}canvas{display:block}</style></head>
<body><canvas id="c"></canvas><div id="hud"><b>Phase 4C coarse greybox — DRAFT, offline</b><br>
Drag: orbit · Right-drag / Shift-drag: pan · Wheel: zoom · Keys 1–6: plan / SE oblique / across the river / Market Square / US 1 join / Chatham Bridge far end<br>
Cyan band = PROPOSED playable edge (far shoreline of the Rappahannock between US 1 and VA 3; bridges playable to their FAR ABUTMENTS, owner D1). Blue = fixed Market Square block, streets and legacy street continuation (read-only, owner D4); the old 2B placeholder silhouettes are replaced by generated buildings. Red-brown buildings = provisional heights. River: water surface has no collision; the walkable bed under it is an ESTIMATE (0.25 m at the shore + 6 %, max 1.0 m in rapids / 2.5 m elsewhere; no bathymetry). Terrain resampled to 30 m in this viewer only.<div id="info"></div></div>
<script src="greybox_data.js"></script><script>
const cv=document.getElementById('c'),gl=cv.getContext('webgl2',{antialias:true});
function b64(s,T){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new T(u.buffer)}
const pos=b64(GB.pos,Int16Array),col=b64(GB.col,Uint8Array),idx=b64(GB.idx,Uint32Array);
document.getElementById('info').textContent='triangles: '+GB.n.toLocaleString()+' · '+JSON.stringify(GB.counts);
const vs=`#version 300 es
in vec3 p;in vec3 c;uniform mat4 M;out vec3 vc;out vec3 wp;void main(){vec3 w=vec3(p.x*0.5,p.y*0.5,p.z*0.1);wp=w;vc=c/255.0;gl_Position=M*vec4(w,1.0);}`;
const fs=`#version 300 es
precision highp float;in vec3 vc;in vec3 wp;uniform vec3 eye;out vec4 o;void main(){vec3 n=normalize(cross(dFdx(wp),dFdy(wp)));vec3 L=normalize(vec3(-0.4,0.5,0.75));float l=abs(dot(n,L))*0.75+0.3;float d=length(wp-eye);float f=clamp((d-1500.0)/12000.0,0.0,0.65);o=vec4(mix(vc*l,vec3(0.78,0.84,0.92),f),1.0);}`;
function sh(t,s){const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(x);return x}
const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(pr);gl.useProgram(pr);
function buf(T,d,loc,n,norm,type){const b=gl.createBuffer();gl.bindBuffer(T,b);gl.bufferData(T,d,gl.STATIC_DRAW);if(loc>=0){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,type,norm,0,0)}}
buf(gl.ARRAY_BUFFER,pos,gl.getAttribLocation(pr,'p'),3,false,gl.SHORT);buf(gl.ARRAY_BUFFER,col,gl.getAttribLocation(pr,'c'),3,false,gl.UNSIGNED_BYTE);buf(gl.ELEMENT_ARRAY_BUFFER,idx,-1);
gl.enable(gl.DEPTH_TEST);
let tgt=[-600,0,15],yaw=-0.6,pit=0.7,dist=7000;
const presets={1:[[-600,300,0],0.0,1.55,9000],2:[[-700,200,20],-0.75,0.35,5200],3:[[-300,-150,18],-1.83,0.02,950],4:[[-55,-60,14],0.55,0.45,350],5:[[-1050,1750,10],0.95,0.2,600],6:[[300,145,13],-1.9,0.12,420]};
function persp(f,a,n,fr){const t=1/Math.tan(f/2);return[t/a,0,0,0,0,t,0,0,0,0,(fr+n)/(n-fr),-1,0,0,2*fr*n/(n-fr),0]}
function look(e,c,u){let z=[e[0]-c[0],e[1]-c[1],e[2]-c[2]];let l=Math.hypot(...z);z=z.map(v=>v/l);let x=[u[1]*z[2]-u[2]*z[1],u[2]*z[0]-u[0]*z[2],u[0]*z[1]-u[1]*z[0]];l=Math.hypot(...x);x=x.map(v=>v/l);const y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]];return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-(x[0]*e[0]+x[1]*e[1]+x[2]*e[2]),-(y[0]*e[0]+y[1]*e[1]+y[2]*e[2]),-(z[0]*e[0]+z[1]*e[1]+z[2]*e[2]),1]}
function mul(a,b){const r=new Array(16).fill(0);for(let i=0;i<4;i++)for(let j=0;j<4;j++)for(let k=0;k<4;k++)r[j*4+i]+=a[k*4+i]*b[j*4+k];return r}
function draw(){cv.width=innerWidth;cv.height=innerHeight;gl.viewport(0,0,cv.width,cv.height);gl.clearColor(0.78,0.84,0.92,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
const e=[tgt[0]+dist*Math.cos(pit)*Math.sin(yaw),tgt[1]-dist*Math.cos(pit)*Math.cos(yaw),tgt[2]+dist*Math.sin(pit)];
const M=mul(persp(0.9,cv.width/cv.height,Math.max(0.5,dist/2000),40000),look(e,tgt,[0,0,1]));
gl.uniformMatrix4fv(gl.getUniformLocation(pr,'M'),false,new Float32Array(M));gl.uniform3fv(gl.getUniformLocation(pr,'eye'),e);gl.drawElements(gl.TRIANGLES,idx.length,gl.UNSIGNED_INT,0)}
let drag=null;cv.onmousedown=e=>{drag={x:e.clientX,y:e.clientY,b:e.button||(e.shiftKey?2:0)}};onmouseup=()=>drag=null;cv.oncontextmenu=e=>e.preventDefault();
onmousemove=e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;if(drag.b==2){const s=dist/800;tgt[0]-=(dx*Math.cos(yaw)+dy*Math.sin(yaw))*s;tgt[1]-=(dx*Math.sin(yaw)-dy*Math.cos(yaw))*s}else{yaw+=dx*0.005;pit=Math.min(1.55,Math.max(0.0,pit+dy*0.005))}draw()};
cv.onwheel=e=>{dist*=Math.exp(e.deltaY*0.001);dist=Math.max(20,Math.min(30000,dist));draw();e.preventDefault()};
onkeydown=e=>{const p=presets[e.key];if(p){tgt=[...p[0]];yaw=p[1];pit=p[2];dist=p[3];draw()}};onresize=draw;draw();
</script></body></html>"""

if __name__ == "__main__":
    main()
