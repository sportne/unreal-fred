"""Matched 4A.1 / 4A.2 shots. UE editor Python via runpy, clean MarketStreets map."""
from pathlib import Path
import hashlib
import json
import runpy

HERE = Path(__file__).resolve().parent
helper = runpy.run_path(str(HERE/'views.py'))
env = helper['env']
ROOT = env['ROOT']
OUT = ROOT/'Saved/phase4a2/final'
BASELINE = 'bc629616b5e9293848bf830d1fc38e0eb285594743abfbb6f7959b226ac8f42d'
MAP_FILE = ROOT/'Content/World/MarketStreets/L_MarketStreets.umap'
# Camera positions use the original street grid, a fixed aim point and pitch.
# Heights default to 1.68 m above 4A.1 ground. The diagnostic views marked
# Lift and Plan use elevated viewpoints for the mast clamp and road paint.
CAMS = {**helper['VIEWS'], **{k:helper['FINAL'][k] for k in
        ('CrownStreet','CrownWalk','Grip','PostCaroline','PostAnne')}}
CAMS.update(
    WCWilliam=(20,1.85,4,4,3), WCCaroline=(1.6,21,5.7,4,4),
    WCHandCaroline=(-.5,5.7,6.86,5.74,14), WCHandWilliam=(6.85,-1,6.86,5.74,16),
    WCPole=(4.98,4.84,6.86,5.74,35), WCRear=(8.48,7.4,6.86,5.74,33),
    WCBase=(5.65,6.75,6.86,5.74,-40),
    WPWilliam=(118,1.55,93.14,1.7,5), WPPrincess=(99,-18,100,7.4,12),
    WPPlaza=(104,1.8,93.14,1.4,19), WPConnect=(101,-4,101,7.4,21),
    WPPlazaRear=(85,2.12,93.14,1.6,30), WPConnectRear=(100.8,15.8,101.25,7.4,26),
    WPPosts=(89.7,4.85,93.35,6.8,23), WPConnectingPost=(105.55,1.4,106.65,7.4,23),
    WPPlazaBase=(91.98,6.9,93.14,6.55,-44), WPConnectingBase=(107.9,6.2,106.65,7.4,-41),
    WPPlazaLift=(95.55,4,93.14,4,1,5.9), WPConnectLift=(103.8,5,103.7,7.4,0,5.9),
    WPPlazaCollar=(91.7,5.8,93.14,6.55,1,5.93), WPConnectingCollar=(106,8.65,106.65,7.4,0,5.93),
    WPRightArrow=(96.1,3.25,93.14,3.25,0,5.87), WPLeftArrow=(99.3,4.4,99.3,7.4,-2,5.85),
    WPShield=(102.98,4.86,102.98,7.20,1,5.91), WPCountdown=(102.25,6.95,106.65,7.35,17),
    WPTimerFace=(107.2,3.6,107.2,7.4,18), WPTimerBack=(107.85,9.6,107.14,7.4,26),
    WPParking=(93.87,4.15,93.87,7.32,18),
    AccessNorth=(96.05,96.6,94.14,96.6,13), AccessSouth=(96.11,102.65,94.12,102.65,13),
    AccessWalk=(93.16,93,93.72,103,1), AccessRear=(93.16,101.15,94.12,102.65,12),
    CGCarolineBuff=(4.6,110.1,5.74,110.1,-48), CGGeorgeBuff=(9.92,116.2,9.92,114.5,-42),
    CGCarolineJoint=(5.42,108.6,5.74,110.3,-12,.35),
    CGGeorgeJoint=(11.72,114.91,9.85,114.51,-12,.35),
    WPRegulation=(90,7.24,93.91,7.44,15), WPReverse=(84,3,102,4,11),
    CGCaroline=(1.2,138,4.85,113.82,2), CGGeorge=(23,119.7,5.9,114,0),
    CGHand=(1.1,113.35,6.45,113.55,14), CGRamp=(4.6,116.7,6.45,113.82,-18),
    CGFoot=(7.7,112.8,6.45,113.82,-42), CGRear=(7.87,111.56,6.45,113.82,20),
    GPGeorge=(78,119,93.48,114.11,11), GPPrincess=(99,101,94,114.11,7),
    GPChurch=(93.5,120.75,93.48,114.11,11), GPRegulation=(93.6,117.12,93.48,114.11,14),
    GPBracket=(92.38,112.68,93.48,114.11,25), GPFoot=(92.43,113.06,93.48,114.11,-42),
    P02Front=(96.53,27.55,94.05,27.55,15), P02Rear=(92.4,27.22,94.05,27.55,25),
    C13Front=(5.33,62.49,5.94,60.55,17), C13Rear=(6.58,58.75,5.94,60.55,18),
    PaintWilliam=(81,2,61,2,-14), PaintCrown=(25,5,7.1,4.7,-11),
    PaintCaroline=(1.5,53,2,26,-13), PaintGeorge=(42,117.25,21,117,-10),
    PaintAnne=(97.5,88,97,111,-13), PaintPlaza=(99,-10,99,6,-8),
    WPCrossingPlan=(99,-1.6,99,1,-86,28), WCCrossingPlan=(1,-2,1,1,-86,28),
    CGCrossingPlan=(.65,117,.65,121,-86,28), GPCrossingPlan=(100,117,100,121,-86,28))


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify(stage):
    env['clean']()
    stamp = sha(MAP_FILE)
    assert stage in ('before','after')
    assert stamp==json.loads((HERE/'installed.json').read_bytes())['map_sha256']
    audit = env['audit']()
    if stage=='before':
        assert stamp==BASELINE and audit['actors']==526
    else:
        assert stamp!=BASELINE
    return dict(audit,sha256=stamp,protected=env['check']())


async def capture(stage):
    audit = verify(stage)
    OUT.mkdir(parents=True,exist_ok=True)
    count = await helper['render'](stage,CAMS,comparison=OUT)
    assert verify(stage)==audit
    audit.update(count=count, fov=78, resolution=[1600,1000], gamma=2.2, cameras=sha(OUT/'cameras.json'),
                 sunlight='Saved level defaults at 10 am, no extra lights')
    (OUT/stage/'level.json').write_text(json.dumps(audit,indent=2))
    return count



# Fixed samples of the existing day and weather recipe in the unsaved
# comparison world. No player input, sequence editing or saved light changes.
SKY = {
    'Clear': (38.,125.,('WCHandCaroline','WPConnect','WPPlaza','GPChurch','CGHand')),
    'Late': (150.,125.,('WPPrincess','GPChurch','CrownStreet')),
    'Night': (218.,125.,('WPConnect','WPPlaza','WCHandWilliam','CGHand'))}


async def sky_samples(stage, *, folder=OUT, samples=SKY, validate=verify):
    import asyncio
    from types import SimpleNamespace
    import unreal as u
    audit = validate(stage)
    script = runpy.run_path(str(ROOT/'tools/unreal/import_sky.py'))
    cameras = json.loads((folder/'cameras.json').read_bytes())
    dest = folder/stage/'sky'
    dest.mkdir(parents=True,exist_ok=True)
    L,ED,wp,A,IO = [env[k] for k in ('L','ED','wp','A','IO')]
    camera = ED.get_level_viewport_camera_info()
    assert IO.new_map_from_template(env['MAP'],False)
    tmp = wp.package()
    assert tmp.startswith('/Temp/Untitled')
    report = {}
    try:
        world = ED.get_editor_world()
        live = wp.actors()
        sun = live['MS_Sun']
        sky = live['MS_Sky'].light_component
        mpc = u.load_asset(script['BASE']+'/MPC_MS_Sky')
        for tag,(seconds,weather,names) in samples.items():
            # import_sky.py uses 2-second keys. The clear weather plateau
            # (122–145 seconds) has zero coverage and unit transmission.
            assert 122 <= weather <= 145 and seconds % 2 == 0
            solar,pitch,yaw = script['daylight'](seconds)
            def smooth(x):
                x = min(1,max(0,x))
                return x*x*(3-2*x)
            light = smooth(solar.b/.42)
            day = smooth((solar.b+.20)/.57)
            u.MaterialLibrary.set_vector_parameter_value(world,mpc,'Solar',solar)
            u.MaterialLibrary.set_scalar_parameter_value(world,mpc,'Coverage',0.)
            sun.set_actor_rotation(u.Rotator(pitch=pitch,yaw=yaw),False)
            sun.light_component.set_intensity(5.*light)
            sun.light_component.set_temperature(2400+3300*light)
            sky.set_intensity(.24+.59*day)
            sky.set_light_color(u.LinearColor(.39+.61*day,.60+.40*day,1.,1.))
            sky.recapture_sky()
            await asyncio.sleep(.75)
            report[tag]=dict(day=seconds,weather=weather,pitch=pitch,yaw=yaw,direct=5.*light,
                             ambient=.24+.59*day,cameras=names)
            ctx = SimpleNamespace(world=tmp,actors={},meshes={},records={},stages=[tag])
            try:
                await helper['capture'](ctx,{k:cameras[k] for k in names},dest,tag)
            finally:
                for a in ctx.actors.values():
                    assert A.destroy_actor(a)
    finally:
        assert wp.package()==tmp and not IO.get_dirty_content_packages()
        assert all(p.get_path_name()==tmp for p in IO.get_dirty_map_packages())
        assert L.load_level(env['MAP'],u.LevelEditorUnsavedChangesPolicy.DISCARD)
        if camera:
            ED.set_level_viewport_camera_info(*camera)
    assert validate(stage)==audit
    (dest/'shots.json').write_text(json.dumps(report,indent=2))
    return len(report)


# Close-ups added after installing the main stage. Record provenance apart
# from the original 85 baseline cameras and leave their files unchanged.
EXTRA = {label:(u+4.45,1.68,u,1.68,-24) for label,u in
         [('BikeUpper',72.70),('BikeLower',31.11)]}


async def extra(stage):
    import asyncio
    import unreal as u
    from types import SimpleNamespace
    audit = verify('after')
    assert stage in ('before','after')
    place = runpy.run_path(str(HERE/'place.py'))
    pub = place['pub']
    pub['check_base']()
    cameras = OUT/'extra_cameras.json'
    dest = OUT/stage
    dest.mkdir(parents=True,exist_ok=True)
    saved = OUT.parent/'ue/base_installed.json'
    base = json.loads(saved.read_bytes())
    assert base['map_sha256']==BASELINE and len(base['actors'])==118
    retained = json.loads((env['OUT']/'c3_actors.json').read_bytes())
    assert len(retained)==408 and env['original']()==retained
    L,ED,wp,A,IO = [env[k] for k in ('L','ED','wp','A','IO')]
    camera = ED.get_level_viewport_camera_info()
    assert IO.new_map_from_template(env['MAP'],False)
    tmp = wp.package()
    assert tmp.startswith('/Temp/Untitled')
    ctx = SimpleNamespace(world=tmp,actors={},meshes={},records={},stages=[stage])
    try:
        report = dict(map_sha256=audit['sha256'],stage=stage,removed=[],replaced=[])
        if stage=='before':
            rows = place['rows']()
            specs,checks = place['specs'](rows,'junctions')
            assert {k:place['fingerprint'](s) for k,s in specs.items()}==base['actors']
            allowed = {r['id'] for r in rows if r.get('preview')}
            live = wp.actors()
            for k,a in live.items():
                if a.actor_has_tag(env['MARK']) and k not in specs:
                    assert a.actor_has_tag(k)
                    assert A.destroy_actor(a)
                    report['removed'].append(k)
            for k,s in specs.items():
                a = live[k]
                if a.static_mesh_component.static_mesh!=s[0]:
                    assert k in allowed
                    a.static_mesh_component.set_static_mesh(s[0])
                    report['replaced'].append(k)
                place['verify'](a,k,s)
            assert len(wp.actors())==526
            assert env['original']()==retained
            A.select_nothing()
            cams = helper['record'](EXTRA)
            if cameras.exists():
                assert cams==json.loads(cameras.read_bytes())
            else:
                cameras.write_text(json.dumps(cams,indent=2))
            report.update(baseline=BASELINE,provenance='Reconstructed 4A.1 in an unsaved temporary copy',
                          verified_original=408,verified_streetscape=118)
        else:
            cams = json.loads(cameras.read_bytes())
            assert cams==helper['record'](EXTRA)
            report.update(provenance='Saved stage rendered from an unsaved temporary copy')
        report.update(cameras=sha(cameras),names=list(cams),gamma=2.2)
        wp.actors()['MS_Sky'].light_component.recapture_sky()
        await asyncio.sleep(1.5)
        await helper['capture'](ctx,cams,dest,stage)
    finally:
        for a in ctx.actors.values():
            assert A.destroy_actor(a)
        assert wp.package()==tmp and not IO.get_dirty_content_packages()
        assert all(p.get_path_name()==tmp for p in IO.get_dirty_map_packages())
        assert L.load_level(env['MAP'],u.LevelEditorUnsavedChangesPolicy.DISCARD)
        if camera:
            ED.set_level_viewport_camera_info(*camera)
    assert verify('after')==audit
    (dest/'extra.json').write_text(json.dumps(report,indent=2))
    return report

