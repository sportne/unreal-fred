"""Offline field, projection, phase and DX11 shader body checks."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import fields as f
from fields import np, Image
import shapely as sh
import water_plan as plan


def samples(name, es):
    image = np.asarray(Image.open(plan.source(name)))
    points = f.atlas(name, np.asarray(es))
    assert np.all(points > 0) and np.all(points < np.asarray(plan.SIZES[name]))
    x, y = points.astype(int).T
    return image[y, x].astype(float) / 255


class Checks(unittest.TestCase):
    def test_batches(self):
        image = np.asarray(Image.open(plan.source("RiverFlow")))
        checked = set()
        for batch, pivot in f.river.geometry():
            es = (np.asarray(batch["vertices"]) + pivot)[:, :2] * [1, -1]
            center = es[np.asarray(batch["faces"])].mean(1)
            xy = f.atlas("RiverFlow", center)
            self.assertTrue((xy > 24).all() and (xy < np.asarray(plan.SIZES["RiverFlow"]) - 24).all())
            x, y = xy.astype(int).T
            speed = np.linalg.norm(image[y, x, :2] / 127.5 - 1, axis=1)
            self.assertTrue(((speed > 0.96) & (speed < 1.025)).all(), batch["name"])
            checked.add(batch["name"])
        self.assertEqual(len(checked), 12)

    def test_direction(self):
        # Approximate east, south velocities. Include the sharp turn north
        # before the headwall and the bend above the canal towpath.
        for key, points in (
            (
                "RiverFlow",
                [
                    (-867, -1759, 0.93, 0.37),
                    (-312, -1100, 0.19, 0.98),
                    (215, -200, 0.47, 0.88),
                    (910, 1690, 0.43, 0.90),
                    (1595, 2320, 1.0, 0.0),
                ],
            ),
            ("CanalFlow", [(-1851, -1072, 1.0, 0.0), (-1473, -807, 0.37, 0.93), (-634, -590, 0.0, -1.0)]),
        ):
            q = np.asarray(points)
            flow = samples(key, q[:, :2])[:, :2] * 2 - 1
            self.assertTrue(np.all((flow * q[:, 2:]).sum(1) > 0.925), flow)

    def test_shelves(self):
        # Bank at William, side channel, main channel and the C1/C2 seam.
        a, b, c, d, e, bar = samples(
            "RiverFlow", [(110, -150), (123, -150), (215, -200), (248, -200), (252, -200), (-360, -1300)]
        )
        self.assertTrue(a[2] < 0.13 < b[2] < 0.57 < c[2] < 0.96 < d[2])
        self.assertTrue(abs(d[2] - e[2]) < 0.05 and abs(d[3] - e[3]) < 0.02)
        self.assertTrue(bar[2] < 0.05 and bar[3] < 0.33)
        mid, edge = samples("CanalFlow", [(-650, -490), (-637, -490)])
        self.assertGreater(mid[2] - edge[2], 0.21)
        self.assertGreater(mid[3] - edge[3], 0.25)

    def test_foam(self):
        mask = np.asarray(Image.open(plan.source("Ledges")))[:, :, 0]
        self.assertEqual(mask.shape, (1024, 1024))
        self.assertTrue(1200 < (mask > 64).sum() < 3800)
        self.assertFalse(mask[:, [0, -1]].any() or mask[[0, -1]].any())
        centers = np.array(
            [
                (-867, -1759),
                (-850.5, -1758.5),
                (-877.5, -1824),
                (-904, -1850),
                (-906, -1845),
                (-908, -1840),
                (-910, -1839),
                (-989, -1776),
            ]
        )
        q = (np.argwhere(mask > 10)[:, ::-1] + 0.5) * [160 / 1024, 128 / 1024] - [1002, 1867]
        d = np.linalg.norm(q[:, None] - centers, axis=-1)
        self.assertLess(d.min(1).max(), 6.0)
        self.assertLess(d.min(0).max(), 2.0)
        # Most of the mask hugs the actual contact line, with short wakes
        # only. Check both broken, quiet sections and strong white crests.
        arcs = f.contacts()
        offset = sh.distance(sh.points(q), sh.multilinestrings(arcs))
        self.assertLess(np.median(offset), 0.26)
        self.assertTrue(2.0 < offset.max() < 4.0)
        x, y = f.atlas("Ledges", arcs.mean(1)).astype(int).T
        self.assertTrue(0.66 < (mask[y, x] > 90).mean() < 0.96)
        self.assertTrue(np.array_equal(mask, np.asarray(f.ledges())[:, :, 0]))

    def test_phase(self):
        # Compare the weight of each sheet at both sides of each phase reset.
        t = np.arange(-2, 10003) / 10000
        phase = np.mod(t[:, None] + [0.0, 0.5], 1.0)
        w = 1.0 - abs(2 * phase - 1)
        w = w * w * (3 - 2 * w)
        w /= np.linalg.norm(w, axis=1, keepdims=True)
        self.assertTrue(np.isfinite(w).all())
        self.assertLess(np.abs(np.diff(w * (phase - 0.5), axis=0)).max(), 0.0002)

    def test_review(self):
        for canal in (True, False):
            final = plan.code(canal)
            review = plan.code(canal, True)
            self.assertNotIn("GeneralPurposeTweak", "".join(final.values()))
            self.assertEqual(review["Fill"], final["Fill"])
            self.assertEqual("Ledges" in final["Water"], not canal)
            self.assertIn("-182.", review["Waves"])
            self.assertIn("-183.", review["Water"])
            self.assertEqual("-184." in review["Water"], not canal)


def compile_sm5():
    sdk = Path("C:/Program Files (x86)/Windows Kits/10/bin")
    fxc = sorted(sdk.glob("*/x64/fxc.exe"))[-1]
    header = """
struct Params { float GeneralPurposeTweak; };
Params View;
Texture2D Field, Shore, Grain, Ledges;
SamplerState FieldSampler, ShoreSampler, GrainSampler, LedgesSampler;
#define Texture2DSample(T,S,U) T.Sample(S,U)
#define Texture2DSampleLevel(T,S,U,L) T.SampleLevel(S,U,L)
float3 Solar;
float Clock, Coverage;
"""
    with tempfile.TemporaryDirectory(dir=plan.OUT) as work:
        for canal in (False, True):
            for review in (False, True):
                shader = plan.code(canal, review)
                source = (
                    header
                    + """
float3 flowAt(float3 Place) { %s }
float3 wavesAt(float3 Place,float3 Local) { %s }
float3 waterAt(float3 Place,float3 Local,float3 Waves,float3 Eye) { %s }
float3 fillAt(float Side) { %s }
float3 main(float3 Place:TEXCOORD0,float3 Eye:TEXCOORD1,float Side:TEXCOORD2) : SV_Target {
    float3 Local=flowAt(Place);
    float3 Waves=wavesAt(Place,Local);
    return waterAt(Place,Local,Waves,Eye)+fillAt(Side);
}
"""
                    % tuple(shader.values())
                )

                def compile_body(body):
                    (Path(work) / "water.hlsl").write_text(body)
                    subprocess.run(
                        [
                            fxc,
                            "/nologo",
                            "/WX",
                            "/T",
                            "ps_5_0",
                            "/O3",
                            "/Fc",
                            "ps.asm",
                            "/Fo",
                            "ps.bin",
                            "water.hlsl",
                        ],
                        cwd=work,
                        check=True,
                        stdout=subprocess.DEVNULL,
                    )
                    asm = (Path(work) / "ps.asm").read_text()
                    count = len(re.findall(r"^\s*sample(?:_l)?(?:_indexable)?\b", asm, re.M))
                    return count, asm

                count, asm = compile_body(source)
                print(
                    "Canal" if canal else "River",
                    "review" if review else "final",
                    count,
                    "samples",
                    asm.splitlines()[-1],
                )
                final = 6 if canal else 7
                if not review:
                    assert count == final
                    continue
                # Fold each comparison to prove the expected texture paths
                # survive. The actual comparison shader has a runtime uniform.
                for mode, expected in [(-180, 3), (-181, 5), (-182, 4), (-183, 4), (-184, 6), (1, final)]:
                    folded, _ = compile_body(source.replace("View.GeneralPurposeTweak", str(mode) + "."))
                    assert folded == expected, (canal, mode, folded, expected)


if __name__ == "__main__":
    if "--sm5" in sys.argv:
        sys.argv.remove("--sm5")
        compile_sm5()
    unittest.main()
