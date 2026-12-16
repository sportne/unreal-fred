"""Utility comparisons against the accepted 4A.2 MarketStreets map."""
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE/'junction_views.py'))
helper, env, sha = [base[k] for k in ('helper','env','sha')]
OUT = env['ROOT']/'Saved/phase4a3/final'
BASELINE = '52926023cfe381f3d989d44d65f34afddd36788593a97f5842b2643ded37b732'
CAMS = dict(helper['VIEWS'])
# Street metres, aim point and pitch. Heights other than 1.68 m are
# diagnostic views from the curb, above an arm or beside an attachment.
CAMS.update(
    GeorgeRise=(14.44,116.1,44.48,114.48,16),
    GeorgeFall=(67.11,116.45,42.21,114.11,10),
    GeorgeWalk=(18.21,113.09,33.65,113.17,4),
    GeorgeReverse=(55.6,112.96,42.29,112.98,0),
    GeorgeService=(43.77,119.4,45.19,111.02,10),
    LaneEntry=(48.6,117.84,48.73,106.44,8),
    LaneExit=(48.46,102.17,49.85,114.48,15),
    LaneLamp=(48.34,111.42,48.91,107.62,45),
    LaneBack=(48.35,104.59,49.95,107.62,43),
    LanePlate=(48.18,109.68,49.93,107.62,14),
    LaneBase=(48.53,108.18,49.93,107.62,-17,.48),
    LaneWall=(48.57,113.21,46.38,111.13,-7),
    TimberDown=(23.42,117.31,29.3,114.49,34),
    TimberUp=(56.92,118.39,51.41,114.48,32),
    TimberLow=(28.69,113.02,29.3,114.49,-14,.43),
    TimberFoot=(52.19,112.88,51.41,114.48,-15,.46),
    TimberBand=(50.11,113.56,51.41,114.48,21),
    TimberHigh=(47.98,116.73,51.41,114.48,73),
    WireProfile=(40.08,123.56,40.18,114.48,45),
    WireSky=(46.33,116.25,27.9,114.48,26),
    WireLane=(48.4,109.64,51.41,114.48,50),
    WireDownLift=(31.79,115.42,29.3,114.49,-5,10.45),
    WireUpLift=(52.69,117.6,51.41,114.48,-6,11.73),
    WirePlan=(41.36,119.97,41.08,114.48,-14,12.9),
    GuyAnchor=(49.44,115.38,50.63,114.48,-18,.54),
    GuyStreet=(49.81,117.74,51.02,114.48,10),
    GuyWalk=(48.93,113.14,51.23,114.48,-8),
    MeterPair=(24.64,112.94,24.62,110.67,-14),
    MeterSide=(26.69,112.85,24.62,110.67,-14),
    MeterLow=(23.59,112.04,24.62,110.67,17,.46),
    Cabinet=(9.06,5.94,6.86,5.74,-13),
    CabinetLeft=(8.42,4.48,6.86,5.74,-9),
    CabinetRear=(5.27,6.87,6.86,5.74,-14),
    CabinetLow=(8.18,6.74,6.86,5.74,12,.35),
    WCSlot=(11.05,2.55,10.91,5.35,-7,.38),
    WPSlot=(87.57,2.89,89.81,5.69,-7,.43),
    GPSlot=(97.3,106.44,94.45,107.89,-6,.39),
    CGSlot=(2.58,106.71,5.51,106.63,-8,.42),
    CGDrain=(3.43,103.36,5.51,106.21,-15),
    LaneSlot=(44.3,117.39,44.77,114.97,-9,.43),
    LaneDrain=(47.36,116.37,44.77,114.97,-24),
    RoadLid=(18.42,4.15,19.78,4.55,-48),
    RoadLidLow=(20.95,4.75,19.78,4.55,-11,.29),
    PatchLid=(43.35,7.41,43.91,6.33,-53),
    PatchLidLow=(43.32,6.95,43.91,6.33,-17,.24),
    ShopLid=(48.58,6.95,47.65,6.35,-55),
    ShopLidLow=(47.06,6.97,47.65,6.35,-16,.24),
    LaneLid=(45.37,113.28,44.77,114.44,-52),
    LaneLidLow=(45.53,114.03,44.77,114.44,-16,.24),
    MauvePlate=(42.21,7.5,46.9,6.4,-24),
    JewelPlate=(51.15,7.48,45.33,6.35,-23),
    Caroline902=(6.01,99.44,7.45,95.85,-22),
    CarolineBlue=(6.64,79.52,7.71,73.23,-21),
    CarolineAntique=(6.64,59.42,7.93,54.09,-21),
    CellarWalk=(72.92,7.46,81.12,8.03,-17),
    CellarReverse=(87.46,7.14,77.4,8.14,-18),
    Cellar216=(62.16,7.16,66.76,8.25,-23),
    Cellar218=(75.55,7.32,70.68,8.35,-23),
    CellarLow=(68.3,7.66,73.47,8.27,-7,.32),
    CellarEdge=(68.11,7.52,63.35,8.37,-7,.32),
    MauveCurb=(36.24,7.54,40.67,6.42,-22),
    JewelCurb=(46.65,7.6,49.48,6.37,-23),
    WilliamPlates=(43.1,6.86,48.54,6.35,-6,.31),
    BlueShop=(6.65,89.73,8.14,97.4,-16),
    BlueLow=(7.38,93.74,8.1,96.61,-8,.34),
    AntiqueLow=(7.21,52.24,8.14,57.9,-6,.31),
    SquareLip=(51.54,41.01,67.41,42.34,4),
    SquareNorth=(65.24,44.53,55.69,42.27,1),
    SquareEntry=(49.56,82.42,48.64,96.74,4),
    SquareReturn=(48.56,96.44,48.71,82.41,2),
    SquareRear=(47.52,41.33,62.44,41.33,4))
CAMS.update(
    GrateEye=(64.78,7.37,66.55,7.97,-40),
    GrateReverse=(68.33,7.51,66.55,7.97,-40),
    GrateLow=(67.82,7.45,66.55,7.97,-13,.32),
    HatchEye=(69.63,7.36,73.16,8.03,-27),
    HatchReverse=(75.86,7.42,72.91,8.15,-30),
    HatchLow=(74.94,7.43,72.55,8.02,-8,.33),
    CrownFront=(7.98,6.188,7.196,5.404,-14),
    CrownReturn=(6.412,4.62,7.196,5.404,-14),
    CrownTight=(7.196,5.404,6.412,4.62,0),
    CrownReverse=(7.196,5.404,7.98,6.188,0),
    CrownCase=(7.25,5.47,6.97,5.62,-13),
    CrownOblique=(7.78,5.22,6.93,5.53,-7),
    NoticeFront=(48.48,110.26,49.93,107.62,8),
    NoticeRear=(48.45,105.78,49.93,107.62,10),
    NoticeSide=(48.31,107.66,49.93,107.62,14),
    CourtBoxes=(55.76,42.3,49.21,44.35,1),
    ServiceBank=(52.65,36.22,49.97,36.16,-9),
    ServiceReverse=(51.91,38.42,49.97,36.16,-7),
    ServiceLow=(51.37,35.43,49.97,36.16,11,.52),
    CourtLip=(49.1,39.28,51.44,43.78,-1),
    CourtWall=(50.88,43.45,53.27,39.56,4),
    ServiceDoor=(48.83,108.46,47.18,107.13,10),
    PlazaLid=(93.27,14.53,94.22,15.27,-53),
    PlazaSlot=(96.89,15.21,94.67,15.22,-9,.39),
    PlazaDown=(95.42,16.93,94.67,15.22,-12,.35),
    PlazaUp=(95.41,13.37,94.67,15.22,-8,.37),
    CGSlotLow=(3.95,105.91,5.33,105.77,-9,.27),
    LaneSlotLow=(44.56,116.41,44.75,114.92,-9,.27),
    C02Slab=(7.22,103.23,7.5,105.03,-42),
    C02Edge=(7.13,106.74,7.5,105.03,-12,.36),
    C08Plate=(7.32,100.84,6.25,99.99,-49),
    C16Slab=(7.59,61.84,6.91,63.27,-47),
    W19Wall=(62.23,7.29,63.32,8.095,-49),
    W19Bin=(59.61,7.13,60.56,6.31,-50))
SKY = {
    'Clear':(38.,125.,('GeorgeRise','WireProfile','LaneEntry','Cabinet','MeterPair')),
    'Late':(150.,125.,('GeorgeFall','WireSky','LaneLamp','LaneSlot')),
    'Night':(218.,125.,('WireProfile','LaneEntry','GeorgeRise','Cabinet'))}


def verify(stage):
    env['clean']()
    pub = runpy.run_path(str(HERE/'publish.py'))
    pub['check_utility_base']()
    assert pub['packages']()==pub['read'](pub['INDEX'])['packages']
    stamp = sha(base['MAP_FILE'])
    ledger = json.loads((HERE/'installed.json').read_bytes())
    assert stamp==ledger['map_sha256']
    assert stage in ('before','after')
    assert (stage=='before')==(stamp==BASELINE)
    audit = env['audit']()
    if stage=='before':
        assert audit['actors']==609
    return dict(audit,sha256=stamp,protected=env['check']())


async def capture(stage, *, append=False):
    audit = verify(stage)
    OUT.mkdir(parents=True,exist_ok=True)
    if append:
        # Only extend a verified baseline before the first map update.
        assert stage=='before'
        path = OUT/'cameras.json'
        prior = json.loads(path.read_bytes())
        recorded = helper['record'](CAMS)
        assert all(recorded[k]==v for k,v in prior.items())
        added = {k:CAMS[k] for k in CAMS if k not in prior}
        assert added
        scratch = OUT.parent/'camera_extensions'/str(len(CAMS))
        scratch.mkdir(parents=True,exist_ok=True)
        assert await helper['render'](stage,added,comparison=scratch)==len(added)
        assert verify(stage)==audit
        for k in added:
            filename = 'before_'+k+'.png'
            dest = OUT/stage/filename
            assert not dest.exists()
            (scratch/stage/filename).replace(dest)
        path.write_text(json.dumps(recorded,indent=2))
        count = len(recorded)
    else:
        count = await helper['render'](stage,CAMS,comparison=OUT)
    assert verify(stage)==audit
    audit.update(count=count,fov=78,resolution=[1600,1000],gamma=2.2,
                 cameras=sha(OUT/'cameras.json'),sunlight='Saved level defaults, 10 am')
    (OUT/stage/'level.json').write_text(json.dumps(audit,indent=2))
    return count


async def sky_samples(stage):
    return await base['sky_samples'](stage,folder=OUT,samples=SKY,validate=verify)
