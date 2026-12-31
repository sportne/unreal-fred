"""Sign schedule. Reuse poles before adding curbside clutter.

A plate is a face toward its approaching viewer. Restrain speed reminders to
arterial changes and long gaps. Crossing warnings belong to uncontrolled
through approaches, not to a STOP or a conflicting traffic signal.
"""
from collections import defaultdict
import math
import signs
from layout import Layout, OUT, delta, distance, dot, flip, normal, toward


def road(name):
    return bool(name) and ' To ' not in name and name != 'Unnamed'


def distinct(arms):
    selected = {}
    for a in sorted(arms, key=lambda a:-a['length']):
        if road(a['name']) and not a['ramp']:
            selected.setdefault(a['name'], a)
    return list(selected.values())


def candidate(a):
    for key, sign in (('right',1),('left',-1)):
        for s in a[key]:
            yield s, sign


def at(frame,p):
    origin, tangent = frame
    v = delta(p,origin)
    return dot(v,tangent), dot(v,normal(tangent))


class Placements(Layout):
    def __init__(self, root=OUT, *, survey=OUT/'network/junctions.json'):
        super().__init__(root, survey=survey)
        self.local_signs = defaultdict(list)
        self.arrows = set()
        self.warned = []
        self.names = set()
        self.metrics = defaultdict(int)

    def new(self,prefix,j,a,s):
        key = prefix+'_'+a['id']
        self.add_pole(key,s['xyz'],'post',j['id'],height_cm=217,arm=a['id'],station=s['station'])
        self.local_signs[j['id']].append(key)
        return key

    def plate(self,host,key,face,center,side=0,*,extension_cm=0):
        p = self.poles[host]
        corner = p['junction']
        blade = not key.startswith('@')
        if p['kind'] == 'post':
            radius = signs.RADIUS
            if not blade:
                top = center+signs.dimensions(key)[1]/2
                p['height_cm'] = max(p['height_cm'],math.ceil(top-5))
        else:
            assert p['kind'] in ('mast','retained') and center<535, (host,key)
            radius = 14.9-.006*center
        name = f"{host}_{sum(row['host']==host for row in self.plates)}"
        row = dict(id=name, host=host, junction=corner, xyz=p['xyz'],
                   key=key, facing=face, center_cm=center, radius_cm=radius, side=side)
        if extension_cm:
            row['extension_cm'] = extension_cm
        self.plates.append(row)

    def seek(self, j, a, station, bias=0, near=0, radius=16, right=True):
        """Prefer the signed shoulder. Only use the opposite side if necessary."""
        options = []
        for s, sign in candidate(a):
            err = s['station']-station
            if abs(err)>radius or s['station']<near or not self.clear(s['xyz']):
                continue
            cost = abs(err)+bias*max(0,-err) + 10*s['foot_delta'] \
                + (13 if (sign==1)!=right else 0) + (.5 if s['finish']=='ground' else 0)
            options.append((cost, s, sign))
        return min(options,key=lambda x:x[0])[1:] if options else (None,None)

    def controls(self):
        for j in self.j.values():
            q = self.q[j['id']]
            for aid in q['stops']+q['yields']:
                a = self.arms[aid]
                painted = self.bars.get(aid)
                zebra = max([0.]+[r['station'] for r in self.zebra[aid] if r['station'] < 18])
                target = painted or max(zebra+2.1, max(b['width']/2 for b in j['arms'] if b!=a)+3.7)
                # Prefer the conventional right approach, unless it would
                # separate the sign conspicuously from its own stop bar.
                s, side = self.seek(j,a,target,bias=1,near=zebra+1.45 if zebra else 0,
                                    radius=5 if painted else 16)
                if not s:
                    s, side = self.seek(j,a,target,bias=1)
                if not s:
                    self.notes.append(('control',aid))
                    continue
                key = '@stop' if aid in q['stops'] else '@yield'
                host = self.new('Control',j,a,s)
                self.plate(host,key,s['out'],271 if q['all_way'] else 251)
                if q['all_way']:
                    self.plate(host,'@allway',s['out'],222)
                self.metrics['control_left'] += int(side<0)
                self.metrics['controlled'] += 1

    def directions(self):
        for j in self.j.values():
            q=self.q[j['id']]
            if j['hold'] or any(a['ramp'] or a['divided'] for a in j['arms']):
                continue
            for a in sorted(j['arms'],key=lambda arm:bool(arm['hold'])):
                if not a['incoming'] or not road(a['name']):
                    continue
                other = [b for b in j['arms'] if (b['incoming'] or b['outgoing']) and road(b['name']) and
                         b['name']!=a['name'] and abs(dot(a['out'],b['out']))<.52]
                if not other or len({b['name'] for b in other})!=1:
                    continue
                # Only show an arrow where there is a road to turn into.
                # An arriving-only T leg gets a DO NOT ENTER instead.
                # This also excludes the change to two-way on Amaret at Race.
                if any(b['incoming']==b['outgoing'] for b in other) or not any(
                        b['outgoing'] for b in other):
                    continue
                paths = [b['out'] if b['outgoing'] else flip(b['out']) for b in other]
                if min(dot(v,paths[0]) for v in paths) < .75:
                    continue
                key = '@oneway_' + ('right' if dot(normal(a['out']),paths[0])>0 else 'left')
                aid = a['id']
                host = 'Control_'+aid
                if host in self.poles:
                    z = self.poles[host]['height_cm'] + 26
                else:
                    # Work on an existing mast where the higher one-way arrow
                    # clears the crossing apparatus and faces the arriving lane.
                    choices = []
                    for h,p in self.poles.items():
                        if p['junction']!=j['id'] or p['kind'] not in ('retained','mast'):
                            continue
                        station, offset = at((j['xy'],a['out']),p['xyz'])
                        if abs(offset)>1 and distance(p['xyz'],j['xy'])<16:
                            if h not in self.arrows:
                                choices.append((abs(station+7)+abs(offset-6), h))
                    if choices:
                        host, z = min(choices)[1], 416
                    else:
                        s, side = self.seek(j,a,10)
                        if s:
                            host, z = self.new('Oneway',j,a,s), 234
                        else:
                            # The short Hanover connector has room only on
                            # the far corner. Face it from the reverse of
                            # the same install, using the opposite arrow.
                            other_side = [r for r in self.plates if r['junction']==j['id']
                                          and r['key'].startswith('@oneway_')
                                          and dot(r['facing'],a['out'])<-.98
                                          and r['key']!=key]
                            if not other_side:
                                self.notes.append(('oneway',aid))
                                continue
                            rev = other_side[0]
                            host,z = rev['host'],rev['center_cm']
                self.plate(host,key,a['out'],z)
                self.arrows.add(host)

    def wrong_way(self):
        # A single-faced prohibition faces the intersection, never a
        # legal approach. Limit these to transitions and T junctions.
        for j in self.j.values():
            if j['hold'] or any(
                    a['ramp'] or a['divided'] for a in j['arms']):
                continue
            for a in j['arms']:
                if a['outgoing'] or not a['incoming'] or not road(a['name']):
                    continue
                if any(b['outgoing'] and not b['incoming'] and
                       dot(a['out'],b['out']) < -.7 for b in j['arms']):
                    continue
                same = 'Control_'+a['id']
                if same in self.poles and not self.q[j['id']]['all_way']:
                    self.plate(same,'@closed',flip(a['out']),251)
                else:
                    s,_ = self.seek(j,a,8, right=False)
                    if s:
                        self.plate(self.new('Exit',j,a,s),'@closed',flip(s['out']),251)

    def warnings(self):
        for aid, rows in self.zebra.items():
            a = self.arms[aid]
            j = self.node[aid]
            q = self.q[j['id']]
            if q['controller'] or j['hold'] or aid in q['stops']+q['yields'] or a['ramp']:
                continue
            # Do not double plate the same pair of legs. Cover each direction
            # at its first crossing through this junction.
            if not a['incoming'] or not road(a['name']):
                continue
            row = max(rows,key=lambda r:r['station'])
            if row['station'] > 23 or a['length']<19:
                continue
            # A tree well, existing installation or driveway can occupy
            # the right shoulder. Mirror the arrow if using the left.
            choices = [(s,side) for s,side in candidate(a) if self.clear(s['xyz']) and
                       row['station']+1.42 <= s['station'] <= row['station']+6.5]
            if not choices and aid == '353117s':
                # The skewed William ladder spans the midpoint of the
                # Adams–Stafford link. The far half is indexed at Stafford.
                for seat, other in candidate(self.arms['353117e']):
                    t = a['length'] - seat['station']
                    if self.clear(seat['xyz']) and 1.42 <= t-row['station'] <= 6.5:
                        choices.append((dict(seat,station=t,out=flip(seat['out'])), -other))
            if not choices:
                continue
            s,side = min(choices,key=lambda r:(r[1]<0,abs(r[0]['station']-row['station']-2.3)))
            h=self.new('Cross',j,a,s)
            self.plate(h,'@ped',s['out'],298)
            self.plate(h,'@down_left' if side==1 else '@down_right',s['out'],225)
            self.warned.append((aid,j['id'],a['name'],s))
        # A single ladder across a two-way through road has two approaches.
        # For the exiting driver the pole belongs before the ladder, on the
        # other shoulder. It must not occupy a side street or an existing ramp.
        done = set()
        for aid,jid,name,s in self.warned:
            a,j = self.arms[aid], self.j[jid]
            if (jid,name) in done or not a['outgoing'] or any(
                    dot(a['out'],v['out']) < -.65 and v['id'] in self.q[jid]['stops'] for v in j['arms']):
                continue
            done.add((jid,name))
            rows = [v for v in j['arms'] if v['name']==name and v['id']!=aid and
                    v['incoming'] and dot(v['out'],a['out']) < -.75]
            if len(rows)!=1 or any(other==rows[0]['id'] for other,_,_,_ in self.warned):
                continue
            z = max(x['station'] for x in self.zebra[aid])
            available = [s for s in a['left'] if self.clear(s['xyz']) and 1.42 < z-s['station'] < 4.8]
            if available:
                seat=min(available,key=lambda s:abs(s['station']-z+2.2))
                host=self.new('Back',j,a,seat)
                self.plate(host,'@ped',flip(seat['out']),298)
                self.plate(host,'@down_left',flip(seat['out']),225)

    def blades(self):
        for jid,j in self.j.items():
            q = self.q[jid]
            if not q['label']:
                continue
            group = next((g['nodes'] for g in self.obs['controllers'] if g['nodes'][0]==jid), [jid])
            arms = [a for k in group for a in self.j[k]['arms']]
            names = distinct(arms)
            if len(names)<2:
                continue
            near = self.local_signs[jid]
            if q['controller']:
                near = [h for h,p in self.poles.items() if p['junction'] in group and
                        p['kind']=='mast'] + [h for h,p in self.poles.items() if
                        p['junction'] in group and p['kind']=='retained'] + near
            near = [h for h in near if not h.startswith(('Cross_','Back_'))]
            if not near:
                seats = []
                for a in arms:
                    if not road(a['name']):
                        continue
                    s,side=self.seek(j,a,9)
                    if s:
                        seats.append((abs(s['station']-9)+(not a['incoming'])+2*(side==-1),a,s))
                if not seats:
                    self.notes.append(('label',jid))
                    continue
                _,a,s=min(seats,key=lambda row:row[0])
                near=[self.new('Name',j,a,s)]
            # Crossed blades share a post. Favor a plain support over an
            # arrow cluster when both are available.
            host = min(near,key=lambda h:(h in self.arrows,self.poles[h].get('height_cm',0)))
            self.names.add(jid)
            pole=self.poles[host]
            loc=pole['xyz']
            extension = 0
            if pole['kind']=='post':
                traffic = [(r['key'], r['center_cm']) for r in self.plates
                           if r['host']==host and r['key'].startswith('@')]
                if traffic:
                    pole['height_cm'] = signs.blade_post_height(pole['height_cm'], traffic)
                    extension = signs.SHARED_EXTENSION
            brown = (-920 <= j['xy'][1] <= 660 and -630 <= j['xy'][0] <= 405)
            for i,a in enumerate(names):
                key=('brown:' if brown else '')+a['name']
                f=normal(a['out'])
                if pole['kind']=='post':
                    center=pole['height_cm']+signs.FIRST_CENTER+i*(signs.PITCH+extension)
                    side=0
                else:
                    # Project toward the street, as opposed to a facade.
                    center=448+i*signs.PITCH
                    side = 1 if dot(delta(j['xy'],loc),normal(f))>0 else -1
                self.plate(host,key,f,center,side,extension_cm=extension if i else 0)
        # The existing square has two authored blade sets, supplemented by
        # the perpendicular George street sets supplied by square_traffic.

    def speeds(self):
        reminders = defaultdict(list)
        for j in self.j.values():
            q = self.q[j['id']]
            if j['hold']:
                continue
            for a in j['arms']:
                name = a['name']
                if not road(name) or a['ramp'] or not a['outgoing'] or a['length']<70:
                    continue
                change = any(b['name']==name and b['incoming'] and b['speed']!=a['speed']
                             and dot(b['out'],a['out']) < -.6 for b in j['arms'])
                if not change and (a['speed']<=25 or not q['controller'] or a['length']<100):
                    continue
                opts = [s for s in a['left'] if s['station']>=15 and self.clear(s['xyz'],3.5)]
                if not opts:
                    continue
                s=max(opts,key=lambda r:r['station'])
                if not change and any(distance(s['xyz'],p)<350 and dot(f,s['out'])>.5
                                      for p,f in reminders[name]):
                    continue
                host=self.new('Speed',j,a,s)
                self.plate(host,'@speed_'+str(a['speed']),flip(s['out']),253)
                reminders[name].append((s['xyz'],s['out']))

    def arrange(self):
        self.prepare()
        self.controls()
        self.directions()
        self.warnings()
        self.wrong_way()
        self.blades()
        self.speeds()
        print('Signed street junctions',len(self.names),'through warnings',len(self.warned),dict(self.metrics))
        return self


if __name__ == '__main__':
    Placements().arrange().write()
