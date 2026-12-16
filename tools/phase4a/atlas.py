"""Validate project-painted signs in both host applications without Pillow."""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent


def check_atlas(path):
    path = path.resolve()
    sheet = path.stem.removeprefix('T_Fred_')
    if sheet.startswith('StreetNames'):
        return runpy.run_path(str(HERE/'signs.py'))['check_atlas'](path)
    # The standalone paint scripts share helpers. Do not retain imported
    # recipes in either application's Python process between art updates.
    previous = sys.path.copy()
    cached = {k:sys.modules.pop(k) for k in ('reg','signs') if k in sys.modules}
    try:
        sys.path.insert(0,str(HERE))
        custom = {'LaneNotice':'lane_notice','Panels':'panels','HistoryMarker':'history_marker',
                  'ChurchDisplay':'church_display','Visitor':'visitor','Shops':'shops'}
        if sheet in custom:
            return runpy.run_path(str(HERE/(custom[sheet]+'.py')))['check_atlas'](path)
        if sheet in ('Parking','Accessible'):
            return runpy.run_path(str(HERE/(sheet.lower()+'.py')))['check_atlas'](path)
        reg = runpy.run_path(str(HERE/'reg.py'))
        if sheet in reg['SHEETS']:
            assert reg['paths'](sheet)[2].resolve()==path
            reg['check_atlas'](sheet)
    finally:
        sys.path[:] = previous
        for key in ('reg','signs'):
            sys.modules.pop(key,None)
        sys.modules.update(cached)

