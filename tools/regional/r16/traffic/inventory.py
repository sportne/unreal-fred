"""R16A. Interpret evidence against the installed streets, independent of prop fitting.

Keys are RCL_ID + endpoint letter. Preserve the difference between a painted
line, a controller decision, and a model-only guess on an unmarked side road.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3] / 'Saved/R16Traffic'
EVIDENCE = HERE / 'observations.json'


def infer(arms, lines):
    """Select the through street using continuity, function and traffic.

    Intersections with no entering side street can legitimately have no stop.
    A missing stop line is not evidence that a vehicle has priority.
    """
    entries = [a for a in arms if a['incoming'] and not a['ramp']]
    if not entries:
        return []
    properties = defaultdict(list)
    for a in arms:
        if a['name'] and ' To ' not in a['name'] and not a['ramp']:
            properties[a['name']].append(a)
    if len(properties) < 2:
        return [a['id'] for a in entries if a['id'] in lines]

    def score(name):
        road = properties[name]
        opposing = max((-sum(x*y for x, y in zip(a['out'], b['out']))
                        for a in road for b in road), default=0)
        rank = max({'OPA': 4, 'MIA': 3, 'MAC': 2, 'MIC': 1}.get(a['functional'], 0) for a in road)
        return (not any(a['id'] in lines for a in road),
                3 * int(opposing > .45) + rank,
                max(a['aadt'] or 0 for a in road),
                max(a['width'] for a in road),
                round(opposing, 1), name)
    through = max(properties, key=score)
    return [a['id'] for a in entries if a['id'] in lines or
            (a['name'] != through and a['name'] in properties)]


def build(network, evidence):
    junctions = {j['id']: j for j in network['junctions']}
    assert network['fitted'] and set(evidence['screened']) == junctions.keys()
    groups = {}
    for group in evidence['controllers']:
        valid = {a['id'] for jid in group['nodes'] for a in junctions[jid]['arms'] if a['incoming']}
        red, blue = group['stages']
        assert red and blue and not set(red).intersection(blue)
        assert set(red + blue) <= valid, group
        # A signal covers each entering direction, not every short piece of
        # road between lanes. The northern half of Hanson's divided mouth
        # carries outbound traffic only in the aerial. Both GIS halves say B.
        links = {a['id'] for jid in group['nodes'] for a in junctions[jid]['arms']}
        through = {k for k in valid if k[:-1]+('s' if k[-1]=='e' else 'e') not in links}
        assert set(red+blue) == through - {'737167s'}, (group,through)
        assert len(red+blue) == len(set(red+blue))
        for jid in group['nodes']:
            assert jid not in groups
            groups[jid] = group
    result = {}
    for jid, j in junctions.items():
        obs = evidence['observed'].get(jid, {})
        manual = evidence['decisions'].get(jid, {})
        group = groups.get(jid)
        # Preserve the survey in the network, but omit disconnected arms
        # from through-street scoring, crossing checks and name requests.
        arms = [a for a in j['arms'] if a['incoming'] or a['outgoing']]
        entering = [a['id'] for a in arms if a['incoming']]
        lines = [aid for aid in obs.get('line', []) if aid in entering]
        xy = obs.get('crosswalk', []).copy()
        if 'share_with' in obs:
            xy = [aid for aid in xy if aid != arms[0]['id']]
        if 'joint_pair' in obs:
            xy.remove(obs['joint_pair'][0])
        signals, stops, yields = [], [], []
        nodes = group['nodes'] if group else [jid]
        names = {a['name'] for k in nodes for a in junctions[k]['arms']
                 if (a['incoming'] or a['outgoing']) and a['name'] and a['name']!='Unnamed'
                 and ' To ' not in a['name'] and not a['ramp']}
        label = bool(manual.get('label', not j['hold'] and len(names) > 1))
        controller = None
        if group:
            controller = group['nodes'][0]
            basis = 'signal'
            signals = [aid for phase in group['stages'] for aid in phase if aid in entering]
            label = label and jid == controller
        elif manual:
            stops, yields, basis = manual['stops'], manual['yields'], manual['basis']
        elif j['hold']:
            basis = j['hold']
        elif obs.get('all_way'):
            basis = 'all bars'
            stops = entering
        else:
            basis = 'line and priority' if lines else 'estimated priority'
            stops = infer(arms, lines)
        assert set(stops + yields) <= set(entering), (jid, stops, yields, entering)
        assert set(xy) <= {a['id'] for a in arms}
        # Preserve positions of observed paint. Do not invent stop bars at
        # unsigned residential lanes merely because a control was estimated.
        bars = sorted(set(signals + [s for s in stops if s in lines]))
        result[jid] = {
            'controller': controller, 'signals': signals, 'stops': stops, 'yields': yields,
            'bars': bars, 'crossings': xy, 'parallel': obs.get('parallel', []),
            'stations': obs.get('stations', {}), 'label': label,
            'all_way': len(stops) >= 3 and set(stops) == set(entering),
            'basis': basis, 'unresolved_lines': sorted(set(obs.get('line', [])) - set(bars+yields)),
        }
    return result


def main():
    network = json.loads((OUT / 'network/junctions.json').read_bytes())
    decisions = build(network, json.loads(EVIDENCE.read_bytes()))
    (OUT / 'controls.json').write_text(json.dumps(decisions, indent=1, sort_keys=True))
    print(Counter(d['basis'] for d in decisions.values()))
    print({k: sum(len(d[k]) for d in decisions.values())
           for k in ['signals','stops','yields','crossings','bars','unresolved_lines']})
    print('name sites', sum(d['label'] for d in decisions.values()))


if __name__ == '__main__':
    main()
