"""R16B–D. Join tested curb positions, old mounts and new displays.

All planning uses east, north and absolute NAVD88 metres. Directions are
outward from the junction or from a sign to its intended reader.
"""
from collections import Counter, defaultdict
import json
import math

from inventory import OUT, EVIDENCE, build
import signals
import signals_existing
import square_traffic
from network_ground import sh

PAD = 1.75


def xy(v):
    return v[:2]


def delta(a, b):
    return a[0]-b[0], a[1]-b[1]


def dot(a, b):
    return a[0]*b[0] + a[1]*b[1]


def normal(a):
    return -a[1], a[0]


def flip(v):
    return -v[0], -v[1]


def move(a, b, k):
    return a[0]+k*b[0], a[1]+k*b[1]


def toward(a, b):
    v = delta(b, a)
    return (v[0]/math.hypot(*v), v[1]/math.hypot(*v))


def cm(xyz):
    return [100*xyz[0], -100*xyz[1], 100*(xyz[2]-10)]


def distance(a, b):
    return math.hypot(*delta(a, b))


class Layout:
    def __init__(self, root=OUT, *, survey=OUT/'network/junctions.json'):
        self.root = root
        network = json.loads(survey.read_bytes())
        self.obs = json.loads(EVIDENCE.read_bytes())
        self.j = {j['id']:j for j in network['junctions']}
        self.q = build(network, self.obs)
        assert self.q == json.loads((root/'controls.json').read_bytes())
        self.arms = {a['id']:a for j in self.j.values() for a in j['arms']}
        self.node = {a['id']:j for j in self.j.values() for a in j['arms']}
        self.poles, self.plates, self.parts, self.notes = {}, [], [], []
        self.bins = defaultdict(list)
        self.ped = defaultdict(list)
        self.beams = []
        self.shown = set()
        self.control = {}
        self.assigned = {}
        self.before = [r for r in signals_existing.existing() if r['host'] != 'FW_Signal']
        self.zebra = defaultdict(list)
        self.bars = {}
        self.paint = json.loads((OUT/'network/markings.json').read_bytes())
        for aid, rows in self.paint['prior'].items():
            self.zebra[aid].extend(rows)
        for row in self.paint['markings']:
            if row['role'] == 'crossing':
                self.zebra[row['arm']].append(row)
            if row['role'] == 'stop':
                self.bars[row['arm']] = row['station']
        # See cross_geometry.OLD_BARS and the Market Square supplement.
        self.bars.update({'353072s':13.5, '353419s':8.21})
        # Do not seat a post or lamp inside a new landing or on the ramp.
        self.landings = [point['xy'] for rows in self.zebra.values() for z in rows
                         for point in z['access'].values()]
        self.index = sh.STRtree(sh.points(self.landings))

    @staticmethod
    def block(site):
        return tuple(int(v//10) for v in site[:2])

    def local(self, site):
        x, y = self.block(site)
        for u in range(x-1, x+2):
            for v in range(y-1, y+2):
                yield from self.bins[u, v]

    def clear(self, site, margin=PAD):
        if any(distance(q, site) < margin for q in self.local(site)):
            return False
        return not self.index.query(sh.Point(site[:2]), predicate='dwithin', distance=1.43).size

    def add_pole(self, name, xyz, kind, junction, **kw):
        assert name not in self.poles, name
        self.bins[self.block(xyz)].append(xyz)
        self.poles[name] = dict(id=name, xyz=xyz, kind=kind, junction=junction, **kw)

    def lit(self, junction, parts, phase, arm):
        self.parts.extend(parts)
        for part in parts:
            if part['mesh'].endswith(('WalkHead','SignalHead')):
                self.assign(junction, part, phase, arm)

    def assign(self, junction, part, phase, arm):
        ctrl = self.control[self.q[junction]['controller']]
        assert part['id'] not in self.assigned
        self.assigned[part['id']] = dict(arm=arm, phase=phase, controller=ctrl['id'])
        ctrl['heads'].append(dict(xyz_cm=part['xyz_cm'], phase=phase))

    def phases(self):
        self.phase = {}
        for index, g in enumerate(self.obs['controllers']):
            a, b = g['stages']
            self.phase.update({key: f for f, phase in enumerate((a,b)) for key in phase})
            key = g['nodes'][0]
            group = [self.j[jid] for jid in g['nodes']]
            pos = [sum(j['xy'][i] for j in group)/len(group) for i in (0, 1)]
            self.control[key] = dict(id=key, xy=pos, axis=self.arms[a[0]]['out'], heads=[])
            # A small, reproducible offset makes consecutive one-way signals
            # turn over in street order. Gaming time, not a city timing plan.
            main = self.arms[a[0]]['name']
            if main in ('William St', 'Amelia St'):
                sign = 1 if main == 'William St' else -1
                self.control[key]['offset'] = round(6-sign*dot(pos, (.894427,.447214))/10) % 64
            for j in group:
                for r in j['arms']:
                    aid = r['id']
                    if aid in self.phase:
                        continue
                    # An exit-only or split carriageway also has a crossing axis.
                    def match(src):
                        v = self.arms[src]
                        return abs(dot(r['out'],v['out'])) + .15*(r['name']==v['name'])
                    self.phase[aid] = self.phase[max(a+b,key=match)]

    def retain(self):
        for head in self.before:
            jid = head['junction']
            host, xyz = head['host'], head['base']
            if host not in self.poles:
                self.add_pole(host, xyz, 'retained', jid, mast=head['mast'])
            vehicle = head['kind'] == 'vehicle'
            arms = self.q[jid]['signals']
            best = max(arms,key=lambda key: (dot(self.arms[key]['out'],head['facing'])
                       if vehicle else abs(dot(self.arms[key]['out'],head['facing']))))
            if vehicle:
                self.shown.add(best)
                assert dot(self.arms[best]['out'], head['facing']) > .98
                if not head['square']:
                    self.beams.append(sh.LineString([xy(xyz),xy(head['xyz'])]))
            self.assign(jid,head,self.phase[best],best)

    def square(self):
        for jid, data in square_traffic.plan().items():
            for row in data['posts']:
                self.parts.extend(signals.post(**{k:row[k] for k in ('xyz','mast','facing')},key=row['id']))
                self.add_pole(row['id'],row['xyz'],'mast' if row['mast'] else 'pedestrian',jid)
            for row in data['arms']:
                arm = row['arm']
                parts = signals.arm(row['id'],**{k:row[k] for k in ('xyz','facing','reach','stations','side')})
                self.lit(jid,parts,self.phase[arm],arm)
                self.shown.add(arm)
            for row in data['peds']:
                # The George corner light already supports a one-way control,
                # but had no animated signal for retain() to discover.
                if row['host'] not in self.poles:
                    assert row['host'] == 'L02_G_001'
                    self.add_pole(row['host'],row['xyz'],'retained',jid,mast=row['mast'])
                aid = row['arm']
                self.lit(jid,square_traffic.pedestrian(row),1-self.phase[aid],aid)
            self.plates.extend(dict(r,junction=jid) for r in data['plates'])

    def vehicles(self):
        # Near-side and far-side candidates may belong to another leg of the
        # same physical intersection. Use a single set of conflict checks.
        pending = []
        for group in self.obs['controllers']:
            nodes = [self.j[k] for k in group['nodes']]
            for aid in sum(group['stages'], []):
                if aid in self.shown:
                    continue
                j, a = self.node[aid], self.arms[aid]
                f, center = a['out'], j['xy']
                choices = []
                for b in (b for n in nodes for b in n['arms']):
                    for s in b['right']+b['left']:
                        # The full-width mast apron must clear the lowered
                        # Germania ramp. The 9.75 m seat fits only a slim post.
                        if b['id']=='353920e' and s['offset']<0 and s['station']<11:
                            continue
                        p = s['xyz']
                        rel = delta(p,center)
                        back, ofs = -dot(rel,f), dot(rel,normal(f))
                        if back < -15 or back > 29 or abs(ofs) < a['width']*.28:
                            continue
                        kit = signals.fit(j, a, s)
                        if not kit:
                            continue
                        vec = signals.arm_vector(f,kit['side'])
                        end = move(p,vec,kit['reach'])
                        beam = sh.LineString([xy(p),end])
                        score = (abs(back-(8 if len(nodes)==1 else 16))
                                 + .34*abs(abs(ofs)-a['width']/2-.9)
                                 + (10 if back < 1 else 0) + (5 if kit['side'] == -1 else 0)
                                 + (9 if len(kit['stations']) == 1 else 0)
                                 + (2 if s['finish']=='ground' else 0) + 24*s['foot_delta'])
                        choices.append((score, s, kit, beam, b['id']))
                pending.append((len(choices), aid, sorted(choices,key=lambda c:c[0])))
        for _,aid,choices in sorted(pending):
            for _, s, kit, beam, owner in choices:
                if not self.clear(s['xyz']) or any(beam.distance(b) < 1.1 for b in self.beams):
                    continue
                p = s['xyz']
                jid = self.node[aid]['id']
                host = 'M_' + aid
                self.beams.append(beam)
                self.add_pole(host,p,'mast',jid,arm=aid,site=owner,station=s['station'])
                self.parts += signals.post(host,p,True,signals.arm_vector(kit['facing'],kit['side']))
                self.lit(jid,signals.arm(host,p,**kit),self.phase[aid],aid)
                self.shown.add(aid)
                break
            else:
                self.notes.append(('mast', aid, len(choices)))

    def pedestrian(self):
        for group in self.obs['controllers']:
            ids = group['nodes']
            if self.j[ids[0]]['hold'] == 'Market Square':
                continue
            pool = [a for j in ids for a in self.j[j]['arms']]
            for a in pool:
                aid, jid = a['id'], self.node[a['id']]['id']
                for k, row in enumerate(self.zebra[aid]):
                    # Both west-side spans across Blue Gray are beyond
                    # the usual corner search. Each has an island landing.
                    if row['station'] > 26 and aid not in ('353010s','353123s'):
                        continue
                    # Hold back both ends together until a fitting can be
                    # supported on each side. Aim at the opposing landing.
                    ends = [row['access'][s]['xy'] for s in ('right','left')]
                    if aid == '353669s':
                        # Dixon's pair continues without a usable island.
                        continue
                    if aid == '353668s':
                        other = self.zebra['353669s'][0]
                        ends[1] = other['access']['left']['xy']
                    opts = []
                    for i, pt in enumerate(ends):
                        facing = toward(pt, ends[1-i])
                        selections = []
                        for h, post in self.poles.items():
                            if post['junction'] not in ids or len(self.ped[h])>=2:
                                continue
                            if any(dot(facing,v) > .65 for v in self.ped[h]):
                                continue
                            dist = distance(pt,post['xyz'])
                            # Cowan's west leg stops at the playable seam.
                            # Share its two established masts across the boulevard.
                            limit = 7.0 if aid == '626150s' else 4.6
                            if dist < limit and dot(delta(pt,post['xyz']),facing) > -1.75:
                                selections.append((dist-2.0, h, post['xyz'], facing))
                        for b in pool:
                            for s in b['right']+b['left']:
                                p = s['xyz']
                                dist = distance(pt,p)
                                if 1.42 < dist < 5.4 and self.clear(p) and dot(delta(pt,p),facing) > -1.25:
                                    selections.append((dist + s['foot_delta']*10, '',p,facing))
                        opts.append(sorted(selections,key=lambda c:c[0]))
                    matched = next(((u,v) for u in opts[0] for v in opts[1]
                                    if distance(u[2],v[2])>max(3.,.55*a['width'])),None)
                    if not matched:
                        self.notes.append(('walk',aid,[len(o) for o in opts]))
                        continue
                    for i, (_,h,p,face) in enumerate(matched):
                        name = f'P_{aid}_{k}_{i}'
                        if not h:
                            h = name
                            self.add_pole(h,p,'pedestrian',jid,arm=aid)
                            self.parts += signals.post(h,p,False,face)
                        mast = self.poles[h]['kind']!='pedestrian'
                        phase_arm = '353010s' if aid=='353123s' else aid
                        self.lit(jid,signals.pedestrian(name,p,face,mast,bool(self.ped[h])),
                                 1-self.phase[phase_arm],aid)
                        self.ped[h].append(face)

    def fall_hill(self):
        # median.links continues each marked walk straight across the
        # outbound carriageway. Reverse the lower median display and aim
        # its far partner along the same axis, parallel to Fall Hill.
        for aid, outer, median in (
            ('353778e', 'P_353834e_0_0', 'P_626135e_0_1'),
            ('353552s', 'P_353717s_0_0', 'P_626133s_0_1'),
        ):
            jid = self.node[aid]['id']
            phase = 1-self.phase[aid]
            assert phase == 1 and self.q[jid]['controller'] == 'J353552s'
            facing, = self.ped[median]
            assert dot(facing, toward(self.poles[outer]['xyz'], self.poles[median]['xyz'])) > .9
            for i, (host, face) in enumerate(((outer, facing), (median, flip(facing)))):
                pole = self.poles[host]
                lower, = self.ped[host]
                assert pole['kind'] == 'pedestrian' and dot(lower, face) < .65
                parts = signals.pedestrian(f'US1_{aid}_{i}', pole['xyz'], face, mast=False, upper=True)
                self.lit(jid, parts, phase, aid)
                self.ped[host].append(face)

    def prepare(self):
        self.phases()
        self.retain()
        self.square()
        self.vehicles()
        self.pedestrian()
        self.fall_hill()
        return self

    def write(self, table=signals.TABLE):
        target = self.root/'signal'
        target.mkdir(exist_ok=True,parents=True)
        controllers = list(self.control.values())
        signals.write_table(controllers, table)
        (target/'controllers.json').write_text(json.dumps(dict(controllers=controllers), indent=1))
        info = dict(poles=self.poles, plates=self.plates, parts=self.parts,
                    assigned=self.assigned, issues=self.notes)
        (self.root/'layout.json').write_text(json.dumps(info, allow_nan=False, indent=1))
        print(len(self.control),'controllers,',len(self.shown),'approaches,',
              Counter(r['mesh'].split('SM_Fred_')[-1] for r in self.parts))
        print(Counter(p['kind'] for p in self.poles.values()), Counter(r['key'].split('_')[0] if r['key'].startswith('@') else 'name' for r in self.plates))
        print(len(self.notes),'fit notes',self.notes[:15])


if __name__ == '__main__':
    Layout().prepare().write()
