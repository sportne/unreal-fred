"""Fit the authored first 4A.1 furniture pass to the unchanged 3M4 transfer.

Run python tools/phase4a/layout.py to check the layout or add --write to
publish placements.json. Reservations are planning notes, never instances.
Stations estimate the observed frontage relationships. The USGS 3DEP winter
profiles are corroboration for crown groups only. No imagery is embedded.
"""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations, product
import json
from math import ceil, cos, dist, radians, sin
from pathlib import Path
from struct import pack, unpack
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/phase3m'))
from pilot import local, signed

OUT = Path(__file__).with_name('placements.json')
FOLDERS = dict(W='William', C='Caroline', G='George', P='Princess Anne')
YAW = dict(W=0, C=-90, G=180, P=90)


def pavement(include_ramps=False):
    """Index upward-facing brick and concrete triangles in street metres."""
    cells = defaultdict(list)
    meshes = json.loads((ROOT/'Saved/phase3m4/site/site.json').read_bytes())['meshes']
    for mesh in meshes:
        if mesh['name'] not in ('SM_3M_Junction', 'SM_3M_Sidewalk'):
            continue
        verts = list(map(local, mesh['vertices']))
        for face, slot in zip(mesh['faces'], mesh['slots'], strict=True):
            mat = mesh['materials'][slot]
            if mat not in ('SiteBrick', 'SiteSidewalk', 'SiteSlab') and not (
                    include_ramps and mat == 'Concrete'):
                continue
            a,b,c = [verts[i] for i in face]
            d = signed(a,b,c)
            if d <= 1e-10:
                continue
            xs,ys,_ = zip(a,b,c)
            for i in range(int(min(xs)), int(max(xs))+1):
                for j in range(int(min(ys)), int(max(ys))+1):
                    cells[i,j].append((a,b,c,d,mat))

    def at(u,v):
        for a,b,c,d,mat in cells[int(u),int(v)]:
            s,t = signed((u,v),b,c)/d, signed(a,(u,v),c)/d
            if min(s,t,1-s-t) >= -1e-7:
                return round(10+s*a[2]+t*b[2]+(1-s-t)*c[2],5), mat
        raise ValueError(f'Outside walk at {u} {v}')
    return at


# Stable ID, u, v, rotation, crown width and height factors, references, placement estimate.
TREES = [
    ('T01_W_001',25.3,6.65,28,.96,1,'W04','Narrow crown at former bank arches.'),
    ('T01_W_002',15.45,6.42,165,.91,.94,'WC04','Crown extension taper after reading panels.'),
    ('T01_W_003',45,6.62,223,.86,.99,'W05','Mauve shop near Jewel Box. Count once across both views.'),
    ('T01_W_004',51.85,6.66,114,.81,.95,'W05 W08','Jewel Box lamp companion. Keep ladder bar clear.'),
    ('T01_W_005',58.35,6.64,315,.91,1.03,'W05','Dark frontage between Jewel Box and deli.'),
    ('T01_W_006',71.05,6.65,108,.85,.91,'W15','Near western corner. Shifted 0.75 m to clear the shop sign.'),
    ('T01_C_002',6.17,59.5,193,.91,.96,'C15 C12','Single upright trunk by restriction post at the join of the antique shops.'),
    ('T01_C_003',6.15,69.4,38,.90,.99,'C07','North opening of Caroline Square. Crown spread uncertain.'),
    ('T01_C_004',6.19,82.9,287,.81,1.03,'C07','Younger upright tree at green metal canopy.'),
    ('T01_C_005',6.18,104.6,166,.94,.96,'C03','Corner display to music shop. Summer color estimated.'),
    ('T01_G_001',13.55,114.13,171,.8,.84,'G02','Small crown beside 900 display return.'),
    ('T01_G_002',23.4,114.12,50,.96,.93,'G02','Beyond exterior stair on shop return.'),
    ('T01_G_003',32,114.08,244,1.05,1.06,'G02','Near end of intermittent soil strip.'),
    ('T01_G_004',43.4,114.12,89,.83,.92,'G02','Downhill from service driveway at arched doorway.'),
    ('T01_G_005',58.5,114.1,317,.93,.92,'G12','Lower gabled entrance. Shifted 0.4 m uphill to fit well to grade.'),
    ('T01_G_006',69.1,114.13,173,1.08,1.06,'G12','Nave pilaster in front of retaining wall.'),
    ('T01_G_007',81.7,114.13,15,.93,.88,'GP08','Church end on George. Summer habit estimated.'),
    ('T01_P_001',93.83,16.9,245,.84,.91,'WP15 P03','Plaza near hedge. Crown also visible in July 2016 view.'),
    ('T01_P_002',93.81,28.7,53,1.09,1.08,'P03','Upright dense tree at Hall north end by parking plate.'),
    ('T01_P_003',93.84,106.85,132,.97,.97,'GP08','South of church stair. 2017 habit may have changed.'),
]

LAMPS = [
    ('L01_W_001',28.1,6.33,'W02 W04','At former bank door between narrow and broad trees.'),
    ('L01_W_002',49.95,6.32,'W08 W09','Jewel Box. Seasonal flag omitted.'),
    ('L01_W_003',83.95,6.49,'WP06 WP13','Plaza side below hedge. Relative pole order uncertain.'),
    ('L01_C_001',5.92,34.45,'AC03','At 922 beyond alley flare. Recheck after construction.'),
    ('L01_C_002',5.89,61.5,'C12 C13 C15','Beside slim separate signpost at antique shops.'),
    ('L01_C_003',5.91,107.2,'CG06','By 900 display, separate from corner signal.'),
    ('L01_P_001',94.04,103.6,'P23','By church entrance. Scaffolding conceals base and shaft.'),
]

# Separate ground anchors. Do not turn these into actors until reviewed.
RESERVE = [
    ('T02_W_001',32.8,6.7,'W04','Broad crown west of former bank lantern.'),
    ('T02_C_001',6.27,52.6,'C15','Distinct spreading green crown at right edge toward 920. Winter 3DEP cluster v48-55 supports canopy, base unseen.'),
    ('T02_C_002',6.25,88.4,'C07','Collectibles pair near end of brick.'),
    ('T02_C_003',6.21,95.3,'C07','Second mature tree opposite antiques.'),
    ('T02_P_001',93.74,54.3,'P08','Large spreading tree above south passage.'),
    ('T02_P_002',93.76,77.1,'P19','Check curb versus churchyard location and current planting.'),
    ('T02_P_003',93.78,87.9,'P19','Check churchyard crown against completed works.'),
    ('L02_W_001',6.86,5.74,'WC07 WC08 WC10','Crown mast shared with street names. Signal hardware pending 4A.2.'),
    ('L02_P_001',93.91,7.44,'WP05 WP06','Black plaza-side swept arm pole.'),
    ('L02_G_001',93.48,114.11,'GP03 GP18','Gray later support. Confirm current bracket and wire.'),
    ('L02_G_002',56.15,113.85,'AG06','Lane arm requires a wood pole. Verify location beyond flare.'),
    ('U09_C_001',5.98,101.8,'C01','902 only. Confirm current paint and chain.'),
    ('N13_C_001',5.94,60.55,'C13','Edge-on plate between tree and lamp.'),
    ('N13_C_002',6.01,47.65,'AC06','Near bin outside apron. Confirm side and lettering.'),
    ('N13_P_001',94.05,27.55,'P02','Separate green parking blade before Hall tree.'),
    ('N18_P_001',94.09,96.6,'P21','North of central church stair. Confirm after work.'),
    ('N18_P_002',94.07,102.65,'P21','South of central church stair. Confirm after work.'),
    ('N09_G_001',86.8,113.94,'GP09','Church historical marker. Check current location.'),
]

# These relationships have no independent ground footprint.
MOUNTS = [
    ('N01_W_001','L02_W_001','WC10','Perpendicular street blades and blue tab.'),
    ('N01_P_001',None,'WP03 WP04','Check perpendicular signal arms and opposite support.'),
    ('N01_C_001',None,'CG15','May be across junction. No block anchor confirmed.'),
    ('N01_G_001',None,'GP16','Verify approach and support before placement.'),
    ('N06_W_001','L01_W_002','W09','Jewel Box restriction plate. Verify hours.'),
    ('N06_W_002','L01_W_003','WP13','Plaza side plate. Lettering unconfirmed.'),
    ('N07_P_001','L02_P_001','WP05','Regulation with parking arrow below.'),
    ('N07_G_001','L02_G_001','GP14','Do Not Enter and upper plate. Check later pole.'),
    ('N08_W_001','L02_W_001','WC11','Visitor direction and one way. Check arrow.'),
    ('N06_G_001',None,'AG07','Inner lane pole. Separate from approach light.'),
]

# Width, height and deviation from the street normal. The two uncertain
# churchyard crowns and hostless lane light remain in the planning list.
BROAD = {
    'T02_W_001': (.76,.97,3),
    'T02_C_001': (.87,.99,-6),
    'T02_C_002': (.89,1.04,6),
    'T02_C_003': (.95,1.02,-4),
    'T02_P_001': (1.05,1.09,4),
}
ROADWAY = {'L02_W_001', 'L02_P_001', 'L02_G_001'}
BANNERS = {
    'L01_W_001': (65, ['W02','W03']),
    'L01_W_002': (-65, ['W08','W10']),
    'L01_C_002': (-90, ['C12','C14']),
    'L01_C_003': (-90, ['CG06','CG07']),
}


def fit_well(at, tree):
    """Rest a visual-only soil insert just above the sampled walk plane."""
    key = tree['id']
    street = key[4]
    u,v,z = tree['position']
    slab = tree['surface'] == 'SiteSlab'
    sx = {'T01_G_001':.82, 'T01_G_005':.72, 'T01_G_006':.84,
          'T01_G_007':.84, 'T01_W_001':1.16}.get(key, 1.)
    sy = .91 if key == 'T01_G_005' else 1.
    # Match Blender's single-precision bounds before sampling the site.
    dims = (1.56,1.24) if slab else (1.12,1.12)
    width,depth = unpack('ff', pack('ff', *dims))
    rx,ry = .5*width*sx,.5*depth*sy
    if street in 'CP':
        rx,ry = ry,rx
    du = round((at(u+rx,v)[0]-at(u-rx,v)[0])/(2*rx),5)
    dv = round((at(u,v+ry)[0]-at(u,v-ry)[0])/(2*ry),5)
    grid = range(-14,15)
    errors = [at(u+i*rx/14,v+j*ry/14)[0]-z-du*i*rx/14-dv*j*ry/14
              for i,j in product(grid,repeat=2)]
    lift = ceil(max(0,max(errors))*10000)*.0001
    # Sample the curb-facing edge all along the actual footprint, including
    # the taper by Crown. Report a conservative distance to the nearest cm.
    clear = 0
    for cm in range(1,101):
        try:
            for i in grid:
                x,y = rx*i/14, ry*i/14
                at(*dict(W=(u+x,v-ry-cm/100), C=(u-rx-cm/100,v+y),
                         G=(u+x,v+ry+cm/100), P=(u+rx+cm/100,v+y))[street])
        except ValueError:
            break
        clear = cm
    assert clear >= 5, (key, clear)
    return dict(id='T03_'+key, host=key, mesh='SM_Fred_TreeWell'+('Strip' if slab else ''),
                position=[u,v,round(z+lift,5)], ground_z=z, surface=tree['surface'],
                folder=tree['folder'], yaw=YAW[street], scale=[sx,sy,1], slope=[du,dv],
                size=[round(rx*2,4),round(ry*2,4)], tested_setback_m=clear/100,
                max_error_m=round(max(map(abs,errors)),5),
                observation=tree['observation'], confidence='Low',
                estimate='Open soil. Dimensions inferred from walk finish and available width.')


def mount(at, parent, key, mesh, yaw, offset, estimate):
    """Upright fitting in street axes. Sample the pavement below its own pivot."""
    u,v,z = [round(p+d,6) for p,d in zip(parent['position'],offset,strict=True)]
    ground,mat = at(u,v)
    return dict(id=key, host=parent['id'], mesh='SM_Fred_'+mesh, yaw=yaw,
                position=[u,v,z], ground_z=ground, surface=mat, scale=[1,1,1],
                folder=parent['folder'], observation=parent['observation'],
                confidence='Medium', estimate=estimate)


def crown_names(post):
    # Only the overhanging blade may sample the concrete crossing ramp.
    at = pavement(include_ramps=True)
    bracket = 'Shared bands with two perpendicular grips on the Crown mast.'
    bands = mount(at,post,'N02_W_001','SignBladeBands',0,(0,0,2.67),bracket)
    bands['observation'] = ['WC10']
    long = mount(at,bands,'N02_W_002','SignBladeGripTab',0,(0,0,0),bracket)
    short = mount(at,bands,'N02_W_003','SignBladeGrip',90,(0,0,0),bracket)
    return [bands,long,short,
            mount(at,long,'N01_W_001','StreetWilliam',0,(.5735,0,0),
                  'William parallel to +u. Reverse face inferred.'),
            mount(at,long,'N01_W_001_Tab','StreetDistrict',0,(.5735,0,0),
                  'Blue sub-plate beneath William. Small lettering uncertain.'),
            mount(at,short,'N01_C_002','StreetCaroline',90,(0,.6235,0),
                  'Caroline parallel to +v. Exact lettering and reverse inferred.')]


def preview_sign(at,post):
    # C13 is seen nearly edge-on, facing traffic approaching from George.
    # P02 faces directly across Princess Anne. Leave unverified copy off both.
    yaw = post['yaw']
    dx,dy = .052*sin(radians(yaw)), -.052*cos(radians(yaw))
    prefix = 'N02'+post['id'][3:]
    bracket = mount(at,post,prefix+'_Mount','SignPostBracket',yaw,(0,0,2.32),
                    'Estimated pair of straps on standalone post.')
    blank = mount(at,bracket,prefix+'_Blank','SignBlank',yaw,(dx,dy,0),
                  'Unlettered preview only. Verify current copy and bearing.')
    for row in (post,bracket,blank):
        row.update(preview=True,folder='Preview/'+row['folder'])
    return [post,bracket,blank]




def build(enable=()):
    if 'N01' in enable and 'L02' not in enable:
        raise ValueError('The Crown street names require the L02 mast.')
    at = pavement()
    active, future = [], []
    entries = []
    wells = []
    for key,u,v,angle,w,h,obs,note,*conf in TREES:
        entries.append((key,u,v,obs,note,dict(yaw=angle, scale=[w,w,h],
                        mesh='SM_Fred_StreetTree', proxy=[round(.12*w,3),2.1]),conf))
    for key,u,v,obs,note in LAMPS:
        entries.append((key,u,v,obs,note,dict(yaw=YAW[key[4]], scale=[1,1,1],
                        mesh='SM_Fred_CurbLantern', proxy=[.11,2.1]),[]))
    for key,u,v,obs,note in RESERVE:
        spec = {}
        if 'T02' in enable and key in BROAD:
            w,h,angle = BROAD[key]
            spec = dict(yaw=YAW[key[4]]+angle, scale=[w,w,h],
                        mesh='SM_Fred_BroadTree', proxy=[round(.185*w,3),2.1])
        if 'L02' in enable and key in ROADWAY:
            plain = key == 'L02_G_001'
            spec = dict(yaw=YAW[key[4]], scale=[1,1,1],
                        mesh='SM_Fred_RoadwayPost'+('Plain' if plain else ''),
                        proxy=[.195 if plain else .125,2.1])
        if 'U09' in enable and key == 'U09_C_001':
            spec = dict(yaw=-90,scale=[1,1,1],mesh='SM_Fred_Hydrant',proxy=[.21,.94])
        if 'N13' in enable and key in ('N13_C_001','N13_P_001'):
            spec = dict(yaw=-160 if key == 'N13_C_001' else 90,scale=[1,1,1],
                        mesh='SM_Fred_SignPost',proxy=[.031,2.56])
        entries.append((key,u,v,obs,note,spec,['Low']))

    for key,u,v,obs,note,spec,conf in entries:
        z, mat = at(u,v)
        street = key[4]
        tree = key.startswith('T')
        radius = .56 if tree else .146 if key.startswith('L01') else .17
        if key.startswith('U09'):
            radius = .15
        if key.startswith('N13'):
            radius = .032
        if key == 'L02_G_001':
            radius = .268
        if street == 'G':
            assert u+radius < 45.45 or u-radius > 55.75, key
        if street == 'C':
            assert v+radius < 35.7 or v-radius > 46.4, key
        heights = [at(u+x,v+y)[0] for x,y in product((-radius,0,radius),repeat=2)]
        origin = z
        if spec and not tree:
            # Seat the level base below its lowest sampled corner.
            origin = round(min(heights)-.001,5)
            assert max(heights)-origin < .033, (key, heights)
        row = dict(id=key, folder=FOLDERS[street], position=[u,v,origin],
                   ground_z=z, surface=mat, observation=obs.split(),
                   confidence=conf[0] if conf else 'Medium', estimate=note, **spec)
        if tree and spec:
            wells.append(fit_well(at,row))
        (active if spec else future).append(row)

    for a,b in combinations(active+future,2):
        gap = dist(a['position'][:2], b['position'][:2])
        assert gap > sum(.56 if r['id'].startswith('T') else .18 for r in [a,b]), (a,b)
    for post in active.copy():
        key = post['id']
        if 'L03' in enable and key in BANNERS:
            yaw, obs = BANNERS[key]
            u,v,z = post['position']
            staff = dict(post, id='L03'+key[3:], host=key, mesh='SM_Fred_BannerStaff',
                         position=[u,v,round(z+2.5025,5)], yaw=yaw, observation=obs,
                         estimate='Angled staff only. Year-round retention and exact bearing uncertain.')
            del staff['proxy']
            active.append(staff)
        if key not in ROADWAY:
            continue
        u,v,z = post['position']
        r,dz = (.09,8.05) if key == 'L02_G_001' else (.052,7.05)
        x,y = dict(W=(u,v-r), G=(u,v+r), P=(u+r,v))[key[4]]
        arm = dict(post, id=key+'_Arm', host=key, mesh='SM_Fred_RoadwayArm',
                   position=[round(x,4),round(y,4),round(z+dz,5)], ground_z=at(x,y)[0])
        del arm['proxy']
        active.append(arm)
    mounts = [dict(id=i,host=h,observation=o.split(),confidence='Low',estimate=n)
              for i,h,o,n in MOUNTS if not ('N01' in enable and i == 'N01_W_001')]
    if 'T03' in enable:
        active.extend(wells)
        wells = []
    # Preserve the order and transforms of the first 67 visuals.
    additions = [r for r in active if r['id'].startswith(('N13','U09'))]
    active = [r for r in active if r not in additions]
    if 'N01' in enable:
        mast = next(r for r in active if r['id'] == 'L02_W_001')
        active.extend(crown_names(mast))
    for row in additions:
        active.extend(preview_sign(at,row) if row['id'].startswith('N13') else [row])
    ids = [r['id'] for r in active+future+mounts+wells]
    assert len(set(ids)) == len(ids)
    assert all(not r.get('host') or r['host'] in ids for r in active+mounts+wells)
    return dict(placements=active, reservations=future, attachments_pending=mounts,
                wells_pending=wells)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--enable', nargs='*', choices=['T02','L02','T03','L03','N01','U09','N13'],
                        help='Optional groups. Omit to retain the existing selection.')
    args = parser.parse_args()
    enabled = args.enable
    if enabled is None:
        previous = json.loads(OUT.read_bytes())['placements'] if OUT.exists() else []
        enabled = {r['id'][:3] for r in previous}
    data = build(enabled)
    source = '{\n'+',\n'.join(f'  "{k}": [\n    '+
             ',\n    '.join(json.dumps(r) for r in rows)+'\n  ]'
             for k,rows in data.items())+'\n}\n'
    if args.write:
        OUT.write_text(source, encoding='utf8')
    assert json.loads(OUT.read_bytes()) == data, 'Review layout changes before --write'
    print({k:len(v) for k,v in data.items()})
