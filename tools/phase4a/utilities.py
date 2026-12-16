"""Add reviewed utilities to the unchanged 4A.2 layout, in street metres.

Use --through to select a stage and --write to save it. The 3M4 site transfer
supplies grade. Survey IDs refer to docs/phase4a/survey/observations.csv.
Coordinates, heights, counts and fittings are estimates from local reference.
"""
from argparse import ArgumentParser
from collections import defaultdict
import json
from math import cos, dist, floor, pi, radians, sin
from pathlib import Path

import layout

OUT = Path(__file__).with_suffix('.json')
BASE = OUT.with_name('junctions.json')
STAGES = ('U11', 'L02', 'U03', 'U16', 'D01', 'U01', 'U06', 'U13', 'U02',
          'U07', 'U08', 'U14', 'U01Lane', 'AG07')


def surface():
    """Top of the 3M4 transfer at each pivot, including the back of the walk."""
    cells = defaultdict(list)
    site = json.loads((layout.ROOT/'Saved/phase3m4/site/site.json').read_bytes())
    for m in site['meshes']:
        if m['name'] not in ('SM_3M_Ground', 'SM_3M_Sidewalk', 'SM_3M_Junction'):
            continue
        points = list(map(layout.local,m['vertices']))
        for face,slot in zip(m['faces'],m['slots'],strict=True):
            a,b,c = (points[i] for i in face)
            d = layout.signed(a,b,c)
            if d <= 1e-10:
                continue
            xs,ys,_ = zip(a,b,c)
            for u in range(floor(min(xs)),floor(max(xs))+1):
                for v in range(floor(min(ys)),floor(max(ys))+1):
                    cells[u,v].append((a,b,c,d,m['materials'][slot]))

    def at(u,v):
        hits = []
        for a,b,c,d,mat in cells[floor(u),floor(v)]:
            s,t = layout.signed((u,v),b,c)/d,layout.signed(a,(u,v),c)/d
            if min(s,t,1-s-t) >= -1e-7:
                hits.append((round(10+s*a[2]+t*b[2]+(1-s-t)*c[2],5),mat))
        if not hits:
            raise ValueError(f'No 3M4 surface at {u}, {v}')
        return max(hits)
    return at


def timber(rows, at):
    # Shaft pivot at pavement, buried end extends another 90 mm below grade.
    # The curb pole has three high bands of December 2022 3DEP returns near
    # 24.2, 25.5 and 26.2 m. Follow only the upper silhouette, skewed along
    # George. The lower fittings and exact allocation of wires are unresolved.
    for key,u,v,yaw,sz,arm,obs,note in [
            ('U11_G_001',29.30,114.49,90,1,True,'G07',
             'Downhill of the tree at the paired drains. Top inferred from the uphill view.'),
            ('U11_G_002',51.41,114.48,165,1.15,True,'AG03 G07',
             'Concrete beyond the driveway, uphill of the guy foot. Height estimated from winter returns.'),
            ('U11_G_003',49.93,107.62,-90,1,False,'AG05',
             'Asphalt beside the church wall. Top cropped. No additional pole at the distant turn.')]:
        z,mat = at(u,v)
        assert mat == ('SiteSlab' if arm else 'Asphalt')
        radius = .165
        for i in range(32):
            a = i*pi/16
            h,m = at(u+.17*cos(a),v+.17*sin(a))
            assert m == mat and abs(h-z) < .04, key
        for other in rows.values():
            if 'proxy' in other:
                assert dist((u,v),other['position'][:2]) > radius+other['proxy'][0], key
        # Keep a clear strip through the drop and into the lane. The side
        # wall starts at u=50.235, with a cap projecting another 24 mm.
        if v > 111.5:
            assert v-radius >= 114 and (u+radius < 47.25 or u-radius > 50.25)
        else:
            assert 49.5 < u-radius and u+radius < 50.211
        rows[key] = dict(id=key, mesh='SM_Fred_TimberPole', position=[u,v,z],
                         yaw=yaw, scale=[1,1,sz], proxy=[radius,2.2],
                         ground_z=z, surface=mat, folder='George', observation=obs.split(),
                         confidence='Low', estimate=note)
        if arm:
            beam = key+'_Arm'
            rows[beam] = layout.mount(at,rows[key],beam,'TimberCrossarm',yaw,(0,0,9.8*sz),
                                      'Single upper crossarm. Angle and mounting height estimated.')
            rows[beam]['confidence'] = 'Low'
            a = radians(yaw)
            for suffix,x in [('A',-1.18),('B',1.18)]:
                name = key+'_Insulator'+suffix
                offset = (x*cos(a)+.149*sin(a),x*sin(a)-.149*cos(a),.065)
                rows[name] = layout.mount(at,rows[beam],name,'TimberInsulator',yaw,offset,
                                          'Outer pin above the beam. Count and shape inferred.')
                rows[name]['confidence'] = 'Low'


def guy(rows, at):
    pole = rows['U11_G_002']
    # The stay has a fitted plate at u=50.60, offset from the pivot so
    # one upright blocker covers the exposed run through pedestrian height.
    assert pole['position'] == [51.41,114.48,14.68246] and pole['scale'] == [1,1,1.15]
    assert at(50.60,114.48) == (14.54416,'SiteSlab')
    key = 'U16_G_001'
    stay = layout.mount(at,pole,key,'GuyStay',0,(-.675,0,-.11348),
                        'Low run uphill of the driveway. Sleeve length and strap height inferred.')
    u,v,z = stay['position']
    assert at(u,v) == (z,'SiteSlab') and u-.17 > 50.25
    for other in rows.values():
        if 'proxy' in other:
            assert dist((u,v),other['position'][:2]) > .17+other['proxy'][0], key
    rows[key] = dict(stay,proxy=[.17,1.75],observation=['AG03'],confidence='Low')
    key += '_Bands'
    bands = layout.mount(at,pole,key,'GuyBands',180,(0,0,0),
                         'Three small tags facing George and a loop. Lettering unreadable.')
    rows[key] = dict(bands,observation=['AG03'],confidence='Low')


def inserts(rows, at, fittings):
    for row in fittings:
        key = row['id']
        assert key not in rows and 'proxy' not in row, key
        u,v,z = row['position']
        assert at(u,v) == (row['ground_z'],row['surface']), key
        assert abs(z-row['ground_z']-.0025) < 1e-7, key
        # Lids and plates tilt. The inlet castings already follow both the
        # curb and the gutter grades, which can change independently.
        assert ('slope' in row) == (row['surface'] != 'Curb'), key
        rows[key] = row


def attachments(rows, at, fittings):
    for row in fittings:
        key = row['id']
        assert key not in rows and 'proxy' not in row and 'slope' not in row, key
        assert at(*row['position'][:2]) == (row['ground_z'],row['surface']), key
        assert row['host'] in rows, key
        if 'end_host' in row:
            assert row['end_host'] in rows and row['end_host'] != row['host'], key
        rows[key] = row


def build(through):
    base = json.loads(BASE.read_bytes())
    original = base['placements']
    assert base['through'] == 'M04' and len(original) == 158
    rows = {r['id']:r for r in original}
    stages = STAGES[:STAGES.index(through)+1]
    at = surface()
    timber(rows,at)
    if 'L02' in stages:
        # Reuse the reserved ID and the existing shallow lens. The AG06
        # photograph resolves the host on the lane side of the corner.
        key = 'L02_G_002'
        light = layout.mount(at,rows['U11_G_003'],key,'LaneArm',-90,(-.132,0,5.5),
                             'Inner timber pole. Arm length and height estimated over the lane.')
        rows[key] = dict(light, observation=['AG06'], confidence='Low')
    if 'U03' in stages:
        import lids
        inserts(rows,at,lids.placements())
    if 'U16' in stages:
        guy(rows,at)
    if 'D01' in stages:
        import inlet
        inserts(rows,at,inlet.placements(at))
    if 'U01' in stages:
        import wires
        attachments(rows,at,wires.placements(at,rows))
    if 'U06' in stages:
        import plates
        inserts(rows,at,plates.placements(at))
    if 'U13' in stages:
        # Rosewash below the George landing. The building belongs to 3L,
        # outside the managed streetscape IDs, so record it separately.
        key = 'U13_G_001'
        assert key not in rows and at(24.62,110.66991) == (12.26242,'SiteSlab')
        rows[key] = dict(id=key, mesh='SM_Fred_MeterPair', wall='SM_3L_George_Low',
                         position=[24.62,110.66991,13.31242], yaw=180.462, scale=[1,1,1],
                         ground_z=12.26242, surface='SiteSlab', folder='George',
                         observation=['G04'], confidence='Medium',
                         estimate='Pair under the landing beside the blocked doorway. Pipe returns inferred.')
    if 'U02' in stages:
        import crown_box
        attachments(rows,at,crown_box.placements(at,rows))
        # The cabinet projects far enough for a tangent walk around the
        # pole to clip the near plane. Keep a short blocker inside the case.
        case = rows['U02_W_001']
        assert case['position'] == [6.86,5.74,13.65527] and case['yaw'] == 145
        case.update(proxy=[.04,.80], proxy_position=[7.086251,5.588902,13.25527])
    if 'U07' in stages:
        import grating
        inserts(rows,at,grating.placements(at))
    if 'U08' in stages:
        import hatch
        inserts(rows,at,hatch.placements(at))
    if 'U14' in stages:
        # The loading bay infill already blocks the player. Keep this
        # shallow bank on its wall and clear of the corner into the alley.
        key = 'U14_SQ_001'
        assert key not in rows and at(49.95,36.16) == (14.23159,'SiteGround')
        rows[key] = dict(id=key, mesh='SM_Fred_ServiceBank', wall='SM_C922_InfillLoading',
                         position=[49.95,36.16,14.23159], yaw=90, scale=[1,1,1],
                         ground_z=14.23159, surface='SiteGround', folder='Square',
                         observation=['SQ11'], confidence='Medium',
                         estimate='Stepped panels at the rear of 922–924. Wall attachment and depth inferred.')
    if 'U01Lane' in stages:
        import lane_wires
        attachments(rows,at,lane_wires.placements(at,rows))
    if 'AG07' in stages:
        import lane_notice
        attachments(rows,at,lane_notice.placements(at,rows))
    result = list(rows.values())
    assert result[:len(original)] == original
    assert len({k.lower() for k in rows}) == len(rows)
    return dict(through=through, placements=result)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--through',choices=STAGES)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    previous = json.loads(OUT.read_bytes()) if OUT.exists() else {}
    result = build(args.through or previous.get('through',STAGES[0]))
    if args.write:
        OUT.write_text('{"through": "'+result['through']+'", "placements": [\n'+
                       ',\n'.join('  '+json.dumps(r) for r in result['placements'])+'\n]}\n',
                       encoding='utf8')
    assert result == json.loads(OUT.read_bytes()), 'Review differences before --write'
    print(result['through'],len(result['placements']),'visuals')
