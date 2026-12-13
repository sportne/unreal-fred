"""Street runs and their common junction tile. Invoke via run.py.

Axes follow the city's local William/Caroline metric grid. Source mesh edges
are authoritative at all ties. Radii, pavement widths, drainage profiles and
crossing dimensions are visual estimates, not a civil survey. Sources and
dates are described in data/README.md and Saved/phase3m/evidence/evidence.md.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
from math import cos, sin, pi, dist, sqrt, ceil
from struct import pack, unpack

from shapely import Polygon, constrained_delaunay_triangles

from pilot import local, world, signed, blank, mix

SIGNS = (-1,1)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def smooth(t):
    t = min(max(t,0.),1.)
    return t*t*(3-2*t)


def interp(a,b,t):
    return tuple(mix(x,y,t) for x,y in zip(a,b))


def sample(nodes,s):
    xs = [p[0] for p in nodes]
    i = bisect_left(xs,s)
    if i==0 or i==len(xs):
        return nodes[0 if i==0 else -1][1]
    return mix(nodes[i-1][1],nodes[i][1],(s-xs[i-1])/(xs[i]-xs[i-1]))


def boundary(tris):
    counts = Counter((a,b) for t in tris for a,b in zip(t,t[1:]+t[:1]))
    require(max(counts.values())==1,'Non-manifold edge in input or output')
    return {(a,b) for a,b in counts if (b,a) not in counts}


def cut(src,kind,tiles):
    """Retain every triangle outside the selected crosses, preserving UVs."""
    road = kind=='Road'
    out = blank(kind,['Road'] if road else src['materials'])
    xyz = [(x,y,round(z-10 if road else z,7)) for x,y,z in src['vertices']]
    points = [local(p) for p in xyz]
    remap = {}
    retained = {}
    for j,f in enumerate(src['faces']):
        tri = [points[i] for i in f]
        point = tuple(sum(a)/3 for a in zip(*tri))
        owner = [tile for tile in tiles if tile.contains(point)]
        if owner:
            require(len(owner)==1,'Overlapping street tiles')
            tile = owner[0]
            tile.original.append(tri)
            tile.worlds.update((points[i],xyz[i]) for i in f)
            continue
        for i in f:
            if i not in remap:
                remap[i]=len(remap)
                out['vertices'].append(xyz[i])
                x,y,_=xyz[i]
                out['uv0'].append([x/4,-y/4] if road else src['uv0'][i])
        out['slots'].append(0 if road else src['slots'][j])
        out['faces'].append([remap[i] for i in f])
        if not road:
            for a,b in zip(tri,tri[1:]+tri[:1]):
                retained[a,b]=src['materials'][src['slots'][j]]
    if not road:
        for tile in tiles:
            tile.retained=retained
    return out


def nearest(values,t):
    return min(values,key=lambda a:abs(a-t))


class Tile:
    def __init__(self,data,study,road):
        self.continuous=False
        self.frontages=None
        self.data=data
        streets = {s['name']:s for s in study['streets']}
        self.axes = [streets[data[k+'_street']] for k in 'vu']
        self.name = data['u_street']+'_'+data['v_street']
        self.center = [s['bands'][2] for s in self.axes]
        self.side = [1 if s['bands'][0]>s['bands'][2] else -1 for s in self.axes]
        self.params = dict(study['trial'],tie_length=4.,bevel=.012,crown_rise=.091,
                           stripe_width=.4,stripe_gap=.45,stripe_length=2.2)
        self.params.update(data.get('profile',{}))
        self.finish = dict(block='SiteBrick',far='SiteSidewalk')
        self.finish.update(data.get('finish',{}))
        self.repeat = dict(Curb=1.5,Gutter=2.,Asphalt=4.,Stripe=1.5,Concrete=1.5)
        self.repeat.update(data.get('tile_m',{}))
        self.widen = data.get('widen',{})
        self.shift = self.widen.get('amount',0)
        self.bounds,self.backs,self.toes,self.grid = [],[],[],[]
        # Each cut lies exactly on an inherited station. The final course
        # of original cells against the storefronts stays in the old mesh.
        for d,name in enumerate('uv'):
            stations = defaultdict(list)
            for p in road:
                if abs(p[1-d]-self.center[1-d])<.001:
                    stations[round(p[d],2)].append(p[d])
            grid = sorted(sum(g)/len(g) for g in stations.values())
            self.grid.append(grid)
            pair = [self.center[d]+a for a in data[name+'_extent']]
            bounds = [nearest(grid,t) for t in pair]
            require(max(abs(a-b) for a,b in zip(bounds,pair))<.55,
                    f'{name} extent outside source mesh')
            self.bounds.append(bounds)
            a,b,c,e,f = self.axes[d]['bands']
            self.toes.append({self.side[d]:b,-self.side[d]:e})
            vals = [k for k in grid if min(a,b)<k<max(a,b) and min(abs(k-a),abs(k-b))>.01]
            require(len(vals)>0,'Need at least two inherited sidewalk cells')
            self.backs.append({self.side[d]:nearest(vals,a),-self.side[d]:f})
        self.original,self.worlds=[],{}
        self.verts,self.tris,self.mats={},[],[]
        self.crossings,self.samples=[],[]
        self.grade = defaultdict(list)

    def contains(self,p):
        return (all(a<p[i]<b for i,(a,b) in enumerate(self.bounds)) and
                any(b[-1]<p[i]<b[1] for i,b in enumerate(self.backs)))

    def start(self,out):
        self.out=out
        self.edge=boundary(self.original)
        self.nodes=sorted({a for a,b in self.edge})
        self.original_height=Height(self.original)
        self.perimeter = {a:b for a,b in self.edge}
        require(len(self.perimeter)==len(self.edge),'Ambiguous street boundary')
        self.arms = {(d,s):Arm(self,d,s) for d in (0,1) for s in SIGNS}
        self.samples.append((*self.center,'center'))
        for arm in self.arms.values():
            arm.generate()
        for i in SIGNS:
            for j in SIGNS:
                self.corner(i,j)

    def surface(self,mat,tri,uv=None):
        if len(set(tri))<3:
            return
        a,b,c=tri
        det=signed(a,b,c)
        require(abs(det)>1e-10,f'Collapsed {mat} triangle {tri}')
        if det<0:
            tri=(a,c,b)
            if uv:
                uv=(uv[0],uv[2],uv[1])
        if uv is None:
            if self.continuous:
                from block_profiles import bond
                x,y=(a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3
                mat=bond(x,y,mat)
                if self.frontages:
                    mat=self.frontages.finish(x,y,mat)
            def project(p):
                u,v,z=p
                # Match the two different inherited storefront bonds, using
                # integer tile offsets to protect UE's packed UV precision.
                if mat=='BrickV':
                    return ((43.7-v)/2.4-round((43.7-self.center[1])/2.4),
                            (77.225-u)/2.4-round((77.225-self.center[0])/2.4))
                if mat=='SiteBrick':
                    return ((u-9.25)/2.4-round((self.center[0]-9.25)/2.4),
                            (8.75-v)/2.4-round((8.75-self.center[1])/2.4))
                if mat=='SiteSidewalk':
                    return ((u-75)/1.6-round((self.center[0]-75)/1.6),
                            (78-v)/1.6-round((78-self.center[1])/1.6))
                if mat=='SiteSlab':
                    return self.frontages.slab_uv(u,v)
                tile=self.repeat[mat]
                return (u/tile-round(self.center[0]/tile),-v/tile+round(self.center[1]/tile))
            uv=[project(p) for p in tri]
            if mat=='BrickV':
                mat='SiteBrick'
        if signed(*uv)>0:
            uv=[(u,-v) for u,v in uv]
        require(signed(*uv)<-1e-10,f'Collapsed {mat} UV {tri}')
        mesh=self.out
        ids=[]
        for p,st in zip(tri,uv):
            q = tuple(round(a,8) for a in st)
            key = p,q
            if key not in self.verts:
                self.verts[key]=len(mesh['vertices'])
                mesh['vertices'].append(self.worlds.get(p,world(*p)))
                mesh['uv0'].append(q)
            ids.append(self.verts[key])
        if mat not in mesh['materials']:
            mesh['materials'].append(mat)
        mesh['faces'].append(ids)
        mesh['slots'].append(mesh['materials'].index(mat))
        self.tris.append(tuple(tri))
        self.mats.append(mat)

    def quad(self,mat,a,b,c,d):
        self.surface(mat,(a,b,c))
        self.surface(mat,(a,c,d))

    def pavement(self,mat,points):
        # A constrained subdivision preserves collinear input vertices and
        # the original irregular walk-back elevation samples.
        by_xy = {p[:2]:p for p in points}
        shape=Polygon(list(by_xy))
        require(shape.is_valid,'Invalid pavement outline')
        for f in constrained_delaunay_triangles(shape).geoms:
            self.surface(mat,tuple(by_xy[t] for t in list(f.exterior.coords)[:-1]))

    def rim(self,x,y,mat,ramp=False):
        # Profile from pan edge, to toe, arris, bevel, heel, shoulder.
        self.quad('Gutter',x[0],y[0],y[1],x[1])
        self.quad('Concrete' if ramp else mat,x[-2],y[-2],y[-1],x[-1])
        # Each stone is an independent strip in texture space. A shallow
        # recessed V at the end joints is limited to the face and arris.
        size=self.repeat['Curb']
        L=dist(x[1],y[1])
        def rail(r,t):
            a,b,c,d=r[1:5]
            xyz=[a,b,c,d]
            uv=[0,dist(a,b),dist(a,b)+dist(b,c),dist(a,b)+dist(b,c)+dist(c,d)]
            return [(p,(t/size,w/size)) for p,w in zip(xyz,uv)]
        lhs,rhs=rail(x,0),rail(y,L)
        def joint(r):
            if dist(r[0][0],r[1][0])<.04:
                return r
            ps=list(r)
            for j in (1,2):
                p,uv=r[j]
                ps[j]=(p[:2]+(p[2]-.004,),uv)
            return ps
        ends=joint(lhs),joint(rhs)
        def track(j):
            a,b = ends[0][j],ends[1][j]
            if j in (0,3) or min(dist(x[1],x[2]),dist(y[1],y[2]))<.04 or L<.2:
                return [a,b]
            def pt(f):
                return tuple(interp(m,n,f) for m,n in zip(lhs[j],rhs[j]))
            return [a,pt(.014/L),pt(1-.014/L),b]
        def draw(*verts):
            pts,uv=zip(*verts)
            self.surface('Curb',pts,uv)
        for i in range(3):
            a,b=track(i),track(i+1)
            if len(a)==len(b):
                for k in range(len(a)-1):
                    draw(a[k],a[k+1],b[k+1])
                    draw(a[k],b[k+1],b[k])
            else:
                if len(a)>len(b):
                    a,b=b,a
                draw(a[0],b[0],b[1])
                draw(a[0],b[1],b[2])
                draw(a[0],a[1],b[2])
                draw(a[1],b[2],b[3])

    def corner(self,i,j):
        model = self.params
        u,v = self.arms[0,i], self.arms[1,j]
        a,b=u.rows[0][j],v.rows[0][i]
        mat=u.finish(j)
        # Return follows the same profile and pavement elevations as both
        # tangent ends. A widening on one arm extends the other tangent.
        R=model['return_radius']
        cx,cy=a[1][0],a[1][1]+j*R
        delta=(b[1][1]-cy)*j
        require(delta>-.001,'Invalid return tangencies')
        count=max(6,ceil(R*pi/2/.27))
        ring=[a]
        for k in range(1,count+(1 if delta>.001 else 0)):
            q=(pi/2)*k/count
            frac=smooth(q*R/(pi*R/2+max(delta,0)))
            row=[]
            for p,r in zip(a,b):
                rr=j*(cy-p[1])
                require(rr>.05,'Radius too small for shoulder')
                row.append((cx-i*rr*sin(q),cy-j*rr*cos(q),mix(p[2],r[2],frac)))
            ring.append(row)
        ring.append(b)
        turn=count//2
        for k,(x,y) in enumerate(zip(ring,ring[1:])):
            self.rim(x,y,mat if k<turn else v.finish(i))
        poly=u.start[j]+[r[0] for r in ring[1:-1]]+v.start[i][::-1]
        center=(*self.center,self.original_height.at(*self.center))
        for p,r in zip(poly,poly[1:]):
            self.surface('Asphalt',(center,p,r))
        inside = [row[j][-1] for row in u.rows[::-1]] + [r[-1] for r in ring[1:-1]]
        inside += [row[i][-1] for row in v.rows]
        first=u.back_node(j) if u.join else inside[0]
        last=v.back_node(i) if v.join else inside[-1]
        def route(x,y):
            chain=[x]
            while chain[-1]!=y and len(chain)<=len(self.edge):
                chain.append(self.perimeter[chain[-1]])
            return chain
        outside=min(route(first,last),route(last,first)[::-1],key=len)
        if self.frontages and self.name=='George_Caroline' and (i,j)==(1,-1):
            # Constrain the finish boundary across the rear of the ramp.
            # An unconstrained triangulation can zigzag across this line.
            stop=self.frontages.start
            a=next(k for k,p in enumerate(inside) if abs(p[0]-stop)<.0001)
            b=next(k for k,p in enumerate(outside) if abs(p[0]-stop)<.0001)
            self.pavement(mat,inside[:a+1]+outside[:b+1][::-1])
            self.pavement(v.finish(i),inside[a:]+outside[b:][::-1])
            return
        if self.continuous and mat==v.finish(i):
            self.pavement(mat,inside+outside[::-1])
            return
        # Mitre the change of paving bond from the arc to the wall return.
        pi0=len(u.rows)-1+turn
        back=(self.backs[0][i],self.backs[1][j])
        if mat=='SiteBrick':
            # The inherited v-street brick extends to its full walk back.
            # Carry its bond across the final corner cell at the u-street.
            back=(self.axes[0]['bands'][0],back[1])
        po=min(range(len(outside)), key=lambda n:dist(outside[n][:2],back))
        # Where unlike materials meet, follow the retained break instead of
        # assuming the two storefront lines change finish at their crossing.
        # The Caroline brick, for example, stops one short return into George.
        def slot(name):
            return 'SiteBrick' if name=='BrickV' else name
        def retained(a,b):
            return self.retained.get((a,b),self.retained.get((b,a)))
        if slot(mat)!=slot(v.finish(i)):
            breaks=[n for n in range(1,len(outside)-1)
                    if retained(outside[n-1],outside[n])==slot(mat)
                    and retained(outside[n],outside[n+1])==slot(v.finish(i))]
            if breaks:
                po=min(breaks,key=lambda n:abs(n-po))
        self.pavement(mat,inside[:pi0+1]+outside[:po+1][::-1])
        self.pavement(v.finish(i),inside[pi0:]+outside[po:][::-1])


class Arm:
    def __init__(self,tile,d,s):
        self.tile,self.d,self.s=tile,d,s
        self.join=tile.continuous and s==tile.side[d]
        self.name='uv'[d]+('+' if s>0 else '-')
        self.cfg=tile.params
        self.c,self.c2=tile.center[d],tile.center[1-d]
        self.length=s*(tile.bounds[d][int(s>0)]-self.c)
        self.edge=s*(tile.toes[d][s]-self.c)
        self.begin=self.edge+self.cfg['return_radius']
        self.ramp=self.name in tile.data['ramp_legs']
        self.paint=self.name in tile.data['stripe_legs']
        self.cross=self.edge+self.cfg['crossing_offset']
        self.profile={}
        self.starts={}
        self.rows=[]
        self.start={}
        self.station=[]
        self.cut=[]
        self.track={}
        self.limits={}
        for k in SIGNS:
            self.limits[k]=self.offset(tile.toes[1-d][k],k)
            back=tile.backs[1-d][k]
            self.track[k]=sorted((self.axis(p),p[2]) for p in tile.nodes if
                                 abs(p[1-d]-back)<.001 and self.axis(p)>0)
            require(len(self.track[k])>=2,'Short back edge')
        self.cut=sorted((p for p in tile.nodes if abs(self.axis(p)-self.length)<.001),
                        key=lambda p:p[1-d])
        self.crown=nearest([p[1-d] for p in self.cut],self.c2)
        require(abs(self.crown-self.c2)<.001,'Missing centreline')
        self.drive=None
        if tile.frontages and self.join:
            if self.d==1 and tile.name=='William_Caroline':
                self.drive=tile.frontages.caroline
            elif self.d==0 and tile.data['u_street']=='George':
                self.drive=tile.frontages.george
        self.station=self.stations()

    def axis(self,p):
        return self.s*(p[self.d]-self.c)

    def offset(self,x,k):
        return (x-self.c2)*k

    def point(self,u,k,v,z):
        axis=self.tile.bounds[self.d][int(self.s>0)] if self.join and u==self.length else self.c+self.s*u
        xy=(axis,self.c2+k*v)
        return (xy[::-1] if self.d else xy)+(z,)

    def back_node(self,k):
        return min(self.cut,key=lambda p:abs(p[1-self.d]-self.tile.backs[1-self.d][k]))

    def block(self,k):
        return self.s==self.tile.side[self.d] and k==self.tile.side[1-self.d]

    def finish(self,k):
        finish=self.tile.finish
        mat=finish.get('block_'+'uv'[self.d],finish['block']) if self.block(k) else finish['far']
        if self.tile.continuous and self.d==0 and self.s<0 and self.tile.side[1]>0 and mat=='SiteBrick':
            return 'BrickV'
        return 'BrickV' if self.d==1 and mat=='SiteBrick' else mat

    def stations(self):
        m=self.cfg
        req={self.begin,self.length}
        require(self.length-self.begin>.4,'No room to taper into inherited surface')
        if self.ramp or self.paint:
            half=m['crossing_width']*.5
            flare=half+m['flare_length']
            require(self.cross-flare>=self.begin-.0001 and self.cross+flare+.5<self.length,
                    f'{self.name} ramp or apron outside usable arm')
            require(m['stripe_length']<=2*half,'Paint extends beyond lowered lip')
            for width in (half,flare,m['stripe_length']/2):
                for k in SIGNS:
                    u=self.cross+k*width
                    if abs(self.begin-u)>.001:
                        req.add(u)
        for p in self.tile.grid[self.d]:
            u=self.s*(p-self.c)
            if self.begin<u<self.length and min(abs(u-v) for v in req)>.32:
                req.add(u)
        if self.tile.frontages and self.tile.name=='George_Caroline' and self.name=='u+':
            req.add(self.tile.frontages.start)
        if self.drive:
            self.drive.check_stations([self.c+self.s*u for u in req])
        return sorted(req)

    def rim(self,s,k):
        m=self.cfg
        curb=self.limits[k]
        if self.d==0 and self.block(k) and self.tile.shift:
            w=self.tile.widen
            curb-=w['amount']*smooth((w['end']-s)/(w['end']-w['full']))
        if s==self.length and not self.join:
            points=[p for p in self.cut if self.offset(p[1-self.d],k)>curb-.01]
            toe,shoulder=sorted(points,key=lambda p:self.offset(p[1-self.d],k))[:2]
            require(abs(self.offset(toe[1-self.d],k)-curb)<.001,'Cut misses curb')
            return [toe]*5+[shoulder]
        width=self.offset(self.tile.backs[1-self.d][k],k)-curb
        if self.join and s==self.length:
            width=round(width,3)
        d=min(m['ramp_depth'],width-.16)
        # Carry at most 75% of the radius into the return. Keep a useful
        # through strip behind the lowered approach and its flares.
        arc_depth=min(d,.75*m['return_radius'])
        if self.tile.continuous and self.tile.side[0]<0:
            arc_depth=min(d,.5*m['return_radius'])
        d=mix(arc_depth,d,min(1.,(s-self.begin)/1.25)) if self.ramp else arc_depth
        require(d>m['cap_width']+.15,'Insufficient approach depth')
        tie=1. if self.join else smooth((self.length-s)/min(m['tie_length'],self.length-self.begin))
        cap=m['cap_width']*tie
        g=m['gutter_width']*tie
        reveal=m['curb_height']
        back=sample(self.track[k],s)
        if self.join and s==self.length:
            back=self.back_node(k)[2]
        base=back-width*m['target_crossfall']-reveal
        ramp=smooth((abs(s-self.cross)-m['crossing_width']/2)/m['flare_length']) if self.ramp else 1.
        if self.tile.continuous and self.tile.side[0]<0 and self.ramp:
            ramp=min(1,max(0,(abs(s-self.cross)-m['crossing_width']/2)/m['flare_length']))
        z=base if self.join else self.tile.original_height.at(*self.point(s,k,curb,0)[:2])
        z=mix(z,base,tie)
        if self.tile.continuous and not self.join:
            endz=min(self.cut,key=lambda p:abs(self.offset(p[1-self.d],k)-curb))[2]
            span=.136*(self.length-s)
            z=max(endz-span,min(z,endz+span))
        station=self.c+self.s*s
        opening=self.drive and self.block(k) and self.drive.reveal(station)<1.
        if opening:
            ramp=min(ramp,self.drive.reveal(station))
        h=reveal*ramp*tie
        bevel=min(m['bevel']*tie,h*.3)
        def pt(dx,dz):
            return self.point(s,k,curb+dx,z+dz)
        sh=self.point(s,k,curb+d,0)[:2]
        shz=base+reveal+d*m['target_crossfall']
        if opening:
            shz-=reveal*(1-ramp)*(1-d/width)
            # A flush driveway is one plane from the toe to the walk back.
            # Keep the section subdivisions to match the adjoining curb.
            if ramp==0:
                slope=(back-z)/width
                return [pt(-g,g*m['gutter_slope']),pt(0,0),pt(0,0),
                        pt(m['bevel'],m['bevel']*slope),pt(cap,cap*slope),sh+(shz,)]
        if not self.join:
            shz=mix(self.tile.original_height.at(*sh),shz,tie)
            if self.tile.continuous:
                shz=max(shz,z+h-.06)
        return [pt(-g,g*m['gutter_slope']),pt(0,0),pt(.003*ramp*tie,h-bevel),
                pt(m['bevel']*tie,h),pt(cap,h+cap*m['target_crossfall']),sh+(shz,)]

    def generate(self):
        m=self.cfg
        for s in self.station:
            row={k:self.rim(s,k) for k in SIGNS}
            self.rows.append(row)
        crossing=dict(leg=self.name,axis='uv'[self.d],station=self.c+self.s*self.cross,
                      width=m['crossing_width'],ramp=self.ramp,stripes=0,lips=[])
        # Lay out a single ladder between the gutter pans. An off-centre
        # crown can cut a bar in two but must never add a second gap.
        widths={k:self.limits[k]-m['gutter_width']-
                (self.tile.shift if self.d==0 and self.block(k) else 0) for k in SIGNS}
        w,gap=m['stripe_width'],m['stripe_gap']
        pitch=w+gap
        counts={k:max(1,int(widths[k]/pitch)) for k in SIGNS}
        nbar=sum(counts.values())
        first=(widths[1]-widths[-1]-(nbar-1)*pitch-w)/2
        boundaries=[first+pitch*i+j*w for i in range(nbar) for j in (0,1)]
        if self.paint:
            crossing.update(stripes=nbar,stripe_pitch=pitch)
        for k in SIGNS:
            for s,t,x,y in zip(self.station,self.station[1:],self.rows,self.rows[1:]):
                ramp=self.ramp and abs((s+t)/2-self.cross)<m['crossing_width']/2+m['flare_length']
                if self.drive and self.d==1 and self.block(k) and self.drive.inside(self.c+self.s*(s+t)/2):
                    for j in (0,2,3,4):
                        self.tile.quad('Asphalt',x[k][j],y[k][j],y[k][j+1],x[k][j+1])
                else:
                    self.tile.rim(x[k],y[k],self.finish(k),ramp)
            # Retain the original tie subdivisions away from the crossing.
            width,count=widths[k],counts[k]
            space=(width-count*w-(count-1)*gap)/2
            require(space>.02,'Stripe width exceeds lane')
            tie_bands=[(space+pitch*i+j*w)/width for i in range(count) for j in (0,1)]
            bands=[0]+sorted(k*p/width for p in boundaries if k*p>1e-7)+[1]
            painted=[((a+b)*.5*width*k-first)%pitch<w for a,b in zip(bands,bands[1:])]
            sections=[]
            for s,r in zip(self.station,self.rows):
                if s==self.length and not self.join:
                    section=sorted((p for p in self.cut if -.001<self.offset(p[1-self.d],k)<self.limits[k]+.001),
                                   key=lambda p:k*p[1-self.d])
                else:
                    tie=1. if self.join else smooth((self.length-s)/min(m['tie_length'],self.length-self.begin))
                    center=self.point(s,k,0,0)[:2]
                    height=0 if self.join else self.tile.original_height.at(*center)
                    crest=max(r[1][0][2],r[-1][0][2])+m['crown_rise']
                    if self.tile.continuous:
                        # On steep cross-slopes a camber parallel to the
                        # hillside avoids a false ridge at the centreline.
                        crest=min(crest,(r[1][0][2]+r[-1][0][2])/2+.17)
                    crown=center+(mix(height,crest,tie),)
                    section=[crown]
                    # Outside the paint and uneven inherited ties there is
                    # no need to carry a full row of stripe subdivisions.
                    at_paint=self.paint and abs(s-self.cross)<=m['stripe_length']/2+.001
                    for f in (bands[1:-1] if at_paint else tie_bands if tie<1 else [.5]):
                        a,b,z=interp(crown,r[k][0],f)
                        if tie<1:
                            # Blend the *residual* roughness, never blend
                            # crown or pan twice (that creates a spine).
                            pan=self.tile.original_height.at(*r[k][0][:2])
                            z+=(1-tie)*(self.tile.original_height.at(a,b)-mix(height,pan,f))
                        section.append((a,b,z))
                    section.append(r[k][0])
                sections.append(section)
            self.start[k]=sections[0]
            for s,t,a,b in zip(self.station,self.station[1:],sections,sections[1:]):
                marked=self.paint and abs((s+t)/2-self.cross)<m['stripe_length']/2
                if (t==self.length and not self.join) or len(a)!=len(b):
                    self.tile.pavement('Asphalt',a+b[::-1])
                else:
                    for n in range(len(a)-1):
                        mat='Stripe' if marked and painted[n] else 'Asphalt'
                        self.tile.quad(mat,a[n],b[n],b[n+1],a[n+1])
            if self.ramp:
                p=self.rim(self.cross,k)[1]
                crossing['lips'].append(p[:2])
                for f in (-.06,.06,.7):
                    x,y,z=self.point(self.cross,k,self.offset(p[1-self.d],k)+f,0)
                    self.tile.samples.append((x,y,self.name+('_pan' if f<0 else '_ramp')))
        if self.paint or self.ramp:
            self.tile.crossings.append(crossing)
        for u in (self.length-.03,(self.begin+self.length)/2,self.begin+.15):
            for k in SIGNS:
                for v,kind in ((self.limits[k]+.7,'walk'),(self.limits[k]*.5,'lane')):
                    x,y,z=self.point(u,k,v,0)
                    self.tile.samples.append((x,y,self.name+'_'+kind))

class Height:
    """Local vertical samples on actual triangles, including the old ties."""
    def __init__(self,triangles):
        self.cells=defaultdict(list)
        for a,b,c in triangles:
            det=signed(a,b,c)
            if det>1e-10:
                xs,ys,_=zip(a,b,c)
                for x in range(int(min(xs)),int(max(xs))+1):
                    for y in range(int(min(ys)),int(max(ys))+1):
                        self.cells[x,y].append((a,b,c,det))

    def at(self,x,y):
        p=x,y
        for a,b,c,d in self.cells[int(x),int(y)]:
            t,r=signed(p,b,c)/d,signed(a,p,c)/d
            if min(t,r,1-t-r)>-1e-7:
                return t*a[2]+r*b[2]+(1-t-r)*c[2]
        raise ValueError(f'No supporting surface at {x} {y}')


def check(tile,probes):
    edge=boundary(tile.tris)
    if not tile.continuous:
        require(edge==tile.edge,f'Boundary mismatch {len(edge-tile.edge)}, {list(edge-tile.edge)[:2]}')
    tested=Height(tile.tris)
    for x,y,kind in tile.samples:
        z0=tile.original_height.at(x,y)
        z=tested.at(x,y)
        e,n,_=world(x,y,z)
        probes.append(dict(tile=tile.name,u=x,v=y,kind=kind,x_cm=round(100*e,5),
                           y_cm=round(-100*n,5),old_z_cm=round(100*z0,4),new_z_cm=round(100*z,4)))
    worst=(1,None)
    for (a,b,c),mat in zip(tile.tris,tile.mats):
        area=signed(a,b,c)
        du=((b[2]-a[2])*(c[1]-a[1])-(b[1]-a[1])*(c[2]-a[2]))/area
        dv=((b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0]))/area
        lengths=[dist(a,b),dist(b,c),dist(a,c)]
        h=area*sqrt(1+du*du+dv*dv)/max(lengths)
        if h<worst[0]:
            worst=(h,(a,b,c,mat))
        tile.grade[mat].append((sqrt(du*du+dv*dv),a,b,c))
    grades={k:round(100*max(a[0] for a in v),3) for k,v in tile.grade.items() if k!='Curb'}
    require(worst[0]>.001,f'Needle triangle in curb or transition {worst}')
    area=sum(signed(*f) for f in tile.tris)*.5
    require(abs(area-sum(signed(*f) for f in tile.original)*.5)<(.005 if tile.continuous else .000001),'Street footprint changed')
    return dict(name=tile.name,u_extent=tile.bounds[0],v_extent=tile.bounds[1],cut_faces=len(tile.original),
                new_faces=len(tile.tris),boundary_edges=len(edge),grades=grades,projected_m2=round(area,6),
                crossings=tile.crossings,min_triangle_altitude_mm=round(worst[0]*1000,4))


def build(recipe,out):
    """Create one source-preserving transfer for any disjoint set of tiles."""
    points=[local(p) for p in recipe['_road']['vertices']]
    tiles=[Tile(r,recipe['_study'],points) for r in recipe.get('junctions',[recipe])]
    continuous=recipe.get('continuous',False)
    fronts=None
    if 'frontages' in recipe:
        from frontages import Frontages
        fronts=Frontages(recipe)
    for t in tiles:
        t.continuous=continuous
        t.frontages=fronts
    road=cut(recipe['_road'],'Road',tiles)
    if continuous:
        from block_profiles import prepare
        source=prepare(recipe['_walk'])
        if fronts:
            fronts.split_stop(source)
    else:
        source=recipe['_walk']
    walk=cut(source,'Sidewalk',tiles)
    if continuous:
        from block_profiles import finish_strip
        from upstand import upstand
        finish_strip(walk)
        upstand(walk,fronts)
    patch=blank('Junction',[])
    probes=[]
    records=[]
    for t in tiles:
        t.start(patch)
        records.append(check(t,probes))
    if continuous:
        before=boundary([f for t in tiles for f in t.original])
        after=boundary([f for t in tiles for f in t.tris])
        require(before==after,f'Open block seam {len(after-before)} {list(after-before)[:2]}')
    meshes=[road,walk,patch]
    if fronts:
        original=next(t.original_height for t in tiles if t.name=='William_Caroline')
        meshes.append(fronts.complete(walk,patch,probes,original))
    actors=[dict(name=m['name'].removeprefix('SM_3'),mesh=m['name'],position=[0.,0.,10.]) for m in meshes]
    hide=['SM_Road','L_Site_Sidewalk']
    if fronts:
        hide+=['SM_Alley','L_Site_Ground','SM_Ground']
    site=dict(meshes=meshes,instances=actors,materials={k:k for m in meshes for k in m['materials']},
              hide=hide,disable_collision=hide,collision=[a['name'] for a in actors])
    half=[unpack('ee',pack('ee',*p)) for p in patch['uv0']]
    det=min(-signed(*(half[i] for i in f)) for f in patch['faces'])
    require(det>1e-7,'Half-precision UV collapse on street')
    report=dict(tiles=records,half_uv_min_det=det)
    if fronts:
        report['frontages']=fronts.report
    for stem,data in (('site',site),('probes',probes),('report',report)):
        (out/(stem+'.json')).write_text(json.dumps(data,separators=(',',':')))
