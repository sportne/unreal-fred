"""Offline regional display verification. No Unreal imports or asset writes."""

import math
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

if __package__:
    from . import region_shop as s
else:
    import region_shop as s


def matches(mask, point, face):
    """Read back quantized bytes with the same geometric gates as the shader."""
    x, y, z = point
    nx, ny = face
    a, b, c, d = mask.getpixel((math.floor(3 * x) % 1024, math.floor(3 * y) % 1018))
    for i in (a + b * 256, c + (d - 1) * 256):
        if not i:
            continue
        a, b, c, d = mask.getpixel((i, 1018))
        dx = (a + b * 256 - 39000) * 0.06 - x
        dy = (c + d * 256 - 39000) * 0.06 - y
        a, b, c, d = mask.getpixel((i, 1019))
        q = z + 5 - (a + b * 256) * 0.01
        fx, fy = (c - 128) / 125, (d - 128) / 125
        w, h, _, kind = mask.getpixel((i, 1020))
        reveal = dx * fx + dy * fy
        plane = {1: 0, 2: 0.57, 3: -0.363}[kind]
        if (
            nx * fx + ny * fy >= 0.98
            and min(abs(reveal), abs(reveal - plane)) <= 0.085
            and abs(dx * ny - dy * nx) <= w / 64 + 0.08
            and -0.03 <= q <= h / 64 + 0.03
        ):
            return i


class RegionalCases(unittest.TestCase):
    def test_scope(self):
        rows = list(s.panes())
        self.assertEqual(len(rows), 536)
        self.assertEqual(len({p[4:7] for p in rows}), 536)
        self.assertEqual(len({p[:3] for p in rows}), 536)
        self.assertEqual(sum(p[1] == "2310634" for p in rows), 14)  # GE, split wings
        overrides = s.overrides()
        self.assertEqual(len(overrides), 83)
        self.assertEqual(sum(name.startswith(s.OLD) for name in overrides), 9)
        for mesh, swap in overrides.items():
            self.assertFalse(mesh.startswith("/Game/R12/"))
            with (s.ROOT / "Content" / (mesh[6:] + ".uasset")).open("rb") as file:
                header = file.read(220000)
            self.assertTrue(any(k.encode() in header for k in swap), mesh)
            self.assertTrue(all(v.startswith(s.DEST + "/") for v in swap.values()))

    def test_positions(self):
        with TemporaryDirectory() as dest, patch.object(s, "WORK", Path(dest)):
            self.assertEqual(s.prepare(), s.prepare())
            from PIL import Image

            with Image.open(s.source("Positions")) as im:
                self.assertEqual(im.size, s.SIZES["Positions"])
                for i, row in enumerate(s.panes(), 1):
                    block, _owner, _label, _style, x, y, z, nx, ny, w, h = row
                    face = nx, ny
                    case = block in ("ABC", "DE", "FG")

                    def loc(t, d, height, x=x, y=y, z=z, nx=nx, ny=ny):
                        return x + t * ny + d * nx, y - t * nx + d * ny, z + height

                    # Test centres, near jambs and intermediate locations.
                    for k in range(-30, 31):
                        t = k * w / 60
                        point = loc(t, -0.57 if case else 0, h * 0.3)
                        self.assertEqual(matches(im, point, face), i, row)
                        if case and h > 1.78:
                            self.assertEqual(matches(im, loc(t, 0, h - 0.1), face), i)
                    self.assertIsNone(matches(im, loc(0, 0, h + 1), face))
                    self.assertIsNone(matches(im, loc(0, 0, 0.5), (-ny, nx)))
                    self.assertIsNone(matches(im, loc(0, -1, 0.5), face))
            with Image.open(s.source("Showroom")) as im:
                self.assertEqual(im.size, s.SIZES["Showroom"])
                self.assertEqual(
                    len({im.crop((0, y, 2048, y + 256)).tobytes() for y in range(0, 1024, 256)}), 4
                )

    def test_guard(self):
        flags = "-run=PythonScript -AllowCommandletRendering"
        for root, mode in ((s.ROOT, flags), (s.STUDY, "-game"), (s.STUDY, flags + " -nullrhi")):
            api = SimpleNamespace(
                get_command_line=lambda mode=mode: mode,
                project_dir=lambda root=root: root,
                convert_relative_path_to_full=str,
            )
            with self.assertRaises(RuntimeError):
                s.apply(SimpleNamespace(SystemLibrary=api, Paths=api))

    def test_sm5(self):
        bins = sorted(Path("C:/Program Files (x86)/Windows Kits/10/bin").glob("*/x64/fxc.exe"))
        if not bins:
            self.skipTest("No Windows SDK")
        header = """
Texture2D Field, Showroom, Positions;
SamplerState FieldSampler, ShowroomSampler, PositionsSampler;
#define Texture2DSampleLevel(T,S,U,L) T.SampleLevel(S,U,L)
float3 Solar, ShopTint, SkyTint;
float Coverage;
float3 main(float3 Wall:TEXCOORD0, float3 Face:TEXCOORD1, float3 Eye:TEXCOORD2) : SV_Target {
"""
        with TemporaryDirectory() as dest:
            path = Path(dest)
            (path / "display.hlsl").write_text(header + s.shader() + "\n}")
            subprocess.run(
                [
                    bins[-1],
                    "/nologo",
                    "/WX",
                    "/T",
                    "ps_5_0",
                    "/O3",
                    "/Fc",
                    "ps.asm",
                    "/Fo",
                    "ps.bin",
                    "display.hlsl",
                ],
                cwd=dest,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            asm = (path / "ps.asm").read_text()
            self.assertIn("loop", asm)
            self.assertIn("sample_l", asm)


if __name__ == "__main__":
    unittest.main()
