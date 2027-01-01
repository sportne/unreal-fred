"""Refit the right walk and the west grass verge beneath the Charles Street span."""

from hashlib import sha256
from sources import ROOT, OUT, np, json, write_json
from shape import Frame, Run, rectangle

GROUND = "SM_WP_C315_terrain_block"
WALK = "CharlesWalk"
POLE = "SM_X100Y102_Proxy00_6004eab6fd01"
CHARLES = Frame([112.53, -673.81], [-0.451, 0.89255])
ORIGINAL = {
    GROUND: "6897fac00bda0332e1c9f927a3fad5feb8743808c26a0787f91467747908cd4b",
    WALK: "eb40c51e2a7ffd1bb687063ce95c31ef2faa00b850734cc1db3b6d6b7ff85771",
    POLE: "895ef308d7ec9e9d701cace3f79bda9367e06496348bd01916c90a0b6fa18712",
}


def read(key):
    folder = "R18River" if key == GROUND else "R18"
    raw = (ROOT / f"Saved/{folder}/geo/{key}.bin").read_bytes()
    assert sha256(raw).hexdigest() == ORIGINAL[key], key
    return np.frombuffer(raw, "<f8").reshape(-1, 3, 3)


def clip(poly, distance):
    """Retain the nonnegative halfspace, carrying elevations through each cut."""
    out = []
    for i, (p, d) in enumerate(zip(poly, distance)):
        e = distance[i - 1]
        if d * e < 0:
            out.append((poly[i - 1] * d - p * e) / (d - e))
        if d >= 0:
            out.append(p)
    return np.array(out)


def east(s):
    return np.interp(
        s,
        [-21, -16, -12, -8, -6, -4, 0, 5, 12, 14, 16, 20],
        [11.405, 11.31, 11.23, 11.107, 11.103, 11.16, 11.185, 11.202, 11.233, 11.28, 11.36, 11.56],
    )


def fit(key, src):
    result = src.copy()
    p = result.reshape(-1, 3)
    s, y, z = CHARLES.local(p).T
    # Left grass edge on the 10.2 m carriageway. The original sod triangle
    # climbed over a metre in the 39 cm nearest the pavement.
    if key == POLE:
        pick = (abs(s + 10.28) < 0.2) & (abs(y + 6) < 0.2)
        assert pick.sum() == 108
        p[pick, 2] -= 0.143
        return result
    west = (abs(s) < 9.5) & (y > 5.26) & (y < 9.4)
    target = np.interp(s, [-10, -7, -4, 0, 4, 9], [11.17, 11.025, 11.12, 11.134, 11.175, 11.24])
    target += 0.147 * (y - 5.1) + 0.021
    p[west, 2] = np.minimum(z[west], target[west] + (0.014 if key == WALK else 0))
    # At the right walk, the C315 terrain uses a handful of wide triangles.
    # Recess their outboard corners. Rebuild the soil behind the wall on
    # the original contours. Road seam vertices and upper rail stay fixed.
    right = (abs(s) < 20.35) & (y < -5.16) & (y > -17.6)
    if key == WALK:
        right &= y > -8.45
    lower = east(s) + (0.021 + 0.014 * (-y - 5.1) if key == WALK else -0.112)
    p[right, 2] = lower[right]
    assert np.all(result[:, :, :2] == src[:, :, :2])
    return result


def bank(mesh, solid, old, new):
    q = CHARLES.local(old[np.any(new[:, :, 2] != old[:, :, 2], axis=1)].reshape(-1, 3)).reshape(-1, 3, 3)
    for tri in q:
        # East bank only. Restore every outboard vertex on the original
        # collision edge. Lower the soil at the back of the retaining wall.
        p = clip(tri, -tri[:, 1] - 7.84)
        if not len(p):
            continue
        for a, b in ((7.84, 12.1), (12.1, 100)):
            strip = clip(p, -p[:, 1] - a)
            if not len(strip):
                continue
            strip = clip(strip, b + strip[:, 1])
            if len(strip) < 3:
                continue
            for i, point in enumerate(strip):
                s, y, z = point
                if -y < 12.099 and abs(s) < 19:
                    z = min(z, east(s) + 0.51 + 0.62 * (-y - 7.84))
                strip[i] = CHARLES.pos(s, y, z)
            for j in range(2, len(strip)):
                face = strip[[0, j - 1, j]]
                mesh.faces["Sod"].append(face)
                solid.faces["formed"].append(face)


def retaining(mesh, solid):
    path = np.arange(-19.0, 20.0)

    def height(s):
        return 0.17 + 0.72 * np.clip((18.5 - abs(s)) / 5, 0, 1)

    # Coping, battered face, shallow continuous foundation and panel joints.
    for target in (mesh, solid):
        r = Run(target, CHARLES, grade=east)
        r.sweep("formed", path, lambda s: rectangle(-8.02, -7.63, -0.32, height(s) - 0.105))
        r.sweep("formed", path, lambda s: rectangle(-8.078, -7.56, height(s) - 0.125, height(s)))
    r = Run(mesh, CHARLES, grade=east)
    r.sweep("Joint", path, lambda s: rectangle(-7.64, -7.611, height(s) - 0.18, height(s) - 0.11))
    r.sweep("Buff", path, rectangle(-7.686, -7.57, -0.1, 0.142))
    for s in np.arange(-16, 17, 2.5):
        r.bar("Joint", s - 0.014, s + 0.014, -7.642, -7.615, 0.126, height(s) - 0.16)


def install(mesh, solid):
    report = {}
    out = OUT / "Charles"
    out.mkdir(parents=True, exist_ok=True)
    for key in ORIGINAL:
        src = read(key)
        new = fit(key, src)
        changed = np.any(new[:, :, 2] != src[:, :, 2], axis=1)
        if key == GROUND:
            bank(mesh, solid, src, new)
        if key == WALK:
            rows = json.loads((ROOT / "Saved/R18/geo/street.json").read_bytes())[WALK]
            slots = np.repeat(*np.array(rows["indices"]).T)
            # The visible surface actor has no collision. Give the refit
            # slab an identical, smooth walking surface on the rail solid.
            faces = new[changed & (slots == 5)]
            # C315 has a more distant pivot than the street actor. One
            # microscopic sliver collapses to a line in the local cm buffer.
            local = ((faces - [1000, -1000, 0]) * [100, -100, 100]).astype("<f4")
            area = np.linalg.norm(np.cross(local[:, 1] - local[:, 0], local[:, 2] - local[:, 0]), axis=1)
            assert (area == 0).sum() == 1
            solid.faces["formed"].extend(faces[area > 0])
        path = out / (key + ".bin")
        new.tofile(path)
        print(key, changed.sum(), "refit faces")
        report[key] = dict(file=path.name, triangles=len(new), sha=sha256(new.tobytes()).hexdigest())
    retaining(mesh, solid)
    write_json("Charles/index.json", report)
