"""Generate metric street guides only. Run python tools/phase3m/perimeter.py
after generating the 3L.1 site and 3K block. Inputs stay read-only.

The five ordinates run from block walk back to opposite walk back. Each guide
is [station, [[ordinate, NAVD88], ...]]. Straight sections use the actual
road/sidewalk seam for gutter toes. Raised caps taper to zero at suggested
crossings. Resolve flagged slopes and fit junctions before making meshes.
Frame and source dates follow data/README.md, 2B and 3L.1.
"""
from bisect import bisect_left
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Saved/phase3m/design'
spec = Path(__file__).with_suffix('.json')
site = ROOT / 'Saved/phase3l1/site/site.json'
terrain = ROOT / 'Art/MarketSquare-2B.json'
block = ROOT / 'Saved/phase3l/grey/block.json'


def coords(mesh, bias=0):
    return [(round((-2*x-y)/sqrt(5), 3), round((x-2*y)/sqrt(5), 3),
             round(z+bias, 4)) for x,y,z in mesh['vertices']]


def trace(points, axis, ordinate):
    # At the MS04 stair cheek, the mesh also includes the lower vertical
    # face vertex. The sidewalk follows the upper surface through the joint.
    rows = {}
    for p in points:
        if p[1-axis] == ordinate:
            rows[p[axis]] = max(rows.get(p[axis],p[2]),p[2])
    assert rows, ordinate
    return sorted(rows.items())


def interpolate(rows, station):
    i = bisect_left(rows, (station,))
    if i < len(rows) and rows[i][0] == station:
        return rows[i][1]
    assert 0 < i < len(rows), station
    (a,za),(b,zb) = rows[i-1:i+1]
    assert b-a < 1.1, (a,b)
    return round(za+(zb-za)*(station-a)/(b-a), 4)


def sections(edge, trial, road, walk, limits):
    axis = 'uv'.index(edge['axis'])
    bands = edge['bands']
    assert all((x-y)*(bands[0]-bands[-1])>0 for x,y in zip(bands,bands[1:]))
    tracks = [trace(pts,axis,n) for n,pts in zip(bands,(walk,road,road,road,walk))]
    center = [(s,z) for s,z in tracks[2] if 0 <= s <= edge['length']]
    assert center[0][0]==0 and center[-1][0]==edge['length']
    lo,hi = limits
    assert lo == edge['walk'][0][0] and hi == edge['walk'][-1][1]
    for a,b in zip(edge['walk'],edge['walk'][1:]):
        assert a[1] == b[0]
    r = trial['return_radius']
    start,end = round(lo+r,3),round(hi-r,3)
    half,flare = trial['crossing_width']/2,trial['flare_length']
    crossings = [round(lo+trial['crossing_offset'],3),round(hi-trial['crossing_offset'],3)]
    stations = {s for s,_ in center if start <= s <= end}
    for c in crossings:
        assert start < c-half-flare and c+half+flare < end
        stations.update(round(c+t,3) for t in (-half-flare,-half,0,half,half+flare))
    stations.update([start,end,edge['sample']])
    if edge['name']=='Princess Anne':
        assert interpolate(tracks[0],20.395)==18.62
        stations.add(20.395)
    stations.update(s for a,b,_ in edge['ties'] for s in (a,b) if start < s < end)
    cap,gutter,depth = [trial[k] for k in ('cap_width','gutter_width','ramp_depth')]
    for a,b,side in edge['traffic']['parking']:
        assert crossings[0]+half+flare < a < b < crossings[-1]-half-flare
        assert side in ('block','far')
    assert min(b-a for a,b in zip(sorted(stations),sorted(stations)[1:]))>.005
    guides,stats = [], []
    mismatch = 0
    for n in (bands[1],bands[3]):
        toes = trace(walk,axis,n)
        for s,z in trace(road,axis,n):
            if start <= s <= end:
                mismatch = max(mismatch,abs(interpolate(toes,s)-z))
    assert mismatch < .002, (edge['name'],mismatch)
    for s in sorted(stations):
        t = max(0,min(1,(min(abs(s-c) for c in crossings)-half)/flare))
        old = [interpolate(track,s) for track in tracks]
        halves,flags,slopes,fit = [],[],[],[]
        for i,j,side in [(0,1,'block'),(4,3,'far')]:
            back,toe = bands[i],bands[j]
            d = 1 if toe>back else -1
            h = old[j]+trial['curb_height']
            top = round(old[j]+t*trial['curb_height'],4)
            w = abs(toe-back)
            assert cap < depth < w
            slope = (old[i]-h)/(w-cap)
            slopes.append(round(slope,4))
            if abs(slope)>trial['flag_crossfall']:
                flags.append(side)
            # Second trial holds toe and back heights, varying cap lip only.
            # Record residual slope for local fitting. Never auto-apply.
            h_min,h_max = trial['test_lip_range']
            target = old[i]-old[j]-trial['target_crossfall']*(w-cap)
            lip = min(h_max,max(h_min,target))
            residual = (old[i]-old[j]-lip)/(w-cap)
            fit.append([round(lip,4),round(residual,4)])
            ramp_head = round(h+slope*(depth-cap),4)
            pan = round(old[j]+gutter*trial['gutter_slope'],4)
            halves.append([[back,old[i]],[round(toe-depth*d,3),ramp_head],
                           [round(toe-cap*d,3),top],[toe,top],[toe,old[j]],
                           [round(toe+gutter*d,3),pan]])
        profile = halves[0]+[[bands[2],old[2]]]+halves[1][::-1]
        guides.append([s,profile])
        pitches = [round((part[1][1]-part[2][1])/(depth-cap),4) for part in halves]
        lips = [round(part[3][1]-part[4][1],4) for part in halves]
        assert lips[0]==lips[1]
        stats.append(dict(s=s,z=old,slopes=slopes,fit=fit,flags=flags,
                          lip=lips[0],approach_slopes=pitches))
    assert all(any(k['s']==c and k['lip']==0 for k in stats) for c in crossings)
    print(edge['name'], len(stats),'stations, 3L.1 seam error (m)',round(mismatch,4),
          'flagged block / far',*[sum(side in row['flags'] for row in stats) for side in ('block','far')])
    return dict(edge,center=center,guides=guides,stats=stats,crossings=crossings,
                limits=limits,seam_error=round(mismatch,4))


def generate():
    design = json.loads(spec.read_text(encoding='utf-8-sig'))
    base = json.loads(terrain.read_bytes())['meshes']
    walks = json.loads(site.read_bytes())
    inst = next(i for i in walks['instances'] if i['mesh']=='SM_3L_Site_Sidewalk')
    assert inst['position']==[0,0,10]
    walk = coords(next(i for i in walks['meshes'] if i['name']==inst['mesh']),10)
    road = coords(next(i for i in base if i['name']=='SM_Road'))
    streets = design['streets']
    for edge in streets:
        limits = sorted(o['bands'][1] for o in streets if o['axis']!=edge['axis'])
        edge.update(sections(edge,design['trial'],road,walk,limits))
    steps = coords(next(i for i in json.loads(block.read_bytes())['meshes'] if i['name']=='SM_3K_E_steps'))
    pa = next(e for e in streets if e['name']=='Princess Anne')
    rem = pa['bands'][1]-max(p[0] for p in steps)-design['trial']['cap_width']
    assert rem>0
    design['step_clearance'] = round(rem,3)
    design['input_sha256'] = {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                              for p in [spec,site,terrain,block]}
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'guides.json').write_text(json.dumps(design,separators=(',',':')),encoding='utf-8')
    return design


if __name__=='__main__':
    generate()
