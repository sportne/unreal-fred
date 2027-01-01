"""Apply the remaining R19 finishes to a study seeded from 5be9e528."""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial


def check(u):
    """Read back the study from disk through the same graph validator as R12."""
    sys.path.insert(0, str(trial.HERE.parent))
    from buildings.runtime import ue_palette
    from buildings.wolfe import ue_assets
    import fronts, last, paving
    ue_assets.DEST = '/Game/R12'
    ue_assets.TAG = 'Rehearsal9'
    mat = ue_palette._master(ue_assets, False)
    assert u.EditorAssetLibrary.get_metadata_tag(mat, 'R19Fronts')
    assert mat.get_path_name().split('.')[0] == fronts.PALETTE
    node = u.MaterialEditingLibrary.get_material_property_input_node(
        mat, u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert node.get_editor_property('code').replace('\r\n', '\n') == last.shader()
    for path in fronts.base.SIDING:
        parent = u.load_asset(path).get_editor_property('parent')
        assert parent.get_editor_property('used_with_instanced_static_meshes')
    assert u.load_asset(last.ue_shore.POOL).get_num_triangles(0) == 29390
    paving.apply(u, verify=True)


def execute(u):
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert __debug__ and project == trial.SANDBOX
    assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower().split()
    import fronts, paving, last
    steps = dict(walls=fronts.apply, instanced=fronts.instanced, streets=paving.apply, windows=last.glass,
                 join=last.bank, nosings=fronts.edges, check=check)
    for step in os.environ['FRED_R19'].split('_'):
        steps[step](u)
        u.log('R19 completed '+step)


if os.environ.get('FRED_R19'):
    import unreal
    execute(unreal)
elif __name__=='__main__':
    if sys.argv[1:] == ['prepare']:
        import fronts, paving, last
        fronts.prepare()
        paving.prepare()
        last.prepare()
    else:
        tag = sys.argv[1] if len(sys.argv)>1 else 'walls_instanced_streets_windows_join_nosings'
        assert tag.isidentifier() and tag.isascii()
        log = trial.launch(tag, ['-run=PythonScript', '-script='+str(Path(__file__).resolve()),
                                '-AllowCommandletRendering','-RenderOffscreen','-d3d11'])
        assert all('R19 completed '+step in log for step in tag.split('_'))
