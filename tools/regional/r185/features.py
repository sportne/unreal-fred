"""R18.5 stationary renderer comparisons on one dual-target UE 5.9 cook.

The runner owns resolution, TSR, scalability and the original city controls.
Apply commands after scalability, then query separately. Schedule GPU_SETUP
and one ProfileGPU after scoring. A startup readback alone cannot detect
post-process overrides or a fallback to another tracing method.
"""
import re
from dataclasses import dataclass


# RHI/Private/GPUProfiler.cpp, compact output keeps complete pass names.
GPU_SETUP = ["r.ProfileGPU.ShowUI 0", "r.ProfileGPU.TableFormatting 0",
             "r.ProfileGPU.UnicodeOutput 0", "r.ProfileGPU.ThresholdPercent 0",
             "r.ProfileGPU.ShowLeafEvents 1"]


@dataclass(frozen=True)
class Case:
    name: str
    control: str | None
    width: int = 2560
    height: int = 1440
    rhi: str = "dx12"
    sm: str = "sm6"
    gi: bool = False
    reflections: bool = False
    vsm: bool = False
    hw: bool = False

    @property
    def flags(self):
        # D3D12Adapter.cpp tests -noraytracing at device creation. The
        # project-level r.RayTracing stays read-only and enabled in this cook.
        return [f"-{self.rhi}", f"-{self.sm}"] + ([] if self.hw else ["-noraytracing"])

    @property
    def settings(self):
        return {
            # Keep geometry on the classic mesh path across shader targets.
            # VSM needs Nanite project support, not Nanite mesh rendering.
            "r.Nanite": 0,
            # The old cook lacked distance fields. Avoid adding skylight AO
            # and DF shadows as a side effect of cooking them for SW Lumen.
            "r.DistanceFieldAO": 0,
            "r.DistanceFieldShadowing": 0,
            "r.RayTracing.Enable": int(self.hw),
            "r.RayTracing.Shadows": 0,
            "r.Lumen.HardwareRayTracing": int(self.hw),
            "r.Lumen.HardwareRayTracing.LightingMode": 0,  # Surface cache
            "r.DynamicGlobalIlluminationMethod": int(self.gi),
            "r.ReflectionMethod": 1 if self.reflections else 2,  # Lumen or default SSR
            "r.Shadow.Virtual.Enable": int(self.vsm),
        }

    @property
    def expected(self):
        return {
            **self.settings,
            "r.RayTracing": 1,
            "r.GenerateMeshDistanceFields": 1,
            "r.DistanceFields.SupportEvenIfHardwareRayTracingSupported": 1,
            "r.AOGlobalDistanceField": 1,
            "r.Shadow.Virtual.ProjectEnabled": 1,
            "r.Shadow.Virtual.NonNanite.ProjectEnabled": 1,
            "r.Lumen.Supported": 1,
            "r.Lumen.DiffuseIndirect.Allow": 1,
            "r.Lumen.Reflections.Allow": 1,
            "r.Lumen.FinalGatherMethod": 1,
            "r.Lumen.TraceMeshSDFs": 0,  # UE 5.9 default is global SDF tracing
            "r.SSR.Quality": 3,
        }

    @property
    def commands(self):
        return [f"{key} {value}" for key, value in self.settings.items()]

    @property
    def queries(self):
        return list(self.expected)


CASES = {c.name: c for c in (
    Case("dx11", None, 1920, 1080, "dx11", "sm5"),
    Case("dx12", "dx11", 1920, 1080),
    Case("dx11q", "dx11", rhi="dx11", sm="sm5"),
    Case("base", "dx12"),
    Case("gi", "base", gi=True),
    Case("refl", "gi", gi=True, reflections=True),
    Case("vsm", "base", vsm=True),
    Case("allsw", "refl", gi=True, reflections=True, vsm=True),
    Case("allhw", "allsw", gi=True, reflections=True, vsm=True, hw=True),
    Case("base4k", "base", 3840, 2160),
    Case("allsw4k", "allsw", 3840, 2160, gi=True, reflections=True, vsm=True),
    Case("allhw4k", "allsw4k", 3840, 2160, gi=True, reflections=True, vsm=True, hw=True),
)}


def _readbacks(case, log):
    selected = re.findall(r"LogRHI: RHI (\w+) with Feature Level (\w+) is supported and will be used\.", log)
    expected = ("D3D" + case.rhi[2:], case.sm.upper())
    # The packaged Windows game can confirm the RHI twice during startup.
    # Require at least one confirmation and agreement across all of them.
    if set(selected) != {expected}:
        raise ValueError(f"{case.name}: expected {expected}, selected {selected}")
    modes = re.findall(r"LogRendererCore: Ray tracing is (enabled|disabled)\.", log)
    if modes != ["enabled" if case.hw else "disabled"]:
        raise ValueError(f"{case.name}: unexpected hardware ray tracing startup state {modes}")

    # Require the actual CVar query result. ExecCmds, CsvExecCommand and
    # config lines can all echo a requested value without it taking effect.
    values = {}
    for key, value in re.findall(r'\b(r\.[\w.]+) = "([^"\r\n]*)"\s+LastSetBy:', log, re.I):
        values.setdefault(key.lower(), []).append(value)
    for key, expected in case.expected.items():
        seen = values.get(key.lower(), [])
        if not seen or any(float(value) != expected for value in seen):
            raise ValueError(f"{case.name}: {key} expected {expected}, saw {seen}")
    return case.expected


def _passes(case, log):
    # GPUProfiler.cpp logs the graphics and async compute queues separately.
    # Both queues can carry Lumen work. Accept one profile in this process.
    rows = re.findall(r"LogRHI: (?:Display: )?([^\r\n]+)", log)
    if sum(row.startswith("GPU Profile for Frame ") for row in rows) != 1:
        raise ValueError(f"{case.name}: expected one GPU profile")
    events = set()
    for row in rows:
        match = re.fullmatch(r"\s*[\d.]+%\s+[\d.]+ms(?: \+\s*[\d.]+ Wait)?\s+(.+)", row)
        if match:
            events.add(match[1].strip())
    dims = f"{case.width}x{case.height}"
    # Source: Renderer/Private/PostProcess/TemporalSuperResolution.cpp,
    # Lumen/LumenScreenProbeTracing.cpp and Lumen/*HardwareRayTracing.cpp.
    # TraceGlobalSDFAndApplyRadianceCache is also dispatched on HW to apply
    # skylight to misses. It is insufficient by itself to distinguish paths.
    checks = {
        rf"TemporalSuperResolution\(sg.AntiAliasingQuality=3(?: AlphaChannel)?\) {dims} -> {dims}": True,
        r"LumenScreenProbeGather": case.gi,
        r"TraceGlobalSDFAndApplyRadianceCache.*": case.gi,
        r"LumenReflections": case.reflections,
        r"ScreenSpaceReflections(?:\(Quality=\d+\))?": not case.reflections,
        r"LumenScreenProbeGatherHardwareRayTracingIndirectArgsCS": case.hw,
        r"HardwareRayTracing(?:CS|RGS) .*": case.hw,
        r"ReflectionHardwareRayTracing(?:CS|RGS) .*": case.hw,
        r"VirtualShadowMapMarkPages|FVirtualShadowMapArray::BuildPageAllocation": case.vsm,
        # A warm cache can skip rasterization. VirtualShadowMapProjection.cpp
        # still dispatches a projection for the opaque view against cached pages.
        (r"VirtualShadowMapProjection\((?:SMRT|PCSS),Input:(?:GBuffer|Substrate)(?:,\w+)*\)"
         r"|RenderVirtualShadowMaps\(Non-Nanite\)"): case.vsm,
        r"RenderVirtualShadowMaps\(Nanite\)": False,
        r"ShadowDepthPass(?:Parallel)?": not case.vsm,
    }
    proof = []
    for pattern, expected in checks.items():
        found = sorted(event for event in events if re.fullmatch(pattern, event))
        if bool(found) != expected:
            issue = "missing" if expected else "unexpected"
            raise ValueError(f"{case.name}: {issue} GPU event {pattern}, {len(events)} distinct events")
        proof.extend(found)
    return proof


def validate(case, log, *, gpu_log=None):
    """Verify launch and readbacks. Pass gpu_log for an active-pass check."""
    readbacks = _readbacks(case, log)
    if gpu_log is not None and gpu_log != log:
        _readbacks(case, gpu_log)
    return {"readbacks": readbacks, "passes": _passes(case, gpu_log) if gpu_log is not None else []}
