"""Fixed-camera review only. No travel, timing claims or packaged game writes."""
import json
import re
import sys
from trial import OUT, HERE, CITY, launch
sys.path.insert(0,str(HERE.parent))
from r15 import views

C = views.cameras()
GROUND = dict(
    LeeSlope='-43695 61690 810 -18 -59.31 0',
    LeeYard='-43790 61000 1030 -28 15 0',
    Rail='-8030 80600 1660 -22 138 0',
    Hill='-49780 120100 1180 -18 -165 0',
    Lafayette=C['LafayetteEnd'],
    Woodland='-110000 40000 2710 -10 -135 0',
    Forest='-111000 41500 4300 -29 -85 0',
    Boundary='-125000 -59500 1150 -17 172 0',
    Canal='-118900 -54460 810 -9 -26.3 0',
    North='-88000 -155000 850 -16 130 0',
    OldMill='-60000 -155000 -235 -12 -132 0',
    Bank='10600 -15000 -715 -14 -25 0',
    Chatham='55186 -27817 1886 -18 -170 0',
)
WALLS = dict(Cream='-11841 -9602 1029 3.2 9.2 0', Buff='-40441 65127 723 3.2 9.2 0',
             Lee703='-39819 65901 752 3.2 17.9 0', Lee713='-42923 62636 721 7.04 -35.94 0',
             Lee719='-43893 58898 544 3.2 8.2 0',Lee711='-42507 63512 743 6.71 -35.68 0',
             Street=C['LeePorches'],LongWall='-35825 61834 398 3.2 -173.4 0')
SQUARE = {k:v for k,v in C.items() if k.startswith('MS')}
LOW = {k+'Low':GROUND[k] for k in ('Boundary','Woodland','Hill','Canal')}
LOW['WoodlandCloud'] = GROUND['Woodland']
PAINT = {'CreamLow':WALLS['Cream'], 'Lee719Low':WALLS['Lee719'],
         'Close':'-43608 58961 542 3.2 -80.8 0'}
TERRAIN = {k:v for k,v in GROUND.items() if k not in ('LeeSlope','LeeYard','Rail','Forest')} | LOW
STEPS = {'Step719':'-43703 59149 603 -39 -10 0','Step713':'-42343 61788 735 -39 -10 0'}
WINDOWS = {k:(WALLS|PAINT)[k] for k in ('Lee719','Close','Lee711','Lee719Low')}
MARGINS = {k:GROUND[k] for k in ('Boundary','Hill','Woodland','OldMill','Canal','Bank')}
SAMPLES = STEPS | {'CreamCloud':WALLS['Cream'],'Lee719Cloud':WALLS['Lee719']}
BANKS = {k:(GROUND|LOW)[k] for k in ('Boundary','Canal','BoundaryLow','CanalLow')}
SOFT = {k:(MARGINS|WALLS|SAMPLES)[k] for k in (
    'Boundary','OldMill','Canal','Bank','Cream','Buff','LongWall','CreamCloud')}


def shoot(tag, cameras, width=1280):
    assert re.fullmatch('[a-zA-Z0-9_]+',tag)
    path=OUT/tag
    path.mkdir()
    events=['22:FOV 78','25:Ghost']
    tick=50
    for key,pose in cameras.items():
        weather='overcast' if key.endswith('Cloud') else 'clear'
        clock='dusk' if key.endswith('Low') else 'noon'
        events.extend([f'{tick}:BugItGo {pose}',f'{tick+2}:Fred.Dev {clock}',f'{tick+4}:Fred.Dev {weather}'])
        tick+=142 if tick==50 else 67
        events.extend([f'{tick-3}:Fred.Dev status',f'{tick-1}:LogLoc',f'{tick}:shot -nosuffix filename={(path/key).as_posix()}.png'])
        tick+=5
    events.append(f'{tick}:quit')
    cmd=[*views.playtest.CITY_COMMANDS,'t.IdleWhenNotForeground 0','r.MotionBlurQuality 0','r.VSync 0',
         'csvprofile START',f'csvprofile FRAMES={tick+8}']
    flags=[CITY,'-game','-RenderOffscreen','-windowed',f'-ResX={width}',f'-ResY={width*9//16}',
           '-ForceRes','-NoScreenMessages','-NoVSync','-d3d11','-UseFixedTimeStep','-fps=30',
           '-ExitAfterCsvProfiling','-ExecCmds='+','.join(cmd),'-csvExecCmds='+','.join(events)]
    assert sum(map(len,flags))<15500
    (path/'views.json').write_text(json.dumps(cameras,indent=2))
    log=launch(tag,flags)
    assert all((path/(k+'.png')).is_file() for k in cameras)
    assert 'Default Material will be used in game' not in log
    print(tag, len(cameras), 'photos')


if __name__=='__main__':
    tag,kind=sys.argv[1:3]
    plans={'ground':GROUND,'walls':WALLS,'square':SQUARE,'scout':GROUND|WALLS,
           'extra':SQUARE|LOW|PAINT,'terrain':TERRAIN,'combined':TERRAIN|SQUARE,
           'architecture':WALLS|PAINT|SAMPLES,'samples':SAMPLES,'facade':WINDOWS|STEPS,
           'margins':MARGINS,'banks':BANKS,'soft':SOFT}
    cameras=plans[kind] if kind in plans else json.loads((OUT/(kind+'.json')).read_bytes())
    shoot(tag,cameras,int(sys.argv[3]) if len(sys.argv)>3 else 1280)
