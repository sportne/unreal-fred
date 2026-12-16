"""UE 5.9 matched views, rendered from disposable level copies only."""
from pathlib import Path
from types import SimpleNamespace
import asyncio
import json
import runpy
import unreal as u

HERE = Path(__file__).resolve().parent
helper = runpy.run_path(str(HERE.parent/'phase4a/views.py'))
env, wp, ED, IO, A, L = [helper[k] for k in ('env','wp','ED','IO','A','L')]
OUT = env['ROOT']/'Saved/phase4b/ue'
BASELINE = '69f6214b7ae5e04cd2f5bd6ac57131720e1afcef6cc421d84db006c804b47985'
TARGET = '/Game/World/MarketStreets/Context/L_MarketContext'
VIEWS = dict(helper['VIEWS'],
    ExitCaroline=(12,41.4,-14,41.4,6), ExitGeorge=(49,108,49,137,6),
    W_West=(6,4.7,65,-8,5), W_East=(94,4.7,35,-8,4),
    C_South=(4.2,5,-8,66,5), C_North=(4.2,115,-8,55,5),
    P_South=(96,5,110,65,5), P_North=(96,115,110,55,5),
    G_West=(6,116,65,130,5), G_East=(94,116,35,130,5),
    CornerWC=(5,5,-10,-10,9), CornerWP=(96,5,111,-10,9),
    CornerGC=(5,116,-10,131,9), CornerGP=(96,116,111,131,9),
    SkylineWC=(5,5,73,74,-13,26), SkylineGP=(96,116,30,43,-13,26))
for i in (10,30,50,70,90):
    VIEWS['W%03d'%i] = (i,5.4,i,-10,13)
    VIEWS['G%03d'%i] = (i,115,i,131,13)
for i in (10,30,50,70,90,110):
    VIEWS['C%03d'%i] = (5,i,-10,i,13)
    VIEWS['P%03d'%i] = (95,i,111,i,13)
DETAILS = dict(
    CarolineAwning=(-5.4,112.3,-11.2,108.6,9), CarolineSill=(-8.5,107,-11.3,108.5,-17),
    CarolineJoin=(-6.4,94,-11.2,103,14), CarolineArcade=(-6.8,79,-11.2,70,12),
    CarolineShops=(-6.3,43,-11.2,29,10), Caroline925=(2.3,17.8,-11.2,17.8,10),
    WilliamJoin=(42,-5.5,55,-11,10), WilliamArch=(33,-5.8,28,-11,14),
    WilliamShops=(12,-6,24,-11,9), WilliamBank=(98,-4.7,86,-14,14),
    AnneBank=(101,116,113,103,12), AnneBankSteps=(107,102.5,113,104,0),
    AnneHotel=(99,75,117,65.5,16), AnneHotelSteps=(108,61,113,65.5,2),
    AnneRow=(105,45,112,33,13), AnneLaw=(94.4,45.8,112,42.2,15),
    GeorgeShop=(4,168,10,175,11), GeorgeRow=(-3,145,10,150,12),
    GeorgePassage=(51,125,51,142,7), GeorgeLibrary=(73,127,62,144,12),
    GeorgePortico=(79,144,67,144,7), GeorgeSteps=(73,140,68,144,-2),
    ExitCarolineSide=(9,40.5,-10,44,6), ExitGeorgeSide=(50.3,112,53,135,8),
    SouthJoin=(0,174,0,188,-15), NorthJoin=(0,-5,0,-19,-17),
    AnneJoin=(97,-5,97,-19,-17), SouthApproach=(0,124,0,181,4))
APPROACHES = dict(
    SE829=(5,140,-11,141,11), SEWindows=(-6,131,-10.5,143,6),
    SEGeorge=(-26,115,-27,132,8), SELanding=(-34.2,128,-39,131,0),
    SEToe=(-46,129,-42,131,-9), SEAlley=(-67,123,-58,140,4),
    SEService=(-65,141,-59,145,-2), SEPort=(-39,117,-39,131,7),
    SWFront=(130,116,130,142,16), SWPorch=(126,133,130,142,10),
    SWSteps=(134,135,130,140,-3), SWBelfry=(107,134,130,149,14),
    SWReturn=(146,120,130,142,14), LibraryToe=(73,138.6,68.8,143,0),
    LibrarySide=(78,132.8,67,144,6), GeorgeAwnings=(-6,177,10,177,8),
    NWSignal=(95,15,111,-13,10), NW301=(105,-7,111,-12,11),
    NW301Door=(108.2,-10,111,-12,1), NW301East=(107.5,-23,110,-14,10),
    NWCorner=(116,-4,111,-12,13), NW311=(149,-1,149,-11,15),
    NW311Door=(147,-8.4,149.2,-11.1,-5), NWCanopy=(155,-7,147,-10.5,15),
    William300=(123,4,124,-11,12), William320=(181,4,181,-11,12),
    North1001=(4,-25,-11,-25,10), NorthEntry=(-1,-10,-10.7,-19.2,8),
    NorthReturn=(-20,5,-20,-11,11), NorthWilliam=(-36,6,-36,-11,10),
    NorthSouth=(7,-51,-10,-51,10), NorthMiddle=(6,-68,-10,-68,11),
    NorthBay=(4,-94,-11,-94,17), NorthStoop=(-5,-86,-10,-94,9),
    North1027=(5,-103,-11,-103,10), NorthAmelia=(1,-126,-16,-101,6),
    GymReturn=(-31,-123,-31,-112,12), GymEnd=(-64,-105,-48,-105,10),
    NorthRise=(-6,-108,-11,-81,7), NorthFall=(-6,-15,-11,-50,7))
LANDMARKS = dict(
    TheatreFace=(-7,-82,10,-82,12), TheatreSide=(2,-72,10,-82,10),
    TheatreUnder=(7,-73,8,-90,6), TheatreReverse=(7,-92,8,-75,7),
    TheatreEdge=(5,-94,10,-88,15), TheatreDoors=(5,-80,10,-82,4),
    StoreFace=(-7,-59,10,-59,10), StoreWalk=(3,-66,10,-57,8),
    StoreJoinSouth=(5,-74,10,-52,13), StoreJoinNorth=(5,-48,10,-65,13),
    StoreEave=(0,-51,10,-48,17), StoreSill=(5,-54,10,-57,0),
    MercerStreet=(-1,-105,11,-105,14), MercerOblique=(1,-121,14,-105,12),
    MercerGarden=(24,-115,15,-105,14), MercerStack=(2,-94,14,-102,21),
    Campus=(100,-75,83,-89,12), Sanctuary=(104,-100,86,-100,20),
    SanctuaryWalk=(96,-115,84,-100,18), Steeple=(109,-119,80,-96,23),
    SanctuaryEntry=(95,-94,85,-100,12), Amelia=(66,-123,69,-107,17),
    EducationWing=(97,-75,87,-77,14), CampusRoof=(109,-119,72,-85,-17,32),
    George102=(-74.5,120,-74.5,131.5,9), StudioLanding=(-78,127,-74.6,131.43,4),
    SophiaChimney=(-91,126,-81,138,11), SophiaPorch=(-94,136,-87.4,140,9),
    Sophia818=(-102,140,-87,140,11), SophiaEntry=(-94,140,-87,140,4),
    SophiaCross=(-102,115,-81,134,7), SophiaReturn=(-96,151,-86,139,9))
EXTENSIONS = dict(
    RiverStation=(-80,8,-80,20,8), RiverGable=(-94,16,-84,22,8),
    RiverSalon=(-80,15,-84,20.5,4), RiverService=(-76,13,-77,19,5),
    River101=(-85,1.8,-85,-10,12), River103=(-74,3,-74,-11,11),
    River105=(-64,3,-64,-11,13), RiverApproach=(-106,2,-75,0,5),
    RiverSophia=(-101,-17,-91,-17,10), RiverCross=(-99,4,-81,-10,10),
    RiverShops=(-52,-4,-66,-10,9), RiverWalk=(-30,-5,-72,-9,6),
    William312=(139,-7,146,8,14), WilliamPair=(148,-6,151,9,14),
    William314=(162.6,-2,156.3,9,12), William318=(170,-5,170,8,13),
    William322=(183,-5,183,8,12), William324=(201,-6,188,10,9),
    CharlesReturn=(207,35,190.75,38,10), CharlesLookback=(168,.9,190.7,9,9),
    George304=(154,117,154,131,11), George306=(165,117,165,131,11),
    George308=(177,117,177,131,11), GeorgeWestWalk=(143,124,178,131,8),
    George309=(146,123,146,107,12), George311=(157,124,157,110,11),
    George313=(165,124,165,110,11), George317=(176,124,176,110,11),
    George319=(185,124,185,110,12), GeorgeCharles=(198,117,176,110,9),
    GeorgeReturn=(185,128,154,132,7), GeorgeBankWalk=(135,114,170,109,8))
DISTRICT = dict(
    EastWilliam=(-80,1,-32,10,6), EastGap=(-71.5,8,-72,21,6),
    East102=(-63,0,-63,10,10), East104=(-41,-3,-41,10,10),
    EastTower=(-50,1,-58,10,15), EastCorner=(-18,2,-30,10,9),
    TwinStoops=(145,2.5,145,8.1,3), CharlesAngle=(196,2,190,9,7),
    CharlesDoor=(193.3,5.3,190,9,0), CharlesWalk=(195,18,190,8,8),
    CharlesRoof=(194,1,173,17,-34,25), CharlesCanopy=(195,26,191,40,13),
    Charles903=(204,87,191,84,8), Charles905=(201,72,191,72,9),
    Charles907=(202,59,191,64,11), CharlesShade=(195,65,191,74,9),
    CharlesBlock=(198,95,191,72,8), GeorgeArch=(170.6,117,170.47,108.85,9),
    GeorgeAlleyRear=(170.6,99,170.5,108.4,6), GeorgeVilla=(134.1,118,145.45,106.6,13),
    GeorgePairA=(161.4,127,161,108.8,15), GeorgePairB=(180,127,180,108.8,15),
    GeorgeStairs=(169,115,163,109,5), GeorgePorch=(182.3,128,179,134,9),
    GeorgeFacades=(199,122,165,136,8), GeorgeChurchHouse=(140,122,152,136,12),
    PrisonCourt=(68,164,61,170,10), PrisonAlley=(51,181,56,173,10),
    Courthouse=(106,175,85,176,21), CourtSteps=(99,172,89,176,10),
    CourtSouth=(104,199,84,176,14), CourtAerial=(109,136,77,175,-26,36),
    Anne1013=(99.5,-59.8,90,-59,14), Anne1013Side=(95,-68,90,-59,14),
    Hall810=(99,184,119,184,13), Education810=(133,166,133,175,11),
    Office806=(96,202,110,202,8), Entry806=(105.7,198,110,202,6),
    AnneSouth=(103,219,110,197,10), AnneNorth=(103,142,100,191,6))
SOUTH = dict(
    Caroline801=(5,229,-10,229,12), Caroline805=(5,216,-10,216,12),
    Caroline809=(5,204,-10,204,12), Caroline813=(5,192,-10,192,12),
    Caroline817=(5,180,-10,180,12), Caroline821=(5,167,-10,167,12),
    CarolineTowardHanover=(-6.7,155,-10,190,8), CarolineTowardGeorge=(-6.7,230,-10,187,7),
    CarolineAtHanover=(-1,240,-11,229,8), CarolineApproach=(4,226,-8,170,6),
    CarolineReturn=(2,145,-7,215,6), Hanover111=(-29,243,-29,231,10),
    Hanover115=(-15,243,-15,231,10), HanoverCorner=(1,240,10,230,12),
    HanoverWest=(7,237,72,230,8), HanoverEast=(93,237,20,230,6),
    Hanover205=(18,243,18,231,11), Hanover209=(40,243,40,231,12),
    Hanover211=(62,243,62,231,12), Hanover217=(78,243,78,231,12),
    HanoverPassage=(52,238,52,215,8), HanoverAnne=(102,239,87,227,10),
    Anne801=(98,228,88,228,11), Anne805=(98,209,88,209,11),
    HanoverSkyline=(98,233,44,195,-21,29), SouthSkyline=(-2,233,24,166,-20,29))


EDGES = dict(
    Sophia800=(-103,228,-91,228,12), Sophia802=(-103,216,-91,216,12),
    SophiaHanover=(-97,240,-90,221,9), Sophia1006=(-105,-40,-93,-40,14),
    SophiaFromWilliam=(-97,-17,-93,-41,9), SophiaFromAmelia=(-98,-61,-93,-41,9),
    Charles1011=(204,-66,191,-66,11), Charles1015=(204,-99,191,-99,12),
    CharlesNorth=(195,-48,191,-88,8))

EXTRA = dict(
    Lot823=(5,156,-10,156.77,9), LotApproach=(-4,154,-11,160,8),
    Amelia304=(157,-119,157,-109,13), Amelia306=(184,-121,184,-110,15),
    AmeliaCorner=(193,-116,184,-107,11), SophiaRear=(-69,-41,-79,-40,13),
    Lodge=(109,221,87,227,10))


async def capture(stage, preview=None, only=None, detail=False):
    env['clean']()
    source = TARGET if stage=='after' else env['MAP']
    assert stage.isidentifier() and wp.package()==source
    assert (preview is None)==(stage in ('before','after'))
    stamp = wp.sha(env['ROOT']/'Content'/(source[6:]+'.umap'))
    if source!=TARGET:
        assert stamp==BASELINE and env['audit']()['actors']==699
    before = stage=='before'
    if detail=='extra':
        stage = 'extraBase' if before else stage+'Extra'
        path,views = OUT/'extra_cameras.json',EXTRA
    elif detail=='edges':
        stage = 'edgeBase' if before else stage+'Edges'
        path,views = OUT/'edge_cameras.json',EDGES
    elif detail=='district':
        stage = 'districtBase' if before else stage+'District'
        path,views = OUT/'district_cameras.json',DISTRICT
    elif detail=='south':
        stage = 'southBase' if before else stage+'South'
        path,views = OUT/'south_cameras.json',SOUTH
    elif detail=='extensions':
        stage = 'extensionBase' if before else stage+'Extensions'
        path,views = OUT/'extension_cameras.json',EXTENSIONS
    elif detail=='landmarks':
        stage = 'landmarkBase' if before else stage+'Landmarks'
        path,views = OUT/'landmark_cameras.json',LANDMARKS
    elif detail=='approaches':
        stage = 'approachBase' if before else stage+'Approaches'
        path,views = OUT/'approach_cameras.json',APPROACHES
    elif detail:
        stage = 'detailBase' if before else stage+'Detail'
        path,views = OUT/'detail_cameras.json',DETAILS
    else:
        path,views = OUT/'cameras.json',VIEWS
    dest = OUT/stage
    dest.mkdir(parents=True,exist_ok=True)
    if before:
        data = helper['record'](views)
        if path.exists():
            assert wp.read(path)==data
        else:
            path.write_text(json.dumps(data,indent=2))
    cams = wp.read(path)
    assert cams.keys()==views.keys()
    if only:
        cams = {k:cams[k] for k in only}
    camera = ED.get_level_viewport_camera_info()
    assert IO.new_map_from_template(source,False)
    tmp = wp.package()
    assert tmp.startswith('/Temp/Untitled')
    ctx = SimpleNamespace(world=tmp, actors={}, meshes={}, records={}, stages=[stage])
    report = dict(source=source, stamp=stamp, cameras=wp.sha(path), views=list(cams),
                  resolution=[1600,1000], gamma=2.2, lighting='saved defaults')
    try:
        if preview:
            report['preview'] = preview()
        wp.actors()['MS_Sky'].light_component.recapture_sky()
        await asyncio.sleep(1.5)
        await helper['capture'](ctx,cams,dest,stage)
    finally:
        assert wp.package()==tmp and not IO.get_dirty_content_packages()
        assert all(p.get_path_name()==tmp for p in IO.get_dirty_map_packages())
        assert L.load_level(source,u.LevelEditorUnsavedChangesPolicy.DISCARD)
        if camera:
            ED.set_level_viewport_camera_info(*camera)
    env['clean']()
    (dest/'level.json').write_text(json.dumps(report,indent=2))
    return len(cams)
