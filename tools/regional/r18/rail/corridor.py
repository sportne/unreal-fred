"""Finish the main-line gaps between R16 and R17. No changes to their meshes."""

from hashlib import sha256
from sources import OUT, PIVOT, SCALE, tile, route, np, sh, write_json
from alignment import RR
from shape import Mesh, MATERIALS, intervals, rectangle, transfer
import backdrop

# Longitudinal metres increase toward Stafford. The origin is the R16 RR
# origin projected onto the NARN polyline. Respect the actual terminal rings,
# including station.build's two-decimal rail sweep rounding.
JOINS = {
    -334.10: (0.01329, 16.706),
    -213.38: (0.00925, 16.644),
    -135.54389: (0.011905, 16.744),
    144.44307: (0.010615, 16.823),
}
RUNS = (
    ("C308", -1665.0, -1080.0),
    ("C315", -1080.0, -334.1),
    ("C315", -213.38, -135.54389),
    ("C321", 144.44307, 463.0),
)
CLOTH = "/Game/World/C2/Materials/MI_WP_rail_d86ed28491a32b7b"
LINE, ZERO = route()
# Fair the transverse lean of the draped 13 m strip to the higher shoulder.
# Keep the low corridor grade below the highway. No road samples enter this
# schedule. End values are the installed deck levels in NAVD88 metres.
PROFILE = np.array(
    [
        (-1665, 21.16),
        (-1600, 20.75),
        (-1550, 20.30),
        (-1500, 19.93),
        (-1430, 19.38),
        (-1390, 19.125),
        (-1375, 19.03),
        (-1350, 18.71),
        (-1320, 18.47),
        (-1275, 18.27),
        (-1210, 17.90),
        (-1160, 17.67),
        (-1080, 17.39),
        (-1030, 17.08),
        (-1000, 17.05),
        (-955, 16.92),
        (-850, 16.93),
        (-700, 16.91),
        (-610, 16.81),
        (-575, 16.77),
        (-505, 16.75),
        (-453, 16.72),
        (-428, 16.75),
        (-395, 16.70),
        (-345, 16.72),
        (-334.1, 16.706),
        (-213.38, 16.644),
        (-171, 16.60),
        (-135.54389, 16.744),
        (144.44307, 16.823),
        (180, 16.99),
        (233, 17.28),
        (300, 17.36),
        (350, 17.43),
        (463, 17.39),
    ]
).T


def axes(s):
    # Moving average rounds the straight NARN segments into tangent joins.
    # All sweeps, including sleepers and the hidden floor, share this frame.
    s = np.asarray(s)

    def xy(x):
        p = x[:, None] + ZERO + np.linspace(-12, 12, 17)
        return sh.get_coordinates(sh.line_interpolate_point(LINE, p)).reshape(-1, 17, 2).mean(1)

    p = xy(s)
    t = xy(s + 0.1) - xy(s - 0.1)
    t /= np.linalg.norm(t, axis=1)[:, None]
    for end, (y, z) in JOINS.items():
        k = np.where(abs(s - end) < 2)[0]
        if len(k):
            w = np.clip(1 - abs(s[k] - end) / 2, 0, 1)[:, None]
            p[k] += (RR.xy + s[k, None] * RR.t + y * RR.n - p[k]) * w
            t[k] += (RR.t - t[k]) * w
    return p, t[:, ::-1] * [-1, 1]


def stations(s):
    p, n = axes(s)
    z = np.interp(s, *PROFILE)
    return np.column_stack((p, z)), np.column_stack((n, np.zeros(len(s))))


def points(frame, y, z):
    p, n = frame
    q = p[:, None, :] + n[:, None, :] * np.asarray(y)[..., None]
    q[:, :, 2] += z
    return q


def trim_far(mesh):
    # Retain every perimeter edge. A few steep triangles carry the adjacent
    # high bank all the way into the deck, so split at the shoulder before
    # lowering the inner visual surface. The original collision continues
    # below this visual component in scenery beyond the rail blocker.
    src = tile("C321")["rail"]
    xyz = src.reshape(-1, 3)
    pts = sh.points(xyz[:, :2])
    s = sh.line_locate_point(LINE, pts) - ZERO
    dist = sh.distance(LINE, pts)
    gap = np.maximum.reduce([dist - 4.93, 137.4 - s, s - 336.5]).reshape(-1, 3)
    change = np.where(np.min(gap, 1) < 0)[0]
    # Each split uses the same interpolation on the adjacent triangle.
    pieces, inside = [], []
    for k in change:
        if gap[k].max() <= 0:
            pieces.append(src[k])
            inside.extend((True, True, True))
            continue
        left, right = [], []
        for i, d in enumerate(gap[k]):
            p, q = src[k, i], src[k, i - 1]
            e = gap[k, i - 1]
            if d * e < 0:
                x = (q * d - p * e) / (d - e)
                left.append((x, True))
                right.append((x, True))
            (left if d <= 0 else right).append((p, d <= 0))
        for loop in (left, right):
            for j in range(1, len(loop) - 1):
                triangle, flags = zip(loop[0], loop[j], loop[j + 1])
                pieces.append(triangle)
                inside.extend(flags)
    patch = np.array(pieces).reshape(-1, 3)
    pts = sh.points(patch[:, :2])
    s = sh.line_locate_point(LINE, pts) - ZERO
    inside = np.asarray(inside)
    limit = np.interp(
        s,
        [137, 140, 144.44307, 150, 180, 233, 300, 337],
        [16.76, 16.76, 16.81, 16.84, 16.97, 17.25, 17.33, 17.37],
    )
    patch[inside, 2] = np.minimum(patch[inside, 2], limit[inside])
    print("C321 retained", len(src) - len(change), "faces, refit", len(change), "source triangles")
    mesh.kept = np.vstack([np.delete(src, change, 0), patch.reshape(-1, 3, 3)])


def ties(mesh, a, b):
    # Follow the installed .686 m spacing, with an open underside embedded
    # below the aggregate. End spacing is eased evenly over the whole run.
    s = intervals(a, b, 0.686)
    s = (s[:-1] + s[1:]) / 2
    frame = stations(np.column_stack([s - 0.107, s + 0.107]).ravel())
    lift = 0.09 * np.maximum(0, 1 - np.minimum(abs(s - 144.44307), abs(s + 135.54389)) / 12)
    for sign in (-1, 1):
        y, z = np.array(rectangle(-1.24, 1.24, 0.014, 0.129)).T
        rings = points(frame, y + 2.48 * sign, z + np.repeat(lift, 2)[:, None]).reshape(-1, 2, 4, 3)
        for pair in rings:
            mesh.tube("Waterline", pair, True, (1, 2, 3))


def track(mesh, solid, a, b):
    ties(mesh, a, b)
    s = intervals(a, b, 3.3)
    frame = stations(s)
    f = np.maximum(0, 1 - np.minimum(abs(s - 144.44307), abs(s + 135.54389)) / 12)[:, None]
    for u in (-3.234, -1.726, 1.726, 3.234):
        for mat, lo, hi, r in (
            ("Iron", (0.12, 0.20), (0.25, 0.316), (0.049, 0.062)),
            ("Silver", (0.246, 0.312), (0.301, 0.378), (0.038, 0.04)),
        ):
            h = np.array(rectangle(-r[0], r[0], lo[0], hi[0]))
            k = np.array(rectangle(-r[1], r[1], lo[1], hi[1]))
            y, z = (h[None] + f[:, :, None] * (k - h)[None]).transpose(2, 0, 1)
            mesh.tube(mat, points(frame, u + y, z), False, None if mat == "Iron" else (1, 2, 3))

    # Sloped ballast shoulder, darker subgrade and a shallow central swale.
    # The side slope is longer on the steep bank south of the Charles span.
    s = intervals(a, b, 1.72)
    frame = stations(s)
    rng = np.random.default_rng(round(a * 1000) + 2000000)
    w = np.array([0, 0.67, 1.14, 2.48, 3.91, 4.64, 5.97])
    h = np.array([0.054, 0.066, 0.085, 0.068, 0.083, -0.085, -1.1])
    y = np.tile(np.r_[-w[:0:-1], w], (len(s), 1))
    z = np.tile(np.r_[h[:0:-1], h], (len(s), 1))
    z[:, [0, -1]] = -np.interp(
        s,
        [
            -1665,
            -1100,
            -970,
            -715,
            -655,
            -615,
            -605,
            -420,
            -415,
            -375,
            -335,
            -200,
            -158,
            -136,
            144,
            155,
            180,
            220,
            463,
        ],
        [
            0.75,
            0.75,
            1.35,
            1.65,
            3.35,
            3.35,
            0.2,
            0.2,
            1.92,
            1.92,
            0.75,
            1.38,
            1.38,
            0.4,
            1.1,
            2.2,
            1.65,
            1.4,
            1.4,
        ],
    )[:, None]
    y[1:-1, 2:-2] += rng.uniform(-0.12, 0.12, (len(s) - 2, len(w) * 2 - 5))
    z[1:-1, 2:-2] += rng.uniform(-0.012, 0.012, (len(s) - 2, len(w) * 2 - 5))
    z[:, 2:-2] += 0.08 * np.maximum(0, 1 - np.minimum(abs(s - 144.44307), abs(s + 135.54389)) / 12)[:, None]
    rings = points(frame, y[:, ::-1], z[:, ::-1])
    mesh.tube("Ballast", rings, False, range(1, 11))
    mesh.tube("Joint", rings, False, (0, 11))
    # Close exposed gravel end faces without overlapping either neighboring
    # section at the tile seam. Drop to the underside of the existing bed.
    for k, end, order in [(0, a, -1), (-1, b, 1)]:
        if end == -1080:
            continue
        upper = rings[k, 1:-1]
        lower = upper.copy()
        lower[:, 2] = frame[0][k, 2] - (0.54 if end in JOINS else 1.65)
        for i in range(len(upper) - 1):
            p, q, r, t = upper[i], upper[i + 1], lower[i + 1], lower[i]
            mesh.faces["Ballast"].extend([(p, q, r)[::order], (p, r, t)[::order]])
    if solid:
        # A smooth top prevents a walker sinking into the high side of a
        # corrected embankment. Preserve both platform and bridge endpoints.
        cap = rings[:, [0, 1, 2, 10, 11, 12]].copy()
        cap[:, 2:4, 2] = frame[0][:, None, 2] + 0.116
        solid.tube("formed", cap, False, range(5))


def package(key, mesh):
    tile_key = mesh.tile

    def local(xyz):
        return ((xyz - PIVOT[tile_key]) * SCALE).astype("<f4")

    groups = {}
    if mesh.kept is not None:
        uv = np.broadcast_to([[0, 0], [1, 0], [0, 1]], (*mesh.kept.shape[:2], 2))
        groups[CLOTH] = transfer(local(mesh.kept), uv)
    for name, faces in mesh.faces.items():
        xyz = np.asarray(faces)
        n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
        axes = np.array([[1, 2], [0, 2], [0, 1]])[np.abs(n).argmax(1)]
        uv = np.take_along_axis(xyz, axes[:, None, :], axis=2) * [1, -1] / 1.5
        groups[MATERIALS[name]] = transfer(local(xyz), uv)
    raw = b"".join(groups[k].tobytes() for k in sorted(groups))
    file = f"Rail_{key}.bin"
    (OUT / file).write_bytes(raw)
    return dict(
        file=file,
        label=f"SM_WP_{tile_key}_rail_block",
        origin=((np.asarray(PIVOT[tile_key]) - [0, 0, 10]) * SCALE).tolist(),
        hidden=key.endswith("_solid"),
        hide_original=mesh.kept is not None,
        slots=[[k, len(groups[k])] for k in sorted(groups)],
        triangles=len(raw) // 96,
        sha=sha256(raw).hexdigest(),
    )


def build():
    from approaches import supports

    meshes = {key: Mesh(key) for key, _, _ in RUNS}
    solid = meshes["C315_solid"] = Mesh("C315")
    for key, a, b in RUNS:
        track(meshes[key], solid if key == "C315" else None, a, b)
    trim_far(meshes["C321"])
    supports(meshes["C315"], solid)
    import charles, shoulders

    charles.install(meshes["C315"], solid)
    shoulders.strips(meshes["C308"], LINE, ZERO)
    shoulders.trough(meshes["C321"])
    shoulders.verge(meshes["C315"], LINE, ZERO)
    return meshes


if __name__ == "__main__":
    assert __debug__
    backdrop.repair()
    rows = {k: package(k, m) for k, m in build().items()}
    print({k: r["triangles"] for k, r in rows.items()})
    write_json("plan.json", dict(meshes=rows))
