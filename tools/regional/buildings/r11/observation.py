"""One independent reading per ticket. Freeze the cues before opening the R11A key.

Send request(ticket) to an observer. Supply address/use verification separately as
{id, name, street, type, verified}. parse(ticket, raw, identity) also accepts the
older identification_confidence / oblique_dates labels for confidence / dates.
The named street comes from the address record. Only review.reported_street comes
from the observer. A corner can face another street. Road plans must match both
the named road and its indexed front. For a yard, pinned_wall also checks the
direction, alignment and distance to that road. No edge is inferred from a name.
Use select_entrance on an already checked draft before taking a changed entrance.
"""

import math
from collections import Counter
from datetime import date
from urllib.parse import parse_qs, urlsplit

import validation
from facade_rules import CONFIDENCE, FINISHES
from fresh import load, require, save
from validation_wide import PRIOR
from validation_wide import TARGET as WIDE

TARGET = PRIOR.parent / "B"
CHOICES = {
    "approach": ("left", "center", "right"),
    "roof": ("front_gable", "side_gable", "flat", "hip", "other"),
    "finish": FINISHES,
    "porch_span": ("full", "partial_left", "partial_right", "none"),
    "porch_side": ("N", "NE", "E", "SE", "S", "SW", "W", "NW"),
}
DETAILS = ("wall_material", "roof_finish", "trim", "style")
FEATURES = (*validation.FIELDS, "porch_side", "porch_span", "railing", "light_porch")


def request(ticket):
    """Keep the viewer instructions. Replace the older nested response schema."""
    directions = ticket["directions"].partition("Return one JSON record")[0]
    return dict(
        ticket,
        directions=directions
        + (
            "Return one flat JSON object with id, search_latlon, source (viewer_url), retrieved "
            "(YYYY-MM-DD), reuse, identified (boolean), confidence, pin_check (text), dates "
            "(N,E,S,W to YYYY-MM-DD), views (count), elapsed_seconds, tokens if measured, "
            "features_confidence, field_confidence (by field, high/moderate/low), street, "
            "street_edge, entrance_edge (only a visible door), approach (left/center/right "
            "from the street), porch_side (compass), porch (ground-floor front porch including "
            "recessed), porch_span (full/partial_left/partial_right/none), railing, light_porch "
            "(porch roof), stories (full floors above basement), roof (front_gable/side_gable/"
            "hip/flat/other), finish (cream/mist/taupe/burgundy/brick), wall_material, "
            "roof_finish, trim, style, note and edges. Use booleans for porch, railing and "
            "light_porch. Give one row per edge with edge, doors, windows_by_floor from ground "
            "up, confidence and note. Zero means a verified absence. Use null for unknowns."
        ),
    )


def text(value):
    if isinstance(value, str) and value.strip().lower() not in (
        "",
        "unknown",
        "uncertain",
    ):
        return value.strip()


def iso(value):
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        return None


def check_location(ticket, raw):
    """Match the supplied search and any viewer URL pin to the rounded ticket point."""
    if raw.get("id") != ticket["id"]:
        return "wrong ID"
    try:
        lat, lon = map(float, ticket["search_latlon"].split(","))
        point = [float(c) for c in (text(raw.get("search_latlon")) or "").split(",")]
        if point != [lat, lon]:
            return "wrong search point"
        src, viewer = (
            urlsplit(text(raw.get("source")) or ""),
            urlsplit(ticket["viewer_url"]),
        )
        if (src.scheme, src.netloc, src.path) != (
            viewer.scheme,
            viewer.netloc,
            viewer.path,
        ):
            return "wrong viewer"
        params = parse_qs(src.query, keep_blank_values=True)
        for name, expected in (("y", lat), ("x", lon)):
            if name in params and list(map(float, params[name])) != [expected]:
                return "wrong viewer point"
    except ValueError:
        return "invalid location"


def value(field, raw, edges):
    v = raw.get(field)
    if field in CHOICES:
        code = (text(v) or "").lower().replace(" ", "_").replace("-", "_")
        if field == "porch_side":
            code = code.upper()
        return code if code in CHOICES[field] else None
    if field.endswith("_edge"):
        return v if type(v) is int and v in edges else None
    if field == "stories":
        return v if type(v) is int and v > 0 else None
    if field in DETAILS:
        return text(v)
    return v if type(v) is bool else None


def edge_counts(raw, edges):
    """One row per ticketed wall. Keep explicit zeros separate from obscured counts."""
    rows = raw.get("edges")
    rows = rows if isinstance(rows, list) else []

    def count(n):
        return n if type(n) is int and n >= 0 else None

    for edge in edges:
        found = [r for r in rows if isinstance(r, dict) and count(r.get("edge")) == edge]
        row = found[0] if len(found) == 1 else {}
        reliable = row.get("confidence") in CONFIDENCE
        windows = row.get("windows_by_floor")
        yield {
            "edge": edge,
            "confidence": row.get("confidence"),
            "doors": count(row.get("doors")) if reliable else None,
            "windows_by_floor": [count(n) for n in windows]
            if reliable and isinstance(windows, list)
            else None,
            "note": text(row.get("note")),
        }


def parse(ticket, raw=None, identity=None):
    """Accept visual cues independently of authority to modify a particular house."""
    key = ticket["id"]
    identity = identity if isinstance(identity, dict) and identity.get("id") == key else {}
    ref = {name: text(identity.get(name)) for name in ("name", "street", "type")}
    ref.update(id=key, verified=identity.get("verified") is True and all(ref.values()))
    raw = raw if isinstance(raw, dict) else {}
    aerial = {
        k: raw.get(k)
        for k in (
            "source",
            "retrieved",
            "reuse",
            "pin_check",
            "confidence",
            "features_confidence",
            "views",
            "elapsed_seconds",
            "tokens",
            "note",
        )
    }
    aerial["confidence"] = raw.get("confidence", raw.get("identification_confidence"))
    dates = raw.get("dates", raw.get("oblique_dates"))
    dates = dates if isinstance(dates, dict) else {}
    dates = {a: iso(dates[a]) for a in ("N", "E", "S", "W") if iso(dates.get(a))}
    problem = check_location(ticket, raw) if raw else "missing observation"
    views = aerial["views"]
    if not problem and not (
        raw.get("identified") is True
        and aerial["confidence"] in CONFIDENCE
        and text(aerial["pin_check"])
        and iso(aerial["retrieved"])
        and text(aerial["reuse"])
        and dates
        and (views is None or type(views) is int and views >= len(dates))
    ):
        problem = "unconfirmed pin or provenance"
    aerial.update(
        id=key,
        search_latlon=ticket["search_latlon"],
        dates=dates,
        identified=not problem,
    )
    ref["aerial"] = aerial
    issues = [problem] if problem else []
    ref["review"] = {
        "status": "missing" if not raw else "rejected" if problem else "observed",
        "issues": issues,
        "reported_street": text(raw.get("street")),
    }
    if not ref["verified"]:
        issues.append("unverified address or use")
    edges = {e["edge"]: e["faces"] for e in ticket["edges"]}
    ref["edges"] = list(edge_counts({} if problem else raw, edges))
    ratings = raw.get("field_confidence", {})
    for field in (*FEATURES, *DETAILS):
        name = field.removesuffix("_edge")
        rating = None
        if isinstance(ratings, dict):
            rating = ratings.get(field, ratings.get(name, aerial["features_confidence"]))
        ref[name + "_confidence"] = rating
        ref[field] = value(field, raw, edges) if not problem and rating in CONFIDENCE else None

    # Never let an address supply a missing edge, or a porch supply a missing door.
    if ref["street_edge"] is None:
        ref["approach"] = None
    street = ref["review"]["reported_street"]
    if (
        street
        and ref["street"]
        and street.replace(" Street", " St").lower() != ref["street"].lower()
    ):
        issues.append("conflicting street")
        ref["street"] = None
    if (
        ref["street_edge"] is not None
        and ref["porch_side"]
        and (ref["porch_side"] != edges[ref["street_edge"]])
    ):
        issues.append("conflicting frontage directions")
        ref["street"] = None
    span = ref["porch_span"]
    if span and ref["porch"] is not None and (span == "none") == ref["porch"]:
        issues.append("conflicting porch extent")
        ref["porch"] = None
    if ref["porch"] is not True:
        ref.update(porch_span=None, railing=None, light_porch=None)
    return ref


def prepare(tickets, one=None, identity=None):
    one, identity = one or {}, identity or {}
    require(not ((one.keys() | identity.keys()) - tickets.keys()), "Unexpected site")
    require(all(k == t["id"] for k, t in tickets.items()), "Wrong ticket ID")
    return {k: parse(t, one.get(k), identity.get(k)) for k, t in tickets.items()}


def cue_score(cue, draft, log):
    frame = log.get("orientation", {})
    if frame.get("front") != cue["street_edge"]:
        frame = {}
    return validation.score(draft, cue, frame)["matches"]


def same_door(original, draft):
    """Compare installed transforms, including elevation, independently of finish."""

    def placement(d):
        doors = [p for p in d.rows if p["mesh"] == "fitted_door"]
        if len(doors) == 1 and doors[0].get("loc") is not None:
            return tuple(doors[0].get(k) for k in ("loc", "yaw", "scale"))

    a, b = original.site["plan"], draft.site["plan"]
    return (
        a["id"] == b["id"]
        and a["front"] == b["front"]
        and placement(original) is not None
        and placement(original) == placement(draft)
    )


def entrance_review(cue, draft, log, original=None):
    """Entrance placement only. Projection, grade and installation still need review."""
    unchanged = original is not None and same_door(original, draft)
    reasons = [
        s
        for s in cue["review"]["issues"]
        if s in ("conflicting street", "conflicting frontage directions")
    ]
    plan = draft.site["plan"]
    if not unchanged:
        try:
            validation.eligible(plan, cue)
        except ValueError as exc:
            reasons.append(str(exc))
    if plan["id"] != cue["id"] or original and plan["id"] != original.site["plan"]["id"]:
        reasons.append("different building")
    for field, match in cue_score(cue, draft, log).items():
        if field in ("street_edge", "entrance_edge", "approach"):
            if match is False:
                reasons.append(f"conflicting {field}")
            elif match is None and not unchanged:
                reasons.append(f"unconfirmed {field}")
    if any(e["edge"] == plan["front"] and e["doors"] == 0 for e in cue["edges"]):
        reasons.append("no observed door on this wall")
    return {"safe_to_apply": not reasons, "unchanged": unchanged, "reasons": reasons}


def select_entrance(original, draft, cue, log):
    """Keep unrelated work with an unchanged door. Never splice an old door into new walls."""
    review = entrance_review(cue, draft, log, original)
    return (draft if review["safe_to_apply"] else original), review


def stage(log):
    if not log["entered_fit"]:
        return "skipped"
    if not log["projection_applicable"]:
        return "road bypass"
    return log["status"]


def compare(cues, answers, revised, base=None):
    """Keep abstentions in the coverage counts. Only paired readings measure agreement."""
    audit = revised["audit"]
    require(cues.keys() == answers.keys() == audit.keys(), "Different comparison cohorts")
    data = [revised[name] for name in ("inputs", "results", "placements")]
    report = {
        "attempted": len(cues),
        "observations": dict(Counter(c["review"]["status"] for c in cues.values())),
        "paired_pins": 0,
        "verified": sum(c["verified"] for c in cues.values()),
        "reported_streets": sum(c["review"]["reported_street"] is not None for c in cues.values()),
        "edges": Counter(),
        "one_vs_A": {f: Counter() for f in FEATURES},
        "final_vs_cues": {f: Counter() for f in validation.FIELDS},
        "final_vs_A": revised["summary"]["revised"],
        "porch_by_stage": {},
        "check_entrance": [],
        "sites": {},
    }
    for field in ("elapsed_seconds", "views", "tokens"):
        values = [c["aerial"][field] for c in cues.values()]
        known = [x for x in values if type(x) in (int, float) and math.isfinite(x) and x >= 0]
        report[field] = {"reported": len(known), "sum": sum(known) if known else None}
    for key, cue in cues.items():
        log = audit[key]
        require(log["scoring"] == "separate reference", "Self-graded fit")
        answer = answers[key].get("aerial") or {}
        if (
            cue["aerial"]["identified"]
            and answer.get("identified") is True
            and (
                key == answer.get("id") == cue["id"]
                and answer.get("search_latlon") == cue["aerial"]["search_latlon"]
                and answer.get("confidence") in CONFIDENCE
            )
        ):
            report["paired_pins"] += 1
        state = stage(log)
        report["porch_by_stage"].setdefault(state, Counter())[log["porch_result"]] += 1
        for e in cue["edges"]:
            report["edges"]["total"] += 1
            report["edges"]["known_doors"] += int(e["doors"] is not None)
            report["edges"]["any_window_count"] += int(
                any(n is not None for n in e["windows_by_floor"] or [])
            )
        d = validation.draft(data, key)
        against_cues = cue_score(cue, d, log)
        for f, match in against_cues.items():
            counts = report["final_vs_cues"][f]
            counts["known"] += int(match is not None)
            counts["matches"] += int(match is True)
        results = {}
        for field in FEATURES:
            actual, expected = cue[field], validation.observed(answers[key], field)
            if field == "approach" and validation.observed(answers[key], "street_edge") is None:
                expected = None
            paired = actual is not None and expected is not None
            if field == "approach" and cue["street_edge"] != answers[key].get("street_edge"):
                paired = False
            counts = report["one_vs_A"][field]
            counts["one_known"] += int(actual is not None)
            counts["A_known"] += int(expected is not None)
            counts["paired"] += int(paired)
            counts["matches"] += int(paired and actual == expected)
            results[field] = actual == expected if paired else None
        review = entrance_review(cue, d, log, validation.draft(base, key) if base else None)
        if (log["base_changed"] or state == "added") and not review["safe_to_apply"]:
            report["check_entrance"].append(key)
        report["sites"][key] = {
            "stage": state,
            "one_vs_A": results,
            "final_vs_cues": against_cues,
            "issues": cue["review"]["issues"],
            "entrance": review,
        }
    return report


def replay(folder=TARGET):
    for name in (
        "tickets",
        "selection",
        "base/inputs",
        "base/results",
        "base/placements",
    ):
        path = name + ".json"
        require(
            (folder / path).read_bytes() == (WIDE / path).read_bytes(),
            "Changed A+ " + name,
        )
    cues = prepare(*(load(folder / f"{name}.json") for name in ("tickets", "one", "identity")))
    frozen = folder / "observations.json"
    if frozen.exists():
        require(load(frozen) == cues, "Preserve the first reading")
    else:
        save(folder, {"observations": cues})
    answers = load(PRIOR / "observations.json")
    before, revised = validation.run(folder, answers)
    return (
        before,
        revised,
        compare(cues, answers, revised, validation.source(folder / "base")),
    )


if __name__ == "__main__":
    require(
        not any((TARGET / s).exists() for s in ("before", "revised", "comparison.json")),
        "Preserve R11B trials",
    )
    before, revised, report = replay()
    save(TARGET / "before", before)
    save(TARGET / "revised", revised)
    save(TARGET, {"comparison": report})
    print({k: v for k, v in report.items() if k != "sites"})
