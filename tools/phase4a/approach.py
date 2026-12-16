"""PV03 at 900 Caroline. Call placements() from the junction recipe.

The two buff strips follow CG04. Their dimensions, finish and divisions
are estimates. Preserve the 3M4 ramps and crossing paint as the ground.
"""
from math import hypot

import layout

MESH = 'SM_Fred_ApproachBuff'
DEPTH, WIDTH = .61, .8
LIFT = .002
# The 2.2 m painted width on each crossing spans three different planes.
# Breaks are stations along the curb, taken from SM_3M_Junction Concrete.
BREAKS = {
    'C': (109.15, 109.51134, 110.50567, 111.35),
    'G': (8.90, 9.24999, 10.25005, 11.10),
}


def placements():
    walk = layout.pavement(include_ramps=True)
    rows = []
    for street, cuts in BREAKS.items():
        for i, (lo, hi) in enumerate(zip(cuts, cuts[1:]), 1):
            # Local X runs uphill across the 16 cm cap, Y along the curb.
            # place.angle() keeps X's plan bearing. The two neighbouring
            # seams therefore stay parallel even through a grade break.
            station = round((lo+hi)/2, 6)
            u, v, yaw = (5.74, station, 0) if street == 'C' else (station, 114.51, -90)
            key = f'PV03_{street}_{i:03}'

            def ground(du, dv):
                z, surface = walk(u+du, v+dv)
                assert surface == 'Concrete', (key, surface)
                return z

            z = ground(0, 0)
            # Leave a 2 mm construction joint across the change in plane.
            width = hi-lo-.002
            a, b = DEPTH/2, width/2
            if street == 'G':
                a, b = b, a
            du = round((ground(a, 0)-ground(-a, 0))/(2*a), 7)
            dv = round((ground(0, b)-ground(0, -b))/(2*b), 7)
            for j in range(-5, 6):
                for k in range(-5, 6):
                    x, y = j*a/5, k*b/5
                    assert abs(ground(x, y)-z-du*x-dv*y) < .0001, key
            # Restore the intended plan width and depth after rotation.
            sx = hypot(1, du if street == 'C' else dv)
            sy = width/WIDTH * hypot(1, du, dv)/sx
            rows.append(dict(id=key, mesh=MESH, position=[u, v, round(z+LIFT, 5)],
                             ground_z=z, surface='Concrete', yaw=yaw, slope=[du, dv],
                             scale=[round(sx, 7), round(sy, 7), 1], folder=layout.FOLDERS[street],
                             observation=['CG04'], confidence='Medium',
                             estimate='Buff approach at 900. Size and seams inferred. Relief unresolved.'))
    return rows
