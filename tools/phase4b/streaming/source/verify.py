"""Read-only source audit in a second commandlet. Requires the one-time adoption receipt."""
from pathlib import Path
import json
import runpy

import unreal as u


def check_dependencies(base, disk, rows):
    registry = u.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([base], True)
    opts = u.AssetRegistryDependencyOptions()
    hard = u.AssetRegistryDependencyOptions()
    for name in ('include_soft_package_references', 'include_hard_package_references',
                 'include_searchable_names', 'include_soft_management_references',
                 'include_hard_management_references'):
        opts.set_editor_property(name, 'package_references' in name)
        hard.set_editor_property(name, name == 'include_hard_package_references')
    packages = {base + '/' + p.relative_to(disk).with_suffix('').as_posix()
                for p in disk.rglob('*') if p.is_file()}
    assert len(packages) == 365
    result = {}
    for pkg in sorted(packages):
        refs = registry.get_dependencies(pkg, opts)
        direct = registry.get_dependencies(pkg, hard)
        assert refs is not None and direct is not None, pkg
        result[pkg] = sorted(str(ref) for ref in direct)
        for ref in map(str, refs):
            assert not ref.lower().startswith('/game/review/'), (pkg, ref)
            if ref.startswith(base + '/'):
                assert ref in packages, (pkg, ref)
    for key, row in rows.items():
        expected = {m.split('.')[0] if m.startswith('/') else base + '/Materials/M_R02_' + m
                    for m in row['materials']}
        pkg = base + '/Meshes/' + key
        assert expected.issubset(result[pkg]), (pkg, expected.difference(result[pkg]))
    textures = {p for p in result if p.startswith(base + '/Textures/')}
    assert len(textures) == 10
    for tex in textures:
        assert tex in result[base + '/Materials/M_R02_' + tex.rsplit('/', 1)[1]], tex
    return result


def verify():
    if not __debug__:
        raise RuntimeError('Python assertions required')
    src = runpy.run_path(str(Path(__file__).with_name('adopt.py')))
    wp, out, disk = src['wp'], src['TEST'], src['DISK']
    receipt = wp.read(out / 'adopted.json')
    rows = receipt['rows']
    assert len(rows) == 337
    assert wp.L.load_level(wp.MAP) and wp.package() == wp.MAP
    live = wp.actors()
    assert len(live) == 695 and not set(receipt['dropped']) & set(live)
    assert wp.sequences() == receipt['sky']
    for key, row in rows.items():
        src['check_batch'](live[key], row)
    hard = check_dependencies(wp.BASE, disk, rows)
    proof = dict(map=wp.package(), actors=len(live), sky=wp.sequences(), source_batches=len(rows),
                 triangles=sum(r['triangles'] for r in rows.values()), hard=hard,
                 files={p.relative_to(disk).as_posix(): wp.sha(p) for p in disk.rglob('*') if p.is_file()})
    (out / 'verified.json').write_text(json.dumps(proof, indent=2))
    u.log('RegionalSource verified including 365 package dependencies')


if __name__ == '__main__':
    verify()
