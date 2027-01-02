"""R20H cold VSM launches. Fixed-step diagnostics and photographs only."""
import csv
import re
from pathlib import Path

import renderer_trial as trial
from renderer_trial import dx12, features


# Leave the original R18.5/R20G cases intact. UE 5.9's shader uses a fixed
# per-group queue, independent of the physical page and visible instance pools.
class TrialCase(features.Case):
    @property
    def settings(self):
        return super().settings | SETTINGS[self.name]


SETTINGS = {
    "vsm": {},
    "batch": {"r.Shadow.Virtual.NonNanite.Batch": 0},
    "clip": {"r.Shadow.Virtual.Clipmap.FirstLevel": 11},
    "level": {"r.Shadow.Virtual.Clipmap.FirstLevel": 13},
    "far": {"r.Shadow.Virtual.Clipmap.FirstLevel": 15},
    # Two directional levels bound large jobs for a single sun. Test loss
    # of distant shade explicitly against both cascades and unrestricted VSM.
    "near": {"r.Shadow.Virtual.Clipmap.FirstLevel": 11,
             "r.Shadow.Virtual.Clipmap.LastLevel": 12},
    "bias": {"r.Shadow.Virtual.ResolutionLodBiasDirectional": 0,
             "r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving": 0},
    "coarse": {"r.Shadow.Virtual.NonNanite.IncludeInCoarsePages": 0},
    # Test receiver masks on uncached geometry. Preserve the static coarse-page
    # threshold and avoid adding the uncached small-caster radius test.
    "uncached": {"r.Shadow.Virtual.Cache": 0,
                 "r.Shadow.Virtual.NonNanite.UseRadiusThreshold": 0,
                 "r.Shadow.Virtual.CoarsePagePixelThresholdDynamic": 1},
}
CASES = {name: TrialCase(name, "base" if name == "vsm" else "vsm", vsm=True)
         for name in SETTINGS}
CAMERAS = {
    "SunMS01": trial.route.PHOTO["MS01"],
    "SunMS04": trial.route.PHOTO["MS04"],
    "SunLee703": trial.route.PHOTO["Lee703"],
    "Exterior": "-40425 66564 752 13.4 -31.83 0",
    "Reverse": "-39576 66319 752 30.9 -86.52 0",
    "Approach": "-39948 65997 752 23.92 4.3 0",
    "Skyline": trial.route.PHOTO["Skyline"],
    "Lafayette": trial.route.PHOTO["Lafayette"],
}


def plan(casekey, tag, manifest):
    if not re.fullmatch(r"fx[a-z0-9]+g", tag):
        raise ValueError("Use an fx photo tag ending in g")
    p = dx12.schedule(CASES[casekey], tag, manifest)
    events = {int(i): cmd for item in p["commands"].split(",")
              for i, cmd in [item.split(":", 1)] if int(i) < 100}
    photos = {}
    for n, (name, pose) in enumerate(CAMERAS.items()):
        t = 44 + n * 192
        events[t] = "BugItGo " + pose
        events[t+176] = "Fred.Dev status"
        events[t+177] = "Fred.Lighting.Status"
        events[t+182] = "LogLoc"
        events[t+183] = f"shot -nosuffix filename=@OUT@/{name}.png"
        photos[name] = t+183

    # CacheManager decrements before recording. End after the last picture,
    # then allow time for GPU readback and an independent settled MS01 profile.
    rows = max(photos.values()) + 32
    events[rows+10] = "BugItGo " + CAMERAS["SunMS01"]
    for i, cmd in enumerate(features.GPU_SETUP):
        events[rows+30+i] = cmd
    events[rows+190] = "ProfileGPU"
    frames = rows + 310
    commands = ",".join(f"{i}:{events[i]}" for i in sorted(events))
    startup = p["startup"].split(",csvprofile STARTFILE=")[0]
    startup += (f",r.Shadow.Virtual.AccumulateStats {rows+1},"
                f"csvprofile STARTFILE={tag},csvprofile FRAMES={frames}")
    if len(commands) + len(startup) >= 12000:
        raise ValueError("Leave space for expanded screenshot paths")
    p.update(commands=commands, compact=commands, scripts={}, startup=startup, frames=frames,
             samples=[[name, "noon", "clear"] for name in CAMERAS], cameras=dict(CAMERAS),
             photos=photos, paced=False, score=[], rows=rows)
    return p


def stats(path: Path, expected):
    # VirtualShadowMapDefinitions.h, VSM_STAT_OVERFLOW_FLAG_MARKING_JOB_QUEUE.
    # Other flags cover different limits, including missing shadows.
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames or []
        if (len(set(columns)) != len(columns)
                or not {"OVERFLOW_FLAGS", "NON_NANITE_INSTANCES_DRAWN"}.issubset(columns)):
            raise ValueError("Unexpected VSM stats header")
        rows = list(reader)
    if len(rows) != expected or not rows:
        raise ValueError(f"Expected {expected} VSM samples, got {len(rows)}")
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Malformed VSM stats row")
    flags = [int(row["OVERFLOW_FLAGS"]) for row in rows]
    if any(flag not in (0, 1) for flag in flags):
        raise ValueError("Additional VSM overflow")
    drawn = [int(row["NON_NANITE_INSTANCES_DRAWN"]) for row in rows]
    if min(drawn) < 0 or not max(drawn):
        raise ValueError("No valid non-Nanite shadow draw counts")
    marking = [i for i, flag in enumerate(flags, 1) if flag]
    return dict(rows=len(rows), marking=len(marking), first=next(iter(marking), None),
                last=marking[-1] if marking else None, peakDrawn=max(drawn))


def verify(folder: Path, p: dict):
    if (p != plan(p["case"], folder.name, p["manifest"])
            or (folder/"verified.txt").read_text().strip() != "Verified " + p["manifest"]):
        raise ValueError("Wrong VSM plan or package")
    log = (folder/"city.log").read_text(encoding="utf-8-sig")
    for text in ("Load map complete /Game/World/Regional/L_RegionalStream",
                 "-usefixedtimestep -fps=60", " ".join(p["flags"]), p["startup"],
                 f'Writing VSM accumulated stats ({p["rows"]} frames)'):
        if text not in log:
            raise ValueError(f"Missing {text}")
    if re.search(r"Error:|Fatal error|Ensure condition failed|Missing package|"
                 r"Default Material will be used|Failed to load package|Failed to compile Material|"
                 r"Could not find package|Can.t find file for package|"
                 r"LogRenderer: Warning: \[VSM\] (?!Non-Nanite Marking Job Queue overflow).*overflow",
                 log, re.I):
        raise ValueError("Unreal error in VSM diagnostic")
    features.validate(CASES[p["case"]], log, gpu_log=log)
    trial.verify_views(folder, p)
    result = stats(folder/"VSMStats.csv", p["rows"])
    # The cache manager latches the warning. One line can cover many frames.
    warnings = re.findall(r"LogRenderer: Warning: \[VSM\] Non-Nanite Marking Job Queue overflow", log)
    if result["marking"] and not warnings:
        raise ValueError("Missing VSM marking warning")
    return dict(result, warnings=len(warnings), clear=not warnings and not result["marking"])
