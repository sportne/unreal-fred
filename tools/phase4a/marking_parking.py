"""M03. Block-side parking paint, estimated from the 4A observations.

The W17 and P06 aerial scale bar and nearby crossing axes set longitudinal
stations. W18 uses the tree at the change of width, C18 the alley and P22
the church posts. Opposite-curb ticks on George do not establish this side.
"""
import marking


def layouts():
    def tee(s, edge, stem, axis='u'):
        # 1.8 m white cap parallel to traffic. The short stem faces the curb.
        # A millimetre of clear asphalt keeps the two clipped pieces separate.
        side = 1 if stem>0 else -1
        near, far = sorted((edge+side*.051, edge+stem))
        for rect in [(s-.9,edge-.05,s+.9,edge+.05),(s-.05,near,s+.05,far)]:
            a,b,c,d = rect
            yield rect if axis=='u' else (b,a,d,c)

    william = [r for s in (34.12,40.93,47.64,54.37,61.12)
               for r in tee(s,3.65,.87)]
    # Complete run beside the last parked vehicle at 220. Short ends turn
    # toward the sidewalk and stop clear of the gutter pan.
    william.extend([(74.48,3.60,82.83,3.70),(74.48,3.701,74.58,5.25),
                    (82.73,3.701,82.83,5.25)])
    yield ('M03_W', 'WilliamStalls', 'W17 W18 W20 WP08',
           'White T ends and the outlined bay near 220. Spacing estimated.', william)

    # Four short ochre marks in the Crown view. Preserve the straight line
    # while the edge of the enlarged sidewalk pulls away from it.
    yield ('M03_W_Dashes', 'CrownDashes', 'W18',
           'Four short marks at the widening. No restriction inferred.',
           [(u-.31,3.61,u+.31,3.69) for u in (13.91,15.73,17.55,19.37)])

    yield ('M03_C', 'CarolineStall', 'C18',
           'Bay beside the alley in the 922 packet. Other ends obscured.',
           [(3.10,28.28,3.20,35.35),(3.201,28.28,4.74,28.38),
            (3.201,35.25,4.74,35.35)])

    # At the plaza two diagonal strokes meet the white edge. The optional
    # fifth value shifts v at the curb end, tapering away from the crossing.
    plaza = [(96.80,13.82,96.90,18.79),
             (95.38,16.49,96.799,16.615,-.98),
             (95.43,18.66,96.799,18.785,-.95)]
    plaza.extend(r for s in (28.24,36.96,45.89) for r in tee(s,96.85,-.93,'v'))
    yield ('M03_P', 'PlazaStalls', 'P06 WP08',
           'Hooked edge and two angled ticks. North end of Town Hall.', plaza)
    yield ('M03_P_Church', 'ChurchStalls', 'P22',
           'T marks beyond each church post. No symbols inferred.',
           [r for s in (95.24,103.72) for r in tee(s,96.85,-.83,'v')])


def placements():
    return marking.placements(layouts())
