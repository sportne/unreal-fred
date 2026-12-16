"""Matched character studies from the approved AG07 level and each release."""
from pathlib import Path
import json, runpy

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE/'junction_views.py'))
helper, env, sha = [base[k] for k in ('helper','env','sha')]
OUT = env['ROOT']/'Saved/phase4a4/final'
BASELINE = 'b06e011676ada5d5a9ff35fb1e12113e1514dc628ca5c784a0911d328b50fa36'
CAMS = dict(helper['VIEWS'])
CAMS.update({k:base['CAMS'][k] for k in ('WPConnect','WPPlaza','WPWilliam','WPPrincess',
    'WPParking','WPPosts','CrownStreet','CrownWalk','GPChurch','CGRamp','WPCrossingPlan')})
CAMS.update(
    PlazaApproach=(99.8,-1.68,94.12,14.25,10),
    PlazaSigns=(95.8,9.4,94.12,14.25,14),
    PlazaRear=(92.8,18.4,94.12,14.25,8),
    PlazaArm=(102.63,19.12,94.12,14.25,20),
    PlazaCross=(102.9,11.95,93.6,12.3,6),
    PlazaRamp=(92.63,11.69,97.05,13.12,-12),
    PlazaLid=(92.66,15.91,94.32,15.01,-39),
    PlazaSlot=(96.89,15.21,94.67,15.22,-9,.39),
    PlazaFoot=(95.93,12.61,94.2,14.73,-15,1.02),
    PlazaLow=(95.06,14.76,94.12,14.25,-16,.29),
    PlazaBolt=(93.32,13.71,94.12,14.25,-12,.28),
    PlazaSlope=(94.97,16.31,94.12,14.25,-16,.4),
    PlazaVacated=(95.92,5.23,93.91,7.44,-19),
    PlazaWalk=(92.6,19.02,93.91,7.44,2),
    PlazaLine=(98.85,26.52,94.12,14.25,13),
    WilliamNear=(60.14,7.74,61.35,6.55,-36),
    WilliamRear=(63.58,7.31,61.35,6.55,-27),
    WilliamLow=(60.23,6.16,61.35,6.55,-9,.21),
    LanternNear=(85.68,7.93,84.21,6.94,-33),
    LanternRear=(82.42,6.86,84.21,6.94,-30),
    LanternGap=(84.26,5.13,84.13,6.72,-8,.46),
    LanternWalk=(80.55,7.83,84.22,6.94,-8),
    CornerNear=(7.54,105.85,5.92,106.51,-33),
    CornerRear=(4.18,105.27,5.92,106.51,-22),
    CornerLow=(4.79,106.19,5.92,106.51,-2,.28),
    ChurchNear=(87.91,112.74,87.03,114,-39),
    ChurchRear=(86.27,116.33,87.03,114,-25),
    ChurchLow=(88.31,113.78,87.03,114,-7,.2),
    ChurchApproach=(80.95,113.08,86.57,114,3),
    ChurchReturn=(91.76,113.13,86.57,114,4),
    MarkerRead=(86.33,112.11,86.33,113.94,18),
    MarkerBack=(86.33,116.38,86.33,113.94,12),
    MarkerSide=(84.26,113.1,86.33,113.94,11),
    AlleyNear=(11.94,39.53,10.35,38.10,-28),
    AlleyRear=(8.52,39.12,10.35,38.10,-27),
    AlleyLow=(11.81,38.43,10.35,38.10,-6,.22),
    AlleyIn=(6.95,40.26,15.41,38.82,-7),
    AlleyOut=(16.32,39.14,8.53,38.17,-4),
    AlleyRead=(6.57,37.71,8.85,37.34,-24),
    AlleyPanel=(7.25,35.37,8.86,37.24,-16),
    CrownAcross=(11.9,.39,11.42,5.87,-4),
    CrownRise=(7.54,6.62,14.69,5.11,-6),
    CrownFall=(17.31,6.85,10.33,5.24,-4),
    CrownReaders=(11.52,7.66,11.84,5.46,-22),
    CrownFlare=(13.7,4.41,10.28,5.81,-13),
    Steps=(80.91,2.64,80.2,10.94,4),
    StepsWalk=(76.69,7.31,85.67,9.56,1),
    StepsBack=(85.21,8.54,77.43,8.05,-3),
    StepsRead=(80.9,6.74,80.9,9.58,-17))
CAMS.update(
    RightsRead=(12.67,6.20,12.00,6.49,-45),
    CrisisRead=(12.67,6.20,13.315,5.91,-45),
    CivilRead=(14.25,7.69,14.26,6.53,-33),
    AlleyTitle=(7.35,36.78,8.72,36.78,-29),
    StepsTitle=(86.43,18.52,86.43,19.75,-31),
    StepsApproach=(86.09,14.29,86.43,19.75,-5),
    StepsRear=(86.85,21.41,86.43,19.75,-22),
    StepsFromPlaza=(88.85,18.52,84.94,21.78,-3),
    GroupLow=(11.3,5.08,13.41,6.53,2,.61),
    GroupTurn=(12.61,5.38,12.735,7.58,-15),
    ShopsFront=(7.14,2.78,6.86,5.74,20),
    ShopsBack=(6.98,8.31,6.86,5.74,20),
    ShopsNear=(5.06,5.68,6.86,5.74,24),
    ShopsReturn=(9.24,5.16,6.86,5.74,19),
    VisitorGable=(84.12,8.16,75.1,12.42,18),
    VisitorApproach=(91.08,5.85,75.1,12.42,11),
    VisitorSteps=(82.42,18.28,75.1,12.42,17),
    VisitorLow=(78.35,10.56,75.1,12.29,35),
    DisplayGeorge=(84.62,117.35,85.48,110.14,10),
    DisplayApproach=(92.77,113.27,85.48,110.14,4),
    DisplayFace=(91.96,108.67,88.22,108.45,-.533),
    DisplayOblique=(90.6,110.75,88.22,108.45,1.269),
    DisplayAnne=(96.47,106.39,91.62,106.39,8))
CAMS.update(
    MarkerWing=(85.88,113.26,85.97,113.94,32),
    MarkerNear=(85.90,113.94,86.33,113.94,24),
    MarkerCorner=(85.88,114.55,86.16,113.94,32),
    ChurchGate=(74.10,112.80,74.10,108.45,3),
    DisplayYard=(82,108.45,88.18,108.45,3),
    DisplayBack=(86.82,108.45,88.18,108.45,-9),
    DisplayLow=(89.26,108.45,88.18,108.45,-8,.42),
    DisplayRail=(89.22,108.45,88.18,108.45,0),
    DisplayNorth=(87.83,107.81,88.18,108.45,-5),
    DisplaySouth=(87.78,109.02,88.18,108.45,-5),
    VisitorStraight=(82.47,12.75,75.47,12.75,16),
    VisitorEdge=(76.50,8.61,75.47,12.75,29),
    VisitorBase=(76.36,12.82,75.47,12.75,53),
    ShopsWilliam=(7.44,3.99,7.44,5.74,27),
    ShopsReverse=(7.44,7.53,7.44,5.74,27),
    ShopsMount=(7.71,6.53,7.06,5.74,34),
    ShopsArcade=(7.88,11.6,7.43,5.74,8),
    BannerRise=(11.76,40.66,37.20,40.45,10),
    BannerFall=(56.5,42.8,29.50,38.20,9),
    BannerArch=(46.1,40.2,48.75,37.88,15),
    BannerBase=(46.1,40.2,48.75,37.88,-16),
    BannerLine=(13.28,38.85,42.62,37.88,19),
    BannerReturn=(49.58,39.35,12.88,37.88,20),
    BannerDetail=(30.17,40.84,27.95,37.88,30))
SKY = {
    'Clear':(38.,125.,('PlazaSigns','PlazaFoot','PlazaApproach','CrownAcross','ChurchApproach','AlleyIn')),
    'Late':(150.,125.,('PlazaRear','LanternNear','MarkerRead','StepsWalk')),
    'Night':(218.,125.,('PlazaSigns','PlazaApproach','PlazaRear','CrownRise','ChurchReturn'))}


def verify(stage):
    env['clean']()
    pub = runpy.run_path(str(HERE/'publish.py'))
    pub['check_character_base']()
    assert pub['packages']()==pub['read'](pub['INDEX'])['packages']
    stamp = sha(base['MAP_FILE'])
    assert stage in ('before','after')
    assert (stage=='before')==(stamp==BASELINE)
    audit = env['audit']()
    if stage=='before':
        assert audit['actors']==648
    return dict(audit,sha256=stamp,protected=env['check']())


async def capture(stage):
    audit = verify(stage)
    OUT.mkdir(parents=True,exist_ok=True)
    count = await helper['render'](stage,CAMS,comparison=OUT)
    assert verify(stage)==audit
    audit.update(count=count,fov=78,resolution=[1600,1000],gamma=2.2,
                 cameras=sha(OUT/'cameras.json'),sunlight='Saved level defaults, 10 am')
    (OUT/stage/'level.json').write_text(json.dumps(audit,indent=2))
    return count


async def sky_samples(stage):
    return await base['sky_samples'](stage,folder=OUT,samples=SKY,validate=verify)

async def extend():
    """Append late angles. Keep all existing before frames and poses intact."""
    import asyncio
    from types import SimpleNamespace
    import unreal as u
    path = OUT/'cameras.json'
    prior = json.loads(path.read_bytes())
    added = {k:v for k,v in CAMS.items() if k not in prior}
    assert set(prior)<=set(CAMS) and added
    original = sha(base['MAP_FILE'])==BASELINE
    stage = 'before' if original else 'after'
    audit = verify(stage)
    dest = OUT/'before'
    extension = OUT.parent/'camera_extensions'/str(len(CAMS))
    extension.mkdir(parents=True,exist_ok=True)
    L,ED,wp,A,IO = [env[k] for k in ('L','ED','wp','A','IO')]
    camera = ED.get_level_viewport_camera_info()
    assert IO.new_map_from_template(env['MAP'],False)
    tmp = wp.package()
    assert tmp.startswith('/Temp/Untitled')
    ctx = SimpleNamespace(world=tmp,actors={},meshes={},records={},stages=['before'])
    try:
        place = runpy.run_path(str(HERE/'place.py'))
        pub = place['pub']
        live = wp.actors()
        initial = pub['read'](pub['CHARACTER_STAGE']/'base_installed.json')
        assert initial['map_sha256']==BASELINE
        items = pub['read'](HERE/'utilities.json')['placements']
        specs,_ = place['specs'](items,'character')
        assert initial['actors']=={k:place['fingerprint'](v) for k,v in specs.items()}
        restored = []
        if not original:
            for k,a in live.items():
                if a.actor_has_tag(env['MARK']) and k not in specs:
                    assert a.actor_has_tag(k) and A.destroy_actor(a)
            moved = list(pub['read'](pub['CHARACTER_PIN'])['moved'])
            if 'crown' in pub['read'](place['LEDGER']):
                moved.extend(k for k in pub['read'](HERE/'crown.json')['prior'] if k in specs)
            for k in moved:
                place['assign'](live[k],k,specs[k])
                restored.append(k)
        for k,v in specs.items():
            place['verify'](live[k],k,v)
        assert len(wp.actors())==648
        retained = pub['read'](env['OUT']/'c3_actors.json')
        assert len(retained)==408 and env['original']()==retained
        A.select_nothing()
        cams = helper['record'](added)
        wp.actors()['MS_Sky'].light_component.recapture_sky()
        await asyncio.sleep(1.5)
        await helper['capture'](ctx,cams,extension,'before')
    finally:
        for a in ctx.actors.values():
            assert A.destroy_actor(a)
        assert wp.package()==tmp and not IO.get_dirty_content_packages()
        assert all(p.get_path_name()==tmp for p in IO.get_dirty_map_packages())
        assert L.load_level(env['MAP'],u.LevelEditorUnsavedChangesPolicy.DISCARD)
        if camera:
            ED.set_level_viewport_camera_info(*camera)
    assert verify(stage)==audit
    for k in added:
        file = 'before_'+k+'.png'
        assert not (dest/file).exists()
        (extension/file).replace(dest/file)
    path.write_text(json.dumps({**prior,**cams},indent=2))
    record = json.loads((dest/'level.json').read_bytes())
    record.update(count=len(CAMS),cameras=sha(path))
    record.setdefault('extensions',[]).append(dict(names=list(added),reconstructed=not original,
        restored=restored,verified=648,source=audit['sha256']))
    (dest/'level.json').write_text(json.dumps(record,indent=2))
    return len(cams)
