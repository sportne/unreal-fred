"""4A.4 placements over the frozen AG07 layout. Run with --write to save.

WP05 / WP06 / WP09. The 2016 and 2018 views show the signed lamp beyond
the Princess Anne crossing, immediately before the plaza inlet. The exact
station and levelling support are estimates. No original row is removed.
F02 reuses the original StreetLife basket and integral open liner at the
five additional curb and alley sites in the survey. SQ06 is already present.
F01 adds five inclined panels. The three Crown titles have provisional order.
N09 places the George marker downhill of the bin on the slab sidewalk.
N10 adds the church case behind the railing, reachable from the yard.
N22 attaches the blue visitor board to the gable of 218 William.
N08 follows the existing William blade on the Crown mast.
N15 places six fixed museum standards along the 922 alley wall.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import cos, dist, pi, sin
from pathlib import Path

import utilities

BASE = Path(__file__).with_name('utilities.json')
# Hash after normalizing CRLF to LF, preserving all other bytes.
BASE_LF_SHA256 = '429e86b7c4efe8444cfa8d4b400f11fd993d8d14ef92e3d6d5d4477028079d01'
OUT = Path(__file__).with_suffix('.json')
STAGES = ('WP09','F02','F01','N09','N10','N22','N08','N15')
POST = 'L02_P_001'
SHOE = POST+'_Shoe'
# These five visuals and the post's existing L02_P_001_Block translate as
# one unit. Keep all IDs, host links, headings, scales and collision sizes.
MOVED = (POST, POST+'_Arm', 'N02_P_Parking', 'N06_P_001', 'N07_P_001')
DELTA = (.21, 6.81, .63999)
FIELDS = {'position','ground_z','surface'}


def base():
    raw = BASE.read_bytes().replace(b'\r\n',b'\n')
    if sha256(raw).hexdigest() != BASE_LF_SHA256:
        raise ValueError('Review changes to frozen utilities.json before extending AG07')
    source = json.loads(raw)
    assert source['through'] == 'AG07' and len(source['placements']) == 192
    return source['placements']


def translated(position):
    return [round(a+d,6) for a,d in zip(position,DELTA,strict=True)]


def plaza(rows, at):
    assert rows[POST]['proxy'] == [.125,2.1] and 'proxy_position' not in rows[POST]
    assert {r['id'] for r in rows.values() if r.get('host') in MOVED} == set(MOVED[1:])
    for key in MOVED:
        row = rows[key]
        u,v,z = translated(row['position'])
        ground,mat = at(u,v)
        assert mat == 'Concrete', key
        rows[key] = dict(row,position=[u,v,z],ground_z=ground,surface=mat)

    # Shoe is a separate nonblocking mesh. Slope is built into its underside.
    # Top at +41 mm, vertical lamp foot at +40 mm for 1 mm engagement.
    x,y,h = rows[POST]['position']
    assert (x,y,h) == (94.12,14.25,17.70211)
    grade = rows[POST]['ground_z']
    assert grade == 17.66211 and SHOE not in rows
    for i in range(64):
        a = i*pi/32
        du,dv = .19*cos(a),.19*sin(a)
        z,mat = at(x+du,y+dv)
        assert mat == 'Concrete' and abs(z-grade+.052037*du-.166537*dv) < .00002
        assert h-z > .006
    rows[SHOE] = dict(id=SHOE,mesh='SM_Fred_PlazaShoe',host=POST,
                      position=[x,y,grade],ground_z=grade,surface='Concrete',
                      yaw=0,scale=[1,1,1],folder=rows[POST]['folder'],
                      observation=['WP05','WP06','WP09'],confidence='Low',
                      estimate='Level seat inferred at the light just downhill of the plaza inlet.')


def baskets(rows, at):
    # The retained 3I pair and SM_MarketBins collision belong to the lower
    # court. Load the same StreetLife asset directly, with one new blocker
    # per additional site. No liner actor, lantern host or slope correction.
    for key,u,v,material,obs,note in [
            ('F02_W_001',61.35,6.55,'SiteBrick','W12 W19',
             'Just uphill of the curb plate by the orange-door frontage.'),
            ('F02_W_002',84.21,6.94,'SiteBrick','WP12',
             'Beside the short lantern on its plaza side, clear of the ramp flare.'),
            ('F02_C_001',5.92,106.51,'SiteBrick','CG08 CG05',
             'Between the 900 lantern and the Caroline slot inlet.'),
            ('F02_G_001',87.03,114.00,'SiteSlab','GP11 GP09',
             'Uphill of the historical marker, before the George ramp flare.'),
            ('F02_AC_001',10.35,38.10,'Asphalt','AC05',
             'At the 922 wall just inside the alley. Current position after works uncertain.')]:
        assert key not in rows
        z,mat = at(u,v)
        assert mat == material,key
        # The liner skirt reaches -64 mm, the lower cast band begins
        # at +31 mm. Test full rim projection and band at street grade.
        for radius,limit in ((.225,.030),(.305,.040)):
            for i in range(64):
                theta = i*pi/32
                h,m = at(u+radius*cos(theta),v+radius*sin(theta))
                assert m == mat and abs(h-z) < limit,key
        for other in rows.values():
            if 'proxy' in other:
                point = other.get('proxy_position',other['position'])
                assert dist((u,v),point[:2]) > .305+other['proxy'][0],key
        rows[key] = dict(id=key,mesh='SM_MSI_FlutedWastebasket',
                         position=[u,v,z],ground_z=z,surface=mat,yaw=0,
                         scale=[1,1,1],proxy=[.285,.733],
                         folder={'W':'William','C':'Caroline','G':'George',
                                 'AC':'Caroline Alley'}[key.split('_')[1]],
                         observation=obs.split(),confidence='Medium',estimate=note)


def panels(rows, at):
    # Reading side is local -Y. Rights straddles the back of the outer
    # flare, outside the full 2.60 m crossing centered at u10. Its two
    # legs land on different paving. Sample each visible foot individually.
    for key,title,u,v,yaw,folder,obs,note in [
            ('F01_W_001','Rights',12.00,6.49,87,'William','WC03 WC17',
             'Uphill reader at the Caroline end. Crown title order inferred.'),
            ('F01_W_002','Crisis',13.315,5.91,-93,'William','WC03 WC17',
             'Downhill reader opposite Rights. Crown title order inferred.'),
            ('F01_W_003','Civil',14.26,6.53,180,'William','WC03 WC17',
             'Faces Crown by the tree. Crown title order inferred.'),
            ('F01_C_001','Alley',8.72,36.78,-90,'Caroline','AC04',
             'At 922 facing Caroline. Title inferred from the location.'),
            ('F01_P_001','Footsteps',86.43,19.75,0,'William','WP11 SQ02',
             'One panel beside the retained stair foot. Faces William.')]:
        insert = key+'_Insert'
        assert key not in rows and insert not in rows
        z,mat = at(u,v)
        a = yaw*pi/180
        c,s = cos(a),sin(a)
        def world(x,y):
            return round(u+x*c-y*s,6),round(v+x*s+y*c,6)
        common = dict(position=[u,v,z],ground_z=z,surface=mat,yaw=yaw,
                      scale=[1,1,1],folder=folder,observation=obs.split(),
                      confidence='Medium',estimate=note)
        stand = dict(id=key,mesh='SM_Fred_PanelStand',**common)
        for field,x in [('proxy',-.434),('proxy2',.434)]:
            p,q = world(x,0)
            grade,finish = at(p,q)
            assert finish in ('Concrete','SiteBrick')
            for dx in (-.044,.044):
                for dy in (-.064,.064):
                    h,m = at(*world(x+dx,dy))
                    assert m == finish and z-.14 < h < z+.078,key
            # Paired hidden blockers replace the stand's complex collision.
            # The 588 mm opening prevents a 680 mm capsule passing under it.
            stand[field] = [.14,1.0]
            stand[field+'_position'] = [p,q,grade]
        rows[key] = stand
        rows[insert] = dict(id=insert,mesh='SM_Fred_Panel'+title,host=key,**common)


def marker(rows, at):
    # Street photographs show the plain red side toward George. Artwork
    # on the sidewalk side is interpretive. Keep the adjacent bin in place.
    key = 'N09_G_001'
    u,v = 86.33,113.94
    z,mat = at(u,v)
    assert key not in rows and (z,mat) == (18.50328,'SiteSlab')
    for i in range(64):
        a = i*pi/32
        h,m = at(u+.077*cos(a),v+.077*sin(a))
        assert m == mat and abs(h-z) < .014
    basket = rows['F02_G_001']
    assert basket['position'][:2] == [87.03,114.00]
    assert dist((u,v),basket['position'][:2]) > .70
    rows[key] = dict(id=key,mesh='SM_Fred_HistoryMarker',
                     position=[u,v,z],ground_z=z,surface=mat,yaw=0,
                     scale=[1,1,1],proxy=[.08,2.1],folder='George',
                     observation=['GP09'],confidence='Medium',
                     estimate='Downhill of the bin. Parish name and illustration inferred on the sidewalk side.')


def display(rows, at):
    # The retained fence protects the street side only. The open George
    # gate connects to the back of the case. Fit the blocker to the sill,
    # 40 mm toward the yard to keep its front edge behind the rail.
    key = 'N10_G_001'
    u,v = 88.22,108.45
    z,mat = at(u,v)
    ground,m = at(88.18,v)
    assert key not in rows and (z,mat) == (19.00039,'SiteGround')
    assert (ground,m) == (18.98519,mat)
    for dx in (-.069,0,.069):
        for dy in (-.071,0,.071):
            h,m = at(u+dx,v+dy)
            assert m == mat and abs(h-z) < .03
    rows[key] = dict(id=key,mesh='SM_Fred_ChurchDisplay',
                     position=[u,v,z],ground_z=z,surface=mat,yaw=90,
                     scale=[1,1,1],proxy=[.33,2.06],proxy_position=[88.18,v,ground],
                     folder='George',observation=['GP10'],confidence='Medium',
                     estimate='Behind the short railing facing Princess Anne. Slope, support and insert inferred.')


def visitor(rows, at):
    # The wall is part of the retained 3L building, outside this layer.
    # Align the pivot with the brick face. No freestanding supports.
    key = 'N22_W_001'
    u,v = 75.470945,12.75
    z,mat = at(u,v)
    assert key not in rows and (z,mat) == (16.20252,'SiteGround')
    assert abs(u-(75.485585-.00373326*(v-8.828578))) < .00001
    rows[key] = dict(id=key,mesh='SM_Fred_VisitorBoard',wall='SM_3L_William_West',
                     position=[u,v,20.10],yaw=90.2139,scale=[1,1,1],
                     ground_z=z,surface=mat,observation=['W16'],confidence='Medium',
                     folder='William',
                     estimate='218 William gable. High blue visitor board. Layout, anchor rails and art interpreted. No route or address.')


def standards(rows, at):
    # AC08 and the June 2026 press view show freestanding black posts.
    # The seven upper sashes register the count and spacing. Keep the
    # changing textiles separate. Both arms face the lane, toward +v.
    v = 37.88
    for index,u in enumerate((14.60,21.50,27.95,34.60,41.80,48.75),1):
        key = f'N15_AC_{index:03}'
        z,mat = at(u,v)
        assert key not in rows and mat == 'Asphalt'
        for i in range(64):
            t = i*pi/32
            h,m = at(u+.115*cos(t),v+.115*sin(t))
            assert m == mat and z-.065 < h < z+.042
        # Service door, player's radius and the projecting arms.
        assert u+.455 < 39.55 or u-.455 > 40.58
        assert all(z+2.868-at(u,v+d)[0] > 2.8 for d in (.06,.40,.77))
        rows[key] = dict(id=key,mesh='SM_Fred_BannerStandard',
                         position=[u,v,z],ground_z=z,surface=mat,yaw=180,
                         scale=[1,1,1],proxy=[.115,2.1],folder='Caroline Alley',
                         observation=['AC08'],confidence='Medium',
                         estimate='Separate museum post beside 922. Station estimated from the upper windows.')


def build(through):
    if through not in STAGES:
        raise ValueError(through)
    original = base()
    rows = {r['id']:r for r in original}
    at = utilities.surface()
    plaza(rows,at)
    result = list(rows.values())
    assert len({k.lower() for k in rows}) == len(result) == 193
    assert sum('proxy' in r for r in result) == 48
    for old,new in zip(original,result[:len(original)],strict=True):
        if old['id'] in MOVED:
            assert old.keys() == new.keys()
            assert {k for k in old if old[k]!=new[k]} == FIELDS
            assert new['position'] == translated(old['position'])
        else:
            assert old == new,old['id']
    stages = STAGES[:STAGES.index(through)+1]
    if 'F02' in stages:
        baskets(rows,at)
        assert len(rows) == 198 and sum('proxy' in r for r in rows.values()) == 53
    if 'F01' in stages:
        panels(rows,at)
        assert len(rows) == 208
        assert sum('proxy' in r for r in rows.values()) == 58
        assert sum('proxy2' in r for r in rows.values()) == 5
    if 'N09' in stages:
        marker(rows,at)
        assert len(rows) == 209
    if 'N10' in stages:
        display(rows,at)
        assert len(rows) == 210
    if 'N22' in stages:
        visitor(rows,at)
        assert len(rows) == 211
    if 'N08' in stages:
        import shops
        # The WC11 stack projects to the right in the Crown photographs.
        # Keep the retained +u William heading and its relative alignment
        # here. A change to the full mast assembly needs separate review.
        for item in shops.placements(at,rows):
            assert item['id'] not in rows and item['host'] in rows
            assert item['yaw'] == rows['N01_W_001']['yaw'] and 'proxy' not in item
            rows[item['id']] = item
        assert len(rows) == 214
    if 'N15' in stages:
        standards(rows,at)
        assert len(rows) == 220
        assert sum(k in r for r in rows.values() for k in ('proxy','proxy2')) == 71
    assert len({key.lower() for key in rows}) == len(rows)
    return dict(through=through,placements=list(rows.values()))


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
