"""R19 last pass in the isolated copy of the adopted city."""
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial


def poses():
    import finish_views as f
    c = f.cameras()
    return dict(
        Cases='1398 4433 285 3 153.16 0', Oblique='1422 4351 285 3 124 0',
        Oldies='1956 5410 288 4 153.16 0', Court='2240 5830 288 3 124 0',
        CasesLow='1398 4433 285 3 153.16 0', OldiesCloud='1956 5410 288 4 153.16 0',
        Upper='1578 4312 286 30 153.16 0',
        SophiaGravel='16323.30 14310.84 39.62 -33 162.897 0',
        SophiaLane='15741.92 16949.40 38.20 -25 -116.565 0',
        SophiaWear='14176.67 12253.65 38.18 -34 -116.565 0',
        SophiaCloud='16323.30 14310.84 39.62 -33 162.897 0',
        EastJoin=c['EastJoin'], TowpathBank=c['TowpathBank'],
        EastCloud=c['EastJoin'], WestJoin=c['WestJoin'],
        Lee719=c['Lee719'], Lee719Low=c['Lee719Low'], Lee719Cloud=c['Lee719Cloud'],
        Near=c['Near'], Center=c['Center'], Far=c['Far'],
        Step719=c['Step719'], Step713=c['Step713'], Street=c['Street'],
        **f.views.SQUARE)


def command(u, tag):
    import trim, dryland, shop
    assert __debug__ and '-run=pythonscript' in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == trial.SANDBOX
    if tag == 'readback':
        trim.check(u)
        shop.apply(u, verify=True)
        for path, material in ((dryland.TILE, dryland.NEW[2]), (dryland.POOL, dryland.NEW[3])):
            assert u.load_asset(path).get_material(1) == u.load_asset(material)
    else:
        for step in tag.split('_'):
            {'trim':trim, 'dryland':dryland, 'shop':shop}[step].apply(u)
            u.log('R19 applied '+step)
    u.log('R19 bounded complete '+tag)


if os.environ.get('FRED_R19'):
    import unreal
    command(unreal, os.environ['FRED_R19'])
elif __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['photos','prepare','apply','readback'])
    parser.add_argument('label', nargs='?')
    args = parser.parse_args()
    if args.mode == 'photos':
        from views import shoot
        if not args.label:
            parser.error('Specify a fresh output folder name')
        shoot(args.label, poses())
    elif args.mode == 'prepare':
        import trim, dryland, shop
        for module in (trim, dryland, shop):
            module.prepare()
    else:
        tag = 'readback' if args.mode == 'readback' else args.label or 'trim_dryland_shop'
        assert tag == 'readback' or set(tag.split('_')) <= {'trim','dryland','shop'}
        log = trial.launch(tag, ['-run=PythonScript','-script='+str(Path(__file__).resolve()),
                                 '-AllowCommandletRendering','-RenderOffscreen','-d3d11'])
        assert 'R19 bounded complete '+tag in log
