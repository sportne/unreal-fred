"""Offline tests of plan selection, baked gravel addresses and SM5 code."""
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region_ground as g

np, sh = g.offline()


class RegionGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.yards = g.plans()
        cls.slots = g.overrides()

    def test_selection(self):
        self.assertEqual(len(self.yards), 86)
        omitted = {"IV_Service", "ED_Canal", "HM_Summit", "HQ_Drive",
                   "HR_Lanes", "HS_Diamond", "HS_Mound"}
        self.assertTrue(omitted.isdisjoint(self.yards))
        self.assertEqual(len(self.slots), 61)
        self.assertTrue(all(path.startswith(g.CITY+"SM_X") and "_Surface00_" in path
                            and slot == {g.d.STONE: g.INSTANCE} for path, slot in self.slots.items()))
        inventory = g.trial.OUT / "region_inventory.json"
        if inventory.exists():
            graph = json.loads(inventory.read_bytes())["graph"]
            for mesh in self.slots:
                self.assertIn(g.d.STONE, graph[mesh])

    def test_addresses(self):
        from PIL import Image
        atlas = g.bake(self.yards)
        if g.source(g.WEAR).exists():
            with Image.open(g.source(g.WEAR)) as image:
                np.testing.assert_array_equal(np.asarray(image), atlas)
        table = atlas[:768:4, :768:4]
        np.testing.assert_array_equal(table.repeat(4, 0).repeat(4, 1), atlas[:768, :768])
        pages = {}
        addresses = set()
        for j, i in zip(*np.nonzero(table[:,:,2])):
            u, v = np.rint(table[j,i,:2]/8).astype(int)
            self.assertTrue(u >= 12 or v >= 12)
            self.assertNotIn((u,v), addresses)
            addresses.add((u,v))
            pages[i,j] = atlas[v*64:v*64+64, u*64:u*64+64]
        self.assertEqual(len(pages), 681)
        for (i,j), page in pages.items():
            if (i+1,j) in pages:
                np.testing.assert_array_equal(page[:,56:], pages[i+1,j][:,:8])
            if (i,j+1) in pages:
                np.testing.assert_array_equal(page[56:], pages[i,j+1][:8])
        for key, pose in {**g.CAMERAS, **g.d.CAMERAS}.items():
            x, y = np.array(pose.split()[:2], float)/100
            local = np.array([2*x-y, -x-2*y])/np.sqrt(5)
            page = tuple(np.floor(local/28).astype(int)+96)
            if key in ("EastJoin", "TowpathBank"):
                self.assertNotIn(page, pages)
                continue
            cell = f"SM_X{100+int(x//250)}Y{100+int(y//250)}_"
            self.assertTrue(any(cell in path for path in self.slots))
            a, b = np.floor((local % 28)*2).astype(int) + 4
            self.assertGreater(pages[page][b,a,0], 150)

    def test_guard(self):
        flags = "-run=PythonScript -AllowCommandletRendering"
        for path, args in ((g.trial.ROOT, flags), (g.trial.SANDBOX, "-game"),
                           (g.trial.SANDBOX, flags+" -nullrhi")):
            api = SimpleNamespace(get_command_line=lambda: args, project_dir=lambda: path,
                                  convert_relative_path_to_full=str)
            with self.assertRaises(RuntimeError):
                g.apply(SimpleNamespace(Paths=api, SystemLibrary=api))

    def test_sm5(self):
        tools = sorted(Path("C:/Program Files (x86)/Windows Kits/10/bin").glob("*/x64/fxc.exe"))
        if not tools:
            self.skipTest("Missing Windows SDK")
        header = """
Texture2D Wear, Chips;
SamplerState WearSampler, ChipsSampler;
#define Texture2DSampleLevel(T,S,U,L) T.SampleLevel(S,U,L)
#define Texture2DSample(T,S,U) T.Sample(S,U)
float3 main(float3 Stock:TEXCOORD0, float3 Place:TEXCOORD1) : SV_Target {
"""
        g.OUT.mkdir(exist_ok=True, parents=True)
        for code in (g.COLOR, g.RELIEF):
            (g.OUT/"test.hlsl").write_text(header + code + "\n}")
            subprocess.run([tools[-1], "/nologo", "/WX", "/T", "ps_5_0", "/O3", "/Fc", "ps.asm",
                            "/Fo", "ps.bin", "test.hlsl"], cwd=g.OUT, check=True, stdout=subprocess.DEVNULL)
            print((g.OUT/"ps.asm").read_text().splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
