"""Offline checks for R19E. No Unreal import or writes to project content."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __package__:
    from . import last
    from . import ue_glass as glass
else:
    import last
    import ue_glass as glass


class GlassStudy(unittest.TestCase):
    def test_scope(self):
        path, = glass.targets()
        self.assertEqual(path, "/Game/R12/M_Palette_f89342a41022")
        content = glass.r16.ROOT / "Content"
        src = (content / (path.removeprefix("/Game/") + ".uasset")).read_bytes()
        self.assertEqual(sha256(src).hexdigest(), "74dc3a3594fcfbe82057b17e5a912f55e97507d42f72333b0a2c7d2a3ab05340")
        stock = glass.r16.glass("palette")
        self.assertIn(last.shader().encode(), src.replace(b"\r\n", b"\n"))
        self.assertEqual(last.shader().replace(last.DAYLIGHT, ""), stock)
        self.assertEqual(glass.shader().replace(glass.GAIN, ""), stock)
        for house in ("2311775", "2311729"):  # 719 and 711 Lee
            mesh, = (content / "R12").glob(f"SM_Arc_{house}_*.uasset")
            self.assertIn(path.encode(), mesh.read_bytes())

    def test_guard(self):
        flags = "-run=PythonScript -AllowCommandletRendering"
        for project, command in ((glass.r16.ROOT, flags), (glass.STUDY, flags + " -nullrhi"),
                                 (glass.STUDY, "-run=PythonScript"), (glass.STUDY, "-game")):
            api = SimpleNamespace(get_command_line=lambda: command, project_dir=lambda: project,
                                  convert_relative_path_to_full=str)
            fake = SimpleNamespace(SystemLibrary=api, Paths=api)
            with patch.dict(sys.modules, unreal=fake), self.assertRaises(RuntimeError):
                glass.apply()

    def test_sm5(self):
        sdk = Path("C:/Program Files (x86)/Windows Kits/10/bin")
        tools = sorted(sdk.glob("*/x64/fxc.exe"))
        if not tools:
            self.skipTest("No Windows SDK FXC installed")
        header = """
Texture2D Field;
SamplerState FieldSampler;
#define Texture2DSampleLevel(T,S,U,L) T.SampleLevel(S,U,L)
float3 Solar;
float Coverage;
float3 main(float3 Wall:TEXCOORD0, float3 Face:TEXCOORD1, float3 Eye:TEXCOORD2,
            float3 Paint:TEXCOORD3, float Finish:TEXCOORD4) : SV_Target {
"""
        with tempfile.TemporaryDirectory() as work:
            for code in (glass.r16.glass("palette"), glass.shader(), last.shader()):
                (Path(work) / "test.hlsl").write_text(header + code + "\n}")
                subprocess.run([tools[-1], "/nologo", "/WX", "/T", "ps_5_0", "/O3", "/Fc", "ps.asm",
                                "/Fo", "ps.bin", "test.hlsl"], cwd=work, check=True, stdout=subprocess.DEVNULL)
                asm = (Path(work) / "ps.asm").read_text()
                self.assertEqual(len(re.findall(r"^\s*sample_l(?:_indexable)?\b", asm, re.M)), 2)
                self.assertRegex(asm[:asm.index("sample_l")], r"\bif_[nz]+\b")
                print(asm.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
