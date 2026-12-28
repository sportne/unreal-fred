"""Keep the other near owners of the Wolfe batch byte for byte in M6.

Uses the R3a survivor mesh installed in R8i. A distant proxy is intentionally
left on its current shape to let us inspect the change at the handoff.
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from transfer import context, seal

OUT = context.ROLL / "Wolfe6"
SITES = ("T04", "T06", "T07", "T08")
LABEL = "SM_Regional02_0196"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def residual(raw, index, batch, exclude, want):
    """Use the original per-owner triangle spans for the three packed streams."""
    count = batch["count"]
    owners = [None] * count
    if len(raw) != count * 64:
        raise ValueError("unexpected Regional02 buffer length")
    for key in batch["ids"]:
        owner = index[key]
        if owner["batch"] != batch["name"]:
            raise ValueError("wrong batch for " + key)
        for first, end in owner["near"]:
            if not 0 <= first < end <= count or any(owners[first:end]):
                raise ValueError("overlapping or invalid triangle assignment")
            owners[first:end] = [key] * (end - first)
    if None in owners or set(owners) != set(batch["ids"]):
        raise ValueError("unaccounted triangles")
    if not set(exclude).issubset(owners) or set(exclude).intersection(want):
        raise ValueError("a target was already upgraded")
    for key, expected in want.items():
        if owners.count(key) != expected:
            raise ValueError("triangle count changed for " + key)

    def filter_out(skip):
        spans = []
        last = None
        for i, owner in enumerate(owners + [None]):
            if owner is None or owner in skip:
                if last is not None:
                    spans.append((last, i))
                last = None
            elif last is None:
                last = i
        return b"".join(
            raw[base * count + width * begin : base * count + width * end]
            for base, width in ((0, 36), (36, 24), (60, 4))
            for begin, end in spans
        )

    return filter_out(set(exclude)), filter_out(set(exclude) | set(want))


def main():
    seal.verify()
    sample = json.loads((HERE.parent / "transfer/sample.json").read_bytes())["sites"]
    want = {v["id"]: v["earlier"]["triangles"] for v in sample if v["ref"] in SITES}
    if len(want) != 4:
        raise ValueError("missing Wolfe sites")
    index, records, batches = context._sources()
    (batch,) = [b for b in batches if b["name"] == LABEL]
    raw = context.urban._checked(
        context.urban.PHASE2 / batch["file"], records[LABEL]["digest"]
    )
    old = json.loads((context.ROLL / "R3a/verify.json").read_bytes())["batches"][
        LABEL[-4:]
    ]
    check = old["near_check"]
    before, after = residual(raw, index, batch, old["removed"], want)
    if (
        len(before) != check["n"] * 64
        or digest(before) != check["sha"]
        or old["pivot"] != batch["pivot"]
    ):
        raise ValueError("source differs from the reference R3a mesh")
    if len(after) != len(before) - 64 * sum(want.values()):
        raise ValueError("unplanned triangle removal")
    plan = {
        "removed": list(want),
        "pivot": old["pivot"],
        "near_asset": check["mesh"],
        "near_before": check["n"],
        "near_after": len(after) // 64,
        "near_sha": check["sha"],
        "new_near_sha": digest(after),
        "preserved_assemblies": old["removed"],
        "actor_package": old["near"],
        "triangles_by_site": want,
    }
    (OUT / "residual").mkdir(parents=True, exist_ok=True)
    (OUT / "residual" / (LABEL + ".bin")).write_bytes(after)
    (OUT / "plans.json").write_text(json.dumps({LABEL: plan}, indent=2) + "\n")
    print(
        LABEL,
        plan["near_before"],
        "->",
        plan["near_after"],
        "retained near owners",
        len(batch["ids"]) - len(want) - len(old["removed"]),
    )


if __name__ == "__main__":
    main()
