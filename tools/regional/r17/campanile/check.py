"""Check the local tower study before any site placement. Run with python -B."""
from math import isclose
from campanile import Spec, build, collision


def main():
    spec = Spec()
    visual = build(spec)
    zs = [p[2] for faces in visual.objects.values() for f in faces for p in f]
    assert isclose(min(zs), 0, abs_tol=1e-6) and isclose(max(zs), 88*.3048)
    solids = collision(spec).objects
    boxes = []
    for faces in solids.values():
        xyz = list(zip(*(p for face in faces for p in face)))
        if min(xyz[2]) < 2:
            boxes.append([(min(axis), max(axis)) for axis in xyz[:2]])
    assert len(boxes) == 8

    def blocked(x, y):
        return any(a <= x <= b and c <= y <= d for (a, b), (c, d) in boxes)

    for i in (-1, 1):
        for j in (-1, 1):
            # A rectangular pier can leave both axial paths open yet fill
            # the walkable recess on its inside corner.
            assert not blocked(i*1.6, j*1.6)
            assert blocked(i*2.8, j*2.8)
            for x in range(34):
                assert not blocked(i*x/10, j*1.24)
                assert not blocked(j*1.24, i*x/10)
    print("Campanile height, four openings, pier interiors and corners passed")


if __name__ == "__main__":
    main()
