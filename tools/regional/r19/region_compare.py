"""Paired R19 production schedules and separate regional GTX cameras."""
import argparse
import re
import compare as c
import region_ground as ground

SETS = [
    ['Cases', 'Oblique', 'Oldies', 'Court', 'CasesLow', 'CourtCloud', 'Upper'],
    ['Print', 'Regional', 'Outlying', 'Gallery', 'Books', 'William', 'Tea'],
    ['SophiaGravel', 'SophiaLane', 'SophiaWear', *ground.CAMERAS],
    ['Sage', 'SteelBlue', 'Yellow', 'Plum', 'Clay', 'Workshop'],
    ['Cream', 'Buff', 'Lee719', 'Hill', 'Lafayette', 'North', 'EastJoin', 'UMWJefferson'],
    list(c.cameras['SQUARE']),
]
c.VIEWS.update(
    Cases='1398 4433 285 3 153.16 0', Oblique='1422 4351 285 3 124 0',
    Oldies='1956 5410 288 4 153.16 0', Court='2240 5830 288 3 124 0',
    Upper='1578 4312 286 30 153.16 0',
    Print='-21988 10032 1200 2 -116.8 0', Regional='-36364 17398 1190 3 -116.3 0',
    Outlying='-209620 69487 2700 3 143.8 0', Gallery='2407 3074 354 3 -27 0',
    Books='1282 822 378 3 -27 0', William='-4892 3054 628 3 63 0', Tea='14418 30240 297 3 153 0',
    Sage='-39848 -14921 1185 4 -25.74 0', SteelBlue='-40297 -15842 1193 4 -27.2 0',
    Yellow='-41161 -16867 1161 4 -24.97 0',
    SophiaGravel='16323.30 14310.84 39.62 -33 162.897 0',
    SophiaLane='15741.92 16949.40 38.20 -25 -116.565 0',
    SophiaWear='14176.67 12253.65 38.18 -34 -116.565 0',
    Plum='-12091 -199861 2445 3 -54.32 0', Clay='-14741 -202450 2600 3 -44.89 0',
    Workshop='7061 -206953 2912 3 -86.49 0', **ground.CAMERAS,
)
c.VIEWS.update(CasesLow=c.VIEWS['Cases'], CourtCloud=c.VIEWS['Court'])
c.SPOTS[:] = ['Cases', 'Oblique', 'Court', 'SophiaGravel', 'SophiaLane', 'Cream', 'Buff', 'Hill']

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['bench', 'photos', 'paired'])
    parser.add_argument('label')
    parser.add_argument('--previous')
    a = parser.parse_args()
    assert __debug__ and all(re.fullmatch('[a-z][a-z0-9]{1,4}', s) for s in [a.label, a.previous or 'empty'])
    if a.action == 'bench':
        c.bench(a.label, a.previous)
    elif a.action == 'photos':
        c.photos(a.label, a.label + 'v', SETS, lighting=True)
    else:
        c.paired(a.previous, a.label)
