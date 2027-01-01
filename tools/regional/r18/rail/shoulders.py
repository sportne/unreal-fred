"""Stone shoulders and vegetated margins drawn over the existing rail bed."""

from sources import ROOT, np, sh, tile, json
from shape import MATERIALS
from charles import clip

MATERIALS["Sod"] = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Sod"


def strips(mesh, line, zero):
    # The two other NARN records have no reported main tracks. Follow the
    # existing compound bed surface exactly, including the low road crossing.
    for k in ("C308", "C314"):
        t = tile(k)["rail"]
        pts = sh.points(t[:, :, :2].reshape(-1, 2))
        s = sh.line_locate_point(line, pts) - zero
        d = sh.distance(line, pts)
        uneven = d + 0.53 * np.sin(0.17 * s) + 0.29 * np.sin(0.53 * s) + 0.17 * np.sin(0.041 * s)
        z = np.clip(np.minimum(s + 1667, -1080 - s) / 8, 0.0, 1) * 0.032
        xyz = t.copy()
        xyz[:, :, 2] += z.reshape(-1, 3)
        q = np.column_stack((xyz.reshape(-1, 3), s, d, uneven)).reshape(-1, 3, 6)
        v = q[(q[:, :, 3].max(1) > -1665) & (q[:, :, 3].min(1) < -1082) & (q[:, :, 4].max(1) > 3.92)]
        for tri in v:
            p = clip(tri, tri[:, 3] + 1665)
            if len(p):
                p = clip(p, -1082 - p[:, 3])
            if len(p):
                p = clip(p, p[:, 4] - 3.92)
            if len(p) < 3:
                continue
            for a, b, mat in ((0, 5.33, "Ballast"), (5.33, 7.4, "Joint"), (7.4, 100, "Sod")):
                f = clip(p, p[:, 5] - a)
                if len(f):
                    f = clip(f, b - f[:, 5])
                for i in range(2, len(f)):
                    t = f[[0, i - 1, i], :3]
                    if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 0.00008:
                        mesh.faces[mat].append(t)


def trough(mesh):
    # Fill the center slot between R16's two separate beds, matching their
    # actual elevation and width. These actors are already always loaded.
    from alignment import RR

    plan = json.loads((ROOT / "tools/regional/r16/bridges/release.json").read_bytes())
    for k in ("C315", "C2", "C321"):
        row = plan["inputs"]["meshes"][k]
        data = np.fromfile(ROOT / f"Saved/R16/Bridges/Bridge_{k}.bin", "<f4").reshape(-1, 3, 8)
        i = 0
        for mat, count in row["slots"]:
            if mat == MATERIALS["Ballast"]:
                break
            i += count
        else:
            raise ValueError(k)
        from profiles import PIVOT, SCALE

        points = RR.local(data[i : i + count, :, :3].reshape(-1, 3) / SCALE + PIVOT[k])
        # The two inside toes sit 14.5 cm either side of the viaduct axis.
        pts = points[(abs(points[:, 1]) < 0.28) & (points[:, 0] > -136)]
        centers = []
        for s in np.unique(pts[:, 0].round(2)):
            ring = pts[abs(pts[:, 0] - s) < 0.006]
            center = (ring.min(0) + ring.max(0)) / 2
            if centers and center[0] - centers[-1][0] < 0.1:
                continue
            centers.append(center)
        rings = []
        for s, y, z in centers:
            u = np.clip(min(s + 135.544, 144.443 - s) / 6, 0, 1)
            rings.append(
                [
                    RR.pos(s, y + w, z + h)
                    for w, h in (
                        (0.63, 0.12),
                        (0.38, 0.166 - 0.06 * u),
                        (0, 0.163 - 0.105 * u),
                        (-0.38, 0.166 - 0.06 * u),
                        (-0.63, 0.12),
                    )
                ]
            )
        mesh.tube("Ballast", rings, False, (0, 1, 2, 3))


def verge(mesh, line, zero):
    # Cover the steep, asphalt-coloured bank only. Leave parking and the
    # paved Charles lane alone. Follow the original triangle planes.
    t = tile("C315")["terrain"]
    t = t[
        (t[:, :, 0].max(1) > 53)
        & (t[:, :, 0].min(1) < 115)
        & (t[:, :, 1].max(1) > -719)
        & (t[:, :, 1].min(1) < -660)
    ]
    t = t.copy()
    t[:, :, 2] += 0.035
    p = sh.points(t[:, :, :2].reshape(-1, 2))
    s = sh.line_locate_point(line, p) - zero
    d = sh.distance(line, p)
    for tri in np.column_stack((t.reshape(-1, 3), s, d)).reshape(-1, 3, 5):
        f = clip(tri, tri[:, 3] + 482)
        if len(f):
            f = clip(f, -438.2 - f[:, 3])
        if len(f):
            f = clip(f, 8.4 + 0.39 * np.sin(0.38 * f[:, 3]) - f[:, 4])
        for i in range(2, len(f)):
            mesh.faces["Sod"].append(f[[0, i - 1, i], :3])
