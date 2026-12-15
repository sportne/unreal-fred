"""Desktop Python launcher for disjoint C3 Blender workers. Writes only to Saved."""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from c3_decisions import approved

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'Saved/phase4c/c3'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('label')
    parser.add_argument('--phase',default='final')
    parser.add_argument('--workers',type=int,choices=range(1,5),default=3)
    parser.add_argument('--blender',default='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
    parser.add_argument('--groups',nargs='+')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    if not all(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,48}',v) for v in (args.phase,args.label)):
        parser.error('Use simple names for phase and label')
    geo=BASE/'geo'/args.phase/'manifest.json'
    if args.phase=='final':
        approved(geo,BASE/'divisions/approved')
    spec=json.loads(geo.read_bytes())
    costs={name[2:-5]:rec['triangles']+10*rec['objects'] for name,rec in spec['tiles'].items()}
    groups=args.groups or list(costs)
    if len(set(groups))!=len(groups) or any(tag not in costs or not re.fullmatch('C3[0-9]{2}',tag)
                                            for tag in groups):
        parser.error('Unknown or duplicate C3 group')
    run=BASE/'blender/checks'/args.label
    if run.resolve()!=run or (run/'manifest.json').exists():
        parser.error('Invalid path or sealed stage')
    run.mkdir(parents=True,exist_ok=args.resume)
    jobs=[[] for _ in range(min(len(groups),args.workers))]
    for tag in sorted(groups,key=costs.get,reverse=True):
        min(jobs,key=lambda job:sum(costs[t] for t in job)).append(tag)

    def stage(tags):
        log=run/('worker_'+tags[0]+'_'+uuid4().hex[:8]+'.log')
        print(log.name,' '.join(tags),flush=True)
        cmd=[args.blender,'-b','--factory-startup','-t','2','--python-exit-code','1',
             '-P',str(HERE/'c3.py'),'--','stage','--label',args.label,'--phase',args.phase,
             '--groups',*tags]
        if args.resume:
            cmd.append('--resume')
        with log.open('xb') as stream:
            subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,check=True,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

    with ThreadPoolExecutor(len(jobs)) as pool:
        list(pool.map(stage,jobs))
    cmd=[sys.executable,'-B',str(HERE/'c3_check.py'),args.label,'--phase',args.phase]
    if set(groups)!=costs.keys():
        cmd.append('--sample')
    subprocess.run(cmd,check=True)


if __name__=='__main__':
    main()
