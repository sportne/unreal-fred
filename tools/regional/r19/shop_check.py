"""Offline checks on the R19 Caroline display. Does not load UE."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
import unittest

if __package__:
    from . import shop
else:
    import shop


class Showroom(unittest.TestCase):
    def test_pilot(self):
        src = shop.r16.ROOT / "Content" / (shop.DISPLAY[6:] + ".uasset")
        self.assertEqual(sha256(src.read_bytes()).hexdigest(), shop.ORIGINAL)
        stock = shop.r16.glass("display")
        self.assertIn(stock.encode(), src.read_bytes().replace(b"\r\n", b"\n"))
        for key in ("Alley_South", *(f"Caroline_{i:02d}" for i in range(1, 6))):
            name = src.with_name("SM_3L_" + key + ".uasset")
            self.assertIn(b"/Game/MarketSquare/Exteriors_3L1/MI_3L_RetailDark", name.read_bytes())
        self.assertEqual(sorted(shop.shader().replace(shop.CASES, "").splitlines()),
                         sorted(stock.splitlines()))

    def test_texture(self):
        self.assertEqual(shop.prepare(), shop.prepare())
        from PIL import Image
        with Image.open(shop.SOURCE) as image:
            self.assertEqual(image.size, shop.SIZE)
            self.assertEqual(image.mode, "RGB")
            self.assertGreater(image.getextrema()[0][1], 200)

    def test_guard(self):
        flags = "-run=PythonScript -AllowCommandletRendering"
        for root, mode in ((shop.r16.ROOT, flags), (shop.STUDY, "-game"),
                           (shop.STUDY, flags + " -nullrhi")):
            api = SimpleNamespace(get_command_line=lambda: mode, project_dir=lambda: root,
                                  convert_relative_path_to_full=str)
            with self.assertRaises(RuntimeError):
                shop.apply(SimpleNamespace(Paths=api, SystemLibrary=api))

    def test_sm5(self):
        sdk = Path("C:/Program Files (x86)/Windows Kits/10/bin")
        tools = sorted(sdk.glob("*/x64/fxc.exe"))
        if not tools:
            self.skipTest("Missing Windows SDK")
        header = """
Texture2D Field, Showroom;
SamplerState FieldSampler, ShowroomSampler;
#define Texture2DSampleLevel(T,S,U,L) T.SampleLevel(S,U,L)
float3 Solar, ShopTint, SkyTint;
float Coverage;
float3 main(float3 Wall:TEXCOORD0, float3 Face:TEXCOORD1, float3 Eye:TEXCOORD2) : SV_Target {
"""
        work = shop.SOURCE.parent
        work.mkdir(exist_ok=True, parents=True)
        for code, count in [(shop.r16.glass("display"), 2), (shop.shader(), 3)]:
            (work / "test.hlsl").write_text(header + code + "\n}")
            subprocess.run([tools[-1], "/nologo", "/WX", "/T", "ps_5_0", "/O3", "/Fc", "ps.asm",
                            "/Fo", "ps.bin", "test.hlsl"], cwd=work, check=True, stdout=subprocess.DEVNULL)
            asm = (work / "ps.asm").read_text()
            self.assertEqual(len(re.findall(r"^\s*sample_l(?:_indexable)?\b", asm, re.M)), count)
            if count == 3:
                self.assertRegex(asm, r"\bif_[nz]+\b")
            print(asm.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
