"""Isolated R19 study. The installed project and playtest stay untouched."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'Saved/R19'
SANDBOX = OUT / 'Study'
PROJECT = SANDBOX / 'Fredericksburg.uproject'
EDITOR = Path(os.getenv('UE_ROOT', 'C:/Program Files/Epic Games/UE_5.9')) / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
CITY = '/Game/World/Regional/L_RegionalStream'


def prepare():
    assert SANDBOX.resolve() == SANDBOX
    SANDBOX.mkdir(parents=True)
    shutil.copy2(ROOT / PROJECT.name, PROJECT)
    for name in ['Config', 'Content', 'Intermediate/Source']:
        shutil.copytree(ROOT / name, SANDBOX / name)
    for path in [ROOT / 'Binaries', *(p.parent for p in (ROOT / 'Plugins').glob('*/*.uplugin'))]:
        shutil.copytree(path, SANDBOX / path.relative_to(ROOT),
                        ignore=shutil.ignore_patterns('Intermediate', '*.pdb', '*.exp', '*.lib'))
    print('Prepared', PROJECT)


def launch(tag, args):
    assert __debug__ and PROJECT.is_file() and SANDBOX.resolve() == SANDBOX
    log = OUT / (tag + '.log')
    flags = ['-NoTraceServer', '-UDPMESSAGING_TRANSPORT_ENABLE=false', '-ModelContextProtocolPort=8887',
             '-NoLiveCoding', '-NoAnalytics', '-NoAssetRegistryCache', '-unattended', '-nop4', '-nosound',
             '-nosplash', '-nosaveconfig', '-NoAutoSave', '-corelimit=10',
             '-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False',
             '-abslog=' + str(log)]
    with log.with_suffix('.out').open('wb') as f:
        proc = subprocess.run([EDITOR, PROJECT, *args, *flags], cwd=SANDBOX,
                              env=dict(os.environ, FRED_R19=tag), timeout=900, stdout=f,
                              stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    data = log.read_text(errors='replace')
    for line in [x for x in data.splitlines() if 'LogPython: R19 ' in x or 'Error:' in x][-12:]:
        print(line)
    proc.check_returncode()
    return data


def command(tag):
    flags = ['-nullrhi'] if tag in ('probe', 'inspect','bank_probe','edge_probe') else ['-AllowCommandletRendering', '-RenderOffscreen', '-d3d11']
    log = launch(tag, ['-run=PythonScript', '-script=' + str(HERE / 'ue_trial.py'), *flags])
    assert 'R19 complete ' + tag in log


def restore(part):
    """Reset only existing pilot targets within the private study between arms."""
    assert __debug__ and SANDBOX.resolve() == SANDBOX and PROJECT.is_file()
    if part == 'terrain':
        rows = json.loads((OUT/'study.json').read_bytes())['meshes'].values()
        paths = {p for r in rows for p in (r['mesh'], r['materials'][0])}
    else:
        assert part in ('walls','edges','glass','shore','finishes')
        paths = __import__('ue_'+part).targets()
    for package in paths:
        assert package.startswith('/Game/') and '..' not in package
        rel = Path('Content') / (package[6:]+'.uasset')
        copy = SANDBOX / rel
        assert copy.resolve()==copy and copy.is_relative_to(SANDBOX/'Content') and copy.stat().st_nlink==1
        shutil.copy2(ROOT/rel,copy)
    print('Restored', len(paths), 'packages in study')


if __name__ == '__main__':
    if sys.argv[1] == 'prepare':
        prepare()
    elif sys.argv[1] == 'restore':
        restore(sys.argv[2])
    else:
        command(sys.argv[1])
