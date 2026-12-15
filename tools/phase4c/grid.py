"""Shared local-frame raster of the 3DEP DEM (cached as Saved/phase4c/work/dem_local{step}.npz)."""
import common  # noqa: F401
from common import WORK, np

WORLD = (-6500.0, -4500.0, 4500.0, 6000.0)   # local-frame bbox of everything we model (m)


def dem_grid(step=10, bounds=WORLD):
    p = WORK / f"dem_local{step}.npz"
    if p.exists():
        d = np.load(p)
        if tuple(d["bounds"]) == tuple(bounds):
            return d["z"], tuple(d["bounds"]), step
    import dem
    xs = np.arange(bounds[0] + step / 2, bounds[2], step)
    ys = np.arange(bounds[3] - step / 2, bounds[1], -step)
    X, Y = np.meshgrid(xs, ys)
    xy = np.stack([X, Y], -1).reshape(-1, 2)
    z = dem.sample(xy, 4) if step >= 4 else dem.best(xy)
    if step < 4:
        pass
    else:
        core = dem.sample(xy, 2)
        z = np.where(np.isfinite(core), core, z)
    z = z.reshape(X.shape).astype(np.float32)
    np.savez_compressed(p, z=z, bounds=np.array(bounds))
    return z, bounds, step


def cell_centers(bounds, step):
    xs = np.arange(bounds[0] + step / 2, bounds[2], step)
    ys = np.arange(bounds[3] - step / 2, bounds[1], -step)
    return np.meshgrid(xs, ys)
