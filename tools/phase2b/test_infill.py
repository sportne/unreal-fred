"""Withhold patches of known ground close to walls to test the infill alone."""
import wall_grade as wall
from wall_grade import terrain as t, np, sh, cKDTree


def main():
    data, solid = wall.samples()
    p = data[:, :2]
    near = sh.contains_xy(solid.buffer(2), *p.T) & ~sh.contains_xy(solid, *p.T)
    # Five folds, each hiding whole 5 m squares. Check only the missing cores
    # that actually require interpolation. Exclude the manually chosen break.
    x, y = np.floor(p / 5).astype(int).T
    folds = (x + 2*y) % 5
    rows = []
    for i in range(5):
        train = data[folds != i]
        test = data[near & (folds == i) & (np.linalg.norm(p-[49.75, 29], axis=1)>6)]
        test = test[cKDTree(train[:, :2]).query(test[:, :2])[0] > 1.5]
        z, _ = t.interpolate(train[:, :2], train[:, 2])
        old = t.surface(test[:, :2], z)
        wall.repair(t.GRID, z, train, solid, test_all=True)
        new = t.surface(test[:, :2], z)
        rows.append(np.column_stack((test, old, new)))
    check = np.vstack(rows)
    errors = abs(check[:, 3:]-check[:, 2:3])
    print("Withheld ground returns", len(check))
    print("Mean absolute error (original, wall-aware)", errors.mean(axis=0))
    print("P50, P90, P95 and max absolute error")
    print(np.percentile(errors, [50, 90, 95, 100], axis=0))
    print("Improved or worsened by >10 cm", (errors[:, 0]-errors[:, 1]>.1).sum(),
          (errors[:, 1]-errors[:, 0]>.1).sum())


if __name__ == "__main__":
    main()
