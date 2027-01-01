"""Clear verified canal conflicts. Re-seat river trees where their support changed."""

from collections import defaultdict
from hashlib import sha256
import json

import unreal as u


def targets(rows):
    groups = defaultdict(dict)
    for tree in rows:
        assert tree["reason"] in ("water", "towpath", "bank")
        xy = round(tree["x"] * 100), round(-tree["y"] * 100)
        for role in ("near", "far", "collision"):
            group = groups[tree[role]]
            assert xy not in group
            amount = tree.get("delta_m")
            if role == "collision":
                amount = tree.get("collision_delta_m", amount)
            group[xy] = (tree["id"], None if amount is None else amount * 100)
    return groups


def key(c, i):
    t = c.get_instance_transform(i, True)
    p = t.translation
    quat = t.rotation.to_tuple()
    # FTransform may choose the equivalent opposite quaternion on round trip.
    sign = 1 if max(quat, key=abs) >= 0 else -1
    return (round(p.x), round(p.y)), tuple(
        round(q, 4) or 0.0 for q in (*p.to_tuple(), *t.scale3d.to_tuple(), *(sign * v for v in quat))
    )


def fingerprint(entries):
    return sha256(json.dumps(sorted(entries), separators=(",", ":")).encode()).hexdigest()


def fit(actor, group, original=None):
    """Check every unaffected instance. Trunk, card and foliage origins differ in Z."""
    label = actor.get_actor_label()
    pending = dict(group)
    before, hold, remove, update, remaining = [], [], [], [], []
    for c in actor.get_components_by_class(u.InstancedStaticMeshComponent):
        indices = []
        expected = {}
        mesh = c.static_mesh.get_path_name()
        for i in range(c.get_instance_count()):
            xy, t = key(c, i)
            before.append((mesh, t))
            if xy not in group:
                hold.append((mesh, t))
                continue
            assert xy in pending, (label, xy, "duplicate tree")
            name, dz = pending.pop(xy)
            if dz is None:
                assert not original, (label, name, "tree still in canal")
                remove.append(name)
                indices.append(i)
                continue
            update.append(name)
            if not original:
                tform = c.get_instance_transform(i, True)
                tform.translation += u.Vector(0, 0, dz)
                expected[xy] = (t[2] + dz, t[3:])
                c.modify()
                assert c.update_instance_transform(i, tform, True, True, True), (label, i)
        if indices:
            c.modify()
            assert c.remove_instances(indices[::-1]), (label, indices)
        for i in range(c.get_instance_count()):
            xy, t = key(c, i)
            remaining.append((mesh, t))
            if original:
                continue
            if xy in expected:
                h, frame = expected.pop(xy)
                assert abs(h - t[2]) < 0.05 and max(abs(x - y) for x, y in zip(frame, t[3:])) < 0.0003, (
                    label,
                    xy,
                    t,
                    h,
                    frame,
                )
            else:
                assert xy not in group, (label, xy)
        assert not expected
    if original is not None:
        assert all(v[1] is None for v in pending.values())
        assert fingerprint(remaining) == original["after"], label
        assert original["moved"] == len(update) and original["cut"] == len(pending)
        return original
    assert not pending, (label, len(pending), list(pending.items())[:3])
    unchanged = [(mesh, t) for mesh, t in remaining if (round(t[0]), round(t[1])) not in group]
    assert fingerprint(unchanged) == fingerprint(hold), label
    return dict(
        cut=len(remove),
        moved=len(update),
        retained=len(hold),
        original=fingerprint(before),
        after=fingerprint(remaining),
        targets=fingerprint(group.values()),
    )
