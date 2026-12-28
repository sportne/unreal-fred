"""Repeat R11 roof checks offline. Run python -B tools/regional/buildings/r11/roof_check.py.

Requires the inventory.py environment plus NumPy and the local 3DEP cache.
Print JSON to stdout. No changes to the plans, observations or rollout.
"""
from hashlib import file_digest
import json

from inventory import BASE, ROOT, index, read, require
import numpy as np
import shapely as sh

CLOUD = ROOT / "Saved/phase4c/work/ept_d9_0_play.npy"
CLOUD_SHA = "9261e01d0c46908c39d5ba457b93b64d948fa19a022fd710b798bad1d21edd07"
AMELIA, CAROLINE, GARAGE, NEIGHBOR = ("VGIN:2317" + n for n in ("416", "425", "430", "421"))
EDGES = {AMELIA: 4, CAROLINE: 9, GARAGE: 1, NEIGHBOR: 0}


def returns(plans):
    with CLOUD.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == CLOUD_SHA, "Unexpected point cloud")
    x0, y0, x1, y1 = sh.total_bounds([sh.Polygon(p["footprint"]) for p in plans.values()])
    points = np.load(CLOUD, mmap_mode="r")
    x, y, _, category, flight = points[:, :5].T
    return points[(flight == 2) & (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
                  & ((category == 1) | (category == 6))]


def summary(z):
    quantiles = np.quantile(z, [.1, .5, .9]).round(3).tolist() if len(z) else None
    return dict(count=len(z), z10_50_90=quantiles)


def gable(axis, z):
    # Compare the central axis and a small offset either way, including
    # the gallery's -0.125 m. A negative pitch means an inverted section.
    trials = []
    for offset in (-.125, 0., .125):
        design = np.column_stack((np.ones(len(z)), -abs(axis - offset)))
        coeff, _, rank, _ = np.linalg.lstsq(design, z, rcond=None)
        require(rank == 2 and len(z) > 2, "Insufficient spread for section fit")
        rms = np.mean((design @ coeff - z)**2)**.5
        trials.append((rms, offset, *coeff))
    rms, offset, peak, pitch = min(trials)
    return dict(offset_m=offset, center_z=round(float(peak), 4),
                pitch=round(float(pitch), 4), rms_m=round(float(rms), 4))


def report(plan, points):
    key = plan["id"]
    q = np.asarray(plan["footprint"])
    i = EDGES[key]
    along = q[(i+1) % len(q)] - q[i]
    along /= np.linalg.norm(along)
    frame = np.column_stack((along, [-along[1], along[0]]))
    poly = sh.Polygon(q)
    require(poly.is_valid and poly.exterior.is_ccw, "Bad plan for " + key)
    out = dict(edge=i, origin_en=q[i].tolist(), u_en=along.round(6).tolist(),
               ground_m=plan["ground"], seed_top_m=plan["context"]["seed_top"])

    def sample(inset=.35, clearance=2.2):
        x, y, z = points[:, :3].T
        hits = points[sh.contains_xy(poly.buffer(-inset), x, y) & (z > plan["ground"] + clearance)]
        require(np.all(hits[:, 3] == 1), "Unexpected classification for " + key)
        u, v = ((hits[:, :2] - q[i]) @ frame).T
        return u, v, hits[:, 2].astype(float)

    u, v, z = sample()
    out.update(summary(z))
    if key in (AMELIA, CAROLINE):
        # Each row covers one metre inward from the frontage. Keep all
        # selected returns, even when a row crosses multiple roof planes.
        out["depth_profile"] = [dict(v_start_m=int(d), **summary(z[np.floor(v) == d]))
                                for d in np.unique(np.floor(v))]
    if key == AMELIA:
        rear = z[v >= 5.69]
        cutback = z[(u > 4.24) & (v > 3) & (v < 5.69)]
        out["rear"] = dict(**summary(rear), above_20=int(sum(rear > 20)))
        out["near_cutback"] = dict(**summary(cutback), below_19_5=int(sum(cutback < 19.5)),
                                   above_20=int(sum(cutback > 20)))
    elif key == CAROLINE:
        out["porch_corner"] = summary(z[(v < 2) & (u < 4.5)])
        out["main_center"] = summary(z[(v >= 6) & (v < 9) & (u >= 5) & (u <= 6.5)])
        out["west_wing"] = summary(z[(v >= 13) & (u < 8.5)])
        out["nw_strip"] = summary(z[(v >= 13) & (u >= 8.5)])
    elif key == GARAGE:
        center = (q.mean(axis=0) - q[i]) @ frame
        for name, inset in (("inset", .35), ("full", 0.)):
            u, v, z = sample(inset)
            band = (z >= 16) & (z <= 17.8)
            out[name] = dict(total=len(z), band=int(sum(band)),
                             across_edge_1=gable(u[band] - center[0], z[band]),
                             perpendicular=gable(v[band] - center[1], z[band]))
    else:
        _, _, low = sample(clearance=1.)
        out["over_1m"] = dict(**summary(low), z_range=np.round([low.min(), low.max()], 3).tolist())
    return out


def main():
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    plans = index(read(BASE + "plan.json", pins)["buildings"], "id", set(EDGES))
    points = returns(plans)
    print(json.dumps({k: report(plans[k], points) for k in EDGES}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
