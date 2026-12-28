"""R11A single correction. Increase neighbor evidence on the same locked inputs."""

from shutil import copyfile

from experiment import MAX_RADIUS, ROOT, sample_sites, shape
from fresh import load, require, save
from shape_study import context
from split_study import loadable
from validation import run, source
from validation_select import LOCKED
from validation_select import TARGET as PRIOR

TARGET = PRIOR.parent / "Aplus"


def expand():
    inputs, results, rows = source(PRIOR / "base")
    require(list(inputs) == LOCKED, "Changed cohort")
    plans = {p["id"]: p for p in context()[1]}
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    wide = sample_sites(plans, LOCKED, pins, radius=MAX_RADIUS)
    for key, original in inputs.items():
        site = wide[key]
        require(
            site["plan"] == original["plan"]
            and site["xyz"] == original["xyz"]
            and site["neighbor_radius_m"] == MAX_RADIUS
            and shape(site["neighbors"]).covers(shape(original["neighbors"])),
            f"Expanded evidence lost input at {key}",
        )
    return {"inputs": wide, "results": results, "placements": rows}


def main():
    names = ("selection.json", "tickets.json", "observations.json")
    require(
        not any((TARGET / s).exists() for s in (*names, "base", "before", "revised")),
        "Preserve R11A+ trial",
    )
    save(TARGET / "base", expand())
    for name in names:
        copyfile(PRIOR / name, TARGET / name)
    before, revised = run(TARGET)
    previous = source(PRIOR / "revised")[2]
    for key, log in revised["audit"].items():
        plan = revised["inputs"][key]["plan"]
        old = [p for p in previous if p["site"] == key]
        new = [p for p in revised["placements"] if p["site"] == key]
        changed = old != loadable(new)
        print(
            key,
            "changed" if changed else "unchanged",
            plan["access"].get("distance"),
            log["status"],
            log.get("reason", ""),
            log["route"],
            flush=True,
        )
    save(TARGET / "before", before)
    save(TARGET / "revised", revised)
    print(revised["summary"], revised["seconds"])


if __name__ == "__main__":
    main()
