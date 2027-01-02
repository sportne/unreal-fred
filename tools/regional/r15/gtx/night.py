"""R16 paired visits. Preserve the Hanover poses, simulation and scoring spans."""

import re


def read(score, tag, name, plan, seen, mode):
    """The night ShadowDepths pass can round to zero. Require explicit samples."""
    log = score.OUT / tag / (name + ".log")
    samples = verify(log.read_text(encoding="utf-8-sig"), plan, mode)
    original = score.OPTIONAL
    try:
        score.OPTIONAL = original | {"shadow"}
        data, changes, version = score.read(tag, name, plan, seen)
    finally:
        score.OPTIONAL = original
    for a, b in plan["score"]:
        if any("shadow" not in row for row in data[a:b]):
            raise ValueError(f"Missing night shadow counter in {tag}/{name}")
    return data, changes, version, samples


def routes(plans, mode):
    names = {
        "citya": ("Square",),
        "walka": ("WilliamWalk", "TerraceWalk", "LeeWalk"),
        "outa": ("Outside",),
    }
    visits = {}
    for batch, subset in names.items():
        visits[batch] = {}
        for name in subset:
            plan = plans[batch][name].copy()
            commands = [f"8:Fred.Lighting.Pools {int(mode == 'on')}", "35:Fred.Dev night"]
            commands.extend(f"{a-12}:Fred.Lighting.Status" for a, _ in plan["score"])
            plan["commands"] = ",".join([*commands, plan["commands"]])
            visits[batch][name] = plan
    return visits


def verify(text, plan, mode):
    if not re.search(r"LogFredDev: (?:Display: )?action=night .* day=280\.00 playing=0 ", text):
        raise ValueError("Night preset was not held")
    events = re.findall(r'CSVEvent "CsvExecCommand : Fred.Lighting.Status" \[Frame (\d+)\]', text)
    expected = [a - 12 for a, _ in plan["score"]]
    if list(map(int, events)) != expected:
        raise ValueError(f"Missing or misplaced lighting samples: {events}")
    reports = re.findall(r"LogFredLighting: (?:Display: )?status ([^\r\n]+)", text)
    samples = []
    for tick, report in zip(expected, reports, strict=True):
        fields = dict(pair.split("=") for pair in report.split())
        active = int(fields["active"])
        # Archived runs predate the reach control and always used eight slots.
        selection = tuple(fields.get(k) for k in ("reach", "budget", "rangeCM"))
        if selection not in ((None, None, None), ("0", "8", "6500"), ("1", "24", "8500")):
            raise ValueError(f"Unexpected lamp selection at {tick}: {report}")
        budget = 24 if selection[0] == "1" else 8
        if not (
            int(fields["pools"]) == int(mode == "on")
            and fields["sky"] == "1"
            and abs(float(fields["solarZ"]) + .866) < .001
            and abs(float(fields["factor"]) - 1) < .001
            and 0 <= active <= budget
            and (mode == "on" or active == 0)
        ):
            raise ValueError(f"Unexpected lighting at {tick}: {report}")
        samples.append(dict(tick=tick, active=active, fixtures=int(fields["fixtures"]),
                            pending=int(fields["pending"])))
    return samples
