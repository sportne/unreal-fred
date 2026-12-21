"""Plan and grade street replacements against the installed ground, offline."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import time
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'Saved/research/lidar/packages'))

import numpy as np
import shapely as sh
from shapely.ops import split
import pyproj

ELM = ROOT / 'Art/World/ElmPilot'
ENTRIES = Path(__file__).with_name('entries.json')
PROFILE = Path(__file__).with_name('profiles.json')
DEFAULT = ROOT / 'Saved/roads2/geo'


def read(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    blob = json.dumps(obj, separators=(',', ':'), allow_nan=False).encode()
    if not path.exists() or path.read_bytes() != blob:
        path.with_suffix('.part').write_bytes(blob)
        path.with_suffix('.part').replace(path)
    return hashlib.sha256(blob).hexdigest()


def street_lines():
    to_local = pyproj.Transformer.from_crs(
        4326, '+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 +ellps=WGS84 +units=m', always_xy=True)
    return {f['properties']['RCL_ID']: sh.LineString(
                [to_local.transform(*p) for p in f['geometry']['coordinates']])
            for path in sorted((ROOT/'Saved/phase4c/raw/vgin_rcl').glob('page_*.geojson'))
            for f in read(path)['features'] if f['geometry']}


def entry_controls():
    """Capture from a newly adopted transfer only after checking its 16 source scenes."""

    src = ROOT / 'Saved/elm/adoption'
    payload = src/'frozen/transfer.json'
    if hashlib.sha256(payload.read_bytes()).hexdigest() != read(src/'source.json')['transfer']:
        raise ValueError('Changed Elm transfer')
    data = read(payload)
    rows = {}
    for b in read(ELM/'index.json')['buildings']:
        if 'Germania' not in b['name']:
            continue
        steps = [p for p in data['scenes'][0]['placements']
                 if p['site'] == b['id'] and '/front/stair/' in p['id']]
        rows[b['id']] = dict(scene=hashlib.sha256((ELM/b['file']).read_bytes()).hexdigest(),
                             steps=[{k:p[k] for k in ('loc','scale','yaw','mesh')} for p in steps])
    return dict(source='Adopted ElmPilot front stairs 2026-12-19, original project geometry, estimated.',
                transfer=read(src/'source.json')['transfer'], sites=rows)


def toes(street, line):
    """Select the physically nearest stair and require its owning Blender revision."""
    controls = read(ENTRIES)
    sites = {b['id']:b for b in read(ELM/'index.json')['buildings'] if street in b['name']}
    if sites.keys()!=controls['sites'].keys():
        raise ValueError('Entry inventory changed')
    for oid,b in sites.items():
        site = controls['sites'][oid]
        if hashlib.sha256((ELM/b['file']).read_bytes()).hexdigest()!=site['scene']:
            raise ValueError('Readopt and refresh the entry controls for '+b['name'])
        p = min(site['steps'], key=lambda p: line.distance(sh.Point(p['loc'][:2])))
        angle = math.radians(p['yaw'])
        d = np.array([math.cos(angle), math.sin(angle)])
        a = np.array(p['loc'][:2])
        w, length, height = p['scale']
        edge = sh.LineString([a, a+w*d])
        if p['mesh'] != 'molding' or line.distance(edge) > line.distance(sh.Point(a + length*left(d))):
            raise ValueError('Review stair orientation ' + b['name'])
        yield b['id'], b['name'], edge, p['loc'][2]+height


def left(d):
    return np.array([-d[1], d[0]])


def unit(v):
    return v/np.linalg.norm(v)


def xy(line, s):
    return np.array(line.interpolate(s).coords[0])


def key(p):
    return tuple(round(float(x), 6) for x in p[:2])


def subdivisions(points,uv,splits):
    """Resolve all three edges before emitting any subdivision.

    One split edge fans from its opposite corner. If two or more are
    subdivided, use a new central vertex to preserve all original corners.
    """
    chains = []
    for i,a in enumerate(points):
        b = points[(i+1)%3]
        affected = splits.get(tuple(sorted([a,b])),[])
        chains.append(sorted(affected,key=lambda v:math.dist(a,v)))
    active = [i for i,c in enumerate(chains) if c]
    if len(active)<2:
        return chains,None
    boundary = []
    for i,a in enumerate(points):
        b = points[(i+1)%3]
        for v in [a]+chains[i]:
            value = uv[i]+(uv[(i+1)%3]-uv[i])*(math.dist(a,v)/math.dist(a,b))
            boundary.append((v,value))
    return chains,boundary


def check_seams(parts,verts,trim):
    """Opposite oriented partners for every cut. The two original ground
    batches can differ by a few micrometres in Z at an identical XY."""
    seen = Counter()
    for _,_,points,_ in parts:
        seen.update((points[i-1],q) for i,q in enumerate(points))
    unmatched = set()
    for (a,b),count in seen.items():
        if count!=1:
            raise ValueError(('Repeated edge',a,b))
        if not seen[b,a]:
            unmatched.add((b,a))
    n = len(unmatched)
    error = 0
    for tri in trim:
        for i,b in enumerate(tri):
            a = tri[i-1]
            edge = key(a),key(b)
            if edge in unmatched:
                unmatched.remove(edge)
                error = max(error,abs(verts[key(a)]-a[2]),abs(verts[key(b)]-b[2]))
    if unmatched or error>.000005:
        raise ValueError(('Open seam',len(unmatched),error))
    return n,error


def cdt(poly):
    if not poly.is_valid:
        raise ValueError(poly)
    for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
        yield sh.get_coordinates(sh.orient_polygons(tri))[:3]


class Ground:
    def __init__(self, source):
        data = read(ROOT/source)
        offsets = {i['mesh']:i['position'] for i in data['instances']}
        self.faces = {m['kind'].title(): np.array(m['vertices'])[m['faces']]+offsets[m['name']]
                      for m in data['meshes'] if m['kind'] in ('road', 'terrain')}
        self.trims = defaultdict(dict)
        self.building = next(m for m in data['meshes'] if m['kind']=='building')

    def shell(self,oid):
        m = self.building
        part, = [p for obj in m['objects'] for p in obj['parts'] if p['id']==oid]
        faces = m['faces'][part['start']:part['start']+part['count']]
        return np.array([m['vertices'][i] for i in np.unique(faces)])


def returns(chain, radius):
    """Round a sharp inside corner, leaving gentle through bends on their survey lines."""
    coords = np.array(chain.coords)
    result = [coords[0]]
    for a,b,c in zip(coords,coords[1:],coords[2:]):
        d, e = unit(b-a), unit(c-b)
        if d@e>.8 or left(d)@e>=0 or not radius:
            result.append(b)
            continue
        turn = math.acos(d@e)
        length = radius*math.tan(turn/2)
        if length >= min(math.dist(a,b),math.dist(b,c)):
            raise ValueError('Corner too tight for chosen radius')
        center = b-length*d-radius*left(d)
        for t in np.linspace(0,turn,13):
            result.append(center+radius*(math.cos(t)*left(d)+math.sin(t)*d))
    return sh.LineString(result+[coords[-1]])


class Patch:
    def __init__(self, ground, lines, cfg, profiles):
        self.cfg, self.name = cfg, cfg['id']
        self.profile = profiles[cfg['profile']] | cfg.get('override', {})
        self.ground = ground
        self.routes = {}
        self.entry_checks = {}
        self.verts = {}
        self.tris = []
        self.crossings = []
        self.steps = []
        self.exceptions = cfg.get('exceptions', [])
        if self.exceptions and 'link' not in cfg:
            raise ValueError('Station exceptions require a link')
        if 'arms' in cfg:
            arms = [lines[int(k)] for k in cfg['arms']]
            node, = set.intersection(*[{a.coords[0], a.coords[-1]} for a in arms])
            self.node = np.array(node)
            self.axes = []
            for arm, length, drop in zip(arms, cfg['arms'].values(), cfg['drops'], strict=True):
                arm = arm if arm.coords[0] == node else arm.reverse()
                self.axes.append((arm, length))
                self.crossings.append(xy(arm, drop))
        else:
            line = lines[cfg['link']]
            start, end = cfg['extent']
            if not (0 < start < end < line.length):
                raise ValueError('Invalid link extent')
            self.node = xy(line, (start+end)/2)
            self.axes = [(line.reverse(), line.length-start), (line, end)]
            ids = set()
            for spec in self.exceptions:
                kind, side = spec['type'], spec['side']
                a,b = spec['extent']
                if kind not in ('crossing', 'driveway', 'entrance') or not (
                    start+self.profile['tie']+1.5 < a < b < end-self.profile['tie']-1.5
                    and side in (('both',) if kind=='crossing' else ('left','right'))
                    and spec['id'] not in ids
                    and spec.get('finish','Concrete') in ('Concrete','Asphalt')
                    and (kind=='crossing' or spec['depth']>0)):
                    raise ValueError(('Invalid station exception',spec))
                ids.add(spec['id'])
            if 'entries' in cfg:
                self.steps = list(toes(cfg['entries'], line))
        # Clip the existing road to transverse end sections. Its sides, not an
        # assumed centerline buffer, define curb positions and the number of returns.
        ends = [xy(a, s) for a,s in self.axes]
        box = sh.MultiPoint(ends+[self.node]).envelope.buffer(15)
        self.local = {}
        for name, faces in ground.faces.items():
            pts = faces[:,:,:2]
            ix = np.flatnonzero(((pts.max(1)>box.bounds[:2]) & (pts.min(1)<box.bounds[2:])).all(1))
            self.local[name] = ix
        self.old = np.vstack([ground.faces[k][v] for k,v in self.local.items()])
        self.tree = sh.STRtree(sh.polygons(self.old[:,:,:2]))
        normals = np.cross(self.old[:,1]-self.old[:,0],self.old[:,2]-self.old[:,0])
        self.gradient = -normals[:,:2]/normals[:,2:]
        union = sh.union_all(self.tree.geometries[:len(self.local['Road'])],grid_size=.001)
        region, = [p for p in sh.get_parts(union) if p.contains(sh.Point(self.node))]
        caps = []
        self.spines = []
        for (axis, s), end in zip(self.axes, ends):
            d = left(unit(end-xy(axis, s-.05)))
            cap = sh.LineString([end-11*d, end+11*d])
            region, = [p for p in split(region,cap).geoms if p.contains(sh.Point(self.node))]
            caps.append(cap)
            origin = axis.project(sh.Point(self.node))
            self.spines.append([xy(axis, t) for t in np.linspace(origin,s,math.ceil(s-origin)+1)])
        ring = np.array(sh.orient_polygons(region).exterior.coords)[:-1]
        cuts = {i:j for i,a in enumerate(ring) for j,cap in enumerate(caps)
                if max(sh.distance(sh.points([a,ring[(i+1)%len(ring)]]),cap))<1e-6}
        if len(cuts) != len(caps):
            raise ValueError('Section crosses an unsupported junction')
        self.chains = []
        for i, start in cuts.items():
            j = (i+1)%len(ring)
            pts = [ring[j]]
            while j not in cuts:
                j = (j+1)%len(ring)
                pts.append(ring[j])
            chain = returns(sh.LineString(pts).simplify(.002),cfg.get('radius',0))
            side = ('left' if start == 1 else 'right') if 'link' in cfg else 'corner'+str(start)
            self.chains.append((side, chain, start, cuts[j]))
        self.footprint = region

    @lru_cache(maxsize=16000)
    def height(self, point):
        pt = sh.Point(point)
        ix = self.tree.nearest(pt)
        a = self.old[ix,0]
        if self.tree.geometries[ix].distance(pt) > .00015:
            raise ValueError(f'Outside installed surface {point}')
        return float(a[2] + self.gradient[ix]@(point-a[:2]))

    def vertex(self, point, z=None):
        p = key(point)
        h = round(self.height(p) if z is None else float(z),6)
        if abs(self.verts.setdefault(p,h)-h) > .0001:
            raise ValueError(('Conflicting heights',p,h,self.verts[p]))
        return p

    def add(self, part, mat, points, uv):
        coords = np.array(points)
        a,b = coords[1:]-coords[0]
        if a[0]*b[1] < a[1]*b[0]:
            points = points[::-1]
        self.tris.append((self.name+'/'+part, mat, list(points), np.array([uv(p) for p in points])))

    def surface(self, part, mat, points, uv):
        for tri in cdt(sh.Polygon(points)):
            self.add(part, mat, list(map(key,tri)), uv)

    def route(self, part, points):
        self.routes[self.name+'/'+part] = [list(key(p)) for p in points]

    def chain(self, side, line, start, end):
        p = self.profile
        cap, walk, gutter = p['cap'], p['walk'], p['gutter']
        if min(cap-.06,walk-1.0,gutter-.1,p['rise'],p['tie']-2.,p['step']) <= 0:
            raise ValueError('Invalid street dimensions')
        edges = np.array(line.coords)
        tangents = np.array([unit(d) for d in np.diff(edges,axis=0)])
        normals = np.array([left(d)*-1 for d in tangents])
        # Intersect parallel offsets at bends. Grade down to the parent surface
        # at each cap. Sharp changes of direction get formed corner panels.
        miters = [normals[0]]
        for a,b in zip(normals,normals[1:]):
            miters.append((a+b)/(1+a@b))
        miters.append(normals[-1])
        base = np.r_[0,np.cumsum(np.linalg.norm(np.diff(edges,axis=0),axis=1))]
        junctions = []
        for vgin, address, toe, top in self.steps:
            if line.distance(toe)>7:
                continue
            ab = sorted((line.project(sh.Point(pt)), pt) for pt in toe.coords)
            junctions.append((ab, vgin, address, top))
        breaks = set(base)
        frontage = None
        if 'frontage' in self.cfg:
            from geometry_front import Front
            frontage = Front(self,side,line)
            breaks.update(frontage.stations)
        directions = []
        for ab,*_ in junctions:
            breaks.update(x for x,_ in ab)
        drops = [line.project(sh.Point(c)) for c in self.crossings if line.distance(sh.Point(c))<6]
        ramps = [(s-1.3,s+1.3) for s in drops]
        branches = []
        for spec in self.exceptions:
            if spec['side'] not in ('both',side):
                continue
            lo,hi = sorted(line.project(sh.Point(xy(self.axes[-1][0],s))) for s in spec['extent'])
            breaks.update((lo,hi))
            if spec['type']!='entrance':
                ramps.append((lo,hi))
            if spec['type']!='crossing':
                branches.append((lo,hi,spec))
        for a,b in ramps:
            breaks.update(t for t in (a-1.5,a,b,b+1.5) if 0<t<line.length)
        stations = sorted(breaks)
        samples = [float(x) for a,b in zip(stations,stations[1:])
                   for x in np.linspace(a,b,math.ceil((b-a)/p['step']),endpoint=False)]+[line.length]
        rows = []
        paths = {}
        for s in samples:
            i = min(len(edges)-2,np.searchsorted(base,s,side='right')-1)
            f = (s-base[i])/(base[i+1]-base[i])
            m = miters[i]*(1-f)+miters[i+1]*f
            center = xy(line,s)
            directions.append(m)
            back = center+m*(cap+walk)
            tie = min(1,s/p['tie'],(line.length-s)/p['tie'])
            rise = p['rise'] * min([1]+[max(0,a-s,s-b)/1.5 for a,b in ramps])
            old = self.height(key(center))
            zback = self.height(key(back))
            # Lower the channel instead of building the whole walk over existing steps.
            zcap = old+np.clip(zback-old-p['crossfall']*walk,-.04,.065)
            lip = zcap-rise
            profiles = [(-gutter,lip+.03*gutter),(0,lip),(.019,zcap-rise*.12),
                        (.034,zcap),(cap,zcap),(cap+walk,zback)]
            row = []
            for offset,h in profiles:
                q = center+m*offset
                z = h if tie>=1 else self.height(key(q))*(1-tie)+tie*h
                row.append(self.vertex(q,z))
            rows.append(row)
            paths[s] = row[-1]
        if frontage:
            frontage.pave(rows,samples,directions)
        else:
            self.route(side,[np.mean(row[-2:],axis=0) for row in rows])
        for j,(a,b) in enumerate(zip(rows,rows[1:])):
            s,t = samples[j:j+2]
            ramp = any(u-1.5<(s+t)/2<v+1.5 for u,v in ramps)
            finish = 'Concrete' if ramp else 'SiteSlab'
            for lo,hi,spec in branches:
                if lo<=s<t<=hi and spec['type']=='driveway':
                    finish = spec.get('finish','Concrete')
            for k,mat in enumerate(['Gutter','Curb','Curb','Curb',finish]):
                if frontage and k==4:
                    continue
                part = side+('/walk' if k==4 else '/curb')
                corners = [a[k],a[k+1],b[k+1],b[k]]
                scale = 4.5 if mat=='SiteSlab' else 2 if k==0 else 1.5
                width = [gutter,.115,.022,cap-.034,walk][k]
                v = .5 if mat=='SiteSlab' else width/scale
                uv = dict(zip(corners,[(s/scale,0),(s/scale,v),(t/scale,v),(t/scale,0)]))
                for ix in ([0,1,2],[0,2,3]):
                    self.add(part,mat,[corners[i] for i in ix],uv.get)
        for lo,hi,spec in branches:
            inner = [paths[s] for s in samples if lo<=s<=hi]
            d = unit(np.subtract(inner[-1],inner[0]))
            outer = [self.vertex(q-left(d)*spec['depth']) for q in (inner[0],inner[-1])]
            mat = spec.get('finish','Concrete')
            self.surface(spec['id'],mat,inner+outer[::-1],
                         lambda q:(np.subtract(q,inner[0])@np.array([d,left(d)]).T)/(4 if mat=='Asphalt' else 1.5))
            self.route(spec['id'],np.linspace(np.mean(inner,axis=0),np.mean(outer,axis=0),10))
        for ab,vgin,address,top in junctions:
            (lo,a),(hi,b)=ab
            inner = [paths[s] for s in samples if lo<=s<=hi]
            outer = [self.vertex(a),self.vertex(b)]
            d = unit(np.subtract(b,a))
            self.surface(vgin,'Concrete',inner+outer[::-1],
                         lambda q:(np.subtract(q,a)@np.array([d,left(d)]).T)/1.5)
            mid = np.mean(outer,axis=0)
            self.route(vgin,np.linspace(np.mean(inner,axis=0),mid,6))
            self.entry_checks[address] = dict(id=vgin, toe=mid.tolist(), top=top,
                rise=[round(top-self.height(key(q)),5) for q in [a,mid,b]])
        spine = [self.vertex(q) for q in self.spines[end][::-1]+self.spines[start][1:]]
        # Honor every inherited grade break across the clipped end before
        # triangulating. Fanning from the opposite side can create a steep lip.
        ends = []
        for a,b in [(rows[-1][0],spine[0]),(spine[-1],rows[0][0])]:
            capline = sh.LineString([a,b])
            cuts = set()
            for ix in self.tree.query(capline,predicate='intersects'):
                for q in sh.get_coordinates(self.tree.geometries[ix].intersection(capline)):
                    if min(math.dist(a,q),math.dist(b,q))>.00012:
                        cuts.add(self.vertex(q))
            ends.append(sorted(cuts,key=lambda q:math.dist(a,q)))
        self.surface('road','Asphalt',[r[0] for r in rows]+ends[0]+spine+ends[1],lambda q:(q-self.node)/4)

    def crossing(self,spec):
        """Embed explicitly requested paint by splitting asphalt, never an overlay."""
        a,b = spec['extent']
        axis = self.axes[-1][0]
        center = xy(axis,(a+b)/2)
        d = unit(xy(axis,b)-xy(axis,a))
        n = left(d)
        self.route(spec['id'],[center+t*n for t in np.linspace(-6,6,61)])
        if not spec.get('marked'):
            return
        half = (b-a)/2 - .20
        if half<=0:
            raise ValueError('Crossing too narrow')
        stripes = sh.MultiPolygon([sh.Polygon([center+(offset+x)*n+y*d
                    for x,y in ((-.2,-half),(.2,-half),(.2,half),(-.2,half))])
                    for offset in np.arange(-3.825,4.,.85)])
        old,self.tris = self.tris,[]
        painted = 0
        for part,mat,pts,uv in old:
            poly = sh.Polygon(pts)
            if mat!='Asphalt' or not poly.intersects(stripes):
                self.tris.append((part,mat,pts,uv))
                continue
            vs = np.array([[*q,self.verts[q]] for q in pts])
            normal = np.cross(vs[1]-vs[0],vs[2]-vs[0])
            for finish,surface in [('Stripe',poly.intersection(stripes)),('Asphalt',poly.difference(stripes))]:
                if finish=='Stripe':
                    painted += surface.area
                for tri in cdt(surface):
                    corners = [self.vertex(q,vs[0,2]-normal[:2]@(q-vs[0,:2])/normal[2]) for q in tri]
                    if finish=='Stripe':
                        self.add(spec['id'],finish,corners,lambda q:(q-center)/1.5)
                    else:
                        self.add('road',finish,corners,lambda q:(q-self.node)/4)
        if abs(painted-stripes.area)>.00001:
            raise ValueError('Crossing extends beyond road')

    def build(self):
        for side, line, start, end in self.chains:
            self.chain(side,line,start,end)
        for spec in self.exceptions:
            if spec['type']=='crossing':
                self.crossing(spec)
        for i,points in enumerate(self.spines):
            self.route('road'+str(i),points)
        for i,(axis,s) in enumerate(zip(self.axes,self.crossings)):
            line,_ = axis
            t = line.project(sh.Point(s))
            normal = left(unit(xy(line,t+.05)-xy(line,t-.05)))
            self.route('crossing'+str(i),[s+d*normal for d in np.linspace(-6.,6.,61)])
        if len(self.steps) != len(self.entry_checks):
            raise ValueError('Missing connections')
        self.clip()
        if 'frontage' in self.cfg:
            from geometry_front import finish_lips
            finish_lips(self)

    def clip(self):
        """Cut old triangles only inside the replacement. Share interpolated
        elevations at every crossing of the perimeter and an old terrain edge."""
        footprint = sh.coverage_union_all(sh.polygons([t[2] for t in self.tris]))
        if not footprint.is_valid or footprint.geom_type != 'Polygon' or footprint.interiors:
            raise ValueError('Patch coverage failed')
        if 'protect_from' in self.cfg:
            axis = self.axes[-1][0]
            scope = [q for part,mat,pts,_ in self.tris if part.endswith(('/road','/curb')) for q in pts]
            if max(axis.project(sh.Point(q)) for q in scope) >= self.cfg['protect_from']:
                raise ValueError('Protected approach overlap')
        perimeter = list(footprint.exterior.coords)
        edges = [sh.LineString([a,b]) for a,b in zip(perimeter,perimeter[1:])]
        boundary = sh.STRtree(edges)
        splits = defaultdict(set)
        removed = 0.
        trims = []
        for name, ids in self.local.items():
            faces = self.ground.faces[name]
            for i in ids:
                face = faces[i]
                poly = sh.Polygon(face[:,:2])
                if not poly.intersects(footprint):
                    continue
                if i in self.ground.trims[name]:
                    raise ValueError('Conflicting street edits')
                rest = poly.difference(footprint)
                removed += poly.area-rest.area
                n = np.cross(face[1]-face[0],face[2]-face[0])
                retained = []
                for tri in cdt(rest):
                    if sh.Polygon(tri).area<1e-10:
                        continue
                    points = []
                    for q in tri:
                        z = face[0,2]-n[:2]@(q-face[0,:2])/n[2]
                        pt = sh.Point(q)
                        ix = boundary.nearest(pt)
                        a,b = edges[ix].coords
                        v = key(q)
                        if min(math.dist(v,a), math.dist(v,b))<.00012:
                            v = min((a,b),key=lambda point:math.dist(point,v))
                            z = self.verts[v]
                        elif edges[ix].distance(pt)<1e-7:
                            splits[tuple(sorted([a,b]))].add(self.vertex(v,z))
                        points.append([*v,round(float(z),6)])
                    if len({tuple(v[:2]) for v in points})==3:
                        retained.append(points)
                self.ground.trims[name][i] = retained
                trims.extend(retained)
        for part,mat,points,uv in self.tris.copy():
            chains,ring = subdivisions(points,uv,splits)
            if ring:
                center = self.vertex(np.mean(points,axis=0),np.mean([self.verts[q] for q in points]))
                pivot = uv.mean(axis=0)
                for i,(b,ub) in enumerate(ring):
                    a,ua = ring[i-1]
                    if not i:
                        points[:] = [a,b,center]
                        uv[:] = [ua,ub,pivot]
                    else:
                        self.tris.append((part,mat,[a,b,center],np.array([ua,ub,pivot])))
                continue
            for i,nodes in enumerate(chains):
                if not nodes:
                    continue
                a,b = points[i],points[(i+1)%3]
                c = points[i-1]
                ua,ub,uc = uv[i],uv[(i+1)%3],uv[i-1]
                for v in nodes:
                    u = ua+(ub-ua)*(math.dist(a,v)/math.dist(a,b))
                    self.tris.append((part,mat,[a,v,c],np.array([ua,u,uc])))
                    a,ua = v,u
                points[i] = a
                uv[i] = ua
        count,error = check_seams(self.tris,self.verts,trims)
        self.report = dict(area=footprint.area, area_difference=removed-footprint.area,
                           paired_edges=count, seam_z_error_m=error,
                           seam_vertices=sum(map(len,splits.values()))+len(edges),
                           entries=self.entry_checks)

    def transfer(self):
        pts = [t[2] for t in self.tris]
        vs = np.array([[(*q,self.verts[q]) for q in tri] for tri in pts])
        vec = np.cross(vs[:,1]-vs[:,0],vs[:,2]-vs[:,0])
        altitude = vec[:,2]/np.linalg.norm(np.roll(vs[:,:,:2],1,axis=1)-vs[:,:,:2],axis=-1).max(axis=1)
        grade = np.linalg.norm(vec[:,:2],axis=1)/vec[:,2]
        mats = np.array([t[1] for t in self.tris])
        self.report['min_altitude'] = float(altitude.min())
        self.report['max_grades'] = {str(m):float(max(grade[mats==m])) for m in sorted(set(mats))}
        self.report['triangles'] = len(vs)
        if altitude.min() < .001 or max(grade[mats!='Curb']) > .20:
            raise ValueError(('Inspect sliver or grade',self.report))
        if abs(self.report['area_difference'])>.001:
            raise ValueError('Cut outside supported ground')
        for address,entry in self.entry_checks.items():
            if min(entry['rise'])<.05 or max(entry['rise'])>.20:
                raise ValueError(('First riser out of trial bounds',address,entry))
        if 'link' in self.cfg:
            line = self.axes[-1][0]
            # Include the exact end ties and compare them separately from
            # the body of the walk. The fixed grade wins at the seam.
            walk = [i for i,t in enumerate(self.tris) if t[0].endswith('/walk')]
            at = sh.line_locate_point(line,sh.points(vs[walk,:,:2].mean(1)))
            direction = sh.get_coordinates(sh.line_interpolate_point(line,at+.01))-sh.get_coordinates(
                sh.line_interpolate_point(line,at-.01))
            direction /= np.linalg.norm(direction,axis=1)[:,None]
            gradients = -vec[walk,:2]/vec[walk,2:]
            cross = abs((gradients*direction[:,::-1]*[-1,1]).sum(1))
            along = abs((gradients*direction).sum(1))
            a,b = self.cfg['extent']
            body = np.minimum(at-a,b-at)>self.profile['tie']
            self.report['walk'] = dict(max_cross=float(max(cross)), max_along=float(max(along)),
                                       body_cross=float(max(cross[body])))
            if max(cross[body])>.06 or max(cross)>.105:
                raise ValueError(('Inspect walk crossfall', self.report['walk']))
        if 'frontage' in self.cfg:
            from geometry_front import audit
            self.report['frontage'] = audit(self,vs)
        coords = np.concatenate([vs,np.array([t[3] for t in self.tris])],axis=2).round(6)
        self.new = [[t[1], *a.ravel().tolist()] for t,a in zip(self.tris,coords)]
        self.ids = [t[0] for t in self.tris]
        tree = sh.STRtree(sh.polygons(pts))
        def sample(a):
            q = sh.Point(a)
            i = tree.nearest(q)
            if tree.geometries[i].distance(q)>.0001:
                raise ValueError(a)
            return [*a, round(float(vs[i,0,2] - vec[i,:2]@(a-vs[i,0,:2])/vec[i,2]),6)]
        self.routes = {k:[sample(q) for q in route] for k,route in self.routes.items()}


def retained(ground,name):
    uvs = [(0,1),(1,1),(0,0)]
    result = []
    for i,face in enumerate(ground.faces[name].round(6).tolist()):
        for a,b,c in ground.trims[name].get(i,[face]):
            result.append([name,*a,*uvs[0],*b,*uvs[1],*c,*uvs[2]])
    return result


def run(recipe, out, only=None):
    out.mkdir(parents=True,exist_ok=True)
    lines = street_lines()
    for name,data in recipe['areas'].items():
        if only and only!=name:
            continue
        start = time.perf_counter()
        ground = Ground(data['input'])
        report, routes = {}, {}
        mesh = {'tri':[], 'ids':[]}
        for cfg in data['patches']:
            p = Patch(ground, lines, cfg, recipe['profiles'])
            p.build()
            p.transfer()
            mesh['tri'].extend(p.new)
            mesh['ids'].extend(p.ids)
            routes.update(p.routes)
            report[p.name] = p.report
            print(p.name,{k:v for k,v in p.report.items() if k not in ('entries','frontage')})
        meshes = {m:{'tri':retained(ground,m)} for m in ground.faces}
        meshes['New'] = mesh
        digest = save(out/(name+'.json'),dict(meshes=meshes))
        crossing = {k:routes.pop(k) for k in list(routes) if '/crossing' in k}
        if crossing:
            save(out/(name+'_crossings.json'),crossing)
        save(out/(name+'_routes.json'),routes)
        save(out/(name+'_report.json'),dict(digest=digest,patches=report))
        print(name,digest,round(time.perf_counter()-start,2),'s')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--recipe',default=PROFILE,type=Path)
    cli.add_argument('--out',default=DEFAULT,type=Path)
    cli.add_argument('--area',choices=('Germania','William'))
    cli.add_argument('--refresh-entries',action='store_true',
                     help='Stage candidate controls in the output folder for review only')
    args = cli.parse_args()
    if args.refresh_entries:
        args.out.mkdir(parents=True,exist_ok=True)
        save(args.out/'entries.json',entry_controls())
    else:
        run(read(args.recipe),args.out,args.area)
