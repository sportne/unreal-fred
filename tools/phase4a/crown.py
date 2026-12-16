"""Apply the reviewed William and More Shops bearing to an N15 installation."""
from pathlib import Path
import json, runpy

HERE = Path(__file__).resolve().parent
place = runpy.run_path(str(HERE/'place.py'))
env,pub,wp,ledger,level = [place[k] for k in ('env','pub','wp','LEDGER','MAP_FILE')]
OUT = pub['ROOT']/'Saved/phase4a4/crown'
PIN = HERE/'crown.json'
PARTS = {'N02_W_001','N02_W_002','N01_W_001','N01_W_001_Tab',
         'N08_W_001_Bands','N08_W_001_Grip','N08_W_001'}


def turn(items):
    """Keep the Caroline grip fixed on the shared circular bands."""
    result = []
    for row in items:
        if row['id'] in PARTS:
            name = row['id']
            x,y,z = row['position']
            assert y==5.74 and row['yaw']==0
            row = dict(row,yaw=180)
            if name in ('N01_W_001','N01_W_001_Tab','N08_W_001'):
                assert x==(7.437188 if name=='N08_W_001' else 7.4335)
                row.update(position=[round(13.72-x,6),y,z],surface='SiteBrick',
                           ground_z=12.23490 if name=='N08_W_001' else 12.23494)
            else:
                assert x==6.86
        result.append(row)
    assert {r['id'] for r in result} >= PARTS
    return result


def run():
    env['clean']()
    protected = env['check']()
    assert wp.package()==env['MAP']
    audit = env['audit']()
    assert audit['actors']==699 and audit['retained']==408
    pin = pub['read'](PIN)
    old = pub['read'](ledger)
    prior = pub['sha'](level)
    assert prior==old['map_sha256']
    assert set(pin['prior'])==PARTS==set(pin['moved'])
    source = place['LAYERS']['character']
    assert pub['digest'](pub['read'](source))==pin['source']
    index = pub['read'](pub['INDEX'])
    assert pub['packages']()==index['packages']
    installed = 'crown' in old
    if installed:
        assert old['crown']==pub['digest'](pin)
    else:
        assert prior==pin['map_sha256'], 'Start on the approved N15 map'
    base = place['rows']('character')
    rows = turn(base)
    baseline,_ = place['specs'](base,'character',signed_visuals=True)
    desired,ground = place['specs'](rows,'character',signed_visuals=True)
    before = {k:place['fingerprint'](s) for k,s in baseline.items()}
    after = {k:place['fingerprint'](s) for k,s in desired.items()}
    assert pub['digest'](before)==pin['actors']
    assert {k:before[k] for k in PARTS}==pin['prior']
    assert {k for k in before if before[k]!=after[k]}==PARTS
    assert before | pin['moved']==after
    assert old['actors']==(after if installed else before)
    assert all(abs(ground[k]['delta_mm'])<.1 for k in PARTS)
    def check(specs):
        live = wp.actors()
        assert {k for k,a in live.items() if a.actor_has_tag(env['MARK'])}==set(specs)
        for k,spec in specs.items():
            place['verify'](live[k],k,spec)
        return live
    actors = check(desired if installed else baseline)
    if not installed:
        pub['backup']('crown',[level,ledger,source,PIN])
        for name in sorted(PARTS):
            _,loc,rot,*_ = desired[name]
            actors[name].set_actor_location_and_rotation(loc,rot,False,True)
        check(desired)
        assert env['audit']()==audit and pub['read'](PIN)==pin and pub['read'](ledger)==old
        assert pub['digest'](pub['read'](source))==pin['source']
        assert env['L'].save_current_level()
        env['clean']()
        assert env['L'].load_level(env['TEMPLATE']) and env['L'].load_level(env['MAP'])
        check(desired)
    env['clean']()
    assert env['audit']()==audit and env['check']()==protected
    assert pub['packages']()==index['packages']
    radii = place['collision'](rows)
    assert len(radii)==71
    stamp = pub['sha'](level)
    if not installed:
        assert prior!=stamp
        temp = ledger.with_suffix('.pending')
        data = dict(map_sha256=stamp,actors=after,crown=pub['digest'](pin))
        temp.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
        temp.replace(ledger)
    else:
        assert prior==stamp
    pub['check_character_base']()
    OUT.mkdir(exist_ok=True,parents=True)
    changes = [] if installed else sorted(PARTS)
    report = dict(audit,changed=changes,map_sha256=stamp,protected=protected,
                  proxy_radii_cm=radii,placements=[r for r in rows if r['id'] in PARTS],
                  ground={k:ground[k] for k in sorted(PARTS)})
    (OUT/('place_repeat.json' if installed else 'place.json')).write_text(json.dumps(report,indent=2))
    return dict(actors=audit['actors'],changed=len(changes),protected=protected,radii=len(radii),stamp=stamp)
