"""M04. Two bicycle markings in the William lane beside Market Square.

Visual estimates benefit from two registrations. The 218 packet scale bar
and west crossing locate the west symbol. For the second use the 922 packet
ratio from the Crown crossing to the same west stencil. Coordinates are
pixel centres picked from the private comparisons, never copied artwork.
"""
from math import sqrt

import marking

LANE = 1.68


def stations():
    # Project the north-up images onto +u (left and down). The model's
    # inward William ladders are at u = 88.55 and 10.00 respectively.
    def proj(x,y):
        return (-2*x+y)/sqrt(5)

    pixels_per_m = 183/16.09344  # 0.01 mi scale in p48.png
    west = 88.55+(proj(274,176)-proj(103,237))/pixels_per_m
    origin = proj(726,251)
    east = 10+(west-10)*(proj(557,358)-origin)/(proj(210,541)-origin)
    return [(round(west,2), 'West'), (round(east,2), 'East')]


def placements(road=None):
    """Shape faces -u in the mesh. Use the same zero-yaw frame as M01–03."""
    groups = []
    for i,(u,side) in enumerate(stations(),1):
        note = ('West by 220. 218 aerial and 922 packet.' if side=='West' else
                'East under the map label in the 922 packet. Partly obscured.')
        groups.append((f'M04_W_{i:03}', 'BikeWilliam'+side, 'W17 W20', note,
                       [(u-1.7,LANE-.7,u+1.7,LANE+.7)]))
    return marking.placements(groups,road)
