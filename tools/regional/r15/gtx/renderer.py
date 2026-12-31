"""Short matched native TSR screen. The 83% input test is opt-in."""

import argparse
import json
import math
import re

import distance
import measure as m


RIVER = "23400 -18650 1850 -12 -136 0"
PROFILES = {"epic": (3, 1, 2, 1), "high": (2, 1, 1, 1), "medium": (1, 0, 1, 0)}
DEFAULT = ("epic", "high", "medium", "epic")
SCALED = {"scaled83": 83, "medium83": 83, "twothirds": 66.667,
          "scaled75": 75, "scaled80": 80, "medium75": 75, "medium80": 80,
          "noflicker80": 80, "minimal80": 80}
EFFECTS = ("control", "shadows", "gtao", "both")


def effect_settings(mode):
    reuse = int(mode in ("shadows", "both"))
    gtao = int(mode in ("gtao", "both"))
    return {
        "r.Shadow.CSMShadowDepthReuse.Interval": 1 + reuse,
        "r.Shadow.CSMShadowDepthReuse": reuse,
        "r.AmbientOcclusion.Method": gtao,
        "r.GTAO.Downsample": gtao,
        "r.Shadow.CSMShadowDepthReuse.SeparateDynamic": 0,
        "r.Shadow.CSMCaching": 0,
        "r.GTAO.TemporalFilter": 1,
        "r.GTAO.SpatialFilter": 1,
        "r.AmbientOcclusion.Compute": 0,
    }


def effect_commands(mode):
    values = effect_settings(mode)
    commands = [f"{t}:{k} {values[k]}" for t, k in zip((10, 18, 20, 31), list(values)[:4])]
    commands += [f"{50+j}:{k}" for j, k in enumerate(values)]
    return commands


def apply_effects(recipes, modes):
    for i, mode in enumerate(modes):
        commands = effect_commands(mode)
        for route in ("Square", "Lafayette"):
            plan = recipes[f"run{i:02}{route}"]
            plan["commands"] += "," + ",".join(commands)
            plan["effects"] = mode


def check_effects(text, mode):
    for key, value in effect_settings(mode).items():
        values = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', text)
        expected = {str(value)}
        if value in (0, 1):
            expected.add(str(bool(value)).lower())
        if len(values) != 1 or values[0].lower() not in expected:
            raise ValueError(f"Unexpected {key}: {values}")


def settings(profile):
    preset = "medium" if profile.startswith("medium") else "epic" if profile in SCALED else profile
    update, flicker, quality, field = PROFILES[preset]
    if profile in ("noflicker80", "minimal80"):
        flicker = 0
    return {
        "r.TSR.History.UpdateQuality": update,
        "r.TSR.ShadingRejection.Flickering": flicker,
        "r.TSR.RejectionAntiAliasingQuality": quality,
        "r.TSR.ReprojectionField": field,
        "r.TSR.History.R11G11B10": 1,
        "r.TSR.Resurrection": int(profile != "minimal80"),
        "r.DynamicRes.OperationMode": 0,
        "r.ScreenPercentage": SCALED.get(profile, 100),
        "r.AntiAliasingMethod": 4,
        "r.TSR.History.ScreenPercentage": 100,
    }


def plans(profiles):
    original = m.schedules(False, 0, r16="day")["citya"]
    recipes = {}
    for i, profile in enumerate(profiles):
        values = settings(profile)
        extra = [f"{t}:{k} {values[k]}" for t, k in zip((8, 11, 13, 15), list(values)[:4])]
        if not values["r.TSR.Resurrection"]:
            extra.append("4:r.TSR.Resurrection 0")
        if profile in SCALED:
            extra.append(f"16:r.ScreenPercentage {values['r.ScreenPercentage']}")
            extra.append("42:r.ScreenPercentage")
        extra.extend(f"{34+j}:{k}" for j, k in enumerate(list(values)[:7]))
        extra.extend([f"27:{distance.OCCLUSION}", "29:r.CullInstances", f"30:{distance.GPU_LOD}"])
        for route in ("Square", "Lafayette"):
            p = original[route].copy()
            p["commands"] += "," + ",".join(extra)
            if route == "Square":
                p["commands"] += f",1304:BugItGo {RIVER}"
                p["score"] = p["score"] + [[1484, 1604]]
                p["frames"] = 1620
            recipes[f"run{i:02}{route}"] = p
    return recipes


def check(text, profile, rhi="D3D11", feature="SM5", *, startup=False):
    selected = re.findall(r"LogRHI: RHI (\w+) with Feature Level (\w+) is supported and will be used\.", text)
    if set(selected) != {(rhi, feature)}:
        raise ValueError(f"Unexpected RHI selection {selected}")
    for k, v in [("rhifeaturelevel", feature), ("rhiname", rhi), ("shaderplatform", "PCD3D_" + feature)]:
        if set(re.findall(r'LogCsvProfiler: Display: Metadata set : ' + k + r'="([^"]+)"', text)) != {v}:
            raise ValueError(f"Unexpected {k}")
    distance.check_occlusion(text, 0, True)
    for key, value in settings(profile).items():
        actual = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', text)
        expected = [100, value] if key == "r.ScreenPercentage" and profile in SCALED and not startup else [value]
        tolerance = .001000001 if key == "r.ScreenPercentage" and profile == "twothirds" else 0
        if len(actual) != len(expected) or any(abs(float(a)-v) > tolerance or not math.isfinite(float(a))
                                               for a, v in zip(actual, expected)):
            raise ValueError(f"Unexpected {key}: {actual}")


def metrics(rows):
    result = m.summarize(rows)
    result["elapsedMS"] = math.fsum(r["ms"] for r in rows)
    for key, threshold in (("70fps", 1000/70), ("60fps", 1000/60), ("33ms", 33),
                           ("50ms", 50), ("100ms", 100)):
        times = [r["ms"] for r in rows if r["ms"] > threshold]
        result[key] = dict(frames=len(times), elapsedMS=math.fsum(times),
                           elapsedPercent=100 * math.fsum(times) / result["elapsedMS"],
                           excessMS=math.fsum(t-threshold for t in times))
    result["late70"] = sum(r["ms"] > 1000 / 70 for r in rows)
    result["late75"] = sum(r["ms"] > 1000 / 75 for r in rows)
    for key in ("gt", "rt", "gpu"):
        result[key + "95"] = sorted(r[key] for r in rows)[math.ceil(.95 * len(rows)) - 1]
    return result


def analyze(root, tag, recipes, profiles, *, reader=m.score, rhi="D3D11", feature="SM5"):
    expected, inputs = m.verify(root)
    if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
        raise ValueError("Unverified game")
    if json.loads((root / (tag + ".json")).read_bytes()) != recipes:
        raise ValueError("Schedule changed")
    reader.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    reader.OUT = root
    seen, versions, runs = set(), set(), []
    for i, profile in enumerate(profiles):
        core, views = [], {}
        for route in ("Square", "Lafayette"):
            name = f"run{i:02}{route}"
            p = recipes[name]
            log = root / tag / (name + ".log")
            m.check_cascade(log, 0, cells=8)
            text = log.read_text(encoding="utf-8-sig")
            check(text, profile, rhi, feature)
            mode = p.get("effects")
            if mode:
                check_effects(text, mode)
            original = reader.OPTIONAL
            try:
                if mode in ("shadows", "both"):
                    reader.OPTIONAL = original | {"shadow"}
                data, _, version = reader.read(tag, name, p, seen)
            finally:
                reader.OPTIONAL = original
            versions.add(version)
            memory = [row for row in data if row.get("budget", 0) > 0 and row.get("vram", 0) > 0]
            if not memory or any(row["vram"] >= min(4096, row["budget"]) for row in memory):
                raise ValueError("GPU budget unavailable or exhausted")
            spans = [data[a:b] for a, b in p["score"]]
            if any("shadow" not in row for span in spans for row in span):
                raise ValueError("Missing shadow sample")
            if route == "Square":
                views["Square6"] = metrics(sum(spans[:6], []))
                views["Skyline"] = metrics(spans[6])
                views["RiverBend"] = metrics(spans[7])
            else:
                views[route] = metrics(spans[0])
            core.extend(sum(spans, []))
        views["Core"] = metrics(core)
        runs.append(dict(profile=profile, effects=mode, views=views))
        for k, v in views.items():
            print(profile, k, *(round(v[x], 3) for x in
                  ("fps", "gt", "rt", "gpu", "tsr", "p95", "late", "late75")))
    if len(versions) != 1:
        raise ValueError("Mixed versions")
    return dict(inputs=inputs, version=versions.pop(), rhi=rhi, feature=feature, runs=runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--host")
    parser.add_argument("--reuse", help="previous verified label on the dedicated GTX")
    parser.add_argument("--profiles", nargs="+", choices=(*PROFILES, *SCALED), default=DEFAULT)
    args = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,15}", x) for x in (args.label, args.reuse or "empty")):
        parser.error("Choose short lowercase alphanumeric labels")
    if bool(args.host) != bool(args.reuse):
        parser.error("Use --host and --reuse together")
    recipes = plans(args.profiles)
    root = m.SCRATCH / args.label
    if args.host:
        m.launch(root, args.label, args.host, args.reuse, {"screen": recipes}, True)
    report = analyze(root, args.label + "screen", recipes, args.profiles)
    (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    main()
