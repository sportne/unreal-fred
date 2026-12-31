"""Check Pictometry decisions against the fitted R16 network without writing controls."""
import json

from inventory import EVIDENCE, OUT, build


def test_priority():
    if not __debug__:
        raise RuntimeError('Run the Pictometry checks with Python assertions enabled.')
    network = json.loads((OUT / 'network/junctions.json').read_bytes())
    evidence = json.loads(EVIDENCE.read_bytes())
    controls = build(network, evidence)
    junctions = {j['id']: j for j in network['junctions']}
    sites = {
        'J353707e': 'Charles St',  # S04
        'J353119s': 'Parcell St',  # S08
        'J353024e': 'Wolfe St',  # L02
        'J353181s': 'Dandridge St',  # L03
        'J353176s': 'Payne St',  # L04
        'J353161e': 'Mortimer Ave',  # L06
        'J353046s': 'Cornell St',  # L08
        'J353249s': 'Seacobeck St',  # L09
        'J353078s': 'Thornton St',  # L10
        'J353138s': 'Elmhurst Ave',  # L14
        'J353417s': 'Charles St',  # L15
        'J353073s': 'Charles St',  # L16
    }
    unchanged = {
        'J353029e': 'Princess Elizabeth St',  # L01
        'J353161s': 'Littlepage St',  # L05
        'J353167s': 'Rowe St',  # L07
        'J353206s': 'Madison St',  # L11
        'J353273e': 'Herndon St',  # L12
        'J353055e': 'Elmhurst Ave',  # L13
        'J353711e': 'Progress St',  # L17
    }
    # For each end of a Washington median link, remove only the internal STOP.
    medians = {
        'J353061s': ('353632e', ['353101s']),  # W03
        'J353136s': ('353632s', []),           # W04
        'J353048e': ('353048e', []),           # W10
        'J353048s': ('353048s', ['353234e']),  # W11
        'J353049e': ('353494e', ['353359s']),  # W12
        'J353052e': ('353494s', []),           # W13
    }
    for jid in sites.keys() | medians.keys():
        del evidence['decisions'][jid]
    inferred = build(network, evidence)
    # Check the road names independently of the stored endpoint IDs.
    for jid, street in (sites | unchanged).items():
        stops = [a['id'] for a in junctions[jid]['arms'] if a['incoming'] and a['name'] == street]
        assert len(stops) == 2, (jid, street)
        assert inferred[jid]['basis'] == 'estimated priority'
        if jid in unchanged:
            assert controls[jid]['stops'] == stops, (jid, street)
            continue
        assert len(inferred[jid]['stops']) == 2
        assert set(inferred[jid]['stops']).isdisjoint(stops)
        inferred[jid].update(stops=stops, basis='observed STOP')
    for jid, (internal, outer) in medians.items():
        assert inferred[jid]['basis'] == 'estimated priority'
        assert sorted(inferred[jid]['stops']) == sorted([internal] + outer), jid
        inferred[jid].update(stops=outer, basis='no median STOP seen')
    assert inferred == controls  # Including all paint, labels and signal groups.
    # S12. The same Charles corridor has priority at Bridgewater.
    assert controls['J353684s']['stops'] == ['353694s', '353842e']
    # W01–W02. Lewis exits at the west end of the median and enters at the east.
    for jid, incoming in [('J353248e', {'353248e', '353330s'}), ('J353283s', {'353329s'})]:
        assert {a['id'] for a in junctions[jid]['arms'] if a['incoming']} == incoming, jid
        assert controls[jid]['basis'] == 'estimated priority' and not controls[jid]['stops'], jid
    # W05–W07 remain uncertain.
    for jid, stops in [('J353061e', ['353439s']),
                       ('J353121e', ['353121e']), ('J353315s', ['353315s'])]:
        assert controls[jid]['basis'] == 'estimated priority' and controls[jid]['stops'] == stops, jid
    assert len(controls) == 382
    assert sum(len(c['stops']) for c in controls.values()) == 370
    assert sum(c['basis'] == 'estimated priority' for c in controls.values()) == 164


def test_connections():
    network = json.loads((OUT / 'network/junctions.json').read_bytes())
    controls = build(network, json.loads(EVIDENCE.read_bytes()))
    junctions = {j['id']: j for j in network['junctions']}
    # L18. Traffic enters Amaret at US 1 and leaves that block at Race.
    race, highway = 'J353699e', 'J353692s'
    assert controls[race]['basis'] == 'observed STOP'
    assert controls[race]['stops'] == ['353699e']
    assert controls[highway]['stops'] == ['353692s', '353854e']
    for jid, incoming in [(race, True), (highway, False)]:
        arm, = [a for a in junctions[jid]['arms'] if a['rcl'] == 626146]
        assert arm['one_way'] == 'B' and arm['direction'] == 'TF'
        assert arm['incoming'] == incoming and arm['outgoing'] != incoming
    arms = junctions[race]['arms']
    assert {a['id'] for a in arms if a['incoming']} == {'353699e', '626146s', '353784e'}
    assert {a['id'] for a in arms if a['outgoing']} == {'353699e', '353784e'}
    # Race at US 1 and Rocky Lane at both ends (S01/S10). Keep the
    # through roads' travel directions and omit side-street controls.
    through = {
        'J353697s': ({'353697s', '353708e'}, {'353697s', '353708e'}),
        'J354436s': ({'354436s', '354439e'}, {'354436s', '354439e'}),
        'J354524s': ({'354525e'}, {'354524s'}),
    }
    for jid, (enter, leave) in through.items():
        arms = junctions[jid]['arms']
        assert {a['id'] for a in arms if a['incoming']} == enter
        assert {a['id'] for a in arms if a['outgoing']} == leave
        assert controls[jid]['basis'] == 'no vehicle junction'
        assert not controls[jid]['label'] and not controls[jid]['stops']
    for jid in {*through, race, highway}:
        assert not any(controls[jid][k] for k in ('bars', 'crossings', 'signals', 'yields'))


if __name__ == '__main__':
    test_priority()
    test_connections()
    print('Pictometry approach checks passed.')
