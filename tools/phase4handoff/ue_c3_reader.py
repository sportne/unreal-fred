"""Read-only preflight shared by desktop Python and the C3 Unreal importer.
Stream one geographic owner at a time. Never use files in Saved as the C1 or C2 registry.
"""
from pathlib import Path
import hashlib
import json
import re
from struct import Struct

ROOT = Path(__file__).resolve().parents[2]
P = ROOT/'Saved/phase4c/c3'
OUT = P/'ue'
TEMPLATE = '/Game/World/C2/L_Downtown'
BASE = '/Game/World/C3'
MAP = BASE+'/L_Fredericksburg'
DISK = ROOT/'Content/World/C3'
REG = Path(__file__).with_name('ue_c3_registry.json')
C2 = Path(__file__).with_name('ue_c2_registry.json')
C1 = Path(__file__).with_name('ue_pilot_registry.json')
C2_PIN = '143728229cb99715ca7a050bbbb9d75ab9e8f56f94ef114d1ec8cb4c9c69e358'
FLOAT = Struct('<f')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def files(root):
    return {f.relative_to(root).as_posix():sha(f) for f in root.rglob('*') if f.is_file()}


def existing():
    if not __debug__:
        raise RuntimeError('Enable Python assertions for checked imports')
    assert sha(C2)==C2_PIN, 'Review the changed C2 registry before integrating'
    pilot,ring = read(C1),read(C2)
    assert sha(C1)==ring['template_registry_sha256']
    assert ring['level']==TEMPLATE
    for reg,folder in [(pilot,'WilliamPilot'),(ring,'C2')]:
        base = ROOT/'Content/World'/folder
        assert files(base)==reg['packages'],folder
    ids = set()
    for reg in (pilot,ring):
        for kind in ('entries','children','retired'):
            assert ids.isdisjoint(reg[kind])
            ids.update(reg[kind])
    return pilot,ring,ids


def group_pivot(tag):
    assert re.fullmatch(r'C3[0-9]{2}',tag),tag
    n = int(tag[2:])
    if n==99:
        return [0,0,0]
    assert 0<=n<36
    return [(n%6-3)*2000+1000,(n//6-3)*2000+1000,0]


def geometry(stage):
    assert re.fullmatch('[a-zA-Z0-9_]+',stage)
    root = P/'geo'/stage
    manifest = read(root/'manifest.json')
    pilot,ring,reserved = existing()
    assert manifest['published_ring_sha256']==ring['source']
    assert manifest['published_pilot_sha256']==pilot['source']
    groups = {}
    for name,entry in sorted(manifest['tiles'].items()):
        assert re.fullmatch(r'T_C3[0-9]{2}\.json',name)
        tag = name[2:-5]
        source = root/'tiles'/name
        assert sha(source)==entry['sha256'],source
        tile = read(source)
        assert tile['tile']==tag and group_pivot(tag)==entry['pivot']==tile['pivot']
        owners = {}
        for m in tile['meshes']:
            for o in m['objects']:
                oid = o['id']
                assert oid not in reserved and o['face_count']>0,oid
                reserved.add(oid)
                owners[oid] = (m['kind'],m['collision'])
        assert len(owners)==entry['objects']
        groups[tag] = owners
    return groups


def rounded(cm):
    """UE editable mesh positions are float32 in local centimetres."""
    return FLOAT.unpack(FLOAT.pack(cm))[0]


def policy(tag,doc,owners):
    """Validate C0-v1 exported batches against the independent geography ownership table."""
    assert doc['schema']=='c0-v1' and not doc['missing']
    instances = {i['id']:i for i in doc['instances']}
    assert len(instances)==len(doc['instances'])==len(doc['meshes'])
    seen = set()
    for m in doc['meshes']:
        key = m['name']
        rec = instances[key]
        assert rec['mesh']==key==rec['name'] and rec['yaw']==0
        assert rec['position']==group_pivot(tag),key
        assert len(m['materials'])==1 and re.fullmatch('SM_WP_'+tag+'_[a-zA-Z0-9_]+',key)
        assert m['visible']==(m['kind']!='barrier')
        for obj in m['objects']:
            oid = obj['id']
            assert oid not in seen and (m['kind'],m['collision'])==owners[oid],oid
            seen.add(oid)
    assert seen==set(owners),tag


def staged(label,digest):
    assert re.fullmatch('[a-zA-Z0-9_]+',label) and re.fullmatch('[a-f0-9]{64}',digest)
    root = P/'blender/checks'/label
    path = root/'manifest.json'
    assert sha(path)==digest
    record = read(path)
    phase = record['phase']
    assert re.fullmatch('[a-zA-Z0-9_]+',phase)
    source = P/'geo'/phase/'manifest.json'
    assert record['source_sha256']==sha(source)
    tiles = read(source)['tiles']
    owners = geometry(phase)
    assert set(record['groups'])<=set(owners)
    if not record['sample']:
        assert record['groups'].keys()==owners.keys()
    for tag,v in record['groups'].items():
        assert v['tile']==tag and v['phase']==phase and v['pivot']==group_pivot(tag)
        assert v['source_sha256']==tiles['T_'+tag+'.json']['sha256']
        assert v['ids']==len(owners[tag])
        assert sha(root/tag/'publish/current.json')==v['transfer_sha256']
    return root,record,owners


def group(folder,entry,owners):
    tag = entry['tile']
    path = folder/'current.json'
    assert sha(path)==entry['transfer_sha256']
    doc = read(path)
    assert doc['inputs']=={tag:entry['source_sha256']}
    policy(tag,doc,owners)
    idx = read(folder/'index/dependencies.json')
    assert idx['transfer_sha256']==entry['transfer_sha256']==sha(path)
    assert set(idx['objects'])==set(owners) and idx['instances']=={i['id']:i for i in doc['instances']}
    assert len(doc['meshes'])==len(idx['meshes'])==entry['batches']
    assert sum(len(m['faces']) for m in doc['meshes'])==entry['triangles']
    for m in doc['meshes']:
        item = idx['meshes'][m['name']]
        sig = item['sha256']
        assert re.fullmatch('[0-9a-f]{64}',sig)
        batch = folder/'batches'/(sig+'.json')
        assert sha(batch)==sig and read(batch)==m
    return doc,idx


if __name__=='__main__':
    import sys
    records = geometry(sys.argv[1])
    print('Verified',len(records),'groups with',sum(map(len,records.values())),'owners and unchanged C1/C2')
