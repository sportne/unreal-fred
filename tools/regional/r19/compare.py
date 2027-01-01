"""Matched static R18.5 holds, surface holds and separate packaged photographs on the GTX."""
import argparse
import csv
import json
from pathlib import Path
import runpy
import subprocess
import sys

from trial import HERE, OUT, PROJECT, ROOT, SANDBOX

cameras = runpy.run_path(str(HERE/'views.py'))
sys.path.insert(0,str(HERE.parent/'r185'))
import still, metrics, reference, playtest
m = still.m

SURFACES = dict(
    BrickClose='803 4103 283.75 2 200 0',
    SlabClose='-268.33 916.79 328.47 -47 72 0',
    LeeClose='-42347.11 62458.32 692.47 -32 -63.45 0',
    UMWJefferson='-124621 46993 3686 -21 -114.8 0',
    UMWSimpson='-146865 -15116 2547 -21 -107.1 0',
    UMWDouble='-126172 38120 3704 -21 -25.4 0',
    PathClose='-125036 -58271 786 -22 31.4 0',
    PondWalk='-105033 -46483 786 -16 -149.5 0',
    EastJoin='-116325 -54030 698 -22 132 0',
    WestJoin='-130220 -62440 688 -26 99 0',
    TowpathBank='-125410 -59980 679 -19 102 0',
    Bend='-120360 -56790 679 -13 157 0')
VIEWS = cameras['SQUARE']|SURFACES|cameras['GROUND']|cameras['WALLS']|cameras['PAINT']
SPOTS = ['Boundary','Canal','UMWJefferson','BrickClose','SlabClose','Close','OldMill','Cream']
PHOTO = [list(cameras['SQUARE']), ['Boundary','PathClose','Canal','PondWalk','Bank','OldMill'],
         ['UMWJefferson','UMWSimpson','UMWDouble','Woodland','Hill','North'],
         ['BrickClose','SlabClose','LeeClose','Lee719','Close','Cream','Buff']]
JOINS = [['EastJoin','WestJoin','TowpathBank','Bend']]
HOST = 'rts-physical-2022'


def schedules():
    plans=still.schedules(False)
    template=plans['static']['Static']
    prefix=template['commands'].split(',44:BugItGo ')[0]
    cuts=[f'{44+180*i}:BugItGo {VIEWS[k]}' for i,k in enumerate(SPOTS)]
    score=[[124+180*i,204+180*i] for i in range(len(cuts))]
    plans['local']={'Surface':dict(template,commands=','.join([prefix,*cuts]),score=score,frames=score[-1][1]+16)}
    return plans


def target():
    stage=playtest.stage
    assert SANDBOX.resolve()==SANDBOX and PROJECT.is_file()
    stage.LOCAL_PLAYTEST = OUT/'Package'
    stage.REPO = SANDBOX


def bench(label,previous):
    folder=m.SCRATCH/label
    m.launch(folder,label,HOST,previous,schedules(),False,prepare=still.rhi.prepare,bench=folder/'bench.ps1')


def photos(label,name,groups, *, lighting=False):
    root=m.SCRATCH/label
    expected,receipt=m.verify(root)
    plans={}
    for i,group in enumerate(groups):
        plan=reference.schedule(name,receipt['package'],m.score.SETTINGS['gpu'],'noon','clear')
        poses={k:VIEWS[k] for k in group}
        shots={k:240+140*j for j,k in enumerate(group)}
        events=plan['events'].split(',')[:4]
        for k,tick in shots.items():
            events.append(f'{tick-125}:BugItGo {poses[k]}')
            if lighting:
                clock = 'dusk' if k.endswith('Low') else 'noon'
                weather = 'overcast' if k.endswith('Cloud') else 'clear'
                events.extend([f'{tick-123}:Fred.Dev {clock}', f'{tick-121}:Fred.Dev {weather}'])
            events.extend([f'{tick-1}:LogLoc',f'{tick}:shot -nosuffix filename=@OUT@/{k}.png'])
        events.extend([f'{tick+4}:Fred.Dev status',f'{tick+6}:Fred.Woodland.Status',f'{tick+11}:quit'])
        plan['events']=','.join(events)
        plan['startup']=plan['startup'].replace('FRAMES=588',f'FRAMES={tick+18}')
        plan['report'].update(poses=poses,shots=shots,commands=plan['startup'].split(','))
        plans['set'+str(i)]=plan
    script=reference.remote_script(root,name,expected,plans,False)
    assert not (m.SCRATCH/name).exists()
    res=subprocess.run(['ssh','-o','BatchMode=yes',HOST,'powershell -NoProfile -NonInteractive -Command -'],
                       input=script,text=True,stdout=subprocess.PIPE,check=True)
    assert res.stdout.strip()=='Ready',res.stdout
    subprocess.run(['scp','-q','-o','BatchMode=yes','-r',HOST+':FredPlaytest/'+name,m.SCRATCH],check=True)
    for k,plan in plans.items():
        reference.verify(m.SCRATCH/name/k,plan)
    print('Verified',sum(map(len,groups)),'photos',name)


def measure(label,seen=None):
    if seen is None:
        seen=set()
    jobs=schedules()
    local={'local':jobs.pop('local')}
    metrics.NAMES['local']=SPOTS
    runs={}
    for key,plans in [('city',jobs),('surface',local)]:
        result=metrics.score(label,plans,True,False,seen)
        result['levelEvents']={}
        for batch,routes in plans.items():
            for name,plan in routes.items():
                path=m.SCRATCH/label/(label+batch)/(name+'.csv')
                with path.open(encoding='utf-8-sig',newline='') as stream:
                    _,*rows,header,_=(r for r in csv.reader(stream) if r)
                # UE appends columns when events first occur. Earlier rows are shorter.
                for field in ('LevelStreaming/NumLevelsLoading','LevelStreamingDetail/AddToWorldLevelCompleteCount'):
                    if field not in header:
                        result['levelEvents'][batch+'/'+field]='unreported'
                        continue
                    col=header.index(field)
                    for site,(a,b) in zip(metrics.NAMES[batch],plan['score'],strict=True):
                        count=sum(float(row[col] or 0) for row in rows[a:b] if col<len(row))
                        if count:
                            result['levelEvents'][batch+'/'+site+'/'+field]=count
        runs[key]=result
        (m.SCRATCH/label/(key+'.json')).write_text(json.dumps(result,indent=2))
        print(key,result['totals']['Core'],result['confirmedStalls'],result['afterFlushMS'],result['levelEvents'])
    return runs


def paired(before,after):
    seen=set()
    a,b=(measure(label,seen) for label in (before,after))
    assert a['city']['package'] != b['city']['package']
    for run in (a,b):
        assert run['city']['package']==run['surface']['package']
        for part in run.values():
            for field in ('hardware','version'):
                assert part[field]==a['city'][field]
    for key in a:
        left,right=a[key]['totals'],b[key]['totals']
        assert left.keys()==right.keys()
        for site,x in left.items():
            y=right[site]
            assert x['n']==y['n']>0
            print(f"{key} {site} {x['n']} {x['fps']:.1f} -> {y['fps']:.1f} ({y['fps']/x['fps']-1:+.1%})")


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['cook','bench','photos','joins','measure','paired'])
    p.add_argument('label')
    p.add_argument('--previous')
    p.add_argument('--study',action='store_true')
    a=p.parse_args()
    import re
    assert __debug__ and all(re.fullmatch('[a-z][a-z0-9]{1,4}',s) for s in [a.label,a.previous or 'empty'])
    if a.study:target()
    if a.mode=='cook':
        assert a.study
        playtest.cook(PROJECT,city=True)
    elif a.mode=='bench':bench(a.label,a.previous)
    elif a.mode=='photos':photos(a.label,a.label+'v',PHOTO)
    elif a.mode=='joins':photos(a.label,a.label+'x',JOINS)
    elif a.mode=='paired':
        assert a.previous
        paired(a.previous,a.label)
    else:measure(a.label)
