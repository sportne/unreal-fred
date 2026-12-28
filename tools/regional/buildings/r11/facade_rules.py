"""Propose frontage treatments for assembled R11 drafts, never building uses."""

from shapely.geometry import LineString, shape

FINISHES = ("mist", "cream", "burgundy", "taupe", "brick")
CONFIDENCE = ("moderate", "high")


def _estimate(record, result):
    """Trial thresholds in meters, using the inherited front as a hypothesis."""
    plan = record["plan"]
    access = plan.get("access", {})
    if access.get("mode") != "road" or not 0 < access.get("distance", 0) <= 15:
        return "unknown", "uncertain street connection"

    entry = result["entry"]
    roof = (entry.get("roof_specs") or result["mass"]["roofs"])[0]
    if roof["fallback"] or roof["support"] < max(8, roof["samples"] / 4):
        return "unknown", "weak primary roof fit"

    ring = plan["footprint"]
    i = plan["front"]
    previous, start, end, following = (ring[j % len(ring)] for j in range(i - 1, i + 3))
    front = LineString([start, end])
    if not 4 <= front.length <= 15:
        return "unknown", "possible partial or compound frontage"

    # A garage abutting the back of the house says little about its front.
    # Look for a sustained run alongside a street corner, not outline overlap.
    neighbors = shape(record["neighbors"])
    if roof["kind"] == "flat" and entry["levels"] >= 2:
        band = neighbors.buffer(0.50)
        for corner, back in ((start, previous), (end, following)):
            side = LineString([corner, back])
            if side.length >= 4 and band.covers(LineString([corner, side.interpolate(4)])):
                return "row", "estimated multi-level flat roof and close neighboring side wall"
    if (
        roof["kind"] in ("gable", "hip")
        and entry["levels"] in (1, 2)
        and roof["support"] >= roof["samples"] / 3
        and (neighbors.is_empty or front.distance(neighbors) >= 1.5)
    ):
        return "house", "estimated one or two levels, pitched roof and clear front corners"
    return "unknown", "inconclusive front spacing and roof form"


def classify(record, result, evidence=None):
    """Return a JSON proposal. A null finish keeps the previous draft swatch.

    A reviewer sets verified only after checking the identity and roof against
    the dated source. Confidence refers to identity on input and frontage type
    on output. Cap each accepted feature at the identity confidence. Procedural
    style, finish, address and business associations are never observations.
    """
    proposal = {"type": "unknown", "finish": None, "confidence": "low", "basis": "held draft"}
    if result.get("issues") or not result.get("entry"):
        return proposal
    proposal["type"], proposal["basis"] = _estimate(record, result)
    key = record["plan"]["id"]
    if (
        not evidence
        or evidence.get("id", key) != key
        or evidence.get("verified") is not True
        or evidence.get("confidence") not in CONFIDENCE
        or not isinstance(evidence.get("source"), str)
        or not evidence["source"].strip()
    ):
        return proposal

    def confidence(field):
        rating = evidence.get(field + "_confidence")
        if rating in CONFIDENCE:
            return "high" if rating == evidence["confidence"] == "high" else "moderate"

    accepted = []
    if confidence("type") and evidence.get("type") in ("house", "row", "shop", "unknown"):
        proposal.update(type=evidence["type"], confidence=confidence("type"))
        accepted.append("type")
    if confidence("finish") and evidence.get("finish") in FINISHES:
        proposal.update(finish=evidence["finish"], finish_confidence=confidence("finish"))
        accepted.append("finish")
    levels = result["entry"]["levels"]
    count = evidence.get("upper_count")
    if (
        proposal["type"] == "shop"
        and levels == 2
        and type(count) is int
        and count == 2
        and confidence("upper_count")
    ):
        proposal.update(upper_count=count, upper_count_confidence=confidence("upper_count"))
        accepted.append("upper_count")
    group = evidence.get("group")
    if (
        confidence("group")
        and type(group) is int
        and group in (2, 3)
        and proposal["type"] == "house"
    ):
        floors = evidence.get("group_levels", list(range(levels)))
        if (
            isinstance(floors, list)
            and floors
            and all(type(i) is int and 0 <= i < levels for i in floors)
        ):
            proposal.update(
                group=group, group_levels=sorted(set(floors)), group_confidence=confidence("group")
            )
            accepted.append("group")
    if accepted:
        proposal["source"] = evidence["source"]
        prior = "" if "type" in accepted else proposal["basis"] + ", "
        proposal["basis"] = prior + "reviewed " + ", ".join(accepted)
    return proposal
