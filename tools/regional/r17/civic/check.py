"""Offline checks for the three surveyed civic owners. No level or export writes."""

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from blocks.expansion import civic, ofronts, qfronts
from blocks.expansion.public import ROOT, np, sh
from r17.civic import detail, hall


def triangles(mesh):
    for path in mesh:
        assert (
            ROOT / "Content" / (path.removeprefix("/Game/") + ".uasset")
        ).exists(), path
    pts = np.array([p for faces in mesh.values() for p, _, _ in faces], dtype="f4") * [
        0.01,
        -0.01,
        0.01,
    ]
    assert np.isfinite(pts).all()
    n = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
    assert np.linalg.norm(n, axis=1).min() > 1e-7
    return pts


def frontmost(tri, points):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    keep = n[:, 2] > 1e-7
    tree = sh.STRtree(sh.polygons(tri[keep, :, :2]))
    i, j = tree.query(sh.points(points), predicate="intersects")
    a, b = tri[keep][j, 0], n[keep][j]
    hits = a[:, 2] - ((points[i] - a[:, :2]) * b[:, :2]).sum(1) / b[:, 2]
    result = np.full(len(points), -np.inf)
    np.maximum.at(result, i, hits)
    assert np.isfinite(result).all()
    return result


def approach(p, visual, solid, group, stair):
    x, y = p.n
    # Horizontal, depth and up relative to the face of the brickwork.
    axes = np.array([[-y, x, 0], [x, y, 0], [0, 0, 1]])
    origin = p.pt(0, 0, p.depth)
    vis, block = ((t - origin) @ axes.T for t in (visual, solid))
    near = vis[vis[:, :, 1].max(axis=1) < 0.35]
    samples = np.array([(u, v) for u in (-0.32, 0.32) for v in (0.24, 1.33, 1.89)])
    depth = frontmost(near[:, :, [0, 2, 1]], samples)
    assert np.all(depth < -0.185), depth
    # Both sides of each door must have room for a capsule approach.
    reach = sh.box(-0.49, 0.06, 0.49, 4.2)
    low = block[(block[:, :, 2].min(1) < 2.0) & (block[:, :, 2].max(1) > 0.08)]
    assert not sh.intersects(reach, sh.polygons(low[:, :, :2])).any()
    if not stair:
        grades = [
            group.ground.surface(p.pt(u, 0, p.depth + 0.08)[:2])[0]
            for u in (-0.48, 0, 0.48)
        ]
        lips = p.origin[2] - np.array(grades)
        assert min(lips) > 0 and max(lips) < 0.19, lips
        return
    toe = hall.DECK + (hall.COUNT - 1) * hall.TREAD
    # Avoid the rails at ±0.946 and the lamp cheeks beyond ±5.03. Probe
    # the flat landing between the column plinths and its front chamfer.
    offsets = (-4.9, -2.5, -0.5, 0, 0.5, 2.5, 4.9)
    depths = [toe - (i + 0.5) * hall.TREAD for i in range(hall.COUNT - 1)]
    depths.append(hall.DECK - 0.086)
    samples = np.array([(u, d) for u in offsets for d in depths])
    # Changing from along/up/outward to along/outward/up reverses winding.
    block = block[block[:, :, 2].max(1) < 0.08, ::-1]
    vis = vis[vis[:, :, 2].max(1) < 0.08, ::-1]
    steps = frontmost(block, samples)
    np.testing.assert_allclose(frontmost(vis, samples), steps, atol=0.001)
    stairs = steps.reshape(len(offsets), -1)
    rises = np.diff(stairs)
    assert np.all((rises > 0.09) & (rises < 0.19)), rises
    np.testing.assert_allclose(stairs[:, -1], -0.048, atol=0.001)
    # The HallRight sweep caught the lower edge of the visible 17 mm
    # chamfer. Test each packaged lane 2 mm inside every nose, including
    # the landing with its 29 mm chamfer. Only the visual surface drops.
    lanes = (-3.35, 0, 3.35)
    middle = np.array([(u, d) for u in lanes for d in depths])
    noses = np.array(
        [(u, toe - i * hall.TREAD - 0.002) for u in lanes for i in range(hall.COUNT)]
    )
    flat = frontmost(block, middle)
    np.testing.assert_allclose(frontmost(block, noses), flat, atol=0.001)
    drop = np.tile([0.015] * (hall.COUNT - 1) + [0.027], len(lanes))
    np.testing.assert_allclose(flat - frontmost(vis, noses), drop, atol=0.001)
    # At the bottom tread the lamp cheeks stop short of the toe. Include
    # both outer edges and check the actual graded approach, too.
    across = np.linspace(-hall.HALF + 0.01, hall.HALF - 0.01, 13)
    bottom = np.array([(u, depths[0]) for u in across])
    tread = frontmost(block, bottom)
    np.testing.assert_allclose(frontmost(vis, bottom), tread, atol=0.001)
    print("Hall rise range (m)", rises.min().round(3), rises.max().round(3))
    for distance in (0, 0.25):
        grades = [
            group.ground.surface(p.pt(u, 0, p.depth + toe + distance)[:2])[0]
            for u in across
        ]
        lips = tread + p.origin[2] - grades
        print("Hall toe at", distance, "m", lips.min().round(3), lips.max().round(3))
        assert np.all((lips > 0.07) & (lips < 0.20)), lips


def sanctuary_eaves(pane, visual):
    # Reverse the winding to probe *undersides* at their junction heights.
    def underside(z, points):
        band = visual[(np.abs(visual[:, :, 2] - z) < 0.001).all(1), ::-1]
        np.testing.assert_allclose(frontmost(band, np.array(points)), z, atol=0.001)

    top = pane.origin[2] - 6.041 + 8.46
    for sign, dz, d in ((-1, 3.235, 0.161), (1, 0.556, 0.17)):
        center = sign * (7.258 - 3.543 / 2)
        underside(
            top + dz,
            [pane.pt(center + u, 0, pane.depth + d)[:2] for u in (-1.8, 0, 1.8)],
        )
    for scale, dz in ((1.0575, 0), (1.1425, 0.29)):
        r = 2.881 * scale * np.cos(np.pi / 16)
        underside(
            top + 0.14 + 2.765 + dz,
            [
                civic.c.xyz(185.56 + r * np.cos(a), 250.877 + r * np.sin(a), 0)[:2]
                for a in np.arange(16) * np.pi / 8
            ],
        )


def sanctuary_front(panels, visual, entries):
    pane = next(p for p in panels if p.indices == (27, 4, 1))
    np.testing.assert_allclose([pane.w, pane.h, pane.depth], [3.665, 2.84, 0.342])
    x, y = pane.n
    axes = np.array([[-y, x, 0], [0, 0, 1], [x, y, 0]])
    local = (visual - pane.pt(0, 0, pane.depth)) @ axes.T
    # Both mullions run beyond the former spring rail into the pointed head.
    posts = np.array([(u, z) for u in (-pane.w / 6, pane.w / 6) for z in (0.1, 1, 2)])
    np.testing.assert_allclose(frontmost(local, posts), -0.246, atol=0.001)
    fields = np.array([(u, 0.698) for u in (-1.168, 0, 1.168)])
    np.testing.assert_allclose(
        frontmost(local, fields), [-0.296, -0.318, -0.296], atol=0.001
    )
    # Cap of the lantern sits just inside the face of the wall. The white
    # backing is uninterrupted on both sides and on the second entrance.
    points = np.array(
        [(u, -3.368 + 0.776) for u in (0, -0.24, 0.24, 3.543 / 2 - 7.258)]
    )
    np.testing.assert_allclose(
        frontmost(local, points), [-0.003, -0.381, -0.381, -0.381], atol=0.001
    )
    # Three solid fields on each leaf, each surrounded by raised molding.
    for p in entries:
        leaf = (visual - p.origin) @ axes.T
        centers = np.array(
            [(s * p.w / 4, z) for s in (-1, 1) for z in (0.5, 1.35, 2.19)]
        )
        np.testing.assert_allclose(frontmost(leaf, centers), 0.064, atol=0.001)
        centers[:, 0] += p.w * 0.165 - 0.023
        np.testing.assert_allclose(frontmost(leaf, centers), 0.098, atol=0.001)
    sanctuary_eaves(pane, visual)


def roundel_liners():
    # Slice each type of round opening on its cut radius. Every sector
    # must have exactly one inward-facing quad, with no second brick skin.
    for radius, spokes in ((0.641, 8), (0.513, 6), (0.548, 0)):
        mesh = defaultdict(list)
        wall = detail.h.plane((0, 0), (2, 0))
        e = detail.Elevation(mesh, wall, None, 0)
        e.roundel(1, 1, radius, spokes)
        e.close(0, 2)
        t = triangles(mesh) - [1, 0, 1]
        on_cut = np.isclose(np.hypot(t[:, :, 0], t[:, :, 2]), radius).all(1)
        ring = t[on_cut & (np.ptp(t[:, :, 1], axis=1) > 0.001)]
        assert len(ring) == 48
        np.testing.assert_allclose(ring[:, :, 1].min(1), -0.083, atol=1e-5)
        np.testing.assert_allclose(ring[:, :, 1].max(1), 0.23, atol=1e-5)
        n = np.cross(ring[:, 1] - ring[:, 0], ring[:, 2] - ring[:, 0])
        assert ((n * ring[:, 0]).sum(1) < 0).all()


def window_heads():
    # Both wide court tiers must climb continuously to the center. The
    # taller church head should still have a point where its two arcs meet.
    for radius, rise in ((1.3955, 1.115), (1.4455, 0.991), (1.8325, 2.508)):
        crown = np.array(detail.arc(0, 0, radius, rise))
        assert np.all(np.diff(crown[:, 0]) < 0)
        assert np.all(np.diff(crown[:9, 1]) > 0)
        np.testing.assert_allclose(crown[8], [0, rise], atol=1e-6)
        slope = (rise - crown[7, 1]) / crown[7, 0]
        assert slope < 0.1 if rise < radius else slope > 0.3


def main():
    roundel_liners()
    window_heads()
    for owner, group, edge, count in (
        (2317207, ofronts.group, 4, 1),
        (2317173, ofronts.group, 10, 1),
        (2317139, qfronts.group, 27, 2),
    ):
        key = f"VGIN:{owner}"
        mesh, panels = group.build(key)
        visual, solid = map(triangles, (mesh, civic.collision(key)))
        entries = [p for p in panels if p.mat == "HouseDoor" and p.indices[0] == edge]
        assert len(entries) == count
        for p in entries:
            approach(p, visual, solid, group, owner == 2317207)
        if owner == 2317139:
            sanctuary_front(panels, visual, entries)
        print(
            key,
            len(visual),
            "visible",
            len(solid),
            "added solid triangles",
            count,
            "entries",
        )


if __name__ == "__main__":
    main()
