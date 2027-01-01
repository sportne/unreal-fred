"""Audit and apply shared finishes in the private study of the installed regional map."""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial


def inventory(u):
    registry = u.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    options = u.AssetRegistryDependencyOptions()
    root = '/Game/__ExternalActors__/World/Regional/L_RegionalStream'
    files = trial.SANDBOX / 'Content' / root[6:]
    pending = [root + '/' + path.relative_to(files).with_suffix('').as_posix()
               for path in files.rglob('*.uasset')] + [trial.CITY]
    graph = {}
    while pending:
        key = pending.pop()
        if key in graph:
            continue
        deps = [str(x) for x in registry.get_dependencies(key, options) or () if str(x).startswith('/Game/')]
        graph[key] = sorted(deps)
        pending.extend(deps)
    tags = {str(a.package_name): str(a.asset_class_path.asset_name)
            for a in registry.get_assets_by_path('/Game', recursive=True) if str(a.package_name) in graph}
    data = dict(graph=graph, types=tags)
    (trial.OUT / 'region_inventory.json').write_text(json.dumps(data, indent=1))
    meshes = sum(t == 'StaticMesh' for t in tags.values())
    u.log(f'R19 regional graph {len(graph)} packages, {meshes} static meshes')
    assert meshes >= 1307


def run(u, mode):
    assert __debug__ and '-run=pythonscript' in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == trial.SANDBOX
    if mode == 'inventory':
        inventory(u)
    else:
        for name in os.environ['R19_FINISHES'].split(','):
            module = __import__('region_' + name)
            if mode == 'install':
                module.apply(u)
            else:
                module.check(u)
            u.log('R19 ' + mode + ' ' + name)
    u.log('R19 region complete ' + mode)


if os.environ.get('FRED_R19'):
    import unreal
    run(unreal, os.environ['FRED_R19'])
elif __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['inventory', 'prepare', 'install', 'verify'])
    parser.add_argument('finishes', nargs='*', default=['walls', 'ground', 'shop'])
    args = parser.parse_args()
    assert __debug__ and set(args.finishes) <= {'walls', 'ground', 'shop'}
    if args.mode == 'prepare':
        for name in args.finishes:
            __import__('region_' + name).prepare()
    else:
        os.environ['R19_FINISHES'] = ','.join(args.finishes)
        flags = ['-nullrhi'] if args.mode == 'inventory' else ['-AllowCommandletRendering', '-RenderOffscreen', '-d3d11']
        log = trial.launch(args.mode, ['-run=PythonScript', '-script=' + str(Path(__file__).resolve()), *flags])
        assert 'R19 region complete ' + args.mode in log
