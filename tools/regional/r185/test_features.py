"""Offline checks for the UE 5.9 renderer trials. No launcher imports."""
import unittest

from features import CASES, GPU_SETUP, validate


def profile(case):
    # Model compact GPUProfiler.cpp output, including a separate async queue.
    dims = f"{case.width}x{case.height}"
    rows = [
        f"LogRHI: RHI D3D{case.rhi[2:]} with Feature Level {case.sm.upper()} is supported and will be used.",
        "LogRendererCore: Ray tracing is " + ("enabled." if case.hw else "disabled. Reason: not supported by current RHI."),
        *(f'{k} = "{v}"      LastSetBy: Console' for k, v in case.expected.items()),
        "LogRHI: Display: GPU Profile for Frame 3294 - Graphics pipeline 0 - GPU 0",
    ]
    events = [
        f"TemporalSuperResolution(sg.AntiAliasingQuality=3) {dims} -> {dims}",
        "LumenReflections" if case.reflections else "ScreenSpaceReflections(Quality=3)",
        "FVirtualShadowMapArray::BuildPageAllocation" if case.vsm else "ShadowDepthPassParallel",
    ]
    if case.vsm:
        events.append("VirtualShadowMapProjection(SMRT,Input:Substrate,DirectWrite)")
    rows.extend(f"LogRHI: Display:       5.3%  0.13ms   {event}" for event in events)
    if case.gi:
        rows.append("LogRHI: Display: Compute pipeline 0 - GPU 0")
        compute = ["LumenScreenProbeGather", "TraceGlobalSDFAndApplyRadianceCache"]
        if case.hw:
            compute += ["LumenScreenProbeGatherHardwareRayTracingIndirectArgsCS",
                        "HardwareRayTracingCS default", "ReflectionHardwareRayTracingCS default"]
        rows.extend(f"LogRHI: Display:     1.1%  0.02ms + 0.11 Wait   {event}" for event in compute)
    return "\n".join(rows)


class RendererControls(unittest.TestCase):
    def test_matched_comparisons(self):
        changes = {
            "dx12": set(), "dx11q": set(), "base": set(), "base4k": set(), "allsw4k": set(),
            "gi": {"r.DynamicGlobalIlluminationMethod"}, "refl": {"r.ReflectionMethod"},
            "vsm": {"r.Shadow.Virtual.Enable"}, "allsw": {"r.Shadow.Virtual.Enable"},
            "allhw": {"r.RayTracing.Enable", "r.Lumen.HardwareRayTracing"},
            "allhw4k": {"r.RayTracing.Enable", "r.Lumen.HardwareRayTracing"},
        }
        self.assertEqual(CASES["dx11"].flags, ["-dx11", "-sm5", "-noraytracing"])
        self.assertIn("r.ProfileGPU.ShowUI 0", GPU_SETUP)
        for name, expected in changes.items():
            case = CASES[name]
            control = CASES[case.control]
            target = ["-dx11", "-sm5"] if name == "dx11q" else ["-dx12", "-sm6"]
            self.assertEqual(case.flags, target + ([] if case.hw else ["-noraytracing"]))
            self.assertEqual(case.queries, control.queries)
            self.assertEqual({key for key in case.queries if case.expected[key] != control.expected[key]}, expected)
            if name not in {"base", "dx11q", "base4k", "allsw4k"}:
                self.assertEqual((case.width, case.height), (control.width, control.height))
            self.assertEqual(len({cmd.split()[0] for cmd in case.commands}), len(case.commands))

    def test_classic_geometry_at_both_resolutions(self):
        q = CASES["dx11q"]
        self.assertEqual((q.control, q.width, q.height), ("dx11", 2560, 1440))
        self.assertEqual(q.flags, CASES["dx11"].flags)
        self.assertEqual(q.expected, CASES["base"].expected)
        for case in CASES.values():
            self.assertIn("r.Nanite 0", case.commands)
            self.assertIn("r.Nanite", case.queries)
        case = CASES["vsm"]
        active = profile(case) + "\nLogRHI: Display: 1.6% 0.30ms   RenderVirtualShadowMaps(Non-Nanite)"
        validate(case, active, gpu_log=active)
        with self.assertRaises(ValueError):
            validate(case, active, gpu_log=active.replace("(Non-Nanite)", "(Nanite)"))

    def test_all_profiles(self):
        for case in CASES.values():
            with self.subTest(case=case.name):
                log = profile(case)
                self.assertEqual(validate(case, log)["passes"], [])
                self.assertTrue(validate(case, log, gpu_log=log)["passes"])

    def test_virtual_shadow_pages_need_rasterization_or_projection(self):
        case = CASES["vsm"]
        projection = "VirtualShadowMapProjection(SMRT,Input:Substrate,DirectWrite)"
        for event in [projection, "VirtualShadowMapProjection(PCSS,Input:GBuffer,OPP,TileList)",
                      "RenderVirtualShadowMaps(Non-Nanite)"]:
            log = profile(case).replace(projection, event)
            self.assertIn(event, validate(case, log, gpu_log=log)["passes"])
        for event in ["", "VirtualShadowMapProjectionMaskBits", "VirtualShadowMapProjection(SMRT,Input:HairStrands)"]:
            log = profile(case).replace(projection, event)
            with self.subTest(event=event), self.assertRaises(ValueError):
                validate(case, log, gpu_log=log)

    def test_reject_fallback_and_missing_or_conflicting_readbacks(self):
        case = CASES["gi"]
        log = profile(case)
        for bad in [log.replace("SM6", "SM5"), log.replace("disabled.", "enabled."),
                    log.replace("r.Lumen.Supported", "r.Lumen.SupportedMissing"),
                    log + '\nr.DistanceFieldAO = "1" LastSetBy: Console']:
            with self.assertRaises(ValueError):
                validate(case, bad)

    def test_repeated_windows_renderer_confirmation(self):
        for name in ("dx11", "dx12"):
            case = CASES[name]
            log = profile(case)
            first, rest = log.split("\n", 1)
            doubled = first + "\n" + log
            validate(case, doubled, gpu_log=doubled)
            other = profile(CASES["dx11" if name == "dx12" else "dx12"]).splitlines()[0]
            for bad in (rest, other + "\n" + doubled, doubled + "\n" + other):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    validate(case, bad, gpu_log=bad)

    def test_require_real_gpu_passes(self):
        for name, event in [("gi", "LumenScreenProbeGather"), ("gi", "TraceGlobalSDFAndApplyRadianceCache"),
                            ("refl", "LumenReflections"), ("vsm", "FVirtualShadowMapArray::BuildPageAllocation"),
                            ("allhw", "ReflectionHardwareRayTracingCS default"),
                            ("allhw", "LumenScreenProbeGatherHardwareRayTracingIndirectArgsCS"),
                            ("base", "2560x1440 -> 2560x1440")]:
            case = CASES[name]
            log = profile(case).replace(event, "Unrelated") + "\nCmd: " + event
            with self.subTest(name=name, event=event), self.assertRaises(ValueError):
                validate(case, log, gpu_log=log)

    def test_shadow_preparation_alone_fails(self):
        # With the day clock advancing, the first packaged controls reached
        # night by ProfileGPU. ShadowDepths only contained culling work.
        for name in ("dx11", "dx12"):
            case = CASES[name]
            log = profile(case).replace("ShadowDepthPassParallel", "ShadowDepths")
            log += "\nLogRHI: Display:  1.2%  0.05ms   BuildRenderingCommandsDeferred(Culling=On)"
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "ShadowDepthPass"):
                validate(case, log, gpu_log=log)

    def test_reject_unexpected_work_and_wrong_diagnostics(self):
        case = CASES["base"]
        log = profile(case)
        for bad in [log + "\nLogRHI: Display: 4.2% 0.02ms   LumenReflections",
                    log + "\nLogRHI: Display: GPU Profile for Frame 3295",
                    profile(CASES["vsm"]), ""]:
            with self.assertRaises(ValueError):
                validate(case, log, gpu_log=bad)


if __name__ == "__main__":
    unittest.main()
