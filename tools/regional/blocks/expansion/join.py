"""Combine previous downtown previews with the current block for a visual check.

One C1 mesh can cover a dozen streets. Replace a retained copy only when
exactly one group supplies its new exterior. Preserve the old downtown trim.
"""
from importlib import import_module

HIDE = []
_parts = []
_plan = {}


def configure(modules, prior):
    _parts.clear()
    _plan.clear()
    HIDE.clear()
    for label in prior:
        for mod in ("buildings", "public", "plants"):
            _parts.append(import_module(f"{label}.{mod}"))
    _parts.extend(import_module("expansion." + mod) for mod in modules)
    for part in _parts:
        for name in getattr(part, "HIDE", ()):
            if name not in HIDE:
                HIDE.append(name)
    return list(HIDE)


def geometry():
    shapes = {}
    _plan.clear()
    for part in _parts:
        geometry = part.geometry()
        for row in part.placements():
            key, mesh = row["id"], row["mesh"]
            if key in _plan:
                old = _plan[key]
                if not key.startswith("Building_") or any(
                    old[field] != row[field] for field in ("mesh", "xyz_cm", "rotation", "scale")
                ):
                    raise ValueError(f"Repeated actor {key} in {part.__name__}")
                if row["role"] == "retained":
                    if old["role"] == "retained" and shapes[mesh] != geometry[mesh]:
                        raise ValueError(f"Original mesh mismatch at {key}")
                    continue
                if old["role"] != "retained" or row["role"] != "exterior":
                    raise ValueError(f"Conflicting edits at {key}")
                del shapes[mesh]
            if mesh in geometry:
                if mesh in shapes and shapes[mesh] is not geometry[mesh]:
                    raise ValueError(f"Clashing geometry {mesh}")
                shapes[mesh] = geometry[mesh]
            _plan[key] = row
    return shapes


def placements():
    if not _plan:
        raise ValueError("Create the combined geometry before requesting its placements")
    yield from _plan.values()
