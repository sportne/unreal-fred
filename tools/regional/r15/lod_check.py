"""Read-only UE check of three saved R15 meshes including a lost far section.

Run via -AllowCommandletRendering -RenderOffscreen -d3d11 -run=PythonScript.
Set FRED_R15_LOD_VARIANT as for lod_run.py. Reports surviving
corner evidence per rendered material. Newly placed vertices and positions
shared by several materials cannot independently identify the source slot.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def evidence(near, far):
    """Identify material shifts when disappearing sections leave gaps."""
    owners = defaultdict(set)
    for slot, points in near.items():
        for point in points:
            owners[point].add(slot)
    results, suspect = {}, []
    for slot, points in far.items():
        votes = Counter(next(iter(owners[p])) for p in points if p in owners and len(owners[p]) == 1)
        other = max((n for k, n in votes.items() if k != slot), default=0)
        if other >= 3 and other > votes[slot]:
            suspect.append(slot)
        results[slot] = dict(distinct_points=len(points), unambiguous_matches=dict(votes))
    return results, suspect


def geometry(sm, level):
    import unreal as u
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    read = u.GeometryScriptMeshReadLOD()
    read.set_editor_property("lod_type", u.GeometryScriptLODType.RENDER_DATA)
    read.set_editor_property("lod_index", level)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    assert dm.get_triangle_count() == sm.get_num_triangles(level)
    mapping = [editor.get_lod_material_slot(sm, level, i) for i in range(sm.get_num_sections(level))]
    assert len(set(mapping)) == len(mapping)
    assert all(0 <= i < sm.get_num_sections(0) for i in mapping)
    # StaticMeshLODResourcesToDynamicMesh.cpp writes SectionIdx to the
    # triangle group and Section.MaterialIndex to the material ID. Render
    # material IDs can skip an unused slot even when sections are dense.
    slots = set(mapping)
    points = defaultdict(set)
    for i in range(dm.get_triangle_count()):
        slot, valid = dm.get_triangle_material_id(i)
        assert valid and slot in slots, (sm.get_name(), level, i, slot, mapping)
        valid, *xyz = dm.get_triangle_positions(i)
        assert valid
        points[slot].update(p.to_tuple() for p in xyz)
    assert set(points) == slots, (sm.get_name(), level, sorted(points), mapping)
    return points


def main():
    import unreal as u
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.dont_write_bytecode = True
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    import lod
    from lod_run import ROOT, DEST, sha, trial

    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    variant, folder = trial()
    rows = {}
    for file in sorted(folder.glob("SM_*_Building??_*.json")):
        result = json.loads(file.read_bytes())["result"]
        if result["far"]:
            rows[file.stem] = result
    lost = next(key for key, row in rows.items() if row["far"]["sections"] < row["near"]["sections"])
    sample = [lost, *[key for key in rows if key != lost][:2]]
    assert len(sample) == 3
    reports = {name: {} for name, _, _ in lod.PROFILES[variant]}
    for key in sample:
        receipt = json.loads((folder / f"{key}.json").read_bytes())
        assert sha(ROOT / "Content" / DEST[6:] / f"{key}.uasset") == receipt["after"]
        sm = u.load_asset(DEST + key)
        lod.verify(sm, rows[key], variant)
        near = geometry(sm, 0)
        for level, (name, report) in enumerate(reports.items(), 1):
            reduced = geometry(sm, level)
            results, suspect = evidence(near, reduced)
            missing = sorted(near.keys() - reduced.keys())
            report[key] = dict(materials=rows[key]["near"]["materials"], missing=missing,
                               suspect=suspect, evidence=results)
            u.log(f"R15{variant} {key} {name} dropped={missing} suspect={suspect}")
    for name, report in reports.items():
        path = folder / ("material_check.json" if name == "far" else f"material_check_{name}.json")
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    assert all(not r["suspect"] for report in reports.values() for r in report.values()), (
        "Investigate material assignment")


if __name__ == "__main__":
    main()
