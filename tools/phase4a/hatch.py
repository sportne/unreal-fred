"""U08 solid cover at 218, between the orange entry and the plaza."""
import plates

WIDTH, DEPTH = 2.18, 1.38


def placements(at=None):
    if at is None:
        from utilities import surface
        at = surface()
    return [plates.insert(at,'U08_W_001','Hatch',73.92,7.902,0,WIDTH,DEPTH,'W13',
                          'Solid hatch beneath the last green display at 218 William. '
                          'Size and finish estimated. Hinge side unresolved.',True)]
