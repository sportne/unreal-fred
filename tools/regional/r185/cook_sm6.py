"""Build the experimental two-map game in a fresh Saved/R185SM6 directory.

Run with python -B tools/regional/r185/cook_sm6.py from the reviewed DX11
checkout. Requires the matching native editor plugins to have been built.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from baseline import package

stage = package.stage
ROOT = stage.REPO / "Saved/R185SM6"
PROJECT = ROOT / "Project"
OUTPUT = ROOT / "Stage"
NAME = "Fredericksburg.uproject"
RECEIPT = ROOT / "verification.json"


def experimental_config(source):
    settings = {
        "[/Script/WindowsTargetPlatform.WindowsTargetSettings]": [
            "!D3D12TargetedShaderFormats=ClearArray",
            "+D3D12TargetedShaderFormats=PCD3D_SM6",
            "bEnableDistanceFields=True",
            "RayTracingMode=Full",
        ],
        "[/Script/Engine.RendererSettings]": [
            "r.GenerateMeshDistanceFields=True",
            "r.DistanceFields.SupportEvenIfHardwareRayTracingSupported=1",
            "r.SkinCache.CompileShaders=True",
            "r.RayTracing=True",
            "r.Lumen.Supported=1",
            "r.Shadow.Virtual.ProjectEnabled=1",
            "r.Shadow.Virtual.NonNanite.ProjectEnabled=1",
            "r.Shadow.Classic.ProjectEnabled=1",
        ],
    }
    for section, extra in settings.items():
        if source.count(section) != 1:
            raise ValueError(f"Unexpected settings section {section}")
        source = source.replace(section, "\n".join([section, *extra]))
    return source


def prepare():
    if ROOT.resolve() != ROOT or not __debug__:
        raise RuntimeError("Use a plain Saved directory and unoptimized Python")
    ROOT.mkdir()
    PROJECT.mkdir()
    project = PROJECT / NAME
    shutil.copy2(stage.REPO / NAME, project)
    # Content/RegionalVegetation/Intermediate contains shipped tree levels.
    # Exclude only the generated Intermediate directory of each native plugin.
    for folder in ("Config", "Build", "Content", "Intermediate/Source"):
        shutil.copytree(stage.REPO / folder, PROJECT / folder)
    shutil.copytree(stage.REPO / "Binaries", PROJECT / "Binaries",
                    ignore=shutil.ignore_patterns("*.pdb", "*.lib", "*.exp"))
    for plugin in (stage.REPO / "Plugins").glob("*/*.uplugin"):
        folder = plugin.parent
        shutil.copytree(folder, PROJECT / "Plugins" / folder.name,
                        ignore=lambda path, names: ["Intermediate"] if Path(path) == folder else [])
    config = PROJECT / stage.CONFIG
    config.write_text(experimental_config(config.read_text(encoding="utf-8-sig")), encoding="utf-8")


def check_inputs():
    config = (stage.REPO / stage.CONFIG).read_text(encoding="utf-8-sig")
    if (PROJECT / stage.CONFIG).read_text(encoding="utf-8-sig") != experimental_config(config):
        raise ValueError("Unexpected experimental renderer settings")
    original = stage.inventory(stage.REPO)
    scratch = stage.inventory(PROJECT)
    scratch[stage.CONFIG] = original[stage.CONFIG]
    if scratch != original:
        raise ValueError("Source project and scratch inputs differ outside DefaultEngine.ini")
    check_plugins()


def plugin_inputs(project):
    files = {}
    for plugin in (project / "Plugins").glob("*/*.uplugin"):
        files[plugin.relative_to(project).as_posix()] = stage.sha(plugin)
        for name in ("Source", "Config", "Content", "Shaders"):
            path = plugin.parent / name
            if path.is_dir():
                files[path.relative_to(project).as_posix()] = stage.inventory(path, True)
    return files


def check_plugins():
    if plugin_inputs(stage.REPO) != plugin_inputs(PROJECT):
        raise ValueError("Native plugin inputs differ from checkout")


def cook():
    check_inputs()
    cmd = stage.playtest_command(PROJECT / NAME, f"{package.MAIN}+{package.CITY}", separate=OUTPUT)
    cmd.extend(["-build", "-UbtArgs=-NoUBA -WaitMutex"])
    with (ROOT / "cook.log").open("wb") as log:
        subprocess.run(cmd, cwd=PROJECT, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
                       stdout=log, stderr=subprocess.STDOUT)
    publish()


def check_log(log):
    issues = re.findall(
        r"^.*(?:Warning:|Error:|Missing package|Failed to find|Can.t find file|"
        r"Couldn.t find file|Could not find package|dependency on package .* which does not exist).*$",
        log, re.I | re.M)
    if issues or "BUILD SUCCESSFUL" not in log:
        raise ValueError(f"Check the complete UAT log for errors or incomplete cook: {issues[:4]}")


def check_shaders(cooked):
    archives = {}
    for fmt in ("PCD3D_SM5", "PCD3D_SM6"):
        for library in ("Global", "Fredericksburg"):
            path = cooked / "Content" / f"ShaderArchive-{library}-{fmt}-{fmt}.ushaderbytecode"
            if not path.stat().st_size:
                raise ValueError(f"Missing shader bytecode: {path}")
            archives[path.name] = stage.sha(path)
    stats = (cooked / "Metadata/ShaderTypeStats-PCD3D_SM6.csv").read_text()
    for shader in ("VirtualShadowMap", "Lumen", "RayGen", "DistanceField"):
        if shader not in stats:
            raise ValueError(f"Missing SM6 shader family: {shader}")
    return archives


def publish():
    """Seal once, after checking both source identity and the staged container."""
    if not __debug__:
        raise RuntimeError("The package audit requires unoptimized Python")
    check_log((ROOT / "cook.log").read_text(errors="replace"))
    check_inputs()
    archives = check_shaders(PROJECT / "Saved/Cooked/Windows/Fredericksburg")
    contents = package.check_contents(package.latest(PROJECT), package.listing(OUTPUT))
    windows = OUTPUT / "Windows"
    package.playtest.game_command(windows)
    receipt = dict(**contents, shaders=archives, package=stage.digest(stage.inventory(windows, True)),
                   sources=package.playtest.city_inputs(PROJECT / NAME)["sources"])
    with RECEIPT.open("x") as f:
        json.dump(receipt, f, indent=2)
    print(json.dumps(receipt))


def verify():
    """Return the Windows game directory only if it still matches the audited build."""
    windows = OUTPUT / "Windows"
    if not __debug__ or stage.digest(stage.inventory(windows, True)) != stage.read(RECEIPT)["package"]:
        raise ValueError("Experimental game no longer matches its audit")
    return windows


if __name__ == "__main__":
    prepare()
    cook()
