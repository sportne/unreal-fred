"""U03 visual inserts over the retained 3M4 street. All dimensions estimated.

The four local views in docs/phase4a/survey establish silhouettes and
finishes. No reliable lettering, measured diameters or utility ownership.
"""
import layout
from marking import Road

# Footprint width along curb, depth, circular frame diameter in metres.
PROFILES = {
    'Road': (.62, .62, .62),
    'Patch': (.50, .50, .216),
    'Plate': (.35, .52, .278),
    'Apron': (.62, .62, .62),
}
LIFT = .0025

# Retain the relative offsets from the 4A.1 trees and 4A.2 marks. Keep
# AG10 in the full-height slab beyond the driveway flare above AG09.
STATIONS = (
    ('U03_W_001', 'Road', 19.78, 4.55, 'Asphalt', 'WC06',
     'Off the pale frontage beyond the Crown widening, inside the last yellow dash.'),
    ('U03_W_002', 'Patch', 43.91, 6.33, 'SiteBrick', 'W06',
     'Small valve in light patch, downhill of the mauve shop tree.'),
    ('U03_W_003', 'Plate', 47.65, 6.35, 'SiteBrick', 'W07',
     'Metal surround under Jewel Box, between the tree and lantern.'),
    ('U03_G_001', 'Apron', 44.77, 114.44, 'SiteSlab', 'AG10',
     'Rust-colored lid above the curb slot. Connection to inlet unknown.'),
)


def placements():
    road = Road()
    walk = layout.pavement()
    rows = []
    for key, kind, u, v, material, obs, note in STATIONS:
        def ground(x, y):
            if material == 'Asphalt':
                return road.z(u+x, v+y)
            height, actual = walk(u+x, v+y)
            assert actual == material, (key, actual)
            return height

        width, depth, _ = PROFILES[kind]
        # Enclose the rotated rim. Reject grade breaks rather than bending
        # the iron or raising one side of the casting above the pavement.
        a, b = width/2+.003, depth/2+.003
        z = ground(0, 0)
        du = round((ground(a, 0)-ground(-a, 0))/(2*a), 7)
        dv = round((ground(0, b)-ground(0, -b))/(2*b), 7)
        for i in range(-6, 7):
            for j in range(-6, 7):
                x, y = a*i/6, b*j/6
                assert abs(ground(x, y)-z-du*x-dv*y) < .0001, key
        rows.append(dict(id=key, mesh='SM_Fred_Lid'+kind, position=[u, v, round(z+LIFT, 5)],
                         ground_z=round(z, 5), surface=material, slope=[du, dv],
                         yaw=0, folder=layout.FOLDERS[key[4]], observation=[obs],
                         confidence='Medium', estimate=note))
    return rows
