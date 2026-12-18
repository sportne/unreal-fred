"""Build a checked, offline WilliamPilot preview from a pinned manifest."""
import argparse
import re
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit
from art_stage import FILES, ROOT, WORK, bodies, copy_scene, digest, hashes, intersections, metadata, pilot
from assembly import read, require, sha, stamp, write_new
from preflight import audit, source_flags
from trial import changed, signatures

EFFICIENCY = WORK/'efficiency'
PLACEMENT = r'VGIN:[0-9]+/[A-Za-z0-9_-]+'


def checked_path(value):
    rel = Path(value)
    path = ROOT/rel
    require(not rel.is_absolute() and path.is_relative_to(ROOT) and path.resolve()==path, value)
    return path


def pinned_sha(value):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-fA-F]{64}',value), 'Invalid SHA-256 pin')
    return value.lower()


def pinned_file(record):
    path = checked_path(record['path'])
    expected = pinned_sha(record['sha256'])
    require(path.is_file() and sha(path)==expected, f'Input SHA-256 mismatch: {path}')
    return path, expected


def pinned_scene(record):
    path = checked_path(record['path'])
    expected = {name:pinned_sha(value) for name,value in record['files'].items()}
    require(set(expected)==set(FILES), f'Incomplete scene file pins: {path}')
    require(all((path/name).resolve()==path/name for name in FILES), f'Indirect scene file: {path}')
    require(hashes(path)==expected, f'Input scene SHA-256 mismatch: {path}')
    return path, expected


def receipt_file(path, expected=None):
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=expected or sha(path))


def snapshot(path):
    data = pilot.transfer(path)
    return data, metadata(), {pid:digest(obj) for pid,obj in bodies().items()}


def verify_candidate(base, candidate, placements):
    before, old_meta, old_mesh = base
    data, meta, mesh = candidate
    require(meta==old_meta and mesh.keys()==old_mesh.keys(), 'Changed object metadata or placement identities')
    require(changed(old_mesh,mesh)==placements, 'Unexpected source mesh changes')
    parents = sorted({pid.split('/')[0] for pid in placements})
    prior, current = signatures(before), signatures(data)
    require(prior.keys()==current.keys() and changed(prior,current)==parents, 'Unexpected transfer parent changes')
    require(data['instances']==before['instances'], 'Changed transfer instances')
    require(all(data['materials'].get(k)==v for k,v in before['materials'].items()), 'Changed baseline material definitions')
    return parents


def audit_stage(data, before, owners, parents, grade, grade_sha, baseline_flags):
    prior = audit(before,owners,grade,grade_sha)
    result = audit(data,owners,grade,grade_sha)
    flags = source_flags(owners)
    contacts, old_contacts = result['contacts'], prior['contacts']
    return dict(result, staged_parents=parents, transfer=stamp(data), baseline=stamp(before),
                baseline_errors=prior['errors'], source_flags=flags, baseline_source_flags=baseline_flags,
                new_source_flags={pid:rows for pid,rows in flags.items()
                                  if pid.split('/')[0] in parents or baseline_flags.get(pid)!=rows},
                baseline_topology=prior['topology'], baseline_contacts=old_contacts,
                added_contacts=sorted(contacts.keys()-old_contacts.keys()),
                lost_contacts=sorted(old_contacts.keys()-contacts.keys()),
                changed_contacts=sorted(k for k in contacts.keys() & old_contacts.keys()
                                        if contacts[k]!=old_contacts[k]))


def stage_candidate(work, work_hash, merged, base, placements, owners, grade, grade_sha, baseline_flags):
    with tempfile.TemporaryDirectory(dir=pilot.WORK) as directory:
        scratch = Path(directory)/'candidate'
        copy_scene(work,scratch)
        require(hashes(scratch)==work_hash==hashes(work), 'Candidate changed during staging')
        candidate = snapshot(scratch)
        data = candidate[0]
        parents = verify_candidate(base,candidate,placements)
        require(pilot.transfer(scratch)==data, 'Reopening changed staged transfer')
        result = audit_stage(data,base[0],owners,parents,grade,grade_sha,baseline_flags)
        copy_scene(scratch,merged)
    require(hashes(merged)==work_hash, 'Staged scene differs from reviewed copy')
    return data, parents, result


def run(manifest, workspace):
    require(bpy.app.version[:2]==(5,2) and bpy.app.background,'Background Blender 5.2 required')
    manifest_sha = sha(manifest)
    doc = read(manifest)
    label, inputs = doc['label'], doc['inputs']
    require(doc['schema']==1 and re.fullmatch(r'[A-Za-z0-9]+',label), 'Invalid manifest version or label')
    require(re.fullmatch(r'[A-Za-z0-9_-]+',workspace), 'Invalid workspace')
    out = EFFICIENCY/workspace/'runs'/label
    require(out.resolve()==out and not out.exists(), f'Use a fresh run label: {out}')
    source, source_hash = pinned_scene(inputs['scene'])
    transfer, transfer_sha = pinned_file(inputs['baseline_transfer'])
    grade, grade_sha = pinned_file(inputs['grade'])
    registry, _ = pinned_file(inputs['context_registry'])
    description, desc_sha = pinned_file(inputs['description'])
    manual = inputs.get('working_copy')
    captures = doc.get('captures',[])
    names = [row['name'] for row in captures]
    require(len(set(names))==len(names) and all(re.fullmatch(r'[A-Za-z0-9_-]+',name) for name in names),
            'Invalid or duplicate capture set name')
    for row in captures:
        cameras, _ = pinned_file(row['cameras'])
        require(cameras.is_relative_to(ROOT/'Saved'), 'Use a camera file under Saved')

    context = read(registry)
    require(context['source']==transfer_sha, 'Baseline transfer differs from installed Context registry')
    installed = set(context['changed'])
    require(installed and installed=={pid.split('/')[0] for pid in context['parts']},
            'Context parent list mismatch')
    placements = sorted(doc['changed_placements'])
    assigned = read(description)['buildings']
    described = [row['id'] for row in assigned]
    require(placements and len(described)==len(set(described)) and
            all(re.fullmatch(PLACEMENT,pid) for pid in described) and
            sorted(row['id'] for row in assigned if not row.get('hold'))==placements,
            'Manifest placement list differs from active description')
    owners = installed | {pid.split('/')[0] for pid in placements}
    held = sorted(doc.get('held_foundation',[]))

    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=pilot.WORK) as directory:
        scratch = Path(directory)/'baseline'
        copy_scene(source,scratch)
        require(hashes(scratch)==source_hash, 'Baseline file changed during copy')
        base = snapshot(scratch)
        require(stamp(base[0])==transfer_sha, 'Baseline scene differs from pinned transfer')
        require(set(described)<=base[2].keys(), 'Unknown placement in description')
        baseline_flags = source_flags(owners)

    if manual:
        work, work_hash = pinned_scene(manual)
        fit_report = None
    else:
        fit_report = fit.run(source,source_hash[pilot.SCENE],description,desc_sha,label,False,
                             out=out/'fit',grade=grade,expect_grade=grade_sha)
        work, work_hash = out/'fit/work', fit_report['merged']

    require(all(work_hash[k]==source_hash[k] for k in FILES if k!=pilot.SCENE), 'Changed source registry')
    stage = out/'stage'
    merged = stage/'merged'
    data, parents, result = stage_candidate(work,work_hash,merged,base,placements,owners,grade,grade_sha,baseline_flags)
    require(not fit_report or fit_report['export']==stamp(data), 'Fit export differs from staged scene')
    preflight = out/'preflight.json'
    write_new(preflight,result)
    require(not result['new_source_flags'], f'New source flags in {preflight}')
    misses = fit.foundation_misses(data,result['errors'])
    require(misses==held==fit.foundation_misses(base[0],result['baseline_errors']),
            f'Unreviewed foundation findings in {preflight}')
    write_new(stage/'current.json',data)
    stage_report = stage/'report.json'
    write_new(stage_report,dict(before=source_hash,merged=work_hash,baseline=transfer_sha,
                               export=stamp(data),changed=dict(objects=parents,placements=placements),
                               repeat_equal=True,checks=intersections(data,set(parents)),
                               blender=bpy.app.version_string,mode='manual' if manual else 'fit',
                               manifest=receipt_file(manifest,manifest_sha)))

    require(pinned_scene(inputs['scene'])==(source,source_hash), 'Baseline scene changed')
    for name in ('baseline_transfer','grade','context_registry','description'):
        pinned_file(inputs[name])
    if manual:
        pinned_scene(manual)
    for row in captures:
        pinned_file(row['cameras'])
    require(sha(manifest)==manifest_sha and hashes(merged)==work_hash, 'Manifest or staged files changed')
    stage_transfer = receipt_file(stage/'current.json')
    require(stage_transfer['sha256']==stamp(data), 'Staged transfer SHA-256 mismatch')
    handoff = out/'handoff.json'
    receipt = dict(schema=1,label=label,status='foundation-hold' if held else 'structural-pass',
                   manifest=receipt_file(manifest,manifest_sha),transfer=stage_transfer,
                   staged_parents=parents,context_parents=sorted(owners),captures=captures,
                   preflight=receipt_file(preflight),stage_report=receipt_file(stage_report))
    if fit_report:
        receipt['fit_report'] = receipt_file(out/'fit/report.json')
    write_new(handoff,receipt)
    print(handoff, stage_transfer['sha256'], parents)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',help='Repository-relative manifest path')
    parser.add_argument('--workspace',default='batch02',help='Folder name under Saved/phase4b/efficiency')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(checked_path(args.manifest),args.workspace)
