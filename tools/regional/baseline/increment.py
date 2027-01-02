"""Read-only audit for region.ps1 -Layer houses or -Layer downtown.

Install from the verified R12C stage, one layer at a time. Later checks and
restores use the saved package deltas and do not require the trial project.
After integration, run "final record" once. "final check" needs only the
checked-in receipt and installed Content, including hydrated LFS packages.
"""
import argparse
import json
import re

if __package__:
    from . import region
else:
    import region

stage = region.stage
HOUSES = region.ROLLOUT / "R12C"
DOWNTOWN = region.ROLLOUT / "Baseline/downtown"
TRIAL = HOUSES / "region"
ACTORS = "Content/__ExternalActors__/World/Regional/L_RegionalStream/"
PREFIX = {"houses": "Content/R12/", "downtown": "Content/World/Regional/Downtown/"}
HOUSE_IDS = "bb822a028bc6020a9dcd9d3c86d22baf4ecfe8e46d23ca9cf5a3bcce41803409"
ARC = region.ROOT / "tools/regional/buildings/production/Arc/outcomes.json"
RECEIPT = region.ROOT / "tools/regional/baseline/content.json"
# Pre-promotion R1 hashes under Content/MarketSquare/, also identical in R8i.
MARKET_SQUARE = dict(files=487, sha256="18fd55477a2b94f4d558aba7ed5b833bedee59e6db82b1c7aa091b96a6d93552")


def recovery(layer):
    return region.ROOT / "Saved" / (layer + "-promotion")


def package(path):
    return "Content/" + path.removeprefix("/Game/").split(".")[0] + ".uasset"


def verify_access(signature):
    path = DOWNTOWN / "access-plan.json"
    plan = stage.read(path)
    probe = stage.read(DOWNTOWN / "access-trial.json")
    if (probe["project"] != str(TRIAL) or probe["level"] != stage.LEVEL
            or probe["plan"] != stage.sha(path) or probe["failures"] != {}
            or probe["inputs"] != signature or plan["inputs"] != signature):
        raise ValueError("Expected passing downtown access checks on the current stage")
    for kind, count in (("routes", 117), ("blockers", 85), ("roofs", 7)):
        if len(plan[kind]) != count or probe[kind].keys() != plan[kind].keys():
            raise ValueError(f"Incomplete downtown {kind} checks")
    tested = {key for key, row in probe["routes"].items()
              if {"stop", "door_distance", "threshold"} <= row.keys()}
    if len(tested) != 96 or tested != plan["walls"].keys():
        raise ValueError("Incomplete downtown threshold checks")


def verify_report(layer, changes):
    folder = HOUSES if layer == "houses" else DOWNTOWN
    report = stage.read(folder / "verify.json")
    if report != stage.read(folder / "install.json"):
        raise ValueError(f"{layer} install and verify disagree")
    if layer == "houses":
        probe = stage.read(HOUSES / "probe.json")
        sites = report["sites"]
        actors = report["batches"]
        ids = {key: row["id"] for key, row in sites.items()}
        if (stage.digest(ids) != HOUSE_IDS or probe["failures"]
                or report["level"] != stage.LEVEL or probe["level"] != stage.LEVEL
                or probe["input_sha"] != report["input_sha"]
                or report["input_sha"] != stage.read(ARC)["frozen_transfer_seal"]
                or report["input_sha"] != stage.read(HOUSES / "live/receipt.json")["seal"]
                or {row["ref"] for row in probe["doors"].values()} != sites.keys()
                or {row["batch"] for row in sites.values()} != actors.keys()):
            raise ValueError("Expected the verified 134-house R12C selection and passing probes")
        for row in (*sites.values(), *actors.values()):
            if package(row["mesh"]) not in changes:
                raise ValueError(f"Missing R12 mesh {row['mesh']}")
    else:
        actors = report["actors"]
        inputs = DOWNTOWN / "inputs.json"
        if (report["input_sha"] != stage.sha(inputs)
                or actors.keys() != stage.read(inputs)["actors"].keys()):
            raise ValueError("Downtown inputs changed")
        verify_access(report["input_sha"])
        assets = {package(p) for p in report["assets"]}
        if assets != {k for k in changes if k.startswith(PREFIX[layer])}:
            raise ValueError("Downtown asset list differs from verification")
    if {package(row["package"]) for row in actors.values()} != {
        k for k in changes if k.startswith(ACTORS)
    }:
        raise ValueError("External actor packages differ from verification")


def apply_changes(layer, old, changes):
    replaced = changes.keys() & old.keys()
    added = changes.keys() - old.keys()
    count = 17 if layer == "houses" else 3
    if (len(replaced) != count or not added
            or any(not k.startswith(ACTORS) or old[k] == changes[k] for k in replaced)
            or any(not k.startswith(PREFIX[layer]) for k in added)):
        raise ValueError(f"Unexpected replacements or additions in {layer}")
    for name, digest in changes.items():
        if (not re.fullmatch(r"Content/(?:\w+/)*\w+\.uasset", name)
                or not re.fullmatch("[a-f0-9]{64}", digest)):
            raise ValueError(f"Invalid package or hash: {name}")
    return old | changes


def audit(layer, mode, *, recording=None):
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    source = stage.read(region.REFERENCE / "packaged.json")
    if stage.digest(source) != region.R8I_SOURCE:
        raise ValueError("R8i reference manifest mismatch")
    old = region.content(source)
    if layer == "downtown":
        houses = stage.read(recovery("houses") / "changes.json")
        old = apply_changes("houses", old, houses)
    folder = HOUSES if layer == "houses" else DOWNTOWN
    saved = recovery(layer)
    changes = stage.read((folder if mode == "plan" else saved) / "changes.json")
    if layer == "downtown" and not houses.keys().isdisjoint(changes):
        raise ValueError("Downtown changes would overwrite the houses")
    new = apply_changes(layer, old, changes)
    if recording is not None:
        region.compare("Content to record", new, recording)
        verify_report("houses", houses)
    if mode in ("plan", "installed"):
        if layer == "downtown":
            region.compare("Prior houses", houses, stage.read(HOUSES / "changes.json"))
        region.compare(layer, changes, stage.read(folder / "changes.json"))
        verify_report(layer, changes)
        region.compare("R12C stage", new, region.content(stage.inventory(TRIAL)))
        project = TRIAL
    else:
        project = saved / "withdrawn" if mode == "restored" else region.ROOT
    return region.transfer(mode, old, new, saved, project, layer=layer, changes=stage.digest(changes))


def final(mode):
    if not __debug__ or mode not in ("record", "check"):
        raise ValueError("Use final record or final check with assertions enabled")
    files = {"Content/" + k: v for k, v in stage.inventory(region.ROOT / "Content", True).items()}
    receipt = {}
    prefixes = ["Content/", "Content/MarketSquare/", "Content/R19Pilot/", ACTORS, *PREFIX.values()]
    for folder in ("CityBlocks", "StreetFinish", "Traffic", "Corridors", "Lighting"):
        if (region.ROOT / "Content/World/Regional" / folder).is_dir():
            prefixes.append("Content/World/Regional/" + folder + "/")
    for prefix in prefixes:
        group = {k: v for k, v in files.items() if k.startswith(prefix)}
        if not group:
            raise ValueError(f"Missing installed packages under {prefix}")
        receipt[prefix] = dict(files=len(group), sha256=stage.digest(group))
    if mode == "record":
        if receipt["Content/MarketSquare/"] != MARKET_SQUARE:
            raise ValueError("MarketSquare does not match the pre-promotion packages")
        audit("downtown", "installed", recording=files)
        with RECEIPT.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(receipt, out, indent=2)
            out.write("\n")
    region.compare("Baseline content", stage.read(RECEIPT), receipt)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layer", choices=(*PREFIX, "final"))
    parser.add_argument("mode", choices=("plan", "check", "installed", "restore", "restored", "record"))
    parser.add_argument("--actions", action="store_true")
    args = parser.parse_args()
    if args.layer == "final":
        print(json.dumps(final(args.mode)))
    elif args.mode == "record":
        parser.error("Only the final content receipt can be recorded")
    else:
        result = audit(args.layer, args.mode)
        print(json.dumps(result if args.actions else result["summary"]))
