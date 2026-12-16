"""U07 paired cellar grating. Keep the 216 and 218 hatches separate."""
import plates

WIDTH, DEPTH = 1.78, 1.08


def placements(at=None):
    if at is None:
        from utilities import surface
        at = surface()
    # This offset keeps the grid intersections clear of the grade seams
    # and the rear frame clear of the 3L2 green kickboard.
    return [plates.insert(at,'U07_W_001','Grating',66.552,8.009,0,WIDTH,DEPTH,'W13',
                          'Twin black grilles under the uphill display at 216 William. '
                          'Dimensions and grid pitch estimated from the 2024 photo.',True)]
