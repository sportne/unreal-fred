"""Validate reviewed C3 division evidence before reading any production geometry."""
import hashlib
import json
import re


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def approved(geo,folder):
    manifest=json.loads(geo.read_bytes())
    handoff=folder/'handoff.json'
    pin=digest(handoff)
    doc=json.loads(handoff.read_bytes())
    owners=doc['exports']
    if not (doc['phase']=='final' and doc['testing_only'] is False and
            doc['manifest_sha256']==digest(geo) and owners and
            owners.keys()==doc['sources'].keys()==doc['checks'].keys()):
        raise ValueError('Incomplete, test-only or stale final C3 handoff')
    for oid,h in owners.items():
        tile=doc['checks'][oid]['tile']
        if not (re.fullmatch(r'VGIN:[0-9]+',oid) and re.fullmatch(r'T_C3[0-9]{2}',tile)):
            raise ValueError('Invalid C3 review ID or tile')
        path=folder/(oid[5:]+'.json')
        plan=json.loads(path.read_bytes())
        expected=manifest['tiles'][tile+'.json']['sha256']
        if not (digest(path)==h and plan['id']==oid and
                expected==doc['sources'][oid]==plan['source_sha256']):
            raise ValueError('Stale division evidence '+oid)
    if pin!=digest(handoff):
        raise ValueError('Approval changed during verification')
    return owners,pin
