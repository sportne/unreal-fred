"""Local façade transfer trial. All distances in metres. Uses the existing kit."""

import sys
from copy import deepcopy
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan2")]
import compare
import narrow
import porch_forms
import roof_forms
import storeys
from sites import load, require

OUT = compare.OUT.parent / "Manhattan3"


@cache
def library():
    return load(HERE / "local_examples.json")["examples"]


def single(cues):
    return cues.get("entry_count", 1) == 1 and not cues.get("passage")


def borrow(width, obs, cues):
    """Choose a close donor only for visible porch types. Never infer a door side.

    A grouped window or a particular number of posts needs independent support.
    Related details travel together. The input dictionary always wins.
    """
    span = cues.get("span")
    if (
        span not in ("full", "partial", "hood")
        or obs.get("porch") is not True
        or not single(cues)
        or obs.get("front_visible") not in ("yes", "partial")
    ):
        return dict(cues), {}
    candidates = []
    for ex in library():
        d = ex["cues"]
        if (
            not single(d)
            or ex["id"] == obs["id"]
            or d.get("span") != span
            or not d.get("porch_roof")
            or ex["obs"]["porch"] is not True
        ):
            continue
        if (
            d.get("entry_side") in ("left", "right")
            and cues.get("entry_side") in ("left", "right")
            and d["entry_side"] != cues["entry_side"]
        ):
            continue
        if cues.get("porch_roof") and cues["porch_roof"] != d["porch_roof"]:
            continue
        # Similar width and number of levels. Repeated runs choose the same family.
        ratio = abs(width - ex["width_m"]) / ex["width_m"]
        if ratio <= 0.55:
            candidates.append(
                (
                    ratio + 0.20 * (ex["obs"]["stories"] != obs.get("stories")),
                    ex["id"],
                    d,
                )
            )
    if not candidates:
        return dict(cues), {}
    _, source, donor = min(candidates)
    inferred = {
        k: donor[k]
        for k in ("porch_roof", "post_style", "railing", "brackets")
        if donor.get(k) is not None and cues.get(k) is None
    }
    return {**cues, **inferred}, {
        "example": source,
        "estimated": inferred,
    } if inferred else {}


def build(record, raw, obs, cues, *, transfer=False, paint=True):
    """Build an isolated proposal. No address switches or writes to the scene."""
    require(
        record["plan"]["id"] == obs["id"] and obs.get("identified") is True,
        "Unmatched observations",
    )
    require(
        single(cues), "One-door solver cannot represent a shared entry or a passage"
    )
    require(
        obs["front_type"] in ("house", "house or mixed use"), "Non-residential input"
    )
    original = deepcopy((record, raw, obs, cues))
    _, wall, _, _ = narrow._front(raw["placements"])
    hints, donor = borrow(wall["scale"][0], obs, cues) if transfer else (dict(cues), {})
    adjusted, axis = narrow.apply(record, raw, obs, hints)
    levels, floors = storeys.apply(record, adjusted, obs)
    levels, axis = narrow.align(record, levels, axis)
    body, roof = roof_forms.apply(record, levels, obs)
    body, roof = narrow.compact_hip(record, body, roof, obs)
    # Only the new axis fitter may re-space bays on this path. The original
    # face rule would otherwise re-cut the panel behind the checked entry.
    trim = {k: v for k, v in hints.items() if k != "bays" and v is not None}
    if "porch_roof" in donor.get("estimated", {}):
        trim["porch_roof_inferred"] = True
    seed = compare.first.front_rows(record, body, trim, "house")[1] if paint else body
    rows, front = porch_forms.apply(record, seed, trim, obs)
    rows, detail = narrow.details(record, rows, trim)
    for name in detail["applied"]:
        front["declined"].pop(name, None)
        if name not in front["applied"]:
            front["applied"].append(name)
    check = compare.audit(record, rows)
    require(original == (record, raw, obs, cues), "Generator altered the host")
    return rows, {
        "checks": check,
        "axes": axis,
        "floors": floors,
        "roof": roof,
        "frontage": front,
        "detail": detail,
        "transfer": donor,
        "proposed_mass": body["mass"],
        "proposed_entry": front.get("entry", body["entry"]),
    }


def proposal(case, version, obs, old, *, transfer=False):
    """Always compare against the exact preceding draft, including unchanged cases."""
    record, raw = case["record"], case["result"]
    uid = record["plan"]["id"]
    require(version["id"] == uid == obs["id"], "Wrong comparison")
    before = compare.audit(record, old)
    require(not before["issues"], "Previous draft already failed its checks")
    if version["kind"] != "house" or not single(version["cues"]):
        new = old
        report = {"checks": before, "hold": "Outside the single-house trial"}
    else:
        new, report = build(record, raw, obs, version["cues"], transfer=transfer)
        added = compare.first.contacts(report["checks"]) - compare.first.contacts(
            before
        )
        report["new_contacts"] = sorted(added)
        if report["checks"]["issues"] or added:
            new = old
            report["held_checks"] = report["checks"]
            report.update(hold="New fit or clearance problem", checks=before)
    report["changed"] = compare.first.loadable(new) != compare.first.loadable(old)
    out = {
        k: version[k]
        for k in ("id", "name", "kind", "group", "notes", "source", "plan", "cues")
    }
    out.update(
        old=old,
        new=new,
        audit=report,
        observation=obs,
        stats={"old": compare.summary(old, uid), "new": compare.summary(new, uid)},
    )
    return compare.first.loadable(out)
