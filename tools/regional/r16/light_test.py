"""Offline checks. Pass --sm5 to also compile the shader bodies with Windows SDK FXC."""

import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import light_plan as p
import light_pins as pins
import light_stock
import square_banners
import surface_plan
from light import Image, np, texture


def lamp(seconds):
    altitude = math.sin(math.tau * (seconds / 480 + 4 / 24)) * math.sqrt(.75)
    value = min(1, max(0, (.25 - altitude) / .28))
    return value * value * (3 - 2 * value)


class LightChecks(unittest.TestCase):
    def test_pins(self):
        approved = {k: str(i + 1) * 64 for i, k in enumerate(pins.PRE)}
        with patch.object(pins, "POST", approved):
            for k, original in pins.PRE.items():
                assert pins.matches(k, original, original)
                assert pins.matches(k, original, approved[k])
                assert not pins.matches(k, "old", approved[k])
                assert not pins.matches(k, original, "unknown")
                assert not pins.matches(k + "_other", original, approved[k])
        ledger = json.loads((p.ROOT / "tools/phase4a/published.json").read_bytes())
        for k in set(pins.PRE) - {pins.PALETTE}:
            assert pins.PRE[k] == ledger["packages"][pins.file(k).name]

    def test_scope(self):
        assert len(p.MASTERS) == 13 and len(p.INSTANCES) == 8
        assert set(pins.PRE) | set(light_stock.STOCK) == p.packages() - {p.TEXTURE}
        assert not p.packages().intersection(surface_plan.BINDINGS)
        assert all(pins.file(k).is_file() for k in p.packages() - {p.TEXTURE})
        assert p.TEXTURE.startswith("/Game/World/Regional/StreetFinish/")
        assert {path for path, role in p.MASTERS.items() if role == "palette"} == {pins.PALETTE}
        assert not any("M_Palette_" in path and "_ISM_" in path for path in p.packages())
        assert list(p.MASTERS.values()).count("pane") == 4
        assert list(p.MASTERS.values()).count("bulb") == 3
        assert list(p.MASTERS.values()).count("road") == 2

    def test_refresh(self):
        # Use distinct miniature package files. Do not rewrite real pins or reports.
        with tempfile.TemporaryDirectory(dir=p.OUT) as folder:
            work = Path(folder)
            target = work / "light_hashes.py"
            target.write_text("POST = {}")
            files = {}
            for i, path in enumerate(sorted(p.packages())):
                files[path] = work / str(i)
                files[path].write_text(path)
            hashes = {k: pins.digest(f) for k, f in files.items()}
            report = dict(inputs=p.inputs(), originals=pins.PRE, packages=hashes)
            apply, verify = work / "apply.json", work / "verify.json"
            apply.write_text(json.dumps(report))
            verify.write_text("{}")
            with patch.multiple(pins, OUT=work, __file__=str(work / "light_pins.py"), file=files.get):
                with self.assertRaises(RuntimeError):
                    pins.refresh()
                verify.write_text(json.dumps(report))
                with patch("builtins.print"):
                    pins.refresh()
                assert json.loads(target.read_text().split("POST = ")[1]) == {k: hashes[k] for k in pins.PRE}
                files[p.DISPLAY].write_text("later graph change")
                with self.assertRaises(RuntimeError):
                    pins.refresh()

    def test_mask(self):
        target = np.array([.01850, .046665, .061246, .115])
        def match(c):
            return np.all(abs(c - target) <= .0004)

        painted = np.array((*square_banners.linear("253D46"), .115))
        assert match(painted) and match(painted.astype("float16"))
        assert not match(np.array([*painted[:3], .65]))
        assert not match(np.array([.08, .15, .17, .115]))
        for colors in square_banners.FABRICS.values():
            for swatch in colors:
                assert not match(np.array([*square_banners.linear(swatch), .115]))
        source = p.glass("palette")
        assert ".01850, .046665, .061246, .115" in source
        assert source.index("ddx(") < source.index("[branch]") < source.index("Texture2DSampleLevel")

    def test_timing(self):
        assert lamp(40) == 0 and lamp(280) == 1
        assert .59 < lamp(152) < .61
        assert abs(lamp(152) - lamp(408)) < 1e-6
        assert lamp(0) == lamp(480) == 0
        assert all(lamp(t) <= lamp(t + 1) for t in range(40, 280))
        assert "1.0 - smoothstep(-.03, .25, Solar.z)" in p.TWILIGHT
        for code in [*p.LAMP.values(), p.glass("palette"), p.glass("display")]:
            assert p.TWILIGHT in code
            assert code.count("Texture2DSample") == (2 if "FieldSampler" in code else 0)

    def test_window_field(self):
        assert json.loads((p.OUT / "inputs.json").read_bytes()) == p.inputs()
        rgba = np.asarray(Image.open(p.FIELD))
        assert rgba.shape == (1024, 1024, 4)
        assert np.array_equal(rgba, texture())
        sky, glow, folds, light = np.moveaxis(rgba / 255, 2, 0)
        assert sky[:50].mean() > .78 and sky[700:800].mean() < .34
        assert 0.01 < (glow > .2).mean() < .1
        assert folds.std() > .14
        assert (light < .15).mean() > .2 and (light > .64).mean() > .15
        # Both interior channels repeat on both axes. The reflection clamps in V.
        for a in (light, folds):
            for axis in (0, 1):
                seam = np.abs(a.take(0, axis) - a.take(-1, axis))
                assert seam.mean() < 2.5 * np.abs(np.diff(a, axis=axis)).mean()


def compile_sm5(fxc):
    # Body-only smoke test. UE compilation still checks the graph and its usage flags.
    header = """
Texture2D Field;
SamplerState FieldSampler;
#define Texture2DSampleLevel(T,S,U,L) T.SampleLevel(S,U,L)
float3 Solar, SkyTint, ShopTint;
float Coverage;
float3 main(float3 Wall:TEXCOORD0, float3 Face:TEXCOORD1, float3 Eye:TEXCOORD2,
            float3 Paint:TEXCOORD3, float Finish:TEXCOORD4) : SV_Target {
"""
    with tempfile.TemporaryDirectory(dir=p.OUT) as work:
        for k in sorted(set(p.MASTERS.values())):
            code = p.LAMP[k] if k in p.LAMP else p.glass(k)
            (Path(work) / "test.hlsl").write_text(header + code + "\n}")
            subprocess.run([fxc, "/nologo", "/WX", "/T", "ps_5_0", "/O3", "/Fc", "ps.asm",
                            "/Fo", "ps.bin", "test.hlsl"], cwd=work, check=True, stdout=subprocess.DEVNULL)
            assembly = (Path(work) / "ps.asm").read_text()
            count = len(re.findall(r"^\s*sample_l(?:_indexable)?\b", assembly, re.M))
            assert count == (0 if k in p.LAMP else 2), k
            if k == "palette":
                assert re.search(r"\bif_[nz]+\b", assembly[:assembly.index("sample_l")])
            print(k, count, "samples", assembly.splitlines()[-1])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    if "--sm5" in sys.argv:
        sys.argv.remove("--sm5")
        sdk = Path("C:/Program Files (x86)/Windows Kits/10/bin")
        compile_sm5(sorted(sdk.glob("*/x64/fxc.exe"))[-1])
    unittest.main()
