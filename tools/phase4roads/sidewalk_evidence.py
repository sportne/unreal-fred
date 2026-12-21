"""Read the city sidewalk inventory in memory and classify existing VGIN street sides.

Only presence estimates and aggregate audit results leave this process. No local
copy of the city features, source feature IDs, distances or sampled traces. Use
only with permission for automated factual classification. Render from our own
VGIN + published terrain, never from the returned polygons.
"""
from collections import Counter
import argparse
from datetime import datetime, timezone
import hashlib
import json
import time
import urllib.parse
import urllib.request

import catalog
import common
from common import np
import shapely as sh

SOURCE = 'https://maps.fredericksburgva.gov/arcgis/rest/services/OpenData/OpenData/MapServer/19'
OUT = common.ROOT / 'Saved/roads5/evidence'
SIDES = ('left', 'right')
PRESENT, PARTIAL, UNOBSERVED, UNKNOWN = 'yes', 'partial', 'unobserved', 'unknown'


def check(test, message):
    if not test:
        raise ValueError(message)


def request(url, **parameters):
    # Never include response bodies, upstream errors or URLs with query strings in logs.
    target = url + '?' + urllib.parse.urlencode(parameters)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(target, timeout=35) as response:
                payload = json.load(response)
            if 'error' not in payload:
                return payload
        except (OSError, ValueError):
            pass
        time.sleep(attempt + 1)
    raise RuntimeError('Sidewalk service failed. No replacement facts written.')


def inventory(play):
    meta = request(SOURCE, f='json')
    check(meta.get('name') == 'EdgeOfPavement' and meta.get('geometryType') == 'esriGeometryPolygon'
          and meta['advancedQueryCapabilities']['supportsPagination'], 'Unexpected sidewalk service')
    # A generous margin avoids clipping sidewalks near the playable edge.
    window = play.buffer(150).envelope
    box = common.to_lonlat(sh.get_coordinates(window))
    params = dict(where="Type='sidewalk'", geometry=','.join(map(str, [*box.min(0), *box.max(0)])),
                  geometryType='esriGeometryEnvelope', inSR=4326, spatialRel='esriSpatialRelIntersects')
    url = SOURCE + '/query'

    def ids():
        data = request(url, f='json', returnIdsOnly='true', **params)
        keys = data['objectIds']
        # Spatial count-only requests can disagree by one with the full ID
        # set. Check exact membership across ordered pages and two ID reads.
        check(len(set(keys)) == len(keys) > 0 and not data.get('exceededTransferLimit'),
              'Incomplete sidewalk inventory')
        return set(keys)

    expected, seen, shapes = ids(), set(), []
    pages = repairs = 0
    while len(seen) < len(expected):
        page = request(url, f='geojson', outSR=4326, outFields='OBJECTID,Type',
                       orderByFields='OBJECTID', resultOffset=len(seen),
                       resultRecordCount=min(meta['maxRecordCount'], 1000), **params)
        batch = page['features']
        check(batch and all(f['properties']['Type'] == 'sidewalk' for f in batch),
              'Empty page or wrong pavement type')
        keys = {f['properties']['OBJECTID'] for f in batch}
        check(len(keys) == len(batch) and keys <= (expected - seen), 'Invalid page membership')
        seen.update(keys)
        check(not page.get('exceededTransferLimit') or seen != expected, 'Unexpected extra features')
        pages += 1
        try:
            chunk = sh.get_parts(sh.transform(sh.from_geojson(json.dumps(page)), common.to_local))
            # The service may envelope a rotated rectangle in native state
            # plane first. Check for wrong CRS/axis order, allowing that fringe.
            check(len(chunk) == len(batch) and np.isin(sh.get_type_id(chunk), [3, 6]).all()
                  and not sh.is_empty(chunk).any() and np.isfinite(sh.get_coordinates(chunk)).all()
                  and sh.intersects(chunk, window.buffer(300)).all(), 'Unexpected projected geometry')
            bad = ~sh.is_valid(chunk)
            repairs += int(bad.sum())
            if bad.any():
                chunk[bad] = sh.buffer(sh.make_valid(chunk[bad]), 0)
                check(sh.is_valid(chunk).all() and not sh.is_empty(chunk).any(), 'Repair failure')
            shapes.extend(chunk[sh.intersects(chunk, play.buffer(30))])
        except Exception:
            raise ValueError('Invalid sidewalk geometry or projection') from None
    check(seen == expected == ids(), 'Inventory changed during read')
    return sh.STRtree(shapes), dict(features=len(seen), pages=pages, repaired=repairs)


def probes(line, radius):
    # Trim the intersection approaches. A crossing walk should not assign both
    # sides of the intersecting street. Skip very short links and clipped stubs.
    margin = max(10., radius + 5.)
    span = line.length - 2 * margin
    if span < 12:
        return None
    n = int(np.ceil(span / 2))
    s = margin + (np.arange(n) + .5) * span / n
    def xy(d):
        return sh.get_coordinates(sh.line_interpolate_point(line, d))

    d = xy(s + 1) - xy(s - 1)
    length = np.linalg.norm(d, axis=1)
    if np.min(length) < 1:
        return None
    normal = np.column_stack((-d[:, 1], d[:, 0])) / length[:, None]
    return xy(s), normal, span


def side_samples(p, normal, radius, roads, owner, walks):
    """Flag sustained evidence. Reject contacts closer to another centreline."""
    near, far = max(1.6, radius - 3), radius + 6
    rays = sh.linestrings(np.stack((p + 1.2 * normal, p + (far + 4) * normal), axis=1))
    stations, features = walks.query(rays, predicate='intersects')
    hit = np.zeros(len(p), dtype=bool)
    if not len(stations):
        return hit, False
    # Broader hits veto an absence even when they do not support a positive.
    cuts = sh.intersection(rays[stations], walks.geometries[features])
    points = sh.centroid(cuts)
    distance = sh.distance(points, sh.points(p[stations]))
    good = (near <= distance) & (distance <= far) & (sh.length(cuts) >= .35)
    if good.any():
        rows, candidates = roads.query(points[good], predicate='dwithin', distance=distance[good] + .8)
        ambiguous = np.zeros(good.sum(), dtype=bool)
        ambiguous[rows[candidates != owner]] = True
        hit[stations[good][~ambiguous]] = True
    return hit, True


def decision(hit):
    # Require longitudinal agreement throughout the interior, not just a
    # corner return or a few scattered transverse contacts.
    # Put any remainder in the middle so reversing VGIN station preserves the test.
    third = len(hit) // 3
    if (hit.mean() >= .65 and hit[:third].any() and hit[third:-third].any() and hit[-third:].any()
            and np.convolve(hit.astype(int), np.ones(4), 'valid').max() == 4):
        return PRESENT
    return PARTIAL if hit.any() else UNKNOWN


def classify(line, radius, roads, owner, walks, allow_absence):
    sample = probes(line, radius)
    if sample is None:
        return dict.fromkeys(SIDES, UNKNOWN)
    p, normal, span = sample
    checks = [side_samples(p, sign * normal, radius, roads, owner, walks) for sign in (1, -1)]
    sides = [decision(hit) for hit, _ in checks]
    for i, (_, touched) in enumerate(checks):
        # A blank layer alone cannot establish absence. Require a well-mapped
        # opposite frontage, no broad contacts and a long, complete interior.
        if (allow_absence and not touched and span >= 32 and sides[1-i] == PRESENT
                and checks[1-i][0].mean() >= .8):
            sides[i] = UNOBSERVED
    return dict(zip(SIDES, sides))


def run(verify=False):
    net, _ = catalog.build({})
    play, = [sh.geometry.shape(f['geometry']) for f in common.read_json(
        catalog.B4 / 'boundary/boundary_local.geojson')['features']
        if f['properties']['name'] == 'playable_draft']
    city, = [sh.transform(sh.geometry.shape(f['geometry']), common.to_local)
             for f in common.read_json(common.REVIEW / 'city_0.json')['features']]
    check(city.is_valid and city.contains(sh.Point(0, 0)), 'Check pinned VGIN city boundary')
    inside = city.buffer(-30)
    sh.prepare(inside)
    walks, info = inventory(play)
    records = catalog.layers.roads()
    roads = sh.STRtree([r['geom'] for r in records])
    facts, reasons = {}, Counter()
    for i, record in enumerate(records):
        key = str(record['id'])
        data = net['segments']['VGIN_RCL:' + key]
        if not data['playable_m']:
            continue
        line = record['geom']
        clipped = line.intersection(play)
        facts[key] = dict.fromkeys(SIDES, UNKNOWN)
        if data['grade']['spans'] or data['grade']['bridge']:
            reasons['bridge_or_deck'] += 1
            continue
        if clipped.geom_type != 'LineString' or not clipped.is_simple or not inside.covers(clipped):
            reasons['boundary_or_complex'] += 1
            continue
        # Preserve original VGIN direction even if a clipping operation flips it.
        if line.project(sh.Point(clipped.coords[0])) > line.project(sh.Point(clipped.coords[-1])):
            clipped = clipped.reverse()
        radius = data['width_estimate_m'] / 2
        allow = (record['dual'] == 'N' and (record['lanes'] or 2) <= 3
                 and line.length - clipped.length < .01)
        facts[key] = classify(clipped, radius, roads, i, walks, allow)
        if verify:
            reverse = classify(clipped.reverse(), radius, roads, i, walks, allow)
            check(facts[key] == {'left': reverse['right'], 'right': reverse['left']},
                  'Orientation mismatch on VGIN ' + key)
        reasons['short_or_tight' if probes(clipped, radius) is None else 'sampled'] += 1
    check(len(facts) == 729, 'Unexpected playable inventory')
    controls = {str(i): facts[str(i)] for i in sorted(catalog.PERIMETER | {353920, 353509, 353433})}
    check(all(set(facts[str(i)].values()) == {PRESENT} for i in catalog.PERIMETER),
          'Review Market Square control streets before publication')
    counts = Counter(v for sides in facts.values() for v in sides.values())
    pairs = Counter('/'.join(sides.values()) for sides in facts.values())
    out = json.dumps(dict(schema=1, roads=facts), sort_keys=True, separators=(',', ':')).encode()
    report = dict(source=SOURCE, selection="Type='sidewalk' near playable streets",
                  retrieved=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                  survey_date='Unknown. Service access time is not a survey date.',
                  use='Owner confirmed factual classification only. No source geometry retained.',
                  vgin=net['sources']['vgin'], rcl=net['sources']['rcl'], inventory=info,
                  sides_sha256=hashlib.sha256(out).hexdigest(), sides=counts, pairs=pairs,
                  eligibility=reasons, controls=controls,
                  orientation='Left and right follow increasing VGIN station.',
                  limits='Whole-side estimates for playable portions. Unobserved is not confirmed absence.')
    if verify:
        stored = common.read_json(OUT / 'sides.json')['roads']
        changes = {k: (stored.get(k), v) for k, v in facts.items() if stored.get(k) != v}
        check((OUT / 'sides.json').read_bytes() == out, 'Changed VGIN facts: ' + str(changes))
        print('Live recheck and reversal passed', dict(reasons), report['sides_sha256'])
        return
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    temp = OUT / 'sides.tmp'
    temp.write_bytes(out)
    temp.replace(OUT / 'sides.json')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Repeat online in both directions, no writes.')
    args = parser.parse_args()
    try:
        run(args.verify)
    except sh.errors.GEOSException:
        raise SystemExit('Geometry operation failed. No classification published.') from None
