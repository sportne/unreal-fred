"""Bound UE render vertex welding against already exact M7 source corners."""

import math


def compare(expected, actual, *, production=False):
    """Keep face count, material/pigment, winding and paired position/UVs."""
    missing = list((expected - actual).elements())
    extra = list((actual - expected).elements())
    assert len(missing) == len(extra)
    corners = {(key, p) for key, row in expected for p in row}
    max_cm, max_uv = 0, 0
    for key, row in extra:
        # No fabricated XYZ or UV, including combinations created by swapping
        # attributes between corners. LOD0 still has to match the source exactly.
        assert all((key, point) in corners for point in row)
        for index, (material, source) in enumerate(missing):
            if material != key:
                continue
            for i in range(3):
                pairs = list(zip(source, row[i:] + row[:i]))
                cm = max(math.dist(a[:3], b[:3]) for a, b in pairs)
                uv = max(math.dist(a[3:], b[3:]) for a, b in pairs)
                if production:
                    # R12B had float32 steps of 2^-14 cm and 2^-21 UV.
                    # Cap render welds at 10 microns and 0.041 texel at 4K.
                    allowed = cm <= 0.001 and uv <= 1e-5
                else:
                    # M9 allows B08's single V step beyond Wolfe only at exact XYZ.
                    allowed = (cm <= 1e-7 and uv <= 2e-7) or (cm == 0 and uv <= 2**-22)
                if allowed:
                    max_cm, max_uv = max(max_cm, cm), max(max_uv, uv)
                    missing.pop(index)
                    break
            else:
                continue
            break
        else:
            raise AssertionError((key, row, missing[:3]))
    assert not missing
    return len(extra), max_cm, max_uv
