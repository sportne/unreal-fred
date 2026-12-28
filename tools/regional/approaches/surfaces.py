"""R11E yard evidence. A texture class is neither a survey nor walking clearance.

R3 codes are Chesapeake Bay 2021 land cover, 2024 edition (CC0). Codes
22 and 25 mean other impervious, in the open or under canopy. R4a may
also paint a hard surface by filling gaps or borrowing nearby colors.
All confidence here describes a proposed treatment of the installed scene.
"""

from functools import cache

import fit
import routing
from fit import ROLLOUT, np, require, sh


@cache
def evidence():
    """The three sources share a one-metre, south-to-north local EN grid."""

    def load(relative, digest):
        return np.load(fit.checked(ROLLOUT / relative, digest), mmap_mode="r")

    r4a = ROLLOUT / "R4a/ground"
    pins = fit.read(
        fit.checked(
            r4a / "totals.json", "eabd1daf059e32d46e01f6e061d726126db94ff37a576213032806cfee8376f5"
        )
    )["hashes"]
    return (
        load("R3/codes.npy", "3bc85cbddc39d2a7f527e5d1159050d17fd725a62b3b5bc5656979fd43747256"),
        load("R4a/ground/method.npy", pins["method.npy"]),
        load("R4a/ground/confidence.npy", pins["confidence.npy"]),
        load(
            "R4/ground/veto.npy", "daa2b672a263529d0a19ab452b76fa5dda69b0308233b818099806ecea0a7583"
        ),
    )


class Cells:
    """Intersect real square metres, avoiding extra votes from repeated samples."""

    def __init__(self, context, extent):
        x, y, xx, yy = extent.bounds
        ox, oy = context.origin
        cols, rows = np.meshgrid(
            np.arange(np.floor(x), np.ceil(xx), dtype=int),
            np.arange(np.floor(y), np.ceil(yy), dtype=int),
        )
        i, j = rows.ravel() - oy, cols.ravel() - ox
        h, w = context.finish.shape
        require(
            i.min() >= 0 and j.min() >= 0 and i.max() < h and j.max() < w,
            "outside surface evidence",
        )
        self.boxes = sh.box(cols.ravel(), rows.ravel(), cols.ravel() + 1, rows.ravel() + 1)
        labels, method, confidence, self.veto = (a[i, j] for a in evidence())
        self.hard = context.finish[i, j] == 4
        self.source = np.isin(labels, [22, 25])
        self.turf = np.isin(labels, [26, 27])
        self.firm = self.hard & self.source & (method == 1) & (confidence == 3) & (self.veto == 0)
        self.thin = self.hard & (method == 3)
        self.inferred = self.hard & np.isin(method, [4, 5])

    def weights(self, area):
        return sh.area(sh.intersection(self.boxes, area)) / area.area


def classify(site, rows, route, walks, context, baseline_row):
    """Screen only the yard between the tread and a measured near-side walk.

    A 1 m strip on each flank distinguishes a narrow blurred stripe in turf
    from a forecourt. A majority of the core must carry firm evidence for
    high confidence. The thresholds are visual estimates for this pilot.
    """
    result = {"decision": "review", "confidence": "low", "reason": "no measured yard"}
    run = baseline_row.get("run_m")
    if run is None or run < 0.5:
        return result
    step, toe, _u, v = fit.lowest(rows)
    width = min(step["scale"][0], 1.22)
    line = sh.LineString([toe, toe + run * v])
    core = line.buffer(width / 2, cap_style="flat")
    full = line.buffer(width / 2 + 1, cap_style="flat")
    cells = Cells(context, full)
    flank = cells.weights(full.difference(core))
    yard = cells.weights(core)
    hard, direct, firm, thin, inferred, turf = (
        float(yard @ a)
        for a in (cells.hard, cells.source, cells.firm, cells.thin, cells.inferred, cells.turf)
    )
    side_turf = float(flank @ cells.turf)
    result.update(
        hard_area_fraction=round(hard, 3),
        source_hard_fraction=round(direct, 3),
        firm_fraction=round(firm, 3),
        thin_fraction=round(thin, 3),
        inferred_fraction=round(inferred, 3),
        turf_fraction=round(turf, 3),
        flank_turf_fraction=round(side_turf, 3),
    )
    # A sub-cell run or almost entirely inferred color can be the public
    # slab's label bleeding into the private yard.
    if run < 1 or firm + thin < 0.25:
        result.update(reason="sub-metre or largely inferred paving")
    elif hard >= 0.95 and direct >= 0.8 and firm >= 0.5:
        result.update(decision="keep_paved", confidence="high", reason="supported hard forecourt")
    elif hard >= 0.95 and direct >= 0.65 and side_turf < 0.25:
        result.update(decision="keep_paved", confidence="medium", reason="likely hard frontage")
    elif (1 - hard) * run >= 0.65 and turf >= 0.12 and side_turf >= 0.35:
        result.update(decision="work_needed", confidence="medium", reason="patchy strip in turf")
    else:
        result.update(reason="mixed, short or inferred paving")
    return result


def targets(site, toe, u, v, limit, cells):
    """Find a perpendicular, full-width join onto a broad supported hard strip.

    Keep the start point within the house's projected street frontage. This
    limits the search. It cannot establish parcel boundaries or ownership.
    """
    extent = (np.asarray(site["plan"]["footprint"]) - toe) @ u
    firm = sh.union_all(cells.boxes[cells.firm])
    if firm.is_empty:
        return
    sh.prepare(firm)
    options = []
    for depth in np.arange(1.5, min(4.6, limit - 2), 0.5):
        corner = toe + depth * v
        for side in (-1, 1):
            across = side * u
            bound = min(5.5, max(extent * side) - 0.70)
            for length in np.arange(1.25, bound + 1e-6, 0.25):
                target = corner + length * across
                # Hard evidence across and beyond the cap. A thin line of
                # impervious cells or a single paint patch cannot qualify.
                pad = sh.LineString([target, target + 2 * across]).buffer(1, cap_style="flat")
                if firm.covers(pad):
                    options.append((depth + length, corner, target, target + 0.7 * across))
                    break
    yield from sorted(options, key=lambda item: item[0])


def continuation(site, step, target, anchor, u, v, walks, context, cells, reach):
    """Require a supported pedestrian line on the hard strip to the near walk.

    The 1 m cells touching the slab can carry its veto. Accept only that
    last diagonal of uncertain labels beside the exact R2 sidewalk mouth.
    No proposal extends across or replaces this existing ground.
    """
    end, end_z, start, _, apron = routing.sidewalk(walks, anchor, v, 1.0, reach)
    edge = anchor + np.arange(-1, 2)[:, None] * 0.5 * u
    tail = sh.Polygon([*edge, *end[::-1]])
    landing = sh.LineString([target, anchor]).buffer(0.5, cap_style="square")
    area = landing.union(tail)
    require(area.is_valid, "invalid hard approach")
    require(
        not len(routing.streets().query(area.union(apron), predicate="dwithin", distance=0.01)),
        "road, curb or gutter by hard approach",
    )
    context.clear(site, step, area.union(apron))
    nearby = walks.tree.query(area, predicate="intersects")
    require(
        sh.area(sh.intersection(walks.tree.geometries[nearby], area)).sum() < 0.0001,
        "hard approach crosses sidewalk",
    )
    supported = sh.union_all(cells.boxes[cells.firm])
    gap = tail.difference(supported)
    fringe = sh.union_all(cells.boxes[(cells.veto == 4) & cells.hard])
    require(
        gap.difference(fringe.intersection(apron.buffer(2**0.5))).area < 0.0001,
        "interrupted hard strip",
    )
    ground, tree = fit.terrain()
    hits = tree.query(area, predicate="intersects")
    pieces = sh.intersection(tree.geometries[hits], area)
    hits = hits[sh.area(pieces) > 1e-9]
    require(
        area.difference(sh.union_all(pieces)).area < 0.0001 and len(hits), "unsupported hard strip"
    )
    require(np.linalg.norm(fit.planes(ground[hits]), axis=1).max() <= 0.18, "steep hard strip")
    require(np.max(np.abs(end_z - fit.grade(end - 0.0001 * v))) < 0.02, "lip by hard strip")
    return [*anchor, fit.grade([anchor])[0]], start


def driveway(site, rows, route, walks, context, baseline_row):
    """Propose a short side spur. Never claim actual driveway use or vehicle access."""
    hold = {"status": "hold", "road": route.get("road"), "reason": "no broad hard approach"}
    try:
        require(
            baseline_row.get("status") == "fit"
            or baseline_row.get("reason") == "no same-side sidewalk",
            "retain prior hold",
        )
        step, toe, u, v = fit.lowest(rows)
        require(route.get("mode") == "road" and route.get("destination"), "no road destination")
        limit = (route["destination"] - toe) @ v
        require(3.5 < limit <= 20, "insufficient or unbounded yard")
        # Include the full lateral search and both sides of the continuation.
        extent = sh.LineString([toe, toe + limit * v]).buffer(8, cap_style="flat")
        cells = Cells(context, extent)
        for _, corner, target, anchor in targets(site, toe, u, v, limit, cells):
            try:
                reach = limit - (anchor - toe) @ v
                start, beyond = continuation(
                    site, step, target, anchor, u, v, walks, context, cells, reach
                )
                row, plan = routing.spur(site, rows, route, walks, context, target, via=corner)
                require(plan is not None, row["reason"])
                # Steps and sidewalks have exact clearance checks in routing.
                # Keep all other R4 exclusions, including unresolved gaps.
                protected = cells.boxes[~np.isin(cells.veto, [0, 2, 4])]
                require(not sh.intersects(protected, plan).any(), "protected ground on spur")
                require(row["hard_fraction"] < 0.70, "already a hard approach")
                row.update(
                    driveway_anchor=start,
                    onward_sidewalk=beyond,
                    driveway_evidence="estimated hard strip to same-side sidewalk",
                )
                return row, plan
            except ValueError as exc:
                hold["reason"] = str(exc)
    except ValueError as exc:
        hold["reason"] = str(exc)
    return hold, None
