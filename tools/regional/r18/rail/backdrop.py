"""Recess only the R8g visual grid where it intersects the lower railway."""

from hashlib import sha256
from sources import ROOT, np, sh, tile, write_json
from clearance_test import elevation
from clearance import HEIGHTS, AFTER, normal


def signature(z, j):
    return sha256(z[150:201, j : j + 51].astype("<f4").tobytes()).hexdigest()


def repair():
    z = np.fromfile(ROOT / "Saved/regional-rollout/R8i/C314.heights", "<f4").reshape(201, 201)
    for k, v in HEIGHTS.items():
        z[k] = v
    assert signature(z, 150) == AFTER  # the earlier 21 changes are the starting point
    # Intersect both lower track sheets and the C315 approach against every
    # coarse triangle in this section, including both side records.
    r = np.vstack([tile(k)["rail"] for k in ("C308", "C314", "C315")])
    x, y = np.mgrid[180:191, 120:184].reshape(2, -1)
    faces = np.stack([x, y], -1)[:, None, None, :] + np.array(
        [[[0, 0], [0, 1], [1, 0]], [[0, 1], [1, 1], [1, 0]]]
    )
    a, b = faces.reshape(-1, 3, 2).transpose(2, 0, 1)

    def grid(h):
        return np.stack([a * 10 - 2000, -b * 10, h[a, b].astype(float) / 100], -1)

    bed, ground = sh.polygons(r[:, :, :2]), sh.polygons(grid(z)[:, :, :2])
    i, j = sh.STRtree(bed).query(ground, predicate="intersects")
    xy, k = sh.get_coordinates(sh.intersection(ground[i], bed[j]), return_index=True)
    i, j = i[k], j[k]
    grade = elevation(r[j], xy)
    gap = grade - elevation(grid(z)[i], xy)
    # Plane difference is affine on each clipped polygon. For each vertex
    # where clearance is low, distribute the necessary drop among the three
    # coarse nodes in proportion to barycentric influence. Taking the largest
    # deficits first avoids lowering neighboring vertices unnecessarily.
    mask = gap < 0.1199
    t = grid(z)[i[mask], :, :2]
    w = np.linalg.solve(
        np.concatenate((t, np.ones((*t.shape[:2], 1))), 2).transpose(0, 2, 1),
        np.column_stack((xy[mask], np.ones(mask.sum())))[:, :, None],
    )[:, :, 0]
    dz = np.zeros_like(z)
    for k in np.argsort(gap[mask], kind="stable"):
        corners = (a[i[mask][k]], b[i[mask][k]])
        influence = np.maximum(0, w[k])
        deficit = (0.14 - gap[mask][k]) * 100 - dz[corners] @ influence
        if deficit > 0:
            dz[corners] += deficit * influence / (influence @ influence)
    dz[dz < 0.05] = 0
    revised = z - np.ceil(dz * 10) / 10
    changes = {tuple(map(int, p)) for p in np.argwhere(revised != z)}
    assert not changes.intersection(HEIGHTS)
    assert all(152 < x < 198 and 2 < y % 50 < 48 for x, y in changes)
    gap2 = grade - elevation(grid(revised)[i], xy)
    assert gap2.min() > 0.11989
    for lo, hi in ((1410, 1480), (1680, 1810)):
        u = (-xy[:, 1] >= lo) & (-xy[:, 1] <= hi)
        print(
            f"Southings {lo}-{hi} m, {sum(u)} overlap vertices, min clearance "
            f"{min(gap[u]):.4f} -> {min(gap2[u]):.4f} m"
        )
    report = {}
    for offset in (100, 150):
        pts = sorted((x, y) for x, y in changes if offset < y < offset + 50)
        ns = sorted({(i, j) for x, y in pts for i, j in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))})
        report[f"R8gDistant_C314_150_{offset}"] = dict(
            before=signature(z, offset),
            after=signature(revised, offset),
            heights=[[i, j, float(revised[i, j])] for i, j in pts],
            normals=[[i, j, *normal(revised.astype(float), i, j)] for i, j in ns],
        )
    print(len(changes), "grid corrections")
    write_json("backdrop.json", report)


if __name__ == "__main__":
    assert __debug__
    repair()
