"""Build junctions from 4A.1 placements, retaining existing IDs and transforms.

Run with --write to update junctions.json. Use --through for a staged fit.
Stationing, mounting heights and hidden details are estimates. Observation IDs
refer to docs/phase4a/survey. No images are used in the geometry or transfer.
"""
import argparse
from itertools import product
import json
from math import cos, dist, pi, sin
from pathlib import Path

import layout

OUT = Path(__file__).with_suffix('.json')
STAGES = ('S01', 'S02', 'N03', 'N04', 'N05', 'S04', 'N06', 'N07', 'S05', 'S06',
          'N18', 'PV03', 'M02', 'M03', 'M04')
# ID, mesh, u, v, yaw, half-pad, proxy radius, evidence, estimate
POSTS = (
    ('S01_W_001', 'SignalMast', 93.14, 6.55, 0, .31, .22, 'WP01 WP04',
     'Plaza side, between the two ramp flares. Separate from the swept light.'),
    ('S01_P_001', 'SignalMast', 106.65, 7.4, -90, .31, .22, 'WP01 WP02 WP03',
     'Connecting support for the William name arm and documented pedestrian countdown.'),
    ('S01_C_001', 'PedestrianPost', 6.45, 113.82, -90, .23, .165, 'CG01',
     'Between the two ramps at 900. Top cropped, height provisional.'),
)


def grade():
    """Height under each fitting, including over the road and crossing paint."""
    site = json.loads((layout.ROOT/'Saved/phase3m4/site/site.json').read_bytes())
    m = next(m for m in site['meshes'] if m['name']=='SM_3M_Junction')
    vertices = list(map(layout.local, m['vertices']))
    triangles = []
    for face, slot in zip(m['faces'], m['slots'], strict=True):
        a,b,c = (vertices[i] for i in face)
        area = layout.signed(a,b,c)
        if area > 1e-10:
            triangles.append((a,b,c,area,m['materials'][slot]))

    def at(u,v):
        hits = []
        for a,b,c,area,material in triangles:
            s = layout.signed((u,v),b,c)/area
            t = layout.signed(a,(u,v),c)/area
            if min(s,t,1-s-t) >= -1e-7:
                hits.append((round(10+s*a[2]+t*b[2]+(1-s-t)*c[2],5),material))
        if not hits:
            raise ValueError(f'No junction surface under {u}, {v}')
        return max(hits)
    return at


def build(through):
    source = json.loads(layout.OUT.read_bytes())
    rows = {r['id']:r for r in source['placements']}
    stages = STAGES[:STAGES.index(through)+1]
    walk = layout.pavement()
    at = grade()
    for key,mesh,u,v,yaw,r,block,obs,note in POSTS:
        ground,mat = walk(u,v)
        assert (ground,mat)==at(u,v)
        samples = [walk(u+i*r/8,v+j*r/8) for i,j in product(range(-8,9),repeat=2)]
        assert all(m==mat for _,m in samples), key
        z = round(min(samples)[0]-.001,5)
        assert max(samples)[0]-z < .033, key
        for other in rows.values():
            if 'proxy' in other:
                assert dist((u,v),other['position'][:2]) > r*2**.5 + other['proxy'][0], key
        assert key not in rows
        rows[key] = dict(id=key, mesh='SM_Fred_'+mesh, position=[u,v,z],
                         yaw=yaw, proxy=[block,2.1], ground_z=ground, surface=mat,
                         folder=layout.FOLDERS[key[4]], observation=obs.split(),
                         confidence='Low', estimate=note)

    def fit(host,key,mesh,yaw,offset,obs,note):
        assert key not in rows
        row = layout.mount(at,rows[host],key,mesh,yaw,offset,note)
        row['observation'] = obs.split()
        rows[key] = row

    def arm_fit(side,key,mesh,station,obs,note,forward=0,dz=0):
        # From sign front, local +X points back toward the mast on both arms.
        assert 0 < station < 10.4
        offset = (forward,-station,dz) if side=='W' else (-station,-forward,dz)
        fit(f'S02_{side}_001',key,mesh,90 if side=='W' else 0,offset,obs,note)

    if 'S02' in stages:
        for side in 'WP':
            post = f'S01_{side}_001'
            fit(post,f'S02_{side}_001','SignalArm',rows[post]['yaw'],(0,0,5.95),
                'WP01','Perpendicular cantilevers on separate posts in 2018.')
    if 'N03' in stages:
        # Inbound William travels -u. Princess Anne travels +v.
        fit('S02_W_001','N02_W_004','SignalSignClamp',90,(0,-3.29,0),
            'WP04','Direct arm mount beside the pedestrian notice.')
        fit('N02_W_004','N03_W_001','OneWayRight',90,(.198,0,0),
            'WP04','Faces +u. Right arrow points toward George.')
        fit('S02_P_001','N02_P_001','SignalSignMount',0,(-7.3,0,0),
            'WP03','Shared mount for William and its lower arrow.')
        fit('S02_W_001','N02_W_005','SignalSignMount',90,(0,-7.3,0),
            'WP04','Overhead blade toward the tip, beyond the visible head.')
        fit('N02_W_005','N01_W_002','StreetPrincessAnneOverhead',90,(.198,0,0),
            'WP04','Abbreviated street name across William.')
        fit('N02_P_001','N01_P_001','StreetWilliamOverhead',0,(0,-.198,0),
            'WP03','William name across Princess Anne.')
        fit('N02_P_001','N02_P_001_Splice','SignalSignSplice',0,(0,0,-.2285),
            'WP03','Rear lugs join the two pairs of rails.')
        fit('N02_P_001','N03_P_001','OneWayLeft',0,(0,-.198,-.381),
            'WP03','Faces -v. Left arrow points toward Caroline.')
    if 'N04' in stages:
        for side,s,obs,turn in [('P',9.10,'WP03','Left'),('W',2.15,'WP04','Right')]:
            for suffix,x in [('L',-.24),('R',.24)]:
                arm_fit(side,f'N02_{side}_Yield_{suffix}','SignalSignStud',s-x,obs,
                        'Rear standoff aligned with the warning plate rail.')
            arm_fit(side,f'N04_{side}_001','PedYield'+turn,s,obs,
                    'Left turn warning.' if side=='P' else
                    'Right turn heading estimated from blurred lettering and turn direction.',.198)
    if 'N05' in stages:
        arm_fit('P','N02_P_Route','SignalSignStud',3.67,'WP03',
                'One centre rail carries both route plates.')
        fit('N02_P_Route','N05_P_001','Business3',0,(0,-.198,0),
            'WP03','Business 3 shield. Faded first letter restored.')
        fit('N05_P_001','N05_P_001_Arrow','Business3ArrowLeft',0,(0,0,0),
            'WP03','Left arrow below route number, sharing the centre rail.')
    if 'S04' in stages:
        # Two on the William name arm. The perpendicular photograph crops
        # the tip, so include just the single visible head on that arm.
        for side,key,s in [('P','S04_P_001',5.50),('P','S04_P_002',9.98),
                           ('W','S04_W_001',4.95)]:
            obs = 'WP01 WP03' if side=='P' else 'WP01 WP04'
            arm_fit(side,key,'SignalHead',s,obs,'Head centred on the arm axis.')
            if side=='P':
                fit(key,key+'_Aspect','SignalGreen',0,(0,-.410,-.58),
                    obs,'Static green in the 2016 view.')
            else:
                fit(key,key+'_Aspect','SignalRed',90,(.410,0,.18),
                    obs,'Static red for the crossing direction in the 2018 view.')
    if 'N06' in stages:
        for suffix,x in [('L',-.24),('R',.24)]:
            arm_fit('W','N02_W_Parking_'+suffix,'SignalSignStud',1.06-x,'WP04',
                    'Rear standoff at each parking panel rail.')
        arm_fit('W','N06_W_Parking','ParkingRight',1.06,'WP04',
                'Green parking panel closest to the mast.',.198)
        fit('L02_P_001','N02_P_Parking','ParkingPoleBracket',0,(0,0,2.404),
            'WP05 WP06','Shared rail for the two parking panels and bicycle restriction.')
        fit('N02_P_Parking','N06_P_001','ParkingLeft',0,(0,-.121,0),
            'WP05','Blue parking and left arrow panels on the plaza lamp.')
        # Reuse the entire existing preview assembly and its installed labels.
        blank = rows['N02_P_001_Blank']
        assert blank['preview'] and blank['observation']==['P02']
        assert blank['mesh']=='SM_Fred_SignBlank'
        rows[blank['id']] = dict(blank,mesh='SM_Fred_ParkingTwoHour',confidence='Low',
            estimate='Two-hour parking header inferred. Operating days and times omitted.')
    if 'N07' in stages:
        fit('N02_P_Parking','N07_P_001','NoBikeSidewalk',0,(0,-.121,.695),
            'WP05','Sidewalk riding restriction above the blue parking sign.')
        fit('L02_G_001','N02_G_Restriction','RestrictionBracket',180,(0,0,2.530),
            'GP02 GP14 GP18','Estimated shared stack on the later grey mast.')
        fit('N02_G_Restriction','N07_G_001','DoNotEnter',180,(0,.178,0),
            'GP02 GP14','Do Not Enter facing George in 2021 and 2022.')
        fit('N02_G_Restriction','N07_G_001_Notice','SidewalkNotice',180,(0,.178,.677),
            'GP02 GP14','Upper sidewalk restriction wording estimated from 2021 and 2022.')
    if 'S05' in stages:
        # Offsets in street coordinates. Face each case toward its crossing.
        for side,host,bracket,z,yaw,offset,obs,note in [
                ('W','L02_W_001','WalkBracketTwin',3.44,0,(.40,0,0),'WC07',
                 'Crown pair. The near cases are seen from behind, indications inferred.'),
                ('C','S01_C_001','WalkBracket',2.72,-90,(0,-.40,0),'CG01',
                 'Single visible hand across Caroline, toward William from the post.'),
                ('Plaza','S01_W_001','WalkBracketMast',2.84,90,(0,.40,0),'WP01 WP02',
                 'Faces across Princess Anne. Near-side display inferred from rear view.'),
                ('Connect','S01_P_001','WalkBracketMast',2.84,0,(.40,0,0),'WP02',
                 'Faces across William. Raised hand in the 2018 view.')]:
            key = f'S05_{side}_001'
            fit(host,key+'_Bracket',bracket,yaw,(0,0,z),obs,note)
            fit(key+'_Bracket',key,'WalkHead',yaw,offset,obs,note)
        fit('S05_W_001_Bracket','S05_W_002','WalkHead',-90,(0,.40,0),
            'WC07','Perpendicular Crown case across Caroline. Indication inferred.')
    if 'S06' in stages:
        fit('S05_Connect_001','S06_P_001','Countdown',0,(.315,0,0),
            'WP02','Static zero at the photographed connecting mast.')
    if 'N18' in stages:
        anchors = [r for r in source['reservations'] if r['id'].startswith('N18_')]
        assert len(anchors)==2
        for anchor in anchors:
            key = anchor['id']
            u,v,ground = anchor['position']
            assert key not in rows and at(u,v)==(ground,'SiteBrick')
            rim = [walk(u+.032*cos(i*pi/16),v+.032*sin(i*pi/16)) for i in range(32)]
            assert all(m=='SiteBrick' for _,m in rim)
            z = round(min(rim)[0]-.0005,5)
            assert max(rim)[0]-z < .005
            rows[key] = dict(anchor,mesh='SM_Fred_SignPost',yaw=90,scale=[1,1,1],
                             position=[u,v,z],proxy=[.031,2.56])
            for part,dz,mesh,note in [
                    ('Upper',2.32,'AccessibleParking','Heading and symbol on the main sign.'),
                    ('Lower',1.9045,'AccessibleNotices','Two auxiliary notices. Fine text omitted.')]:
                bracket = key+'_'+part+'Bracket'
                fit(key,bracket,'SignPostBracket',90,(0,0,dz),'P21',
                    'Estimated mounting height. Confirm after church work.')
                if part=='Lower':
                    rows[bracket]['scale'] = [1,1,.80]
                fit(bracket,key+'_'+part,mesh,90,(.052,0,0),'P21',note)
                rows[bracket]['confidence'] = rows[key+'_'+part]['confidence'] = 'Low'
    if 'PV03' in stages:
        import approach
        for panel in approach.placements():
            assert panel['id'] not in rows and 'proxy' not in panel
            assert at(*panel['position'][:2])==(panel['ground_z'],'Concrete')
            rows[panel['id']] = panel
    # M01 and M02 are grouped in the same Marking scene. Keep each
    # group's estimated placement and retain the unmodified 3M4 collision.
    paint = []
    if 'M02' in stages:
        import marking
        paint.extend(marking.placements())
    if 'M03' in stages:
        import marking_parking
        paint.extend(marking_parking.placements())
    if 'M04' in stages:
        import marking_bike
        paint.extend(marking_bike.placements())
    for row in paint:
        key = row['id']
        assert key not in rows and 'proxy' not in row
        u,v,z = row['position']
        assert at(u,v)==(row['ground_z'],'Asphalt'), key
        assert abs(z-row['ground_z']-.002)<1e-7, key
        rows[key] = row
    return dict(through=through, placements=list(rows.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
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
