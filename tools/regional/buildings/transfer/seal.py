"""Record the exact generators, development descriptions and kit used for M5."""

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILDINGS = HERE.parent
TOOLS = BUILDINGS.parents[1]
FAMILIES = ("storefronts", "residential", "urban")


def fingerprints():
    for folder in [
        *(BUILDINGS / name for name in FAMILIES),
        TOOLS / "phase4b/residential",
        BUILDINGS / "r9",
    ]:
        files = sorted(
            p
            for p in folder.iterdir()
            if p.suffix in (".py", ".json") and not p.name.startswith("test")
        )
        data = hashlib.sha256()
        for p in files:
            data.update(p.name.encode() + b"\0")
            data.update(hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).digest())
        if not files:
            raise RuntimeError(str(folder))
        yield folder.relative_to(TOOLS).as_posix(), data.hexdigest()


def verify():
    rows = (HERE / "controls.sha256").read_text(encoding="utf8").splitlines()
    current = [f"{digest}  {name}" for name, digest in fingerprints()]
    if rows != current:
        raise ValueError(
            "Building sources differ from the Milestone 5 study. Recheck this comparison before reusing its conclusions."
        )


if __name__ == "__main__":
    verify()
